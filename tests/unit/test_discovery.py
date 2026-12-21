"""Discovery output must change when campaign constraints change."""

import pytest

from app.models.schemas import CampaignCreate
from app.stages.discovery import run_discovery


@pytest.mark.asyncio
async def test_us_and_de_campaigns_select_different_inventory(us_campaign, de_campaign):
    us = await run_discovery(CampaignCreate.model_validate(us_campaign))
    de = await run_discovery(CampaignCreate.model_validate(de_campaign))

    assert us.selected_inventory_id == "inv-ctv-trail-us"
    assert de.selected_inventory_id == "inv-ctv-trail-de"
    assert us.selected_inventory_id != de.selected_inventory_id
    assert "inv-ctv-unsafe-us" in {item.inventory_id for item in us.rejected}
    assert us.mcp_trace[0]["method"] == "tools/list"


@pytest.mark.asyncio
async def test_format_filter_changes_selected_inventory(us_campaign):
    display_only = dict(us_campaign)
    display_only["formats"] = ["display"]
    ctv = await run_discovery(CampaignCreate.model_validate(us_campaign))
    display = await run_discovery(CampaignCreate.model_validate(display_only))

    assert ctv.selected_inventory_id == "inv-ctv-trail-us"
    assert display.selected_inventory_id == "inv-display-outdoor-us"
    assert display.opportunities[0].format == "display"


@pytest.mark.asyncio
async def test_max_cpm_below_floor_rejects_premium_inventory(us_campaign):
    cheap = dict(us_campaign)
    cheap["formats"] = ["ctv"]
    cheap["max_cpm"] = 10
    result = await run_discovery(CampaignCreate.model_validate(cheap))
    reasons = {item.inventory_id: item.reason for item in result.rejected}
    assert reasons["inv-ctv-trail-us"] == "floor_above_max_cpm"
    assert result.selected_inventory_id is None
