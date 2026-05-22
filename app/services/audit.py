from sqlalchemy.orm import Session

from app.core.logging import request_id_ctx_var
from app.models.audit_log import AuditLog


def record_audit_event(
    db: Session,
    *,
    user_id: str | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    metadata: dict | None = None,
) -> AuditLog:
    event = AuditLog(
        user_id=user_id,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        request_id=request_id_ctx_var.get(),
        metadata_json=metadata or {},
    )
    db.add(event)
    return event

