from app.core.celery_app import celery_app
from app.modules.trial_classes.services import deliver, pending_messages


@celery_app.task(
    name="trial_classes.dispatch", ignore_result=True, soft_time_limit=15, time_limit=20
)
def dispatch():
    for message_id in pending_messages():
        deliver_trial.delay(message_id)


@celery_app.task(
    name="trial_classes.deliver",
    ignore_result=True,
    acks_late=True,
    reject_on_worker_lost=True,
    soft_time_limit=15,
    time_limit=20,
)
def deliver_trial(message_id: str):
    return deliver(message_id)
