from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.modules.enrollments.models import Enrollment
from app.modules.plans.models import Plan
from app.modules.students.models import Student
from app.modules.training.models import (
    EnrollmentProgramAssignment,
    Exercise,
    PlanTrainingOption,
    TrainingDay,
    TrainingDayExercise,
    TrainingModality,
    TrainingProgram,
    WorkoutSession,
)


class TrainingRepository:
    def __init__(self, session: Session):
        self.session = session

    def modalities(self):
        return self.session.scalars(select(TrainingModality).order_by(TrainingModality.code)).all()

    def exercise(self, exercise_id: str, lock: bool = False):
        query = select(Exercise).where(Exercise.id == exercise_id)
        return self.session.scalar(query.with_for_update() if lock else query)

    def exercises(self, modality_code: str | None = None, include_archived: bool = False):
        query = select(Exercise).order_by(Exercise.modality_code, Exercise.name)
        if modality_code:
            query = query.where(Exercise.modality_code == modality_code)
        if not include_archived:
            query = query.where(Exercise.status == "active")
        return self.session.scalars(query).all()

    def program(self, program_id: str, lock: bool = False):
        query = (
            select(TrainingProgram)
            .options(
                selectinload(TrainingProgram.modality),
                selectinload(TrainingProgram.days)
                .selectinload(TrainingDay.exercises)
                .selectinload(TrainingDayExercise.exercise),
            )
            .where(TrainingProgram.id == program_id)
        )
        return self.session.scalar(query.with_for_update() if lock else query)

    def programs(
        self,
        modality_code: str | None = None,
        published_only: bool = False,
        include_archived: bool = False,
    ):
        query = select(TrainingProgram).options(
            selectinload(TrainingProgram.modality),
            selectinload(TrainingProgram.days)
            .selectinload(TrainingDay.exercises)
            .selectinload(TrainingDayExercise.exercise),
        )
        if modality_code:
            query = query.where(TrainingProgram.modality_code == modality_code)
        if published_only:
            query = query.where(TrainingProgram.status == "published")
        elif not include_archived:
            query = query.where(TrainingProgram.status != "archived")
        return self.session.scalars(query.order_by(TrainingProgram.modality_code, TrainingProgram.name)).all()

    def plan(self, plan_id: str, lock: bool = False):
        query = select(Plan).where(Plan.id == plan_id)
        return self.session.scalar(query.with_for_update() if lock else query)

    def plan_options(self, plan_id: str, published_only: bool = False):
        query = (
            select(PlanTrainingOption)
            .join(TrainingProgram, TrainingProgram.id == PlanTrainingOption.program_id)
            .options(
                selectinload(PlanTrainingOption.program)
                .selectinload(TrainingProgram.modality),
                selectinload(PlanTrainingOption.program)
                .selectinload(TrainingProgram.days)
                .selectinload(TrainingDay.exercises)
                .selectinload(TrainingDayExercise.exercise),
            )
            .where(PlanTrainingOption.plan_id == plan_id)
        )
        if published_only:
            query = query.where(TrainingProgram.status == "published")
        return self.session.scalars(query.order_by(PlanTrainingOption.is_recommended.desc())).all()

    def enrollments_for_student(self, student_id: str):
        return self.session.scalars(
            select(Enrollment)
            .options(selectinload(Enrollment.plan))
            .where(Enrollment.student_id == student_id, Enrollment.status == "ativa")
            .order_by(Enrollment.created_at.desc())
        ).all()

    def all_enrollments_for_student(self, student_id: str):
        return self.session.scalars(
            select(Enrollment)
            .options(selectinload(Enrollment.plan))
            .where(Enrollment.student_id == student_id)
            .order_by(Enrollment.created_at.desc())
        ).all()

    def enrollment(self, enrollment_id: str, lock: bool = False):
        query = (
            select(Enrollment)
            .options(selectinload(Enrollment.plan), selectinload(Enrollment.student))
            .where(Enrollment.id == enrollment_id)
        )
        return self.session.scalar(query.with_for_update() if lock else query)

    def student_owns_enrollment(self, enrollment_id: str, student_id: str):
        return self.session.scalar(
            select(Enrollment).where(
                Enrollment.id == enrollment_id,
                Enrollment.student_id == student_id,
                Enrollment.status == "ativa",
            )
        )

    def active_assignment(self, enrollment_id: str):
        return self.session.scalar(
            select(EnrollmentProgramAssignment)
            .options(
                selectinload(EnrollmentProgramAssignment.program)
                .selectinload(TrainingProgram.modality),
                selectinload(EnrollmentProgramAssignment.program)
                .selectinload(TrainingProgram.days)
                .selectinload(TrainingDay.exercises)
                .selectinload(TrainingDayExercise.exercise),
            )
            .where(
                EnrollmentProgramAssignment.enrollment_id == enrollment_id,
                EnrollmentProgramAssignment.status == "active",
            )
        )

    def assignments_for_enrollment(self, enrollment_id: str):
        return self.session.scalars(
            select(EnrollmentProgramAssignment)
            .where(EnrollmentProgramAssignment.enrollment_id == enrollment_id)
            .order_by(EnrollmentProgramAssignment.starts_at)
        ).all()

    def workout_history(self, assignment_ids: list[str], limit: int = 100):
        if not assignment_ids:
            return []
        return self.session.scalars(
            select(WorkoutSession)
            .options(
                selectinload(WorkoutSession.day),
                selectinload(WorkoutSession.assignment).selectinload(
                    EnrollmentProgramAssignment.program
                ),
            )
            .where(WorkoutSession.assignment_id.in_(assignment_ids))
            .order_by(WorkoutSession.completed_at.desc(), WorkoutSession.id)
            .limit(limit)
        ).all()

    def student(self, student_id: str):
        return self.session.scalar(select(Student).where(Student.id == student_id))

    def add(self, record):
        self.session.add(record)
        self.session.flush()
