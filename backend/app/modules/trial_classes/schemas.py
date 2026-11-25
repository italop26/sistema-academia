from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from app.core.domain import Input, Output, Reason

TrialStatus = Literal["agendada", "confirmada", "realizada", "cancelada", "faltou"]


class ScheduleInput(Input):
    starts_at: AwareDatetime
    ends_at: AwareDatetime

    @model_validator(mode="after")
    def valid_interval(self):
        self.starts_at = self.starts_at.astimezone(UTC)
        self.ends_at = self.ends_at.astimezone(UTC)
        if not timedelta(0) < self.ends_at - self.starts_at <= timedelta(hours=4):
            raise ValueError("A aula deve durar mais de zero e no máximo quatro horas.")
        return self


class TrialCreate(ScheduleInput):
    student_id: UUID
    request_key: UUID


class TrialReschedule(ScheduleInput):
    expected_version: int = Field(ge=1)
    reason: Reason


class TrialChange(Input):
    status: Literal["confirmada", "realizada", "cancelada", "faltou"]
    expected_version: int = Field(ge=1)
    reason: Reason


class TrialPublic(Output):
    id: str
    student_id: str
    starts_at: datetime
    ends_at: datetime
    status: TrialStatus
    version: int
    schedule_version: int
    created_at: datetime


class MessagePublic(Output):
    id: str
    schedule_version: int
    status: str
    due_at: datetime
    attempts: int
    sent_at: datetime | None
    receipt: str | None
    message: str | None
