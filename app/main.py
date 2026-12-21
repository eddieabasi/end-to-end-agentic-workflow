"""FastAPI application."""

from fastapi import FastAPI

from app.api.campaigns import router as campaigns_router
from app.api.health import router as health_router
from app.observability import configure_logging

configure_logging()

app = FastAPI(
    title="End-to-End Agentic Workflow",
    version="0.1.0",
    description="Discovery, negotiation, creative generation, and serve-time decisioning.",
)
app.include_router(health_router)
app.include_router(campaigns_router)
