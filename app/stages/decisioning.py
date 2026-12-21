"""Serve-time Trusted Match decision. No model call on this path."""

from __future__ import annotations

import time

from app.config import get_settings
from app.data.seed import inventory_by_id
from app.models.schemas import (
    CampaignCreate,
    CreativeResult,
    DecisionResult,
    NegotiationResult,
)
from app.protocols.trusted_match import build_request


async def run_decision(
    campaign: CampaignCreate,
    campaign_id: str,
    negotiation: NegotiationResult,
    creative: CreativeResult,
) -> DecisionResult:
    started = time.perf_counter()
    item = inventory_by_id(negotiation.inventory_id) if negotiation.inventory_id else None
    brand_safety = item["brand_safety"] if item else "unknown"
    request = build_request(
        campaign_id=campaign_id,
        inventory_id=negotiation.inventory_id,
        deal_status=negotiation.status,
        creative_variant_id=creative.selected_variant_id,
        brand_safety=brand_safety,
        agreed_cpm=negotiation.agreed_cpm,
        spend_usd=negotiation.spend_usd,
        budget_usd=campaign.budget_usd,
    )

    reasons: list[str] = []
    decision = "serve"
    if request["deal_status"] != "accepted":
        decision = "suppress"
        reasons.append("NO_ACCEPTED_DEAL")
    if campaign.brand_safety == "strict" and brand_safety != "safe":
        decision = "suppress"
        reasons.append("BRAND_SAFETY")
    if creative.status != "generated" or not creative.selected_variant_id:
        decision = "suppress"
        reasons.append("CREATIVE_MISSING")
    spend = request["spend_usd"] or 0
    if spend > campaign.budget_usd:
        decision = "suppress"
        reasons.append("BUDGET_EXCEEDED")
    if decision == "serve":
        reasons.append("ELIGIBLE")

    latency_ms = round((time.perf_counter() - started) * 1000, 3)
    budget = get_settings().decision_latency_budget_ms
    return DecisionResult(
        decision=decision,  # type: ignore[arg-type]
        reason_codes=reasons,
        bid_cpm=negotiation.agreed_cpm if decision == "serve" else None,
        creative_variant_id=creative.selected_variant_id if decision == "serve" else None,
        inventory_id=negotiation.inventory_id,
        latency_ms=latency_ms,
        within_budget=latency_ms <= budget,
    )
