from uuid import UUID

from fastapi import APIRouter, Depends

from app.core.dependencies import Admin, BusinessSession
from app.modules.auth.dependencies import require_admin
from app.modules.students.portal_dependencies import Student
from app.modules.training.repositories import TrainingRepository
from app.modules.training.schemas import (
    ExerciseCreate,
    ExercisePublic,
    AdminEnrollmentTraining,
    ModalityPublic,
    PlanTrainingOptionPublic,
    PlanTrainingOptionsUpdate,
    StudentEnrollmentTraining,
    TrainingAssignmentCreate,
    TrainingProgramCreate,
    TrainingProgramPublic,
    WorkoutSessionPublic,
)
from app.modules.training.services import TrainingService
from app.modules.training.models import TrainingDay

admin_router = APIRouter(
    prefix="/admin/training", tags=["Training administration"], dependencies=[Depends(require_admin)]
)
student_router = APIRouter(tags=["Student training"])


@admin_router.get("/modalities", response_model=list[ModalityPublic])
def modalities(session: BusinessSession):
    return TrainingService(TrainingRepository(session)).modalities()


@admin_router.get("/exercises", response_model=list[ExercisePublic])
def exercises(
    session: BusinessSession,
    modality_code: str | None = None,
    include_archived: bool = False,
):
    return TrainingService(TrainingRepository(session)).exercises(modality_code, include_archived)


@admin_router.post("/exercises", response_model=ExercisePublic, status_code=201)
def create_exercise(data: ExerciseCreate, session: BusinessSession, actor: Admin):
    return TrainingService(TrainingRepository(session)).create_exercise(data, actor.id)


@admin_router.post("/exercises/{exercise_id}/archive", response_model=ExercisePublic)
def archive_exercise(exercise_id: UUID, session: BusinessSession, actor: Admin):
    return TrainingService(TrainingRepository(session)).archive_exercise(str(exercise_id), actor.id)


@admin_router.get("/programs", response_model=list[TrainingProgramPublic])
def programs(
    session: BusinessSession,
    modality_code: str | None = None,
    published_only: bool = False,
):
    return TrainingService(TrainingRepository(session)).programs(modality_code, published_only)


@admin_router.post("/programs", response_model=TrainingProgramPublic, status_code=201)
def create_program(data: TrainingProgramCreate, session: BusinessSession, actor: Admin):
    return TrainingService(TrainingRepository(session)).create_program(data, actor.id)


@admin_router.put("/programs/{program_id}", response_model=TrainingProgramPublic)
def update_program(
    program_id: UUID,
    data: TrainingProgramCreate,
    session: BusinessSession,
    actor: Admin,
):
    return TrainingService(TrainingRepository(session)).update_program(
        str(program_id), data, actor.id
    )


@admin_router.post("/programs/{program_id}/publish", response_model=TrainingProgramPublic)
def publish_program(program_id: UUID, session: BusinessSession, actor: Admin):
    return TrainingService(TrainingRepository(session)).publish_program(str(program_id), actor.id)


@admin_router.post("/programs/{program_id}/archive", response_model=TrainingProgramPublic)
def archive_program(program_id: UUID, session: BusinessSession, actor: Admin):
    return TrainingService(TrainingRepository(session)).archive_program(str(program_id), actor.id)


@admin_router.get("/plans/{plan_id}/options", response_model=list[PlanTrainingOptionPublic])
def plan_options(plan_id: UUID, session: BusinessSession):
    return TrainingService(TrainingRepository(session)).plan_options(str(plan_id))


@admin_router.put("/plans/{plan_id}/options", response_model=list[PlanTrainingOptionPublic])
def set_plan_options(
    plan_id: UUID,
    data: PlanTrainingOptionsUpdate,
    session: BusinessSession,
    actor: Admin,
):
    return TrainingService(TrainingRepository(session)).set_plan_options(
        str(plan_id), data, actor.id
    )


@admin_router.post("/enrollments/{enrollment_id}/assign", status_code=201)
def assign_program(
    enrollment_id: UUID,
    data: TrainingAssignmentCreate,
    session: BusinessSession,
    actor: Admin,
):
    assignment = TrainingService(TrainingRepository(session)).assign_program(
        str(enrollment_id), data, actor.id
    )
    return {"assignment_id": assignment.id, "program_id": assignment.program_id}


@admin_router.get("/students/{student_id}/history", response_model=list[WorkoutSessionPublic])
def admin_history(student_id: UUID, session: BusinessSession):
    return TrainingService(TrainingRepository(session)).admin_history(str(student_id))


@admin_router.get("/enrollments", response_model=list[AdminEnrollmentTraining])
def admin_enrollments(student_id: UUID, session: BusinessSession):
    return TrainingService(TrainingRepository(session)).admin_enrollments(str(student_id))


@student_router.get("/student/training", response_model=list[StudentEnrollmentTraining])
def student_training(student: Student, session: BusinessSession):
    return TrainingService(TrainingRepository(session)).student_training(student)


@student_router.post("/student/enrollments/{enrollment_id}/training", status_code=201)
def student_choose_program(
    enrollment_id: UUID,
    data: TrainingAssignmentCreate,
    student: Student,
    session: BusinessSession,
):
    assignment = TrainingService(TrainingRepository(session)).assign_program(
        str(enrollment_id), data, student.user_id, source="student", student_id=student.id
    )
    return {"assignment_id": assignment.id, "program_id": assignment.program_id}


@student_router.post(
    "/student/enrollments/{enrollment_id}/training-days/{day_id}/complete",
    response_model=WorkoutSessionPublic,
    status_code=201,
)
def complete_workout(
    enrollment_id: UUID,
    day_id: UUID,
    student: Student,
    session: BusinessSession,
):
    service = TrainingService(TrainingRepository(session))
    entry = service.complete_workout(student, str(enrollment_id), str(day_id))
    result = service.student_training(student)
    program_name = next(
        (
            enrollment.assigned_program.name
            for enrollment in result
            if enrollment.assignment_id == entry.assignment_id
            and enrollment.assigned_program is not None
        ),
        "Jornada",
    )
    day = session.get(TrainingDay, entry.day_id)
    return WorkoutSessionPublic(
        id=entry.id,
        day_id=entry.day_id,
        day_name=day.name,
        program_name=program_name,
        completed_at=entry.completed_at,
    )
