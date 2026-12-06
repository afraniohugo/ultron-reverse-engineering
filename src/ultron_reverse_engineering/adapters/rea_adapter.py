"""Ponte opcional para o MCP REA já homologado no host.

Reaproveita a configuração do OpenCode (`$OPENCODE_CONFIG` ou `~/.config/opencode/opencode.json`).
Uma sequência de análise (open → analyze → close) usa **uma única sessão stdio**,
pois o estado do binário aberto vive no processo REA daquela sessão.
"""

from __future__ import annotations

import asyncio
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

OPENCODE_CONFIG = Path(
    os.environ.get(
        "OPENCODE_CONFIG",
        str(Path.home() / ".config" / "opencode" / "opencode.json"),
    )
)


def _server_config() -> dict[str, Any]:
    raw = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
    return raw["mcp"]["servers"]["rea"]


def _params() -> Any:
    from mcp import StdioServerParameters

    server = _server_config()
    command = list(server["command"])
    environment = dict(os.environ)
    environment.update({k: str(v) for k, v in server.get("environment", {}).items()})
    return StdioServerParameters(command=command[0], args=command[1:], env=environment)


@asynccontextmanager
async def _session() -> AsyncIterator[Any]:
    from mcp import ClientSession
    from mcp.client.stdio import stdio_client

    async with stdio_client(_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def _invoke(session: Any, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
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


def sequence(tool_calls: list[tuple[str, dict[str, Any]]], timeout_ms: int) -> list[dict[str, Any]]:
    """Executa várias ferramentas REA em uma única sessão com timeout global."""

    async def _run() -> list[dict[str, Any]]:
        async with _session() as session:
            outputs: list[dict[str, Any]] = []
            for tool, arguments in tool_calls:
                outputs.append(await _invoke(session, tool, arguments))
            return outputs

    try:
        return asyncio.run(asyncio.wait_for(_run(), timeout=max(1, timeout_ms) / 1000.0))
    except asyncio.TimeoutError:
        return [
            {
                "tool": tool,
                "isError": True,
                "error": "REA_SEQUENCE_TIMEOUT",
                "detail": f"{timeout_ms} ms",
            }
            for tool, _ in tool_calls
        ]
    except Exception as exc:  # noqa: BLE001 - bridge failure is reported, never fabricated
        return [
            {
                "tool": tool,
                "isError": True,
                "error": "REA_BRIDGE_FAILED",
                "detail": f"{type(exc).__name__}: {str(exc)[:300]}",
            }
            for tool, _ in tool_calls
        ]


def call(tool: str, arguments: dict[str, Any], timeout_ms: int) -> dict[str, Any]:
    """Compatibilidade: uma única ferramenta em sessão própria."""
    return sequence([(tool, arguments)], timeout_ms)[0]


def _normalized(reply: dict[str, Any]) -> Any:
    parsed = reply.get("parsed")
    if isinstance(parsed, dict):
        if isinstance(parsed.get("normalized_result"), (dict, list)):
            return parsed["normalized_result"]
        if isinstance(parsed.get("result"), dict):
            return parsed["result"]
        return parsed
    return None


def deep_overview(path: Path, timeout_ms: int) -> dict[str, Any]:
    """Abre o alvo no Ghidra via REA, coleta visão geral e fecha a sessão."""
    opened, overview, session_info, closed = sequence(
        [
            ("open_binary", {"path": str(path), "provider_id": "ghidra"}),
            ("binary_overview", {}),
            ("binary_session", {}),
            ("close_binary", {}),
        ],
        timeout_ms,
    )
    if opened.get("isError"):
        return {"engine": "rea-ghidra", "available": False, "open": opened}
    return {
        "engine": "rea-ghidra",
        "available": not overview.get("isError", False),
        "provider": (opened.get("parsed") or {}).get("provider", {}).get("id", "ghidra"),
        "evidence_id": (opened.get("parsed") or {}).get("evidence_id"),
        "overview": _normalized(overview),
        "session": _normalized(session_info),
        "close_ok": not closed.get("isError", False),
        "limitations": [
            "Sessão Ghidra efêmera: o banco de análise é descartado no fechamento; o arquivo original não é alterado."
        ],
    }


def decompile(path: Path, procedure: str, timeout_ms: int) -> dict[str, Any]:
    """Descompila uma função com Ghidra/REA (pseudocódigo C real)."""
    if not procedure.strip():
        raise ValueError("EMPTY_PROCEDURE")
    opened, analysis, closed = sequence(
        [
            ("open_binary", {"path": str(path), "provider_id": "ghidra"}),
            ("analyze_function", {"procedure": procedure.strip(), "detail": "complete"}),
            ("close_binary", {}),
        ],
        timeout_ms,
    )
    if opened.get("isError"):
        return {
            "engine": "rea-ghidra",
            "available": False,
            "procedure": procedure,
            "open": opened,
            "limitations": ["Sessão Ghidra não pôde ser aberta."],
        }
    normalized = _normalized(analysis)
    if analysis.get("isError") or not isinstance(normalized, dict) or not normalized.get("procedure"):
        return {
            "engine": "rea-ghidra",
            "available": False,
            "procedure": procedure,
            "analysis": analysis,
            "close_ok": not closed.get("isError", False),
            "limitations": ["Ghidra não retornou dossiê para o procedimento informado."],
        }
    return {
        "engine": "rea-ghidra",
        "available": True,
        "procedure": procedure,
        "evidence_id": (analysis.get("parsed") or {}).get("evidence_id"),
        "provider": (analysis.get("parsed") or {}).get("provider", {}).get("id", "ghidra"),
        "identity": normalized.get("procedure"),
        "pseudocode": normalized.get("pseudocode"),
        "assembly": normalized.get("assembly"),
        "callers": normalized.get("callers"),
        "callees": normalized.get("callees"),
        "limitations": normalized.get("limitations") or [],
        "close_ok": not closed.get("isError", False),
    }
