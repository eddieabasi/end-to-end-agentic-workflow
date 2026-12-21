"""Request, response, and stage schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class Audience(BaseModel):
    age_min: int = Field(ge=13, le=99)
    age_max: int = Field(ge=13, le=99)
    interests: list[str] = Field(min_length=1)

    @field_validator("interests")
    @classmethod
    def normalize_interests(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip().lower() for item in value if item.strip()]
        if not cleaned:
            raise ValueError("interests must include at least one value")
        return cleaned


class CampaignCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    advertiser: str = Field(min_length=1, max_length=120)
    objective: str = Field(min_length=1, max_length=500)
    geo: list[str] = Field(min_length=1)
    audience: Audience
    formats: list[str] = Field(min_length=1)
    budget_usd: float = Field(gt=0)
    max_cpm: float = Field(gt=0)
    brand_voice: str = Field(min_length=1, max_length=300)
    brand_safety: Literal["strict", "standard"] = "strict"

    @field_validator("geo", "formats")
    @classmethod
    def normalize_tokens(cls, value: list[str]) -> list[str]:
        cleaned = [item.strip().lower() for item in value if item.strip()]
        if not cleaned:
            raise ValueError("list must include at least one value")
        return cleaned


class RejectedInventory(BaseModel):
    inventory_id: str
    reason: str


class InventoryOpportunity(BaseModel):
    inventory_id: str
    name: str
    format: str
    geo: list[str]
    floor_cpm: float
    available_impressions: int
    brand_safety: str
    score: float
    explanation: str


class DiscoveryResult(BaseModel):
    protocol: Literal["mcp"] = "mcp"
    tool: str = "discover_inventory"
    query: str
    considered: int
    rejected: list[RejectedInventory]
    opportunities: list[InventoryOpportunity]
    selected_inventory_id: str | None
    mcp_trace: list[dict[str, Any]]


class A2AMessage(BaseModel):
    round: int
    from_agent: str
    to_agent: str
    type: Literal["offer", "counter", "accept", "reject"]
    cpm: float | None = None
    impressions: int | None = None
    note: str


class NegotiationResult(BaseModel):
    protocol: Literal["a2a"] = "a2a"
    status: Literal["accepted", "rejected", "skipped"]
    inventory_id: str | None
    agreed_cpm: float | None
    impressions: int | None
    spend_usd: float | None
    reason: str
    buyer_card: dict[str, Any]
    seller_card: dict[str, Any]
    rounds: list[A2AMessage]


class CreativeVariant(BaseModel):
    variant_id: str
    headline: str
    body: str
    cta: str
    image_prompt: str
    score: float


class CreativeResult(BaseModel):
    status: Literal["generated", "skipped"]
    retrieved_docs: list[str]
    variants: list[CreativeVariant]
    selected_variant_id: str | None
    prompt_fingerprint: str
    reason: str


class DecisionResult(BaseModel):
    protocol: Literal["trusted-match"] = "trusted-match"
    decision: Literal["serve", "suppress", "skipped"]
    reason_codes: list[str]
    bid_cpm: float | None
    creative_variant_id: str | None
    inventory_id: str | None
    latency_ms: float
    within_budget: bool


class StageBundle(BaseModel):
    discovery: DiscoveryResult
    negotiation: NegotiationResult
    creative: CreativeResult
    decision: DecisionResult


class WorkflowEvent(BaseModel):
    event_id: str
    campaign_id: str
    stage: str
    event_type: str
    payload: dict[str, Any]
    created_at: str


class CampaignResponse(BaseModel):
    id: str
    status: Literal["completed", "failed"]
    trace_id: str
    request: CampaignCreate
    stages: StageBundle
    events: list[WorkflowEvent]


class HealthResponse(BaseModel):
    status: Literal["ok"]
    app_env: str
    store: str
    gemini_mode: str
    auth_required: bool
    pubsub_enabled: bool
    decision_latency_budget_ms: int
