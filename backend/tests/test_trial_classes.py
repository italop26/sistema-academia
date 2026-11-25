from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from test_business import ADMIN_ID, MEMBER_ID
from test_business import business_client as business_client
from test_business import business_db as business_db

from app.core.config import get_settings
from app.core.errors import ApplicationError
from app.core.security import create_access_token
from app.modules.trial_classes.models import TrialClass, TrialMessage
from app.modules.trial_classes.repositories import TrialRepository
from app.modules.trial_classes.schemas import TrialCreate
from app.modules.trial_classes.services import TrialService, deliver

ROOT = "/admin/trial-classes"


@pytest.fixture
def clock(monkeypatch):
    class Clock:
        now = datetime(2028, 2, 10, 12, tzinfo=UTC)

    clock = Clock()
    monkeypatch.setattr("app.modules.trial_classes.services.utcnow", lambda: clock.now)
    monkeypatch.setenv("TRIAL_REMINDERS_ENABLED", "true")
    get_settings.cache_clear()
    return clock


def payload(client, clock, hours=25):
    student = client.post("/admin/students", json={"name": "Aluno experimental"}).json()
    start = clock.now + timedelta(hours=hours)
    return {
        "student_id": student["id"],
        "request_key": str(uuid4()),
        "starts_at": start.isoformat(),
        "ends_at": (start + timedelta(hours=1)).isoformat(),
    }


def test_create_replay_conflict_adjacent_and_history(business_client, clock):
    data = payload(business_client, clock)
    first = business_client.post(ROOT, json=data)
    assert first.status_code == 201
    assert business_client.post(ROOT, json=data).json() == first.json()
    assert business_client.post(ROOT, json={**data, "request_key": str(uuid4())}).status_code == 409
    adjacent = {
        **data,
        "request_key": str(uuid4()),
        "starts_at": data["ends_at"],
        "ends_at": (clock.now + timedelta(hours=27)).isoformat(),
    }
    assert business_client.post(ROOT, json=adjacent).status_code == 201
    assert (
        business_client.post(
            ROOT, json={**adjacent, "request_key": data["request_key"]}
        ).status_code
        == 409
    )
    events = business_client.get(
        f"/admin/history?entity_type=trial_class&entity_id={first.json()['id']}"
    ).json()
    assert len(events) == 1 and events[0]["action"] == "created"


@pytest.mark.parametrize("start,end,code", [(-1, 1, 409), (1, 1, 422), (1, 6, 422)])
def test_invalid_intervals(business_client, clock, start, end, code):
    data = payload(business_client, clock)
    data.update(
        starts_at=(clock.now + timedelta(hours=start)).isoformat(),
        ends_at=(clock.now + timedelta(hours=end)).isoformat(),
    )
    assert business_client.post(ROOT, json=data).status_code == code


def test_timezone_required_and_permissions(business_client, clock):
    data = payload(business_client, clock)
    assert (
        business_client.post(ROOT, json={**data, "starts_at": "2028-02-11T13:00:00"}).status_code
        == 422
    )
    business_client.headers["Authorization"] = f"Bearer {create_access_token(MEMBER_ID)[0]}"
    assert business_client.post(ROOT, json=data).status_code == 403
    business_client.headers.clear()
    assert business_client.get(ROOT).status_code == 401


def test_simulation_boundary_and_duplicates(business_client, business_db, clock):
    row = business_client.post(ROOT, json=payload(business_client, clock)).json()
    msg = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    assert deliver(msg["id"]) == "early"
    clock.now += timedelta(hours=1)
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(deliver, [msg["id"]] * 8))
    assert outcomes.count("sent") == 1
    assert outcomes.count("ignored") == 7
    result = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    assert result["attempts"] == 1 and "SIMULAÇÃO" in result["message"]
    assert business_client.get(ROOT).json()[0]["status"] == "agendada"


def test_reschedule_cancel_and_stale_tasks(business_client, clock):
    data = payload(business_client, clock, 3)
    row = business_client.post(ROOT, json=data).json()
    old = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    changed = business_client.post(
        f"{ROOT}/{row['id']}/reschedule",
        json={
            "starts_at": (clock.now + timedelta(hours=5)).isoformat(),
            "ends_at": (clock.now + timedelta(hours=6)).isoformat(),
            "expected_version": 1,
            "reason": "Pedido do aluno",
        },
    )
    assert changed.status_code == 200 and changed.json()["schedule_version"] == 2
    assert deliver(old["id"]) == "ignored"
    assert (
        business_client.post(
            f"{ROOT}/{row['id']}/status",
            json={
                "status": "cancelada",
                "expected_version": 1,
                "reason": "Tela antiga",
            },
        ).status_code
        == 409
    )
    assert (
        business_client.post(
            f"{ROOT}/{row['id']}/status",
            json={
                "status": "cancelada",
                "expected_version": 2,
                "reason": "Cancelou a aula",
            },
        ).status_code
        == 200
    )
    new = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    assert deliver(new["id"]) == "ignored"
    assert business_client.post(ROOT, json={**data, "request_key": str(uuid4())}).status_code == 201


def test_started_and_inactive_students_do_not_receive(business_client, clock):
    data = payload(business_client, clock, 1)
    row = business_client.post(ROOT, json=data).json()
    message = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    clock.now += timedelta(hours=1)
    assert deliver(message["id"]) == "suppressed"
    data = payload(business_client, clock, 2)
    row = business_client.post(ROOT, json=data).json()
    business_client.post(
        f"/admin/students/{data['student_id']}/deactivate", json={"reason": "Inativo"}
    )
    message = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    assert deliver(message["id"]) == "suppressed"


