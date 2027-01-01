"""Audit and error logging service."""

import uuid
from typing import Any, Dict, Optional

from app.extensions import db
from app.models.audit_log_model import AuditLogModel
from app.models.error_log_model import ErrorLogModel


class AuditService:
    """Service managing audit log creation and runtime error captures."""

    @staticmethod
    def record_action(
        action: str,
        entity_type: str,
        entity_id: int,
        admin_id: Optional[int] = None,
        needs_review: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditLogModel:
        """Create and persist an immutable audit log record.

        :param action: Action name (e.g. 'supplier_approval', 'user_status_update').
        :param entity_type: Affected entity name ('supplier_profile', 'user', 'product').
        :param entity_id: Target entity identifier.
        :param admin_id: ID of the admin performing the action.
        :param needs_review: Boolean flag indicating if action requires attention.
        :param metadata: Contextual dictionary detailing before/after state.
        :return: Persisted AuditLogModel instance.
        """
        audit_entry = AuditLogModel(
            user_id=admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            needs_review=needs_review,
            metadata_json=metadata or {},
        )
        db.session.add(audit_entry)
        db.session.commit()
        return audit_entry

    @staticmethod
    def log_error(
        endpoint: str,
        method: str,
        status_code: int,
        error_code: str,
        error_message: str,
        stack_trace: Optional[str] = None,
        user_id: Optional[int] = None,
        request_id: Optional[str] = None,
    ) -> Optional[ErrorLogModel]:
        """Record an application failure or failed checkout into error_logs table.

        Uses safe commit/rollback to prevent disturbing caller context.
        """
        req_id = request_id or f"REQ-{uuid.uuid4().hex[:12]}"
        try:
            log_entry = ErrorLogModel(
                request_id=req_id,
                endpoint=endpoint,
                method=method,
                status_code=status_code,
                error_code=error_code,
                error_message=error_message,
                stack_trace=stack_trace,
                user_id=user_id,
            )
            db.session.add(log_entry)
            db.session.commit()
            return log_entry
        except Exception:
            db.session.rollback()
            return None
