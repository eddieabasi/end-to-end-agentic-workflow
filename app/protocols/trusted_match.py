"""Trusted Match request and response shapes for serve-time decisioning."""

from __future__ import annotations

from typing import Any


def build_request(
    *,
    campaign_id: str,
    inventory_id: str | None,
    deal_status: str,
    creative_variant_id: str | None,
    brand_safety: str,
    agreed_cpm: float | None,
    spend_usd: float | None,
    budget_usd: float,
) -> dict[str, Any]:
    return {
        "profile": "trusted-match",
        "campaign_id": campaign_id,
        "inventory_id": inventory_id,
        "deal_status": deal_status,
        "creative_variant_id": creative_variant_id,
        "brand_safety": brand_safety,
        "agreed_cpm": agreed_cpm,
        "spend_usd": spend_usd,
        "budget_usd": budget_usd,
    }
