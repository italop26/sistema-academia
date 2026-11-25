from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.trial_classes.models import TrialClass, TrialMessage


class TrialRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, trial_id):
        return self.session.get(TrialClass, trial_id)

    def by_key(self, key):
        return self.session.scalar(select(TrialClass).where(TrialClass.request_key == key))

    def overlap(self, start, end, excluding=None):
        query = select(TrialClass.id).where(
            TrialClass.status != "cancelada",
            TrialClass.starts_at < end,
            TrialClass.ends_at > start,
        )
        if excluding:
            query = query.where(TrialClass.id != excluding)
        return self.session.scalar(query.limit(1))

    def list(self, start, end, status, student_id, offset, limit):
        query = select(TrialClass)
        if start:
            query = query.where(TrialClass.starts_at >= start)
        if end:
            query = query.where(TrialClass.starts_at < end)
        if status:
            query = query.where(TrialClass.status == status)
        if student_id:
            query = query.where(TrialClass.student_id == student_id)
        return self.session.scalars(
            query.order_by(TrialClass.starts_at, TrialClass.id).offset(offset).limit(limit)
        ).all()

    def messages(self, trial_id):
        return self.session.scalars(
            select(TrialMessage)
            .where(TrialMessage.trial_id == trial_id)
            .order_by(TrialMessage.schedule_version.desc())
        ).all()
