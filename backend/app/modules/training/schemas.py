from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import AnyHttpUrl, Field, model_validator

from app.core.domain import Input, Output

ModalityCode = Literal["musculacao", "calistenia", "pilates"]


class ModalityPublic(Output):
    code: str
    name: str
    description: str


class ExerciseCreate(Input):
    modality_code: ModalityCode
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=80)
    instructions: str = Field(min_length=8, max_length=4000)
    equipment: str | None = Field(default=None, max_length=160)
    difficulty: Literal["iniciante", "intermediario", "avancado"] = "iniciante"
    source_url: AnyHttpUrl | None = None


class ExercisePublic(Output):
    id: str
    modality_code: str
    name: str
    category: str
    instructions: str
    equipment: str | None
    difficulty: str
    source_url: str | None
    status: str


class TrainingDayExerciseInput(Input):
    exercise_id: UUID
    position: int = Field(ge=1, le=100)
    sets: int | None = Field(default=None, ge=1, le=20)
    repetitions: str | None = Field(default=None, max_length=32)
    duration_seconds: int | None = Field(default=None, ge=1, le=7200)
    rest_seconds: int | None = Field(default=None, ge=0, le=3600)
    coach_notes: str | None = Field(default=None, max_length=1000)


class TrainingDayInput(Input):
    name: str = Field(min_length=2, max_length=100)
    position: int = Field(ge=1, le=100)
    description: str | None = Field(default=None, max_length=1000)
    exercises: list[TrainingDayExerciseInput] = Field(min_length=1, max_length=40)


class TrainingProgramCreate(Input):
    modality_code: ModalityCode
    name: str = Field(min_length=3, max_length=120)
    objective: str = Field(min_length=8, max_length=2000)
    level: Literal["iniciante", "intermediario", "avancado"] = "iniciante"
    days: list[TrainingDayInput] = Field(min_length=1, max_length=14)

    @model_validator(mode="after")
    def unique_positions(self):
        day_positions = [day.position for day in self.days]
        if len(day_positions) != len(set(day_positions)):
            raise ValueError("A ordem dos dias não pode se repetir.")
        for day in self.days:
            positions = [item.position for item in day.exercises]
            if len(positions) != len(set(positions)):
                raise ValueError("A ordem dos exercícios em cada dia não pode se repetir.")
        return self


class TrainingDayExercisePublic(Output):
    id: str
    exercise_id: str
    position: int
    sets: int | None
    repetitions: str | None
    duration_seconds: int | None
    rest_seconds: int | None
    coach_notes: str | None
    exercise: ExercisePublic


class TrainingDayPublic(Output):
    id: str
    name: str
    position: int
    description: str | None
    exercises: list[TrainingDayExercisePublic]


class TrainingProgramPublic(Output):
    id: str
    modality_code: str
    modality_name: str
    name: str
    objective: str
    level: str
    version: int
    status: str
    created_at: datetime
    published_at: datetime | None
    days: list[TrainingDayPublic]


class PlanTrainingOptionsUpdate(Input):
    program_ids: list[UUID] = Field(max_length=20)
    recommended_program_id: UUID | None = None

    @model_validator(mode="after")
    def valid_recommendation(self):
        if self.recommended_program_id and self.recommended_program_id not in self.program_ids:
            raise ValueError("A jornada recomendada deve estar entre as opções do plano.")
        if len(self.program_ids) != len(set(self.program_ids)):
            raise ValueError("Uma jornada não pode aparecer duas vezes.")
        return self


class PlanTrainingOptionPublic(Output):
    program_id: str
    is_recommended: bool
    program: TrainingProgramPublic


class TrainingAssignmentCreate(Input):
    program_id: UUID


class EnrollmentSummary(Output):
    id: str
    plan_name: str
    plan_modality_code: str | None
    starts_on: date
    ends_on: date | None
    due_day: int
    amount_cents: int
    status: str


class WorkoutSessionPublic(Output):
    id: str
    day_id: str
    day_name: str
    program_name: str
    completed_at: datetime


class StudentEnrollmentTraining(Output):
    enrollment: EnrollmentSummary
    options: list[TrainingProgramPublic]
    assigned_program: TrainingProgramPublic | None
    assignment_id: str | None
    workout_history: list[WorkoutSessionPublic]


class AdminEnrollmentTraining(Output):
    enrollment_id: str
    assignment_id: str | None
    assigned_program: TrainingProgramPublic | None
    workout_history: list[WorkoutSessionPublic]
