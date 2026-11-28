"""Prova de comunicação MCP real via stdio (cliente → mcp_server.py)."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402


async def main() -> int:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "src")
    env["PYTHONIOENCODING"] = "utf-8"
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "mcp_server.py")],
        env=env,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            names = sorted(t.name for t in tools.tools)
            health = await session.call_tool("reverse_health", {})
            detect = await session.call_tool(
                "reverse_detect_binary",
                {"path": str(ROOT / "samples" / "hello_v1.exe")},
            )
            payload = {
                "protocol": init.protocolVersion,
                "server": init.serverInfo.model_dump(),
                "tool_count": len(names),
                "tools": names,
                "health": json.loads(health.content[0].text)["ok"],
                "detect": json.loads(detect.content[0].text)["data"]["detection"]["format"],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
            return 0 if payload["tool_count"] == 15 and payload["health"] and payload["detect"] == "PE" else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
