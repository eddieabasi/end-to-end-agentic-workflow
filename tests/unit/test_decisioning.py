"""Serve decisions depend on deal status, creative, and brand safety."""

import pytest

from app.models.schemas import CampaignCreate
from app.stages.creative import run_creative
from app.stages.decisioning import run_decision
from app.stages.discovery import run_discovery
from app.stages.negotiation import run_negotiation


@pytest.mark.asyncio
async def test_accepted_safe_deal_serves(us_campaign):
    campaign = CampaignCreate.model_validate(us_campaign)
    discovery = await run_discovery(campaign)
    deal = await run_negotiation(campaign, discovery)
    creative = await run_creative(campaign, discovery, deal)
    decision = await run_decision(campaign, "camp-1", deal, creative)

    assert decision.decision == "serve"
    assert decision.reason_codes == ["ELIGIBLE"]
    assert decision.bid_cpm == deal.agreed_cpm
    assert decision.creative_variant_id == creative.selected_variant_id
    assert decision.within_budget is True


@pytest.mark.asyncio
async def test_rejected_deal_suppresses(low_budget_campaign):
    campaign = CampaignCreate.model_validate(low_budget_campaign)
    discovery = await run_discovery(campaign)
    deal = await run_negotiation(campaign, discovery)
    creative = await run_creative(campaign, discovery, deal)
    decision = await run_decision(campaign, "camp-2", deal, creative)

    assert decision.decision == "suppress"
    assert "NO_ACCEPTED_DEAL" in decision.reason_codes
    assert "CREATIVE_MISSING" in decision.reason_codes
    assert decision.bid_cpm is None


@pytest.mark.asyncio
async def test_brand_safety_suppresses_even_with_a_deal(us_campaign):
    campaign = CampaignCreate.model_validate(us_campaign)
    discovery = await run_discovery(campaign)
    deal = await run_negotiation(campaign, discovery)
    creative = await run_creative(campaign, discovery, deal)
    deal.inventory_id = "inv-ctv-unsafe-us"
    decision = await run_decision(campaign, "camp-3", deal, creative)

    assert decision.decision == "suppress"
    assert "BRAND_SAFETY" in decision.reason_codes
