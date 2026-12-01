from datetime import datetime

from pydantic import EmailStr, Field, SecretStr, field_validator

from app.core.domain import Input, Output


class ActivateStudentAccess(Input):
    invitation_token: SecretStr = Field(min_length=32, max_length=128)
    email: EmailStr = Field(max_length=254)
    password: SecretStr = Field(min_length=12, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def clean_email(cls, value):
        return value.strip().casefold() if isinstance(value, str) else value


class StudentProfile(Output):
    student_id: str
    name: str
    email: EmailStr | None
    is_active: bool
    created_at: datetime


class InvitationCreated(Output):
    invitation_token: str
    expires_at: datetime


class ActivationComplete(Output):
    activated: bool = True
