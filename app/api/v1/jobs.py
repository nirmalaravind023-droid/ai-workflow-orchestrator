from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.enums import JobStatus
from app.db.session import get_db
from app.models.user import User
from app.schemas.job import (
    JobListResponse,
    WorkflowJobCreate,
    WorkflowJobDetail,
    WorkflowJobRead,
    WorkflowResultRead,
)
from app.services.jobs import (
    cancel_job,
    create_job,
    get_job_for_user,
    list_jobs_for_user,
    retry_failed_job,
)
from app.workers.tasks import process_workflow_job

router = APIRouter(prefix="/jobs", tags=["workflow jobs"])


@router.post("", response_model=WorkflowJobRead, status_code=status.HTTP_202_ACCEPTED)
def submit_job(
    payload: WorkflowJobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = create_job(db, current_user, payload)
    process_workflow_job.delay(job.id)
    return job


@router.get("", response_model=JobListResponse)
def list_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    status_filter: JobStatus | None = Query(default=None, alias="status"),
):
    jobs, total = list_jobs_for_user(
        db,
        current_user,
        limit=limit,
        offset=offset,
        status_filter=status_filter,
    )
    return JobListResponse(items=jobs, total=total, limit=limit, offset=offset)


@router.get("/{job_id}", response_model=WorkflowJobDetail)
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_job_for_user(db, job_id, current_user)


@router.get("/{job_id}/result", response_model=WorkflowResultRead)
def get_job_result(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = get_job_for_user(db, job_id, current_user)
    if not job.result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Result not available")
    return job.result


@router.post("/{job_id}/cancel", response_model=WorkflowJobRead)
def cancel_pending_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = get_job_for_user(db, job_id, current_user)
    return cancel_job(db, job, current_user)


@router.post("/{job_id}/retry", response_model=WorkflowJobRead)
def retry_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job = get_job_for_user(db, job_id, current_user)
    retried_job = retry_failed_job(db, job, current_user)
    process_workflow_job.delay(retried_job.id)
    return retried_job

