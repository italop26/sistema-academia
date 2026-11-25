"""Prévia com dados fictícios, exclusivamente no volume separado de academia-preview."""

import os
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

if os.getenv("PREVIEW_ONLY") != "1" or os.getenv("DATABASE_URL") != (
    "sqlite+pysqlite:///./data/preview.db"
):
    raise SystemExit("Use somente compose.preview.yaml com SQLite separado.")

from alembic import command
from alembic.config import Config
from app.core.config import get_settings
from app.core.database import get_engine
from app.core.domain import local_today
from app.modules.billing.models import MonthlyFee
from app.modules.enrollments.models import Enrollment
from app.modules.plans.models import Plan
from app.modules.students.models import Student
from app.modules.trial_classes.models import TrialClass, TrialMessage
from sqlalchemy import select
from sqlalchemy.orm import Session

code_path = Path("/app/data/initial-setup-code.txt")
if not code_path.exists():
    code_path.write_text(secrets.token_urlsafe(36), encoding="utf-8")
    code_path.chmod(0o600)
os.environ["BOOTSTRAP_TOKEN"] = code_path.read_text(encoding="utf-8").strip()
get_settings.cache_clear()
command.upgrade(Config("alembic.ini"), "head")

# A presença de qualquer aluno impede repetir o seed e preserva as alterações da prévia.
with Session(get_engine()) as session, session.begin():
    if not session.scalar(select(Student.id).limit(1)):
        students = [
            Student(name=name)
            for name in (
                "Ana Lima · demonstração",
                "Bruno Alves · demonstração",
                "Camila Rocha · demonstração",
                "Diego Santos · demonstração",
            )
        ]
        plan = Plan(name="Pilates essencial · demonstração", monthly_amount_cents=24000)
        session.add_all([*students, plan])
        session.flush()
        today = local_today()
        for student in students[:2]:
            enrollment = Enrollment(
                student_id=student.id,
                plan_id=plan.id,
                starts_on=today,
                due_day=10,
                amount_cents=24000,
            )
            session.add(enrollment)
            session.flush()
            session.add(
                MonthlyFee(
                    enrollment_id=enrollment.id,
                    competence=today.replace(day=1),
                    due_on=today.replace(day=10),
                    amount_cents=24000,
                )
            )
        for index, student in enumerate(students):
            start = (datetime.now(UTC) + timedelta(days=index + 1)).replace(
                hour=12 + index,
                minute=0,
                second=0,
                microsecond=0,
            )
            trial = TrialClass(
                student_id=student.id,
                starts_at=start,
                ends_at=start + timedelta(hours=1),
                request_key=str(uuid4()),
                request_fingerprint="demo".ljust(64, "0"),
            )
            session.add(trial)
            session.flush()
            session.add(
                TrialMessage(
                    trial_id=trial.id,
                    schedule_version=1,
                    due_at=start - timedelta(hours=24),
                )
            )

access = Path("/preview-access/setup-code.txt")
access.parent.mkdir(parents=True, exist_ok=True)
access.write_text(os.environ["BOOTSTRAP_TOKEN"], encoding="utf-8")
access.chmod(0o600)
print(
    "Prévia preparada; código inicial salvo em .preview/setup-code.txt. Sem conta padrão."
)
os.execvp("uvicorn", ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"])
