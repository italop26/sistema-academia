from uuid import UUID

from fastapi import APIRouter

from app.core.dependencies import Admin, BusinessSession
from app.modules.students.portal_dependencies import Student
from app.modules.students.portal_repositories import StudentPortalRepository
from app.modules.students.portal_schemas import (
    ActivateStudentAccess,
    ActivationComplete,
    InvitationCreated,
    StudentProfile,
)
from app.modules.students.portal_services import StudentPortalService

admin_router = APIRouter(prefix="/admin/students", tags=["Student access"])
router = APIRouter(tags=["Student portal"])


@admin_router.post(
    "/{student_id}/access-invitation", response_model=InvitationCreated, status_code=201
)
def create_invitation(
    student_id: UUID,
    session: BusinessSession,
    actor: Admin,
) -> InvitationCreated:
    return StudentPortalService(StudentPortalRepository(session)).create_invitation(
        str(student_id), actor.id
    )


@router.post("/student-access/activate", response_model=ActivationComplete, status_code=201)
def activate(data: ActivateStudentAccess, session: BusinessSession) -> ActivationComplete:
    return StudentPortalService(StudentPortalRepository(session)).activate(data)


@router.get("/student/me", response_model=StudentProfile)
def profile(student: Student, session: BusinessSession) -> StudentProfile:
    return StudentPortalService(StudentPortalRepository(session)).profile(student)
