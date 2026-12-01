from datetime import UTC, datetime

from sqlalchemy import select

from app.core.database import write_transaction
from app.core.domain import local_today, required
from app.core.errors import ApplicationError
from app.modules.audit.repositories import record_event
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
from app.modules.training.repositories import TrainingRepository
from app.modules.training.schemas import (
    EnrollmentSummary,
    AdminEnrollmentTraining,
    ExerciseCreate,
    ExercisePublic,
    ModalityPublic,
    PlanTrainingOptionPublic,
    PlanTrainingOptionsUpdate,
    StudentEnrollmentTraining,
    TrainingAssignmentCreate,
    TrainingDayExercisePublic,
    TrainingDayPublic,
    TrainingProgramCreate,
    TrainingProgramPublic,
    WorkoutSessionPublic,
)


def _exercise_output(exercise: Exercise) -> ExercisePublic:
    return ExercisePublic.model_validate(exercise)


def _program_output(program: TrainingProgram) -> TrainingProgramPublic:
    days = []
    for day in sorted(program.days, key=lambda item: item.position):
        exercise_items = []
        for item in sorted(day.exercises, key=lambda value: value.position):
            exercise_items.append(
                TrainingDayExercisePublic(
                    id=item.id,
                    exercise_id=item.exercise_id,
                    position=item.position,
                    sets=item.sets,
                    repetitions=item.repetitions,
                    duration_seconds=item.duration_seconds,
                    rest_seconds=item.rest_seconds,
                    coach_notes=item.coach_notes,
                    exercise=_exercise_output(item.exercise),
                )
            )
        days.append(
            TrainingDayPublic(
                id=day.id,
                name=day.name,
                position=day.position,
                description=day.description,
                exercises=exercise_items,
            )
        )
    return TrainingProgramPublic(
        id=program.id,
        modality_code=program.modality_code,
        modality_name=program.modality.name,
        name=program.name,
        objective=program.objective,
        level=program.level,
        version=program.version,
        status=program.status,
        created_at=program.created_at,
        published_at=program.published_at,
        days=days,
    )


