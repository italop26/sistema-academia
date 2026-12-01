from datetime import datetime

from app.core.domain import Cents, Input, Name, Output
from app.modules.training.schemas import ModalityCode


class PlanCreate(Input):
    name: Name
    monthly_amount_cents: Cents
    modality_code: ModalityCode | None = None


class PlanPublic(Output):
    id: str
    name: str
    monthly_amount_cents: int
    is_active: bool
    modality_code: str | None
    created_at: datetime
