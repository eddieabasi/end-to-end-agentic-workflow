"""In-process MCP-style discovery server."""

from __future__ import annotations

from typing import Any


TOOLS = [
    {
        "name": "discover_inventory",
        "description": "Filter and rank advertising inventory for a campaign brief.",
    }
]


class McpInventoryServer:
    def __init__(self, handler):
        self._handler = handler

    async def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        params = params or {}
        if method == "tools/list":
            return {"tools": TOOLS}
        if method == "tools/call":
            name = params.get("name")
            if name != "discover_inventory":
                raise ValueError(f"unknown tool: {name}")
            result = await self._handler(params.get("arguments") or {})
            return {"content": result}
        raise ValueError(f"unsupported MCP method: {method}")
