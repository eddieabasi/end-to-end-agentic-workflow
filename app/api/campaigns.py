"""Campaign create and read endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Header, HTTPException

from app.models.schemas import CampaignCreate, CampaignResponse
from app.security.auth import require_api_key
from app.workflow.orchestrator import load_campaign, run_campaign

router = APIRouter()


@router.post("/campaigns", response_model=CampaignResponse)
async def create_campaign(
    payload: CampaignCreate,
    actor: str = Depends(require_api_key),
    x_request_id: str | None = Header(default=None),
) -> CampaignResponse:
    trace_id = x_request_id or str(uuid.uuid4())
    return await run_campaign(payload, actor=actor, trace_id=trace_id)


@router.get("/campaigns/{campaign_id}", response_model=CampaignResponse)
async def read_campaign(
    campaign_id: str,
    actor: str = Depends(require_api_key),
) -> CampaignResponse:
    del actor
    found = load_campaign(campaign_id)
    if found is None:
        raise HTTPException(status_code=404, detail="campaign not found")
    return found
