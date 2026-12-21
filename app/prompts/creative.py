"""DSPy-style creative signature rendered as a fenced prompt."""

from __future__ import annotations

from app.security.sanitize import sanitize_text


def build_creative_prompt(
    *,
    advertiser: str,
    objective: str,
    voice: str,
    fmt: str,
    inventory_name: str,
    cpm: float,
    brand_context: list[str],
) -> str:
    context = " | ".join(sanitize_text(item, 240) for item in brand_context)
    return "\n".join(
        [
            "Generate two advertising variants as JSON.",
            f"advertiser={sanitize_text(advertiser, 120)}",
            f"objective={sanitize_text(objective, 240)}",
            f"voice={sanitize_text(voice, 160)}",
            f"format={sanitize_text(fmt, 40)}",
            f"inventory={sanitize_text(inventory_name, 120)}",
            f"cpm={cpm}",
            f"brand_context={context}",
        ]
    )
