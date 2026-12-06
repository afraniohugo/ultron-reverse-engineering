"""Registro idempotente do servidor MCP no opencode.json, com backup atômico."""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CONFIG = Path(
    os.environ.get(
        "OPENCODE_CONFIG",
        str(Path.home() / ".config" / "opencode" / "opencode.json"),
    )
)
SERVER_KEY = "ultron-reverse-engineering"
PYTHON = Path(sys.executable)


def main() -> int:
    if not CONFIG.is_file():
        print(f"CONFIG_MISSING:{CONFIG}")
        return 2
    raw = CONFIG.read_text(encoding="utf-8")
    data = json.loads(raw)
    servers = data.setdefault("mcp", {}).setdefault("servers", {})
    entry = {
        "type": "local",
        "command": [
            str(PYTHON),
            str(REPO / "mcp_server.py"),
        ],
        "environment": {
            "PYTHONPATH": str(REPO / "src"),
            "PYTHONIOENCODING": "utf-8",
        },
    }
    changed = servers.get(SERVER_KEY) != entry
    if changed:
        backups = REPO / "backups"
        backups.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup = backups / f"opencode.json.bak_{stamp}"
        shutil.copy2(CONFIG, backup)
        servers[SERVER_KEY] = entry
        fd, temp_name = tempfile.mkstemp(prefix="opencode-", suffix=".json", dir=str(CONFIG.parent))
        os.close(fd)
        temp = Path(temp_name)
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(temp, CONFIG)
        print(f"REGISTERED {SERVER_KEY} backup={backup}")
    else:
        print("ALREADY_REGISTERED")
    receipt = {
        "action": "register_mcp",
        "server": SERVER_KEY,
        "config": str(CONFIG),
        "changed": changed,
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "command": entry["command"],
    }
    receipts = REPO / "receipts"
    receipts.mkdir(parents=True, exist_ok=True)
    (receipts / "W04-mcp-registration.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
