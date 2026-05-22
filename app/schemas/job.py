from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.core.enums import JobStatus


class WorkflowJobCreate(BaseModel):
    workflow_name: str = Field(min_length=3, max_length=120, examples=["summarize_document"])
    input_payload: dict[str, Any] = Field(default_factory=dict)
    max_attempts: int = Field(default=3, ge=1, le=5)


class WorkflowResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str
    output_payload: dict[str, Any]
    created_at: datetime


class ProviderUsageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    provider_name: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: Decimal | None


class WorkflowJobRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    workflow_name: str
    input_payload: dict[str, Any]
    status: JobStatus
    attempt_count: int
    max_attempts: int
    error_message: str | None
    queued_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
    updated_at: datetime


class WorkflowJobDetail(WorkflowJobRead):
    result: WorkflowResultRead | None = None
    usages: list[ProviderUsageRead] = Field(default_factory=list)


class JobListResponse(BaseModel):
    items: list[WorkflowJobRead]
    total: int
    limit: int
    offset: int

