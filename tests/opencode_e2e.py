"""Validação ponta a ponta pelo transporte stdio usado pelo OpenCode."""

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
    params = StdioServerParameters(command=sys.executable, args=[str(ROOT / "mcp_server.py")], env=env)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            tools = await session.list_tools()
            target = str(ROOT / "samples" / "hello_v2.exe")
            detect = await session.call_tool("reverse_detect_binary", {"path": target})
            report = await session.call_tool("reverse_generate_report", {"path": target, "format": "md"})
            d = json.loads(detect.content[0].text)
            r = json.loads(report.content[0].text)
            result = {
                "harness": "opencode-stdio",
                "protocol": init.protocolVersion,
                "tool_count": len(tools.tools),
                "tool": "reverse_generate_report",
                "target": Path(target).name,
                "sha256": d["sha256"],
                "format": d["data"]["detection"]["format"],
                "report_path": r["data"]["path"],
                "audit_ids": [d["audit_id"], r["audit_id"]],
                "ok": bool(d["ok"] and r["ok"]),
            }
            out = ROOT / "receipts" / "W17-opencode-production.json"
            out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0 if result["ok"] and result["tool_count"] == 15 else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
