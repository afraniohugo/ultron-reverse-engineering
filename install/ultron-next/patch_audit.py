"""Aplica somente a sonda Ultron RE ao architecture_audit.py da branch alvo."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_DEFAULT_TARGET = os.environ.get("ULTRON_AUDIT_TARGET", "")
if len(sys.argv) > 1:
    TARGET = Path(sys.argv[1])
elif _DEFAULT_TARGET:
    TARGET = Path(_DEFAULT_TARGET)
else:
    TARGET = Path(__file__).resolve().parents[3] / "afrantech-hermes" / "scripts" / "architecture_audit.py"

ANCHOR = "def audit_ultron() -> list[dict]:\n"
COLLECT = "    results += audit_ultron()\n"

FUNCTION = ANCHOR + '''

def audit_ultron_reverse() -> list[dict]:
    """Sonda somente leitura do Ultron RE MCP pelo transporte stdio real."""
    repo = Path(os.environ.get("ULTRON_RE_REPO", str(ROOT / "GitHub" / "ultron-reverse-engineering")))
    smoke = repo / "tests" / "mcp_transport_smoke.py"
    python = pathlib.Path(os.environ.get("ULTRON_RE_PYTHON", sys.executable))
    data = {"script": str(smoke), "available": smoke.is_file() and python.is_file()}
    if not data["available"]:
        return [check("ultron_reverse_health", False, "instalação do Ultron RE não localizada", "warn", data)]
    try:
        proc = subprocess.run(
            [str(python), str(smoke)], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False,
        )
        raw, err = proc.stdout or "", proc.stderr or ""
        payload = None
        for idx in (i for i, ch in enumerate(raw) if ch == "{"):
            try:
                candidate = json.loads(raw[idx:])
                if isinstance(candidate, dict) and "tool_count" in candidate:
                    payload = candidate
                    break
            except json.JSONDecodeError:
                continue
        if payload is None:
            raise ValueError("smoke_sem_json_valido")
        ok = bool(
            payload.get("ok", payload.get("health"))
            and payload.get("tool_count") == 15
            and payload.get("detect") == "PE"
        )
        data.update({
            "tool_count": payload.get("tool_count"),
            "health": payload.get("health"),
            "detect": payload.get("detect"),
            "protocol": payload.get("protocol"),
        })
        return [check(
            "ultron_reverse_health", ok,
            f"MCP stdio {payload.get('protocol')}, ferramentas={payload.get('tool_count')}, detect={payload.get('detect')}",
            "warn", data,
        )]
    except Exception as exc:  # noqa: BLE001 - auditoria nunca quebra por um probe
        data["error"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        if err.strip():
            data["stderr"] = err.strip()[-400:]
        return [check("ultron_reverse_health", False, "sonda indisponível: " + data["error"], "warn", data)]
'''


def main() -> int:
    text = TARGET.read_text(encoding="utf-8")
    if "audit_ultron_reverse" in text:
        print("ALREADY_PATCHED")
        return 0
    if ANCHOR not in text or COLLECT not in text:
        print("ANCHOR_MISSING")
        return 2
    text = text.replace(ANCHOR, FUNCTION, 1)
    text = text.replace(COLLECT, COLLECT + "    results += audit_ultron_reverse()\n", 1)
    TARGET.write_text(text, encoding="utf-8")
    print(f"PATCHED {TARGET}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
