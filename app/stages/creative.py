"""Creative generation from brand RAG, campaign brief, and the negotiated deal."""

from __future__ import annotations

import hashlib

from app.data.seed import inventory_by_id
from app.llm.client import get_model, parse_creative_json
from app.models.schemas import (
    CampaignCreate,
    CreativeResult,
    CreativeVariant,
    DiscoveryResult,
    NegotiationResult,
)
from app.prompts.creative import build_creative_prompt
from app.rag.retrieval import retrieve_brand_context


async def run_creative(
    campaign: CampaignCreate,
    discovery: DiscoveryResult,
    negotiation: NegotiationResult,
) -> CreativeResult:
    if negotiation.status != "accepted" or not negotiation.inventory_id or negotiation.agreed_cpm is None:
        return CreativeResult(
            status="skipped",
            retrieved_docs=[],
            variants=[],
            selected_variant_id=None,
            prompt_fingerprint="",
            reason="no_accepted_deal",
        )

    item = inventory_by_id(negotiation.inventory_id)
    inventory_name = item["name"] if item else negotiation.inventory_id
    fmt = item["format"] if item else "unknown"
    docs = retrieve_brand_context(campaign.advertiser, campaign.objective)
    prompt = build_creative_prompt(
        advertiser=campaign.advertiser,
        objective=campaign.objective,
        voice=campaign.brand_voice,
        fmt=fmt,
        inventory_name=inventory_name,
        cpm=negotiation.agreed_cpm,
        brand_context=[doc["text"] for doc in docs],
    )
    raw = await get_model().generate(prompt)
    parsed = parse_creative_json(raw)
    variants: list[CreativeVariant] = []
    for index, variant in enumerate(parsed["variants"], start=1):
        score = 0.9 - (index - 1) * 0.1
        if campaign.advertiser.lower() in variant["headline"].lower():
            score += 0.05
        variants.append(
            CreativeVariant(
                variant_id=f"var-{index}",
                headline=variant["headline"],
                body=variant["body"],
                cta=variant["cta"],
                image_prompt=variant["image_prompt"],
                score=round(score, 2),
            )
        )
    selected = max(variants, key=lambda item: item.score).variant_id if variants else None
    fingerprint = parsed.get("fingerprint") or hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
    # Discovery selection is recorded so a mismatched deal cannot silently reuse another placement.
    if discovery.selected_inventory_id and discovery.selected_inventory_id != negotiation.inventory_id:
        fingerprint = f"{fingerprint}-mismatch"
    return CreativeResult(
        status="generated",
        retrieved_docs=[doc["doc_id"] for doc in docs],
        variants=variants,
        selected_variant_id=selected,
        prompt_fingerprint=fingerprint,
        reason="generated_from_deal",
    )