def test_concurrent_bookings_have_one_winner(business_client, business_db, clock):
    data = payload(business_client, clock)

    def create(_):
        with Session(business_db, expire_on_commit=False) as session:
            try:
                TrialService(TrialRepository(session)).create(
                    TrialCreate(**{**data, "request_key": str(uuid4())}), ADMIN_ID
                )
                return "created"
            except ApplicationError as exc:
                return exc.code

    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes = list(pool.map(create, range(4)))
    assert outcomes.count("created") == 1
    assert outcomes.count("schedule_conflict") == 3


def test_send_failure_retries_are_bounded(business_client, clock):
    row = business_client.post(ROOT, json=payload(business_client, clock, 6)).json()
    message = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]

    def unavailable(*_):
        raise TimeoutError

    for outcome in ["pending", "pending", "failed"]:
        assert deliver(message["id"], unavailable) == outcome
        clock.now += timedelta(minutes=4)
    assert deliver(message["id"]) == "ignored"


def test_audit_failure_rolls_back_schedule(business_client, business_db, clock, monkeypatch):
    data = payload(business_client, clock)

    def broken(*_, **__):
        raise RuntimeError("injected")

    monkeypatch.setattr("app.modules.trial_classes.services.record_event", broken)
    with Session(business_db) as session, pytest.raises(RuntimeError):
        TrialService(TrialRepository(session)).create(TrialCreate(**data), ADMIN_ID)
    with Session(business_db) as session:
        assert session.scalar(select(func.count()).select_from(TrialClass)) == 0
        assert session.scalar(select(func.count()).select_from(TrialMessage)) == 0


def test_schema_matches_migration(business_db):
    command.check(Config("alembic.ini"))


@pytest.mark.parametrize("start,end", [(24.5, 25.5), (25.5, 26.5), (24, 27), (25.2, 25.8)])
def test_partial_and_contained_overlaps_are_blocked(business_client, clock, start, end):
    data = payload(business_client, clock)
    assert business_client.post(ROOT, json=data).status_code == 201
    data.update(
        request_key=str(uuid4()),
        starts_at=(clock.now + timedelta(hours=start)).isoformat(),
        ends_at=(clock.now + timedelta(hours=end)).isoformat(),
    )
    assert business_client.post(ROOT, json=data).status_code == 409


def test_timezone_filters_and_pagination(business_client, clock):
    data = payload(business_client, clock)
    row = business_client.post(ROOT, json=data).json()
    found = business_client.get(
        ROOT,
        params={
            "starts_from": "2028-02-11T10:00:00-03:00",
            "starts_before": "2028-02-11T11:00:00-03:00",
        },
    )
    assert found.status_code == 200 and found.json()[0]["id"] == row["id"]
    assert business_client.get(ROOT, params={"offset": 1}).json() == []
    assert business_client.get(ROOT, params={"status": "cancelada"}).json() == []


def test_outcomes_and_confirmation_do_not_mark_checkin(business_client, clock):
    row = business_client.post(ROOT, json=payload(business_client, clock, 1)).json()
    path = f"{ROOT}/{row['id']}/status"
    assert (
        business_client.post(
            path, json={"status": "realizada", "expected_version": 1, "reason": "Ainda não ocorreu"}
        ).status_code
        == 409
    )
    assert (
        business_client.post(
            path, json={"status": "confirmada", "expected_version": 1, "reason": "Aluno confirmou"}
        ).status_code
        == 200
    )
    message = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    assert deliver(message["id"]) == "ignored"
    clock.now += timedelta(hours=1)
    assert (
        business_client.post(
            path, json={"status": "realizada", "expected_version": 2, "reason": "Aula realizada"}
        ).status_code
        == 200
    )
    assert (
        business_client.get(f"/admin/attendance/students/{row['student_id']}").json()[
            "total_visits"
        ]
        == 0
    )


def test_cancel_racing_with_delivery_cannot_send_after_cancel(business_client, business_db, clock):
    from app.modules.trial_classes.schemas import TrialChange

    row = business_client.post(ROOT, json=payload(business_client, clock, 1)).json()
    message = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]

    def cancel():
        with Session(business_db, expire_on_commit=False) as session:
            TrialService(TrialRepository(session)).change(
                row["id"],
                TrialChange(
                    status="cancelada",
                    expected_version=1,
                    reason="Cancelamento concorrente",
                ),
                ADMIN_ID,
            )
        return "cancelled"

    with ThreadPoolExecutor(max_workers=2) as pool:
        cancellation = pool.submit(cancel)
        sending = pool.submit(deliver, message["id"])
        assert cancellation.result() == "cancelled"
        assert sending.result() in ("sent", "ignored")
    assert deliver(message["id"]) == "ignored"
    with Session(business_db) as session:
        assert session.get(TrialClass, row["id"]).status == "cancelada"
        assert session.get(TrialMessage, message["id"]).attempts <= 1


def test_delivery_audit_failure_can_recover_without_two_receipts(
    business_client, clock, monkeypatch
):
    from app.modules.trial_classes import services

    row = business_client.post(ROOT, json=payload(business_client, clock, 1)).json()
    message = business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]
    real_audit = services.record_event

    def broken(*_, **__):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(services, "record_event", broken)
    with pytest.raises(RuntimeError):
        deliver(message["id"])
    assert business_client.get(f"{ROOT}/{row['id']}/messages").json()[0]["attempts"] == 0
    monkeypatch.setattr(services, "record_event", real_audit)
    assert deliver(message["id"]) == "sent"
    assert deliver(message["id"]) == "ignored"


def test_downgrade_preserves_existing_trial_history(business_client, business_db, clock):
    assert business_client.post(ROOT, json=payload(business_client, clock)).status_code == 201
    with pytest.raises(RuntimeError, match="histórico"):
        command.downgrade(Config("alembic.ini"), "20261112_03")
