"""Append-only audit records for sensitive workflow actions."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("workflow.audit")


def audit(action: str, actor: str, resource: str, detail: dict[str, Any] | None = None) -> dict[str, Any]:
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "action": action,
        "actor": actor,
        "resource": resource,
        "detail": detail or {},
    }
    logger.info("audit action=%s actor=%s resource=%s", action, actor, resource)
    return record
