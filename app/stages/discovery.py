"""Inventory discovery using MCP-style tool calls and RAG ranking."""

from __future__ import annotations

from typing import Any

from app.data.seed import inventory
from app.models.schemas import (
    CampaignCreate,
    DiscoveryResult,
    InventoryOpportunity,
    RejectedInventory,
)
from app.protocols.mcp import McpInventoryServer
from app.rag.embeddings import cosine, embed


def _reject_reason(campaign: CampaignCreate, item: dict[str, Any]) -> str | None:
    geo = set(campaign.geo)
    if geo.isdisjoint(set(item["geo"])):
        return "geo_mismatch"
    if item["format"] not in set(campaign.formats):
        return "format_mismatch"
    if campaign.audience.age_max < item["age_min"] or campaign.audience.age_min > item["age_max"]:
        return "audience_mismatch"
    interests = set(campaign.audience.interests)
    if interests.isdisjoint(set(item["interests"])):
        return "interest_mismatch"
    if campaign.brand_safety == "strict" and item["brand_safety"] != "safe":
        return "brand_safety"
    if item["floor_cpm"] > campaign.max_cpm:
        return "floor_above_max_cpm"
    min_spend = item["floor_cpm"] * item["min_impressions"] / 1000
    if min_spend > campaign.budget_usd:
        return "budget_below_minimum"
    return None


async def _discover(arguments: dict[str, Any]) -> dict[str, Any]:
    campaign = CampaignCreate.model_validate(arguments["campaign"])
    query = f"{campaign.objective} {' '.join(campaign.audience.interests)} {' '.join(campaign.formats)}"
    query_vec = embed(query)
    rejected: list[RejectedInventory] = []
    opportunities: list[InventoryOpportunity] = []
    for item in inventory():
        reason = _reject_reason(campaign, item)
        if reason:
            rejected.append(RejectedInventory(inventory_id=item["inventory_id"], reason=reason))
            continue
        score = cosine(query_vec, embed(f"{item['name']} {item['description']} {' '.join(item['interests'])}"))
        opportunities.append(
            InventoryOpportunity(
                inventory_id=item["inventory_id"],
                name=item["name"],
                format=item["format"],
                geo=item["geo"],
                floor_cpm=item["floor_cpm"],
                available_impressions=item["available_impressions"],
                brand_safety=item["brand_safety"],
                score=round(score, 4),
                explanation=(
                    f"Matched geo {','.join(item['geo'])}, format {item['format']}, "
                    f"floor {item['floor_cpm']}, interests {','.join(item['interests'])}."
                ),
            )
        )
    opportunities.sort(key=lambda item: item.score, reverse=True)
    selected = opportunities[0].inventory_id if opportunities else None
    return {
        "query": query,
        "considered": len(inventory()),
        "rejected": [item.model_dump() for item in rejected],
        "opportunities": [item.model_dump() for item in opportunities],
        "selected_inventory_id": selected,
    }


async def run_discovery(campaign: CampaignCreate) -> DiscoveryResult:
    server = McpInventoryServer(_discover)
    listed = await server.call("tools/list")
    called = await server.call(
        "tools/call",
        {"name": "discover_inventory", "arguments": {"campaign": campaign.model_dump()}},
    )
    content = called["content"]
    return DiscoveryResult(
        query=content["query"],
        considered=content["considered"],
        rejected=content["rejected"],
        opportunities=content["opportunities"],
        selected_inventory_id=content["selected_inventory_id"],
        mcp_trace=[
            {"method": "tools/list", "result": listed},
            {"method": "tools/call", "tool": "discover_inventory"},
        ],
    )
