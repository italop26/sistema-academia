from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.students.portal_models import StudentAccessInvitation
from app.modules.students.models import Student
from app.modules.users.models import User


class StudentPortalRepository:
    def __init__(self, session: Session):
        self.session = session

    def student_for_user(self, user_id: str) -> Student | None:
        return self.session.scalar(select(Student).where(Student.user_id == user_id))

    def student(self, student_id: str, lock: bool = False) -> Student | None:
        query = select(Student).where(Student.id == student_id)
        return self.session.scalar(query.with_for_update() if lock else query)

    def user_by_email(self, email: str) -> User | None:
        return self.session.scalar(select(User).where(func.lower(User.email) == email.casefold()))

    def add_invitation(self, invitation: StudentAccessInvitation) -> None:
        self.session.add(invitation)
        self.session.flush()

    def active_invitations(self, student_id: str, now) -> list[StudentAccessInvitation]:
        return self.session.scalars(
            select(StudentAccessInvitation)
            .where(
                StudentAccessInvitation.student_id == student_id,
                StudentAccessInvitation.used_at.is_(None),
                StudentAccessInvitation.revoked_at.is_(None),
                StudentAccessInvitation.expires_at > now,
            )
            .with_for_update()
        ).all()

    def invitation_by_hash(self, token_hash: str) -> StudentAccessInvitation | None:
        return self.session.scalar(
            select(StudentAccessInvitation)
            .where(StudentAccessInvitation.token_hash == token_hash)
            .with_for_update()
        )
