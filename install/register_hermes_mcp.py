"""Registro idempotente do Ultron RE MCP no config.yaml do Hermes (com backup)."""

from __future__ import annotations

import datetime as dt
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
_LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
CONFIG = Path(os.environ.get("HERMES_CONFIG", str(_LOCAL_APPDATA / "hermes" / "config.yaml")))
PYTHON_BIN = os.environ.get("ULTRON_RE_PYTHON", sys.executable)
KEY = "ultron_reverse_engineering"

STANZA = f"""  {KEY}:
    command: {PYTHON_BIN}
    args:
      - '{REPO / "mcp_server.py"}'
    env:
      PYTHONPATH: '{REPO / "src"}'
      PYTHONIOENCODING: utf-8
    connect_timeout: 60.0
    enabled: true
"""


def main() -> int:
    text = CONFIG.read_text(encoding="utf-8")
    if f"  {KEY}:" in text:
        print("ALREADY_REGISTERED")
        return 0
    # âncora única: o bloco real de servidores MCP, não ocorrências em comentários
    marker = (
        "mcp_servers:\n"
        "  microsoft-learn:\n"
        "    url: https://learn.microsoft.com/api/mcp\n"
        "    enabled: true\n"
    )
    if marker not in text:
        print("MCP_SERVERS_BLOCK_MISSING")
        return 2
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = REPO / "backups" / f"hermes-config.yaml.bak_{stamp}"
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CONFIG, backup)
    updated = text.replace(marker, marker + STANZA, 1)
    try:
        CONFIG.write_text(updated, encoding="utf-8")
    except PermissionError:
        # O gateway pode manter o arquivo aberto por instantes após detectar mudança.
        temp = CONFIG.with_suffix(".yaml.ultronre.tmp")
        temp.write_text(updated, encoding="utf-8")
        shutil.copyfile(temp, CONFIG)
        temp.unlink(missing_ok=True)
    print(f"REGISTERED {KEY} backup={backup}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
