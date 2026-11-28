"""Ponto de entrada stdio do Ultron Reverse Engineering MCP.

Inclui watchdog de morte do cliente: se o processo pai mudar (cliente stdio
encerrado), o servidor termina sozinho. Evita workers órfãos sem matar
processos de produção.
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from ultron_reverse_engineering.server import mcp  # noqa: E402


def _watch_parent(initial_parent: int) -> None:
    while True:
        time.sleep(2.0)
        if os.getppid() != initial_parent:
            os._exit(0)


if __name__ == "__main__":
    threading.Thread(
        target=_watch_parent,
        args=(os.getppid(),),
        name="ultron-re-parent-watchdog",
        daemon=True,
    ).start()
    mcp.run(transport="stdio")
