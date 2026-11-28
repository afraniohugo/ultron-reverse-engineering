"""Ponto de entrada stdio do Ultron Reverse Engineering MCP."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ultron_reverse_engineering.server import mcp  # noqa: E402

if __name__ == "__main__":
    mcp.run(transport="stdio")
