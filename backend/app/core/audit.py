"""Immutable audit log writer for traceability across all edits, approvals, and reversals."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from app.core.db import get_db
from app.core.security import CurrentUser


def record_audit_log(
    *,
    user: CurrentUser,
    action: str,
    entity_type: str,
    entity_id: str,
    summary: str,
    details: Optional[dict[str, Any]] = None,
) -> str:
    db = get_db()
    ref = db.collection("auditLogs").document()
    ref.set(
        {
            "id": ref.id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "userId": user.uid,
            "userName": user.name,
            "userRole": user.role,
            "action": action,
            "entityType": entity_type,
            "entityId": entity_id,
            "summary": summary,
            "details": details or {},
        }
    )
    return ref.id
