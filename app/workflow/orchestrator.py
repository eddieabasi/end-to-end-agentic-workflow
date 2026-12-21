"""Run discovery, negotiation, creative generation, and serve-time decisioning."""

from __future__ import annotations

import uuid

from app.events import emit
from app.models.schemas import CampaignCreate, CampaignResponse, StageBundle
from app.security.audit import audit
from app.stages.creative import run_creative
from app.stages.decisioning import run_decision
from app.stages.discovery import run_discovery
from app.stages.negotiation import run_negotiation
from app.store import get_campaign, save_campaign


async def run_campaign(request: CampaignCreate, actor: str, trace_id: str) -> CampaignResponse:
    campaign_id = str(uuid.uuid4())
    audit("campaign.create", actor, campaign_id, {"name": request.name, "trace_id": trace_id})
    events = [emit(campaign_id, "workflow", "campaign.accepted", {"trace_id": trace_id})]

    discovery = await run_discovery(request)
    events.append(
        emit(
            campaign_id,
            "discovery",
            "discovery.completed",
            {"selected_inventory_id": discovery.selected_inventory_id, "matches": len(discovery.opportunities)},
        )
    )

    negotiation = await run_negotiation(request, discovery)
    events.append(
        emit(
            campaign_id,
            "negotiation",
            "negotiation.completed",
            {"status": negotiation.status, "agreed_cpm": negotiation.agreed_cpm},
        )
    )

    creative = await run_creative(request, discovery, negotiation)
    events.append(
        emit(
            campaign_id,
            "creative",
            "creative.completed",
            {"status": creative.status, "selected_variant_id": creative.selected_variant_id},
        )
    )

    decision = await run_decision(request, campaign_id, negotiation, creative)
    events.append(
        emit(
            campaign_id,
            "decision",
            "decision.completed",
            {"decision": decision.decision, "reason_codes": decision.reason_codes},
        )
    )

    response = CampaignResponse(
        id=campaign_id,
        status="completed",
        trace_id=trace_id,
        request=request,
        stages=StageBundle(
            discovery=discovery,
            negotiation=negotiation,
            creative=creative,
            decision=decision,
        ),
        events=events,
    )
    save_campaign(campaign_id, response.model_dump())
    audit("campaign.completed", actor, campaign_id, {"decision": decision.decision})
    return response


def load_campaign(campaign_id: str) -> CampaignResponse | None:
    payload = get_campaign(campaign_id)
    if payload is None:
        return None
    return CampaignResponse.model_validate(payload)
