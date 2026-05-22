from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.enums import JobStatus
from app.models.provider_usage import ProviderUsage
from app.models.workflow_job import WorkflowJob


def render_prometheus_metrics(db: Session) -> str:
    rows = db.execute(
        select(WorkflowJob.status, func.count(WorkflowJob.id)).group_by(WorkflowJob.status)
    ).all()
    counts = {status: count for status, count in rows}

    lines = [
        "# HELP ai_workflow_jobs_total Number of workflow jobs by status.",
        "# TYPE ai_workflow_jobs_total gauge",
    ]
    for status in JobStatus:
        lines.append(
            f'ai_workflow_jobs_total{{status="{status.value}"}} {counts.get(status, 0)}'
        )

    total_tokens = db.scalar(select(func.coalesce(func.sum(ProviderUsage.total_tokens), 0))) or 0
    lines.extend(
        [
            "# HELP ai_provider_tokens_total Total provider tokens consumed.",
            "# TYPE ai_provider_tokens_total counter",
            f"ai_provider_tokens_total {total_tokens}",
        ]
    )
    return "\n".join(lines) + "\n"

