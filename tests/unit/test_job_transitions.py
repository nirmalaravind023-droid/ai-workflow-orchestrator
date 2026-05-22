import pytest
from sqlalchemy.orm import Session

from app.core.enums import JobStatus, UserRole
from app.core.security import get_password_hash
from app.models.user import User
from app.models.workflow_job import WorkflowJob
from app.services.jobs import RetryableJobError, process_job


def _create_user(db_session: Session) -> User:
    user = User(
        email="worker-owner@example.com",
        hashed_password=get_password_hash("super-secure-password"),
        role=UserRole.USER,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def test_process_job_completes_and_stores_result(db_session: Session):
    user = _create_user(db_session)
    job = WorkflowJob(
        user_id=user.id,
        workflow_name="summarize_document",
        input_payload={"text": "This job should complete successfully."},
    )
    db_session.add(job)
    db_session.commit()

    processed = process_job(db_session, job.id)

    assert processed.status == JobStatus.COMPLETED
    assert processed.result is not None
    assert processed.usages[0].provider_name == "mock"


def test_process_job_marks_non_retryable_failure(db_session: Session):
    user = _create_user(db_session)
    job = WorkflowJob(
        user_id=user.id,
        workflow_name="summarize_document",
        input_payload={"simulate_failure": True},
    )
    db_session.add(job)
    db_session.commit()

    processed = process_job(db_session, job.id)

    assert processed.status == JobStatus.FAILED
    assert "Simulated provider failure" in processed.error_message


def test_process_job_retries_transient_failure_until_max_attempts(db_session: Session):
    user = _create_user(db_session)
    job = WorkflowJob(
        user_id=user.id,
        workflow_name="summarize_document",
        input_payload={"simulate_transient_failure": True},
        max_attempts=2,
    )
    db_session.add(job)
    db_session.commit()

    with pytest.raises(RetryableJobError):
        process_job(db_session, job.id)

    db_session.refresh(job)
    assert job.status == JobStatus.PENDING
    assert job.attempt_count == 1

    processed = process_job(db_session, job.id)

    assert processed.status == JobStatus.FAILED
    assert processed.attempt_count == 2
