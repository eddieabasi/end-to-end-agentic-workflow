"""Fence untrusted campaign text before it is placed in a model prompt."""

from __future__ import annotations

import re

_INJECTION = re.compile(
    r"(ignore (all|previous) instructions|system prompt|developer message)",
    re.IGNORECASE,
)


def sanitize_text(value: str, limit: int = 500) -> str:
    cleaned = " ".join(value.replace("\x00", " ").split())
    cleaned = _INJECTION.sub("[filtered]", cleaned)
    return cleaned[:limit]


def fence(label: str, value: str) -> str:
    safe = sanitize_text(value)
    return f"<{label}>\n{safe}\n</{label}>"
