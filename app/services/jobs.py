import asyncio
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.enums import JobStatus, UserRole
from app.models.provider_usage import ProviderUsage
from app.models.user import User
from app.models.workflow_job import WorkflowJob
from app.models.workflow_result import WorkflowResult
from app.providers.base import ProviderError, TransientProviderError
from app.providers.factory import get_ai_provider
from app.schemas.job import WorkflowJobCreate
from app.services.audit import record_audit_event


class RetryableJobError(Exception):
    """Raised when the Celery task should retry the job later."""


def create_job(db: Session, user: User, payload: WorkflowJobCreate) -> WorkflowJob:
    job = WorkflowJob(
        user_id=user.id,
        workflow_name=payload.workflow_name,
        input_payload=payload.input_payload,
        max_attempts=payload.max_attempts,
        status=JobStatus.PENDING,
        queued_at=datetime.now(UTC),
    )
    db.add(job)
    db.flush()
    record_audit_event(
        db,
        user_id=user.id,
        action="workflow_job.created",
        resource_type="workflow_job",
        resource_id=job.id,
        metadata={"workflow_name": job.workflow_name},
    )
    db.commit()
    db.refresh(job)
    return job


def get_job_for_user(db: Session, job_id: str, user: User) -> WorkflowJob:
    job = db.scalar(
        select(WorkflowJob)
        .options(selectinload(WorkflowJob.result), selectinload(WorkflowJob.usages))
        .where(WorkflowJob.id == job_id)
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")
    if user.role != UserRole.ADMIN and job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return job


def list_jobs_for_user(
    db: Session,
    user: User,
    *,
    limit: int = 50,
    offset: int = 0,
    status_filter: JobStatus | None = None,
) -> tuple[list[WorkflowJob], int]:
    filters: list[Any] = []
    if user.role != UserRole.ADMIN:
        filters.append(WorkflowJob.user_id == user.id)
    if status_filter:
        filters.append(WorkflowJob.status == status_filter)

    query = select(WorkflowJob).where(*filters).order_by(WorkflowJob.created_at.desc())
    count_query = select(func.count()).select_from(WorkflowJob).where(*filters)
    total = db.scalar(count_query) or 0
    jobs = list(db.scalars(query.limit(limit).offset(offset)).all())
    return jobs, total


def cancel_job(db: Session, job: WorkflowJob, user: User) -> WorkflowJob:
    if job.status != JobStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending jobs can be cancelled",
        )
    job.status = JobStatus.CANCELLED
    job.cancelled_at = datetime.now(UTC)
    record_audit_event(
        db,
        user_id=user.id,
        action="workflow_job.cancelled",
        resource_type="workflow_job",
        resource_id=job.id,
    )
    db.commit()
    db.refresh(job)
    return job


def retry_failed_job(db: Session, job: WorkflowJob, user: User) -> WorkflowJob:
    if job.status != JobStatus.FAILED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only failed jobs can be retried",
        )
    job.status = JobStatus.PENDING
    job.error_message = None
    job.queued_at = datetime.now(UTC)
    job.started_at = None
    job.completed_at = None
    record_audit_event(
        db,
        user_id=user.id,
        action="workflow_job.retry_requested",
        resource_type="workflow_job",
        resource_id=job.id,
    )
    db.commit()
    db.refresh(job)
    return job


def process_job(db: Session, job_id: str) -> WorkflowJob:
    job = db.scalar(select(WorkflowJob).where(WorkflowJob.id == job_id).with_for_update())
    if not job:
        raise ValueError(f"WorkflowJob {job_id} was not found")
    if job.status == JobStatus.CANCELLED:
        return job
    if job.status not in {JobStatus.PENDING, JobStatus.FAILED}:
        return job

    job.status = JobStatus.PROCESSING
    job.started_at = datetime.now(UTC)
    job.attempt_count += 1
    job.error_message = None
    db.commit()

    provider = get_ai_provider()
    try:
        provider_response = asyncio.run(provider.run_workflow(job.workflow_name, job.input_payload))
    except TransientProviderError as exc:
        should_retry = job.attempt_count < job.max_attempts
        _handle_provider_failure(db, job, exc, retryable=should_retry)
        if should_retry:
            raise RetryableJobError(str(exc)) from exc
    except ProviderError as exc:
        _handle_provider_failure(db, job, exc, retryable=False)
    else:
        _store_success(db, job, provider_response)

    db.refresh(job)
    return job


def _handle_provider_failure(
    db: Session,
    job: WorkflowJob,
    exc: Exception,
    *,
    retryable: bool,
) -> None:
    if retryable and job.attempt_count < job.max_attempts:
        job.status = JobStatus.PENDING
        job.error_message = f"Retryable provider error: {exc}"
    else:
        job.status = JobStatus.FAILED
        job.completed_at = datetime.now(UTC)
        job.error_message = str(exc)
    db.commit()


def _store_success(db: Session, job: WorkflowJob, provider_response) -> None:
    job.status = JobStatus.COMPLETED
    job.completed_at = datetime.now(UTC)
    db.add(
        WorkflowResult(
            job_id=job.id,
            output_payload=provider_response.output_payload,
        )
    )
    db.add(
        ProviderUsage(
            job_id=job.id,
            provider_name=provider_response.provider_name,
            model_name=provider_response.model_name,
            prompt_tokens=provider_response.prompt_tokens,
            completion_tokens=provider_response.completion_tokens,
            total_tokens=provider_response.total_tokens,
            estimated_cost_usd=provider_response.estimated_cost_usd,
        )
    )
    record_audit_event(
        db,
        user_id=job.user_id,
        action="workflow_job.completed",
        resource_type="workflow_job",
        resource_id=job.id,
        metadata={"provider": provider_response.provider_name},
    )
    db.commit()
