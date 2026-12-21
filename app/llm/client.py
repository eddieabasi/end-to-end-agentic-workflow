"""Gemini client with a deterministic mock used by tests and local demos."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Protocol

from app.config import get_settings


class LanguageModel(Protocol):
    async def generate(self, prompt: str) -> str: ...


class MockGemini:
    """Return structured creative JSON derived from the prompt text."""

    async def generate(self, prompt: str) -> str:
        fingerprint = hashlib.sha256(prompt.encode("utf-8")).hexdigest()[:12]
        fields = _fields_from_prompt(prompt)
        advertiser = fields.get("advertiser", "Advertiser")
        objective = fields.get("objective", "campaign")
        fmt = fields.get("format", "display")
        voice = fields.get("voice", "clear")
        cpm = fields.get("cpm", "0")
        inventory_name = fields.get("inventory", "inventory")
        payload = {
            "fingerprint": fingerprint,
            "variants": [
                {
                    "headline": f"{advertiser}: {objective[:48]}",
                    "body": (
                        f"{voice}. {inventory_name} {fmt} placement. "
                        f"Cleared CPM {cpm}."
                    ),
                    "cta": "See the trail edit",
                    "image_prompt": f"{fmt} still of {advertiser} for {objective[:40]}",
                },
                {
                    "headline": f"{advertiser} on {fmt}",
                    "body": f"{voice}. Built for {objective[:60]}.",
                    "cta": "Shop the drop",
                    "image_prompt": f"{advertiser} product on a {fmt} frame",
                },
            ],
        }
        return json.dumps(payload)


class LiveGemini:
    """Production path. Refuses to call the network without an explicit live mode."""

    async def generate(self, prompt: str) -> str:
        settings = get_settings()
        if not settings.google_cloud_project:
            raise RuntimeError("GOOGLE_CLOUD_PROJECT is required for live Gemini")
        raise RuntimeError(
            "Live Vertex AI calls are disabled in this MVP runtime. "
            "Set GEMINI_MODE=mock for local runs."
        )


def _fields_from_prompt(prompt: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    for line in prompt.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        fields[key.strip().lower()] = value.strip()
    return fields


def get_model() -> LanguageModel:
    settings = get_settings()
    if settings.gemini_mode == "live":
        return LiveGemini()
    return MockGemini()


def parse_creative_json(raw: str) -> dict[str, Any]:
    return json.loads(raw)
