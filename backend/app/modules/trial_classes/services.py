import hashlib
from datetime import UTC, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_engine, write_transaction
from app.core.domain import required, utcnow
from app.core.errors import ApplicationError
from app.modules.audit.repositories import record_event
from app.modules.students.repositories import StudentRepository
from app.modules.trial_classes.models import TrialClass, TrialMessage
from app.modules.trial_classes.repositories import TrialRepository
from app.modules.trial_classes.schemas import TrialPublic

ACTIVE = ("agendada", "confirmada")


def aware(value):
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def snapshot(trial):
    return TrialPublic.model_validate(trial).model_dump(mode="json")


class TrialService:
    def __init__(self, repository: TrialRepository):
        self.repository = repository
        self.session = repository.session

    def validate_schedule(self, data, excluding=None):
        if data.starts_at <= utcnow():
            raise ApplicationError("past_schedule", "Escolha um horário futuro.", 409)
        if self.repository.overlap(data.starts_at, data.ends_at, excluding):
            raise ApplicationError("schedule_conflict", "Já existe uma aula nesse intervalo.", 409)

    def add_message(self, trial):
        self.session.add(
            TrialMessage(
                trial_id=trial.id,
                schedule_version=trial.schedule_version,
                due_at=max(utcnow(), aware(trial.starts_at) - timedelta(hours=24)),
            )
        )

    def suppress(self, trial):
        for message in self.repository.messages(trial.id):
            if message.status == "pending":
                message.status = "suppressed"

    def create(self, data, actor_id):
        fingerprint = hashlib.sha256(
            data.model_dump_json(exclude={"request_key"}).encode()
        ).hexdigest()
        with write_transaction(self.session):
            previous = self.repository.by_key(str(data.request_key))
            if previous:
                if previous.request_fingerprint != fingerprint:
                    raise ApplicationError(
                        "request_conflict", "Chave usada em outra solicitação.", 409
                    )
                return TrialPublic.model_validate(previous)
            student = required(StudentRepository(self.session).get(str(data.student_id)), "Aluno")
            if not student.is_active:
                raise ApplicationError("inactive_student", "Selecione um aluno ativo.", 409)
            self.validate_schedule(data)
            trial = TrialClass(
                student_id=str(data.student_id),
                starts_at=data.starts_at,
                ends_at=data.ends_at,
                request_key=str(data.request_key),
                request_fingerprint=fingerprint,
            )
            self.session.add(trial)
            self.session.flush()
            self.add_message(trial)
            record_event(
                self.session, "trial_class", trial.id, "created", actor_id, snapshot(trial)
            )
            return TrialPublic.model_validate(trial)

    def change(self, trial_id, data, actor_id, reschedule=False):
        with write_transaction(self.session):
            trial = required(self.repository.get(trial_id), "Aula")
            if trial.version != data.expected_version:
                raise ApplicationError(
                    "stale_version", "A aula mudou. Atualize antes de continuar.", 409
                )
            if trial.status not in ACTIVE:
                raise ApplicationError("closed_trial", "Esta aula já foi finalizada.", 409)
            before = snapshot(trial)
            if reschedule:
                if aware(trial.starts_at) <= utcnow():
                    raise ApplicationError("started_trial", "A aula já começou.", 409)
                student = required(StudentRepository(self.session).get(trial.student_id), "Aluno")
                if not student.is_active:
                    raise ApplicationError("inactive_student", "Aluno inativo.", 409)
                self.validate_schedule(data, trial.id)
                if (aware(trial.starts_at), aware(trial.ends_at)) == (data.starts_at, data.ends_at):
                    raise ApplicationError("same_schedule", "Informe um novo intervalo.", 409)
                self.suppress(trial)
                trial.starts_at, trial.ends_at = data.starts_at, data.ends_at
                trial.schedule_version += 1
                trial.status = "agendada"
                self.add_message(trial)
                action = "rescheduled"
            else:
                if data.status == "confirmada" and (
                    trial.status != "agendada" or aware(trial.starts_at) <= utcnow()
                ):
                    raise ApplicationError(
                        "invalid_confirmation", "Aula indisponível para confirmação.", 409
                    )
                if data.status in ("realizada", "faltou") and aware(trial.starts_at) > utcnow():
                    raise ApplicationError("future_outcome", "Aguarde o início da aula.", 409)
                trial.status = data.status
                self.suppress(trial)
                action = data.status
            trial.version += 1
            record_event(
                self.session,
                "trial_class",
                trial.id,
                action,
                actor_id,
                snapshot(trial),
                before,
                data.reason,
            )
            return TrialPublic.model_validate(trial)


def simulate_message(trial, message):
    # Local effect only. A real provider requires its own idempotency contract.
    return (
        f"TEST-TRIAL-{message.id}",
        "SIMULAÇÃO — NENHUMA MENSAGEM REAL FOI ENVIADA. "
        "Solicitação de confirmação da aula experimental em "
        f"{aware(trial.starts_at).isoformat()}.",
    )


def deliver(message_id, sender=simulate_message):
    if not get_settings().trial_reminders_enabled:
        return "disabled"
    with Session(get_engine(), expire_on_commit=False) as session:
        with write_transaction(session):
            message = session.get(TrialMessage, message_id)
            if not message or message.status != "pending":
                return "ignored"
            trial = session.get(TrialClass, message.trial_id)
            now = utcnow()
            student = StudentRepository(session).get(trial.student_id)
            if (
                trial.status != "agendada"
                or not student.is_active
                or message.schedule_version != trial.schedule_version
                or aware(trial.starts_at) <= now
            ):
                message.status = "suppressed"
                return "suppressed"
            if aware(message.due_at) > now:
                return "early"
            message.attempts += 1
            try:
                receipt, text = sender(trial, message)
            except (TimeoutError, ConnectionError):
                message.status = "failed" if message.attempts >= 3 else "pending"
                message.due_at = now + timedelta(minutes=message.attempts)
                return message.status
            message.status, message.sent_at = "sent", now
            message.receipt, message.message = receipt, text
            record_event(
                session,
                "trial_class",
                trial.id,
                "confirmation_simulated",
                None,
                {
                    "message_id": message.id,
                    "schedule_version": message.schedule_version,
                    "receipt": receipt,
                },
            )
            return "sent"


def pending_messages():
    if not get_settings().trial_reminders_enabled:
        return []
    with Session(get_engine()) as session:
        return list(
            session.scalars(
                select(TrialMessage.id)
                .where(
                    TrialMessage.status == "pending",
                    TrialMessage.due_at <= utcnow(),
                )
                .order_by(TrialMessage.due_at, TrialMessage.id)
                .limit(50)
            )
        )
