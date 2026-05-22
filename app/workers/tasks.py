import logging

from app.db.session import SessionLocal
from app.services.jobs import RetryableJobError, process_job
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    autoretry_for=(RetryableJobError,),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 4},
)
def process_workflow_job(self, job_id: str) -> str:
    logger.info("Processing workflow job", extra={"extra": {"job_id": job_id}})
    with SessionLocal() as db:
        job = process_job(db, job_id)
        logger.info(
            "Workflow job processed",
            extra={"extra": {"job_id": job_id, "status": job.status.value}},
        )
        return job.status.value
