import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.exc import IntegrityError

from app.core.database import write_transaction
from app.core.errors import ApplicationError
from app.core.security import hash_password
from app.modules.audit.repositories import record_event
from app.modules.students.portal_models import StudentAccessInvitation
from app.modules.students.portal_repositories import StudentPortalRepository
from app.modules.students.portal_schemas import (
    ActivateStudentAccess,
    ActivationComplete,
    InvitationCreated,
    StudentProfile,
)
from app.modules.users.models import User, UserRole

INVITATION_TTL = timedelta(hours=24)


class StudentPortalService:
    def __init__(self, repository: StudentPortalRepository):
        self.repository = repository

    def create_invitation(self, student_id: str, actor_id: str) -> InvitationCreated:
        now = datetime.now(UTC)
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        try:
            with write_transaction(self.repository.session):
                student = self.repository.student(student_id, lock=True)
                if student is None or not student.is_active or not student.email:
                    raise ApplicationError(
                        "student_access_unavailable",
                        "Aluno precisa estar ativo e ter e-mail cadastrado.",
                        409,
                    )
                if student.user_id is not None:
                    raise ApplicationError(
                        "student_access_exists", "Este aluno já possui acesso ao portal.", 409
                    )
                if self.repository.user_by_email(student.email.strip().casefold()) is not None:
                    raise ApplicationError(
                        "student_access_unavailable",
                        "Não foi possível criar o acesso para este cadastro.",
                        409,
                    )
                for old in self.repository.active_invitations(student_id, now):
                    old.revoked_at = now
                invitation = StudentAccessInvitation(
                    student_id=student_id,
                    token_hash=token_hash,
                    created_by=actor_id,
                    expires_at=now + INVITATION_TTL,
                )
                self.repository.add_invitation(invitation)
                record_event(
                    self.repository.session,
                    "student_access",
                    invitation.id,
                    "invitation_created",
                    actor_id,
                    {"student_id": student_id, "expires_at": invitation.expires_at.isoformat()},
                )
                expires_at = invitation.expires_at
        except IntegrityError as exc:
            raise ApplicationError(
                "student_access_unavailable",
                "Não foi possível criar o acesso para este cadastro.",
                409,
            ) from exc
        return InvitationCreated(invitation_token=token, expires_at=expires_at)

    def activate(self, data: ActivateStudentAccess) -> ActivationComplete:
        token_hash = hashlib.sha256(data.invitation_token.get_secret_value().encode()).hexdigest()
        now = datetime.now(UTC)
        try:
            with write_transaction(self.repository.session):
                invitation = self.repository.invitation_by_hash(token_hash)
                if (
                    invitation is None
                    or invitation.used_at is not None
                    or invitation.revoked_at is not None
                ):
                    raise ApplicationError(
                        "student_invitation_invalid",
                        "Convite inválido ou expirado. Solicite um novo acesso à academia.",
                        400,
                    )
                expires_at = invitation.expires_at
                if expires_at.tzinfo is None:
                    expires_at = expires_at.replace(tzinfo=UTC)
                if expires_at <= now:
                    raise ApplicationError(
                        "student_invitation_invalid",
                        "Convite inválido ou expirado. Solicite um novo acesso à academia.",
                        400,
                    )
                student = self.repository.student(invitation.student_id, lock=True)
                if (
                    student is None
                    or not student.is_active
                    or not student.email
                    or student.user_id is not None
                    or student.email.strip().casefold() != str(data.email).casefold()
                ):
                    raise ApplicationError(
                        "student_invitation_invalid",
                        "Convite inválido ou expirado. Solicite um novo acesso à academia.",
                        400,
                    )
                email = student.email.strip().casefold()
                if self.repository.user_by_email(email) is not None:
                    raise ApplicationError(
                        "student_invitation_invalid",
                        "Convite inválido ou expirado. Solicite um novo acesso à academia.",
                        400,
                    )
                user = User(
                    name=student.name,
                    email=email,
                    password_hash=hash_password(data.password.get_secret_value()),
                    role=UserRole.MEMBER,
                    is_active=True,
                )
                self.repository.session.add(user)
                self.repository.session.flush()
                student.user_id = user.id
                invitation.used_at = now
                record_event(
                    self.repository.session,
                    "student_access",
                    invitation.id,
                    "activated",
                    None,
                    {"student_id": student.id, "user_id": user.id},
                )
        except IntegrityError as exc:
            raise ApplicationError(
                "student_invitation_invalid",
                "Convite inválido ou expirado. Solicite um novo acesso à academia.",
                400,
            ) from exc
        return ActivationComplete()

    def profile(self, student) -> StudentProfile:
        return StudentProfile(
            student_id=student.id,
            name=student.name,
            email=student.email,
            is_active=student.is_active,
            created_at=student.created_at,
        )
