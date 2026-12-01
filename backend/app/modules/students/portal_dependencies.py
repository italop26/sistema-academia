from typing import Annotated

from fastapi import Depends

from app.core.dependencies import BusinessSession
from app.core.errors import ApplicationError
from app.modules.auth.dependencies import CurrentUser
from app.modules.students.portal_repositories import StudentPortalRepository
from app.modules.students.models import Student as StudentModel
from app.modules.users.models import UserRole


def require_student(user: CurrentUser, session: BusinessSession):
    if user.role != UserRole.MEMBER:
        raise ApplicationError("forbidden", "Acesso exclusivo do aluno.", 403)
    student = StudentPortalRepository(session).student_for_user(user.id)
    if student is None or not student.is_active:
        raise ApplicationError("forbidden", "Acesso do aluno indisponível.", 403)
    return student


Student = Annotated[StudentModel, Depends(require_student)]
