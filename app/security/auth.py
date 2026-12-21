"""API-key authentication for campaign routes."""

from __future__ import annotations

import hmac

from fastapi import Header, HTTPException, status

from app.config import get_settings
from app.security.secrets import load_secret


def expected_api_key() -> str:
    settings = get_settings()
    return load_secret("API_KEY", settings.api_key)


async def require_api_key(x_api_key: str | None = Header(default=None)) -> str:
    settings = get_settings()
    if not settings.require_auth:
        return "anonymous"
    expected = expected_api_key()
    provided = x_api_key or ""
    if (
        not expected
        or len(provided) != len(expected)
        or not hmac.compare_digest(provided, expected)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="invalid or missing API key",
        )
    return settings.service_identity
