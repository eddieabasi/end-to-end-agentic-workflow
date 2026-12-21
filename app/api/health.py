"""Health endpoint."""

from fastapi import APIRouter

from app.config import get_settings
from app.events import pubsub_enabled
from app.models.schemas import HealthResponse
from app.store import store_kind

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        app_env=settings.app_env,
        store=store_kind(),
        gemini_mode=settings.gemini_mode,
        auth_required=settings.require_auth,
        pubsub_enabled=pubsub_enabled(),
        decision_latency_budget_ms=settings.decision_latency_budget_ms,
    )