class TrainingService:
    def __init__(self, repository: TrainingRepository):
        self.repository = repository

    def modalities(self):
        return [ModalityPublic.model_validate(item) for item in self.repository.modalities()]

    def exercises(self, modality_code: str | None = None, include_archived: bool = False):
        return [_exercise_output(item) for item in self.repository.exercises(modality_code, include_archived)]

    def create_exercise(self, data: ExerciseCreate, actor_id: str):
        with write_transaction(self.repository.session):
            required(self.repository.session.get(TrainingModality, data.modality_code), "Modalidade")
            exercise = Exercise(
                **data.model_dump(exclude={"source_url"}),
                source_url=str(data.source_url) if data.source_url else None,
            )
            self.repository.add(exercise)
            record_event(
                self.repository.session,
                "exercise",
                exercise.id,
                "created",
                actor_id,
                _exercise_output(exercise).model_dump(mode="json"),
            )
            result = _exercise_output(exercise)
        return result

    def archive_exercise(self, exercise_id: str, actor_id: str):
        with write_transaction(self.repository.session):
            exercise = required(self.repository.exercise(exercise_id, lock=True), "Exercício")
            if exercise.status != "archived":
                before = _exercise_output(exercise).model_dump(mode="json")
                exercise.status = "archived"
                record_event(
                    self.repository.session,
                    "exercise",
                    exercise.id,
                    "archived",
                    actor_id,
                    {**before, "status": "archived"},
                    before,
                )
            return _exercise_output(exercise)

    def programs(self, modality_code: str | None = None, published_only: bool = False):
        return [
            _program_output(item)
            for item in self.repository.programs(modality_code, published_only)
        ]

    def create_program(self, data: TrainingProgramCreate, actor_id: str):
        with write_transaction(self.repository.session):
            required(self.repository.session.get(TrainingModality, data.modality_code), "Modalidade")
            program = TrainingProgram(
                modality_code=data.modality_code,
                name=data.name,
                objective=data.objective,
                level=data.level,
                status="draft",
                created_by=actor_id,
            )
            for day_data in data.days:
                day = TrainingDay(
                    name=day_data.name,
                    position=day_data.position,
                    description=day_data.description,
                )
                for item_data in day_data.exercises:
                    exercise = required(
                        self.repository.exercise(str(item_data.exercise_id)), "Exercício"
                    )
                    if exercise.status != "active" or exercise.modality_code != data.modality_code:
                        raise ApplicationError(
                            "exercise_unavailable",
                            "Use exercícios ativos da mesma modalidade da jornada.",
                            409,
                        )
                    day.exercises.append(
                        TrainingDayExercise(
                            exercise_id=exercise.id,
                            position=item_data.position,
                            sets=item_data.sets,
                            repetitions=item_data.repetitions,
                            duration_seconds=item_data.duration_seconds,
                            rest_seconds=item_data.rest_seconds,
                            coach_notes=item_data.coach_notes,
                        )
                    )
                program.days.append(day)
            self.repository.add(program)
            record_event(
                self.repository.session,
                "training_program",
                program.id,
                "created",
                actor_id,
                {"name": program.name, "modality_code": program.modality_code, "status": "draft"},
            )
            result = _program_output(self.repository.program(program.id))
        return result

    def update_program(self, program_id: str, data: TrainingProgramCreate, actor_id: str):
        with write_transaction(self.repository.session):
            program = required(self.repository.program(program_id, lock=True), "Jornada")
            if program.status != "draft":
                raise ApplicationError(
                    "program_immutable", "Jornadas publicadas ou arquivadas não podem ser editadas; crie uma nova versão.", 409
                )
            if program.modality_code != data.modality_code:
                raise ApplicationError("modality_mismatch", "A modalidade da jornada não pode ser alterada.", 409)
            program.name = data.name
            program.objective = data.objective
            program.level = data.level
            program.days.clear()
            for day_data in data.days:
                day = TrainingDay(
                    name=day_data.name,
                    position=day_data.position,
                    description=day_data.description,
                )
                for item_data in day_data.exercises:
                    exercise = required(
                        self.repository.exercise(str(item_data.exercise_id)), "Exercício"
                    )
                    if exercise.status != "active" or exercise.modality_code != data.modality_code:
                        raise ApplicationError(
                            "exercise_unavailable",
                            "Use exercícios ativos da mesma modalidade da jornada.",
                            409,
                        )
                    day.exercises.append(
                        TrainingDayExercise(
                            exercise_id=exercise.id,
                            position=item_data.position,
                            sets=item_data.sets,
                            repetitions=item_data.repetitions,
                            duration_seconds=item_data.duration_seconds,
                            rest_seconds=item_data.rest_seconds,
                            coach_notes=item_data.coach_notes,
                        )
                    )
                program.days.append(day)
            record_event(
                self.repository.session,
                "training_program",
                program.id,
                "updated",
                actor_id,
                {"name": program.name, "modality_code": program.modality_code, "status": "draft"},
            )
            return _program_output(program)

    def publish_program(self, program_id: str, actor_id: str):
        with write_transaction(self.repository.session):
            program = required(self.repository.program(program_id, lock=True), "Jornada")
            if program.status == "archived":
                raise ApplicationError("invalid_transition", "Jornada arquivada não pode ser publicada.", 409)
            if not program.days or any(not day.exercises for day in program.days):
                raise ApplicationError("program_incomplete", "Inclua exercícios antes de publicar.", 409)
            if any(
                item.exercise.status != "active"
                for day in program.days
                for item in day.exercises
            ):
                raise ApplicationError(
                    "exercise_unavailable",
                    "Substitua os exercícios arquivados antes de publicar a jornada.",
                    409,
                )
            if program.status != "published":
                program.status = "published"
                program.published_at = datetime.now(UTC)
                record_event(
                    self.repository.session,
                    "training_program",
                    program.id,
                    "published",
                    actor_id,
                    {"name": program.name, "status": "published"},
                )
            return _program_output(program)

    def archive_program(self, program_id: str, actor_id: str):
        with write_transaction(self.repository.session):
            program = required(self.repository.program(program_id, lock=True), "Jornada")
            if program.status != "archived":
                program.status = "archived"
                record_event(
                    self.repository.session,
                    "training_program",
                    program.id,
                    "archived",
                    actor_id,
                    {"name": program.name, "status": "archived"},
                )
            return _program_output(program)

    def set_plan_options(self, plan_id: str, data: PlanTrainingOptionsUpdate, actor_id: str):
        with write_transaction(self.repository.session):
            plan = required(self.repository.plan(plan_id, lock=True), "Plano")
            programs = [
                required(self.repository.program(str(program_id)), "Jornada")
                for program_id in data.program_ids
            ]
            if any(program.status != "published" for program in programs):
                raise ApplicationError("program_unavailable", "Só jornadas publicadas podem ser vinculadas.", 409)
            modality_codes = {program.modality_code for program in programs}
            if len(modality_codes) > 1:
                raise ApplicationError("modality_mismatch", "Um plano comercial aceita opções de uma modalidade.", 409)
            if programs:
                modality_code = next(iter(modality_codes))
                if plan.modality_code and plan.modality_code != modality_code:
                    raise ApplicationError("modality_mismatch", "A modalidade não corresponde ao plano.", 409)
                plan.modality_code = modality_code
            self.repository.session.query(PlanTrainingOption).filter(
                PlanTrainingOption.plan_id == plan_id
            ).delete(synchronize_session=False)
            for program in programs:
                self.repository.session.add(
                    PlanTrainingOption(
                        plan_id=plan_id,
                        program_id=program.id,
                        is_recommended=str(program.id) == str(data.recommended_program_id),
                    )
                )
            record_event(
                self.repository.session,
                "plan",
                plan_id,
                "training_options_updated",
                actor_id,
                {
                    "modality_code": plan.modality_code,
                    "program_ids": [program.id for program in programs],
                    "recommended_program_id": str(data.recommended_program_id)
                    if data.recommended_program_id
                    else None,
                },
            )
            return [
                PlanTrainingOptionPublic(
                    program_id=item.program_id,
                    is_recommended=item.is_recommended,
                    program=_program_output(item.program),
                )
                for item in self.repository.plan_options(plan_id)
            ]

    def plan_options(self, plan_id: str):
        required(self.repository.plan(plan_id), "Plano")
        return [
            PlanTrainingOptionPublic(
                program_id=item.program_id,
                is_recommended=item.is_recommended,
                program=_program_output(item.program),
            )
            for item in self.repository.plan_options(plan_id)
        ]

    def assign_program(
        self,
        enrollment_id: str,
        data: TrainingAssignmentCreate,
        actor_id: str,
        source: str = "admin",
        student_id: str | None = None,
    ):
        with write_transaction(self.repository.session):
            if student_id:
                enrollment = required(
                    self.repository.student_owns_enrollment(enrollment_id, student_id), "Matrícula ativa"
                )
            else:
                enrollment = required(self.repository.enrollment(enrollment_id, lock=True), "Matrícula")
            if enrollment.status != "ativa" or enrollment.starts_on > local_today() or (
                enrollment.ends_on and enrollment.ends_on < local_today()
            ):
                raise ApplicationError("enrollment_inactive", "A matrícula não está vigente.", 409)
            program = required(self.repository.program(str(data.program_id)), "Jornada")
            if program.status != "published":
                raise ApplicationError("program_unavailable", "A jornada ainda não foi publicada.", 409)
            option_ids = {
                option.program_id
                for option in self.repository.plan_options(enrollment.plan_id, published_only=True)
            }
            if program.id not in option_ids:
                raise ApplicationError("program_not_in_plan", "Esta jornada não está disponível neste plano.", 409)
            current = self.repository.active_assignment(enrollment.id)
            if current:
                if current.program_id == program.id:
                    return current
                if student_id and (
                    current.source != "recommended"
                    or self.repository.workout_history([current.id])
                ):
                    raise ApplicationError("program_already_selected", "Peça à equipe para alterar sua jornada.", 409)
                current.status = "ended"
                current.ends_at = datetime.now(UTC)
            assignment = EnrollmentProgramAssignment(
                enrollment_id=enrollment.id,
                program_id=program.id,
                assigned_by=actor_id if source == "admin" else None,
                source=source,
            )
            self.repository.add(assignment)
            record_event(
                self.repository.session,
                "enrollment",
                enrollment.id,
                "training_program_assigned",
                actor_id if source == "admin" else None,
                {"program_id": program.id, "source": source},
            )
            return assignment

    def student_training(self, student: Student):
        enrollments = self.repository.enrollments_for_student(student.id)
        results = []
        for enrollment in enrollments:
            assignment = self.repository.active_assignment(enrollment.id)
            options = self.repository.plan_options(enrollment.plan_id, published_only=True)
            all_assignments = self.repository.assignments_for_enrollment(enrollment.id)
            histories = self.repository.workout_history([item.id for item in all_assignments])
            results.append(
                StudentEnrollmentTraining(
                    enrollment=EnrollmentSummary(
                        id=enrollment.id,
                        plan_name=enrollment.plan.name,
                        plan_modality_code=enrollment.plan.modality_code,
                        starts_on=enrollment.starts_on,
                        ends_on=enrollment.ends_on,
                        due_day=enrollment.due_day,
                        amount_cents=enrollment.amount_cents,
                        status=enrollment.status,
                    ),
                    options=[_program_output(option.program) for option in options],
                    assigned_program=_program_output(assignment.program) if assignment else None,
                    assignment_id=assignment.id if assignment else None,
                    workout_history=[
                        WorkoutSessionPublic(
                            id=item.id,
                            day_id=item.day_id,
                            day_name=item.day.name,
                            program_name=item.assignment.program.name,
                            completed_at=item.completed_at,
                        )
                        for item in histories
                    ],
                )
            )
        return results

    def complete_workout(self, student: Student, enrollment_id: str, day_id: str):
        with write_transaction(self.repository.session):
            enrollment = required(
                self.repository.student_owns_enrollment(enrollment_id, student.id), "Matrícula ativa"
            )
            if enrollment.starts_on > local_today() or (
                enrollment.ends_on and enrollment.ends_on < local_today()
            ):
                raise ApplicationError("enrollment_inactive", "A matrícula não está vigente.", 409)
            assignment = required(self.repository.active_assignment(enrollment.id), "Jornada ativa")
            day = required(self.repository.session.get(TrainingDay, day_id), "Treino")
            if day.program_id != assignment.program_id:
                raise ApplicationError("workout_not_available", "Treino não pertence à jornada ativa.", 403)
            session = WorkoutSession(
                assignment_id=assignment.id,
                day_id=day.id,
                started_at=datetime.now(UTC),
                completed_at=datetime.now(UTC),
                status="completed",
            )
            self.repository.add(session)
            record_event(
                self.repository.session,
                "workout_session",
                session.id,
                "completed",
                student.user_id,
                {"enrollment_id": enrollment.id, "program_id": assignment.program_id, "day_id": day.id},
            )
            return session

    def student_history(self, student: Student):
        enrollments = self.repository.all_enrollments_for_student(student.id)
        assignments = [
            assignment
            for enrollment in enrollments
            for assignment in self.repository.assignments_for_enrollment(enrollment.id)
        ]
        histories = self.repository.workout_history([item.id for item in assignments])
        return [
            WorkoutSessionPublic(
                id=item.id,
                day_id=item.day_id,
                day_name=item.day.name,
                program_name=item.assignment.program.name,
                completed_at=item.completed_at,
            )
            for item in histories
        ]

    def admin_history(self, student_id: str):
        required(self.repository.student(student_id), "Aluno")
        assignments = self.repository.session.scalars(
            select(EnrollmentProgramAssignment)
            .join(Enrollment, Enrollment.id == EnrollmentProgramAssignment.enrollment_id)
            .where(Enrollment.student_id == student_id)
        ).all()
        histories = self.repository.workout_history([item.id for item in assignments])
        return [
            WorkoutSessionPublic(
                id=item.id,
                day_id=item.day_id,
                day_name=item.day.name,
                program_name=item.assignment.program.name,
                completed_at=item.completed_at,
            )
            for item in histories
        ]

    def admin_enrollments(self, student_id: str):
        required(self.repository.student(student_id), "Aluno")
        results = []
        for enrollment in self.repository.all_enrollments_for_student(student_id):
            assignment = self.repository.active_assignment(enrollment.id)
            all_assignments = self.repository.assignments_for_enrollment(enrollment.id)
            histories = self.repository.workout_history([item.id for item in all_assignments])
            results.append(
                AdminEnrollmentTraining(
                    enrollment_id=enrollment.id,
                    assignment_id=assignment.id if assignment else None,
                    assigned_program=_program_output(assignment.program) if assignment else None,
                    workout_history=[
                        WorkoutSessionPublic(
                            id=item.id,
                            day_id=item.day_id,
                            day_name=item.day.name,
                            program_name=item.assignment.program.name,
                            completed_at=item.completed_at,
                        )
                        for item in histories
                    ],
                )
            )
        return results
