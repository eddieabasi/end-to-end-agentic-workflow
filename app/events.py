"""Local event log with an optional Pub/Sub publisher."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from app.config import get_settings
from app.models.schemas import WorkflowEvent

logger = logging.getLogger("workflow.events")


def pubsub_enabled() -> bool:
    settings = get_settings()
    return bool(settings.pubsub_project and settings.pubsub_topic)


def emit(campaign_id: str, stage: str, event_type: str, payload: dict[str, Any]) -> WorkflowEvent:
    event = WorkflowEvent(
        event_id=str(uuid.uuid4()),
        campaign_id=campaign_id,
        stage=stage,
        event_type=event_type,
        payload=payload,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    logger.info(
        "event campaign=%s stage=%s type=%s",
        campaign_id,
        stage,
        event_type,
    )
    if pubsub_enabled():
        _publish(event)
    return event


def _publish(event: WorkflowEvent) -> None:
    settings = get_settings()
    try:
        from google.cloud import pubsub_v1  # type: ignore[import-not-found]
    except ImportError:
        logger.warning("pubsub_client_unavailable topic=%s", settings.pubsub_topic)
        return
    publisher = pubsub_v1.PublisherClient()
    topic = publisher.topic_path(settings.pubsub_project, settings.pubsub_topic)
    publisher.publish(topic, event.model_dump_json().encode("utf-8"))
