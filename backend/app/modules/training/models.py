from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.domain import utcnow
from app.models import Base


class TrainingModality(Base):
    __tablename__ = "training_modalities"

    code: Mapped[str] = mapped_column(String(24), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    description: Mapped[str] = mapped_column(Text)
    exercises: Mapped[list["Exercise"]] = relationship(back_populates="modality")
    programs: Mapped[list["TrainingProgram"]] = relationship(back_populates="modality")


class Exercise(Base):
    __tablename__ = "exercises"
    __table_args__ = (
        UniqueConstraint("modality_code", "name", name="uq_exercises_modality_name"),
        CheckConstraint("status IN ('active', 'archived')", name="status"),
        Index("ix_exercises_modality_status_name", "modality_code", "status", "name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    modality_code: Mapped[str] = mapped_column(
        ForeignKey("training_modalities.code", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)
    equipment: Mapped[str | None] = mapped_column(String(160))
    difficulty: Mapped[str] = mapped_column(String(20), default="iniciante", nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(12), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    modality: Mapped[TrainingModality] = relationship(back_populates="exercises")


class TrainingProgram(Base):
    __tablename__ = "training_programs"
    __table_args__ = (
        UniqueConstraint("modality_code", "name", "version", name="uq_program_modality_name_version"),
        CheckConstraint("status IN ('draft', 'published', 'archived')", name="status"),
        CheckConstraint("version >= 1", name="version"),
        Index("ix_training_programs_modality_status", "modality_code", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    modality_code: Mapped[str] = mapped_column(
        ForeignKey("training_modalities.code", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    objective: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[str] = mapped_column(String(24), default="iniciante", nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(12), default="draft", nullable=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    modality: Mapped[TrainingModality] = relationship(back_populates="programs")
    days: Mapped[list["TrainingDay"]] = relationship(
        back_populates="program", cascade="all, delete-orphan", order_by="TrainingDay.position"
    )


class TrainingDay(Base):
    __tablename__ = "training_days"
    __table_args__ = (
        UniqueConstraint("program_id", "position", name="uq_training_days_position"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    program_id: Mapped[str] = mapped_column(
        ForeignKey("training_programs.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    program: Mapped[TrainingProgram] = relationship(back_populates="days")
    exercises: Mapped[list["TrainingDayExercise"]] = relationship(
        back_populates="day", cascade="all, delete-orphan", order_by="TrainingDayExercise.position"
    )


class TrainingDayExercise(Base):
    __tablename__ = "training_day_exercises"
    __table_args__ = (
        UniqueConstraint("day_id", "position", name="uq_day_exercises_position"),
        CheckConstraint("sets IS NULL OR sets BETWEEN 1 AND 20", name="sets_range"),
        CheckConstraint("duration_seconds IS NULL OR duration_seconds BETWEEN 1 AND 7200", name="duration_range"),
        CheckConstraint("rest_seconds IS NULL OR rest_seconds BETWEEN 0 AND 3600", name="rest_range"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    day_id: Mapped[str] = mapped_column(
        ForeignKey("training_days.id", ondelete="CASCADE"), nullable=False, index=True
    )
    exercise_id: Mapped[str] = mapped_column(
        ForeignKey("exercises.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    sets: Mapped[int | None] = mapped_column(Integer)
    repetitions: Mapped[str | None] = mapped_column(String(32))
    duration_seconds: Mapped[int | None] = mapped_column(Integer)
    rest_seconds: Mapped[int | None] = mapped_column(Integer)
    coach_notes: Mapped[str | None] = mapped_column(Text)
    day: Mapped[TrainingDay] = relationship(back_populates="exercises")
    exercise: Mapped[Exercise] = relationship()


class PlanTrainingOption(Base):
    __tablename__ = "plan_training_options"
    __table_args__ = (
        CheckConstraint("is_recommended IN (false, true)", name="recommended_boolean"),
    )

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("plans.id", ondelete="RESTRICT"), primary_key=True
    )
    program_id: Mapped[str] = mapped_column(
        ForeignKey("training_programs.id", ondelete="RESTRICT"), primary_key=True
    )
    is_recommended: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    program: Mapped[TrainingProgram] = relationship()


class EnrollmentProgramAssignment(Base):
    __tablename__ = "enrollment_program_assignments"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'ended')", name="status"),
        CheckConstraint("source IN ('admin', 'student', 'recommended')", name="source"),
        CheckConstraint("ends_at IS NULL OR ends_at >= starts_at", name="time_order"),
        Index(
            "uq_enrollment_program_active",
            "enrollment_id",
            unique=True,
            sqlite_where=text("status = 'active'"),
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    enrollment_id: Mapped[str] = mapped_column(
        ForeignKey("enrollments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    program_id: Mapped[str] = mapped_column(
        ForeignKey("training_programs.id", ondelete="RESTRICT"), nullable=False
    )
    assigned_by: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="RESTRICT"))
    source: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(8), default="active", nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    enrollment: Mapped["Enrollment"] = relationship()
    program: Mapped[TrainingProgram] = relationship()


class WorkoutSession(Base):
    __tablename__ = "workout_sessions"
    __table_args__ = (
        CheckConstraint("status = 'completed'", name="status"),
        Index("ix_workout_sessions_assignment_completed", "assignment_id", "completed_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    assignment_id: Mapped[str] = mapped_column(
        ForeignKey("enrollment_program_assignments.id", ondelete="RESTRICT"), nullable=False
    )
    day_id: Mapped[str] = mapped_column(
        ForeignKey("training_days.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(12), default="completed", nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    assignment: Mapped[EnrollmentProgramAssignment] = relationship()
    day: Mapped[TrainingDay] = relationship()
