"""Load seed inventory, brand documents, and the sample campaign."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _load(name: str) -> Any:
    return json.loads((DATA_DIR / name).read_text(encoding="utf-8"))


@lru_cache
def inventory() -> list[dict[str, Any]]:
    return _load("inventory.json")


@lru_cache
def brand_docs() -> list[dict[str, Any]]:
    return _load("brand_docs.json")


@lru_cache
def sample_campaign() -> dict[str, Any]:
    return _load("sample_campaign.json")


def inventory_by_id(inventory_id: str) -> dict[str, Any] | None:
    for item in inventory():
        if item["inventory_id"] == inventory_id:
            return item
    return None
