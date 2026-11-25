from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import AwareDatetime

from app.core.dependencies import Admin, BusinessSession
from app.core.domain import required
from app.core.errors import ApplicationError
from app.modules.auth.dependencies import require_admin
from app.modules.trial_classes.repositories import TrialRepository
from app.modules.trial_classes.schemas import (
    MessagePublic,
    TrialChange,
    TrialCreate,
    TrialPublic,
    TrialReschedule,
    TrialStatus,
)
from app.modules.trial_classes.services import TrialService, aware

router = APIRouter(
    prefix="/admin/trial-classes", tags=["Trial classes"], dependencies=[Depends(require_admin)]
)


@router.get("", response_model=list[TrialPublic])
def listing(
    session: BusinessSession,
    starts_from: AwareDatetime | None = None,
    starts_before: AwareDatetime | None = None,
    status: TrialStatus | None = None,
    student_id: UUID | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=200),
):
    if starts_from and starts_before and starts_from >= starts_before:
        raise ApplicationError("invalid_period", "Período inválido.", 422)
    return TrialRepository(session).list(
        aware(starts_from) if starts_from else None,
        aware(starts_before) if starts_before else None,
        status,
        str(student_id) if student_id else None,
        offset,
        limit,
    )


@router.post("", response_model=TrialPublic, status_code=201)
def create(data: TrialCreate, session: BusinessSession, actor: Admin):
    return TrialService(TrialRepository(session)).create(data, actor.id)


@router.post("/{trial_id}/reschedule", response_model=TrialPublic)
def reschedule(trial_id: UUID, data: TrialReschedule, session: BusinessSession, actor: Admin):
    return TrialService(TrialRepository(session)).change(str(trial_id), data, actor.id, True)


@router.post("/{trial_id}/status", response_model=TrialPublic)
def change_status(trial_id: UUID, data: TrialChange, session: BusinessSession, actor: Admin):
    return TrialService(TrialRepository(session)).change(str(trial_id), data, actor.id)


@router.get("/{trial_id}/messages", response_model=list[MessagePublic])
def messages(trial_id: UUID, session: BusinessSession):
    repository = TrialRepository(session)
    required(repository.get(str(trial_id)), "Aula")
    return repository.messages(str(trial_id))
