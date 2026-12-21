"""A2A-style agent cards and negotiation messages."""

from __future__ import annotations

from typing import Any


BUYER_CARD = {
    "name": "media-buyer",
    "protocol": "a2a",
    "capabilities": ["offer", "accept", "reject"],
}

SELLER_CARD = {
    "name": "inventory-seller",
    "protocol": "a2a",
    "capabilities": ["counter", "accept", "reject"],
}


def message(
    round_number: int,
    from_agent: str,
    to_agent: str,
    kind: str,
    note: str,
    cpm: float | None = None,
    impressions: int | None = None,
) -> dict[str, Any]:
    return {
        "round": round_number,
        "from_agent": from_agent,
        "to_agent": to_agent,
        "type": kind,
        "cpm": cpm,
        "impressions": impressions,
        "note": note,
    }
