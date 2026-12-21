"""Negotiation price and status depend on floor, max CPM, and budget."""

import pytest

from app.models.schemas import CampaignCreate
from app.stages.discovery import run_discovery
from app.stages.negotiation import run_negotiation


@pytest.mark.asyncio
async def test_agreed_cpm_tracks_floor_and_campaign_cap(us_campaign, tight_cpm_campaign):
    open_campaign = CampaignCreate.model_validate(us_campaign)
    tight = CampaignCreate.model_validate(tight_cpm_campaign)
    open_discovery = await run_discovery(open_campaign)
    tight_discovery = await run_discovery(tight)

    open_deal = await run_negotiation(open_campaign, open_discovery)
    tight_deal = await run_negotiation(tight, tight_discovery)

    assert open_deal.status == "accepted"
    assert tight_deal.status == "accepted"
    assert open_deal.agreed_cpm == 19.8
    assert tight_deal.agreed_cpm == 18.0
    assert open_deal.agreed_cpm != tight_deal.agreed_cpm
    assert open_deal.rounds[0].type == "offer"


@pytest.mark.asyncio
async def test_budget_too_small_rejects_deal(low_budget_campaign):
    campaign = CampaignCreate.model_validate(low_budget_campaign)
    discovery = await run_discovery(campaign)
    deal = await run_negotiation(campaign, discovery)
    assert discovery.selected_inventory_id == "inv-ctv-trail-us"
    assert deal.status == "rejected"
    assert deal.reason == "budget_insufficient"


@pytest.mark.asyncio
async def test_missing_discovery_skips_negotiation(us_campaign):
    campaign = CampaignCreate.model_validate(us_campaign)
    discovery = await run_discovery(campaign)
    discovery.selected_inventory_id = None
    discovery.opportunities = []
    deal = await run_negotiation(campaign, discovery)
    assert deal.status == "skipped"
    assert deal.reason == "no_inventory"
