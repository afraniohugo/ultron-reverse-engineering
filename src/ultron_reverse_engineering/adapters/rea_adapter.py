"""Ponte opcional para o MCP REA já homologado no host.

Reaproveita a configuração real em `C:/Users/Afranio/.config/opencode/opencode.json`
em vez de reinstalar ou duplicar o servidor REA.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

OPENCODE_CONFIG = Path(r"C:\Users\Afranio\.config\opencode\opencode.json")


def _server_config() -> dict[str, Any]:
    raw = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
    return raw["mcp"]["servers"]["rea"]


async def _call_tool(tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server = _server_config()
    command = list(server["command"])
    environment = dict(os.environ)
    environment.update({k: str(v) for k, v in server.get("environment", {}).items()})
    params = StdioServerParameters(command=command[0], args=command[1:], env=environment)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool, arguments)
            payload = result.model_dump()
            texts = [
                item.get("text", "")
                for item in payload.get("content", [])
                if isinstance(item, dict) and item.get("type") == "text"
            ]
            parsed: Any = None
            for text in texts:
                try:
                    parsed = json.loads(text)
                    break
                except (json.JSONDecodeError, TypeError):
                    continue
            return {
                "tool": tool,
                "isError": bool(payload.get("isError")),
                "text": "\n".join(texts)[:400_000],
                "parsed": parsed,
            }


def call(tool: str, arguments: dict[str, Any], timeout_ms: int) -> dict[str, Any]:
    """Chama uma ferramenta REA com timeout exterior."""

    async def _run() -> dict[str, Any]:
        return await asyncio.wait_for(_call_tool(tool, arguments), timeout=max(1, timeout_ms) / 1000.0)

    try:
        return asyncio.run(_run())
    except asyncio.TimeoutError as exc:
        return {"tool": tool, "isError": True, "error": f"REA_TIMEOUT:{timeout_ms}ms", "detail": str(exc)}
    except Exception as exc:  # noqa: BLE001 - falha de ponte é declarada, não inventada
        return {"tool": tool, "isError": True, "error": "REA_BRIDGE_FAILED", "detail": f"{type(exc).__name__}: {str(exc)[:300]}"}


def deep_overview(path: Path, timeout_ms: int) -> dict[str, Any]:
    opened = call(
        "open_binary",
        {"path": str(path), "provider_id": "ghidra"},
        timeout_ms,
    )
    if opened.get("isError"):
        return {"engine": "rea-ghidra", "available": False, "open": opened}
    overview = call("binary_session", {}, min(timeout_ms, 30_000))
    closed = call("close_binary", {}, min(timeout_ms, 30_000))
    return {
        "engine": "rea-ghidra",
        "available": True,
        "open": opened,
        "session": overview,
        "close": closed,
    }
