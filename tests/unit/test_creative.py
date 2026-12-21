"""Creative copy depends on advertiser, format, voice, and deal CPM."""

import pytest

from app.models.schemas import CampaignCreate
from app.stages.creative import run_creative
from app.stages.discovery import run_discovery
from app.stages.negotiation import run_negotiation


@pytest.mark.asyncio
async def test_creative_reflects_advertiser_and_negotiated_cpm(us_campaign, tight_cpm_campaign):
    open_campaign = CampaignCreate.model_validate(us_campaign)
    tight = CampaignCreate.model_validate(tight_cpm_campaign)

    open_discovery = await run_discovery(open_campaign)
    open_deal = await run_negotiation(open_campaign, open_discovery)
    open_creative = await run_creative(open_campaign, open_discovery, open_deal)

    tight_discovery = await run_discovery(tight)
    tight_deal = await run_negotiation(tight, tight_discovery)
    tight_creative = await run_creative(tight, tight_discovery, tight_deal)

    assert open_creative.status == "generated"
    assert "brand-northstar-voice" in open_creative.retrieved_docs
    assert "Northstar Outdoors" in open_creative.variants[0].headline
    assert "19.8" in open_creative.variants[0].body
    assert "18.0" in tight_creative.variants[0].body
    assert open_creative.variants[0].body != tight_creative.variants[0].body
    assert open_creative.prompt_fingerprint != tight_creative.prompt_fingerprint


@pytest.mark.asyncio
async def test_other_advertiser_retrieves_its_own_guidelines(us_campaign):
    lumen = dict(us_campaign)
    lumen["advertiser"] = "Lumen Audio"
    lumen["objective"] = "Promote commute earbuds with all-day battery"
    lumen["brand_voice"] = "bright, concise"
    lumen["formats"] = ["audio"]
    lumen["audience"] = {"age_min": 25, "age_max": 44, "interests": ["commute", "fitness"]}
    campaign = CampaignCreate.model_validate(lumen)
    discovery = await run_discovery(campaign)
    deal = await run_negotiation(campaign, discovery)
    creative = await run_creative(campaign, discovery, deal)

    assert discovery.selected_inventory_id == "inv-audio-commute-us"
    assert creative.retrieved_docs == ["brand-lumen-voice"]
    assert "Lumen Audio" in creative.variants[0].headline
    assert "audio" in creative.variants[0].body


@pytest.mark.asyncio
async def test_rejected_deal_skips_creative(low_budget_campaign):
    campaign = CampaignCreate.model_validate(low_budget_campaign)
    discovery = await run_discovery(campaign)
    deal = await run_negotiation(campaign, discovery)
    creative = await run_creative(campaign, discovery, deal)
    assert deal.status == "rejected"
    assert creative.status == "skipped"
    assert creative.variants == []
