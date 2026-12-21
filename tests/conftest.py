"""Shared fixtures. Auth stays on; tests send the local development key."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import reset_settings
from app.data.seed import sample_campaign
from app.store import clear_memory

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _isolated_runtime(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REQUIRE_AUTH", "true")
    monkeypatch.setenv("API_KEY", "local-dev-key")
    monkeypatch.setenv("GEMINI_MODE", "mock")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("PUBSUB_PROJECT", "")
    monkeypatch.setenv("PUBSUB_TOPIC", "")
    monkeypatch.setenv("SECRET_MANAGER_PROJECT", "")
    reset_settings()
    clear_memory()
    yield
    reset_settings()
    clear_memory()


@pytest.fixture
def client() -> TestClient:
    from app.main import app

    return TestClient(app)


@pytest.fixture
def api_headers() -> dict[str, str]:
    return {"X-API-Key": "local-dev-key"}


@pytest.fixture
def us_campaign() -> dict:
    return sample_campaign()


@pytest.fixture
def de_campaign() -> dict:
    return json.loads((FIXTURES / "campaign_de.json").read_text(encoding="utf-8"))


@pytest.fixture
def tight_cpm_campaign() -> dict:
    return json.loads((FIXTURES / "campaign_tight_cpm.json").read_text(encoding="utf-8"))


@pytest.fixture
def low_budget_campaign() -> dict:
    return json.loads((FIXTURES / "campaign_low_budget.json").read_text(encoding="utf-8"))
