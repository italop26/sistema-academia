from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.domain import utcnow
from app.models import Base


class TrialClass(Base):
    __tablename__ = "trial_classes"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="interval"),
        CheckConstraint("version >= 1 AND schedule_version >= 1", name="versions"),
        CheckConstraint(
            "status IN ('agendada', 'confirmada', 'realizada', 'cancelada', 'faltou')",
            name="status",
        ),
        Index("ix_trial_classes_schedule", "starts_at", "ends_at", "status"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    student_id: Mapped[str] = mapped_column(ForeignKey("students.id", ondelete="RESTRICT"))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16), default="agendada")
    version: Mapped[int] = mapped_column(Integer, default=1)
    schedule_version: Mapped[int] = mapped_column(Integer, default=1)
    request_key: Mapped[str] = mapped_column(String(36), unique=True)
    request_fingerprint: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TrialMessage(Base):
    __tablename__ = "trial_messages"
    __table_args__ = (
        UniqueConstraint("trial_id", "schedule_version", name="uq_trial_message_schedule"),
        CheckConstraint("status IN ('pending', 'sent', 'suppressed', 'failed')", name="status"),
        CheckConstraint("attempts >= 0 AND attempts <= 3", name="attempts"),
        Index("ix_trial_messages_due", "status", "due_at"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    trial_id: Mapped[str] = mapped_column(ForeignKey("trial_classes.id", ondelete="RESTRICT"))
    schedule_version: Mapped[int] = mapped_column(Integer)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(16), default="pending")
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    receipt: Mapped[str | None] = mapped_column(String(80))
    message: Mapped[str | None] = mapped_column(String(500))
