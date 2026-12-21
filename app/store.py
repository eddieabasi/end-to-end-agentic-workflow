"""Campaign persistence. Memory by default; SQLite when DATABASE_URL is a sqlite path."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from app.config import get_settings

_MEMORY: dict[str, dict[str, Any]] = {}


def store_kind() -> str:
    url = get_settings().database_url.strip()
    if url.startswith("sqlite:///"):
        return "sqlite"
    return "memory"


def _sqlite_path() -> Path:
    url = get_settings().database_url.strip()
    return Path(url.removeprefix("sqlite:///"))


def _connect() -> sqlite3.Connection:
    path = _sqlite_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS campaigns (
            id TEXT PRIMARY KEY,
            payload TEXT NOT NULL
        )
        """
    )
    return conn


def save_campaign(campaign_id: str, payload: dict[str, Any]) -> None:
    if store_kind() == "memory":
        _MEMORY[campaign_id] = payload
        return
    with _connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO campaigns (id, payload) VALUES (?, ?)",
            (campaign_id, json.dumps(payload)),
        )


def get_campaign(campaign_id: str) -> dict[str, Any] | None:
    if store_kind() == "memory":
        return _MEMORY.get(campaign_id)
    with _connect() as conn:
        row = conn.execute("SELECT payload FROM campaigns WHERE id = ?", (campaign_id,)).fetchone()
    if not row:
        return None
    return json.loads(row[0])


def clear_memory() -> None:
    _MEMORY.clear()
