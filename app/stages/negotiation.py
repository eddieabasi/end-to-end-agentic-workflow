"""A2A-style media negotiation driven by the selected inventory and campaign caps."""

from __future__ import annotations

from app.data.seed import inventory_by_id
from app.models.schemas import A2AMessage, CampaignCreate, DiscoveryResult, NegotiationResult
from app.protocols.a2a import BUYER_CARD, SELLER_CARD, message


def _impressions(budget_usd: float, cpm: float, available: int) -> int:
    if cpm <= 0:
        return 0
    affordable = int(budget_usd / cpm * 1000)
    return min(available, affordable)


async def run_negotiation(campaign: CampaignCreate, discovery: DiscoveryResult) -> NegotiationResult:
    cards = {"buyer_card": BUYER_CARD, "seller_card": SELLER_CARD}
    if not discovery.selected_inventory_id:
        return NegotiationResult(
            status="skipped",
            inventory_id=None,
            agreed_cpm=None,
            impressions=None,
            spend_usd=None,
            reason="no_inventory",
            rounds=[],
            **cards,
        )

    item = inventory_by_id(discovery.selected_inventory_id)
    if item is None:
        return NegotiationResult(
            status="rejected",
            inventory_id=discovery.selected_inventory_id,
            agreed_cpm=None,
            impressions=None,
            spend_usd=None,
            reason="inventory_missing",
            rounds=[],
            **cards,
        )

    floor = float(item["floor_cpm"])
    rounds: list[dict] = []
    if floor > campaign.max_cpm:
        rounds.append(
            message(1, "media-buyer", "inventory-seller", "offer", "Opening below floor", cpm=campaign.max_cpm)
        )
        rounds.append(
            message(2, "inventory-seller", "media-buyer", "reject", "Floor exceeds campaign max CPM", cpm=floor)
        )
        return NegotiationResult(
            status="rejected",
            inventory_id=item["inventory_id"],
            agreed_cpm=None,
            impressions=None,
            spend_usd=None,
            reason="floor_above_max_cpm",
            rounds=[A2AMessage.model_validate(entry) for entry in rounds],
            **cards,
        )

    buyer_open = round(min(campaign.max_cpm, floor * 0.80), 2)
    seller_counter = round(floor * 1.10, 2)
    agreed = seller_counter if seller_counter <= campaign.max_cpm else round(campaign.max_cpm, 2)
    impressions = _impressions(campaign.budget_usd, agreed, int(item["available_impressions"]))

    rounds.append(message(1, "media-buyer", "inventory-seller", "offer", "Opening offer", cpm=buyer_open))
    rounds.append(
        message(2, "inventory-seller", "media-buyer", "counter", "Counter at floor premium", cpm=seller_counter)
    )

    if impressions < int(item["min_impressions"]):
        rounds.append(
            message(3, "media-buyer", "inventory-seller", "reject", "Budget cannot cover minimum impressions")
        )
        return NegotiationResult(
            status="rejected",
            inventory_id=item["inventory_id"],
            agreed_cpm=None,
            impressions=None,
            spend_usd=None,
            reason="budget_insufficient",
            rounds=[A2AMessage.model_validate(entry) for entry in rounds],
            **cards,
        )

    if seller_counter <= campaign.max_cpm:
        rounds.append(
            message(
                3,
                "media-buyer",
                "inventory-seller",
                "accept",
                "Accepted seller counter",
                cpm=agreed,
                impressions=impressions,
            )
        )
    else:
        rounds.append(
            message(3, "media-buyer", "inventory-seller", "counter", "Counter at campaign max CPM", cpm=agreed)
        )
        rounds.append(
            message(
                4,
                "inventory-seller",
                "media-buyer",
                "accept",
                "Accepted campaign max CPM",
                cpm=agreed,
                impressions=impressions,
            )
        )

    spend = round(impressions * agreed / 1000, 2)
    return NegotiationResult(
        status="accepted",
        inventory_id=item["inventory_id"],
        agreed_cpm=agreed,
        impressions=impressions,
        spend_usd=spend,
        reason="deal_accepted",
        rounds=[A2AMessage.model_validate(entry) for entry in rounds],
        **cards,
    )
