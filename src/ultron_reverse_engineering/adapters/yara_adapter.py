"""YARA opcional com fallback de padrões regex (sem falsar resultado)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def engine_status() -> dict[str, Any]:
    try:
        import yara  # type: ignore

        return {"available": True, "engine": "yara-python", "version": getattr(yara, "__version__", None)}
    except ImportError:
        return {
            "available": False,
            "engine": "pattern-fallback",
            "reason": "YARA_NATIVE_UNAVAILABLE",
        }


def scan(
    path: Path,
    *,
    rules: str | None = None,
    patterns: list[dict[str, str]] | None = None,
    redact: callable | None = None,
) -> dict[str, Any]:
    status = engine_status()
    data = path.read_bytes()
    if status["available"] and rules:
        import yara  # type: ignore

        compiled = yara.compile(source=rules)
        matches = compiled.match(data=str(path))
        rows = [
            {
                "rule": m.rule,
                "tags": list(m.tags),
                "strings": [
                    {
                        "offset": hex(s[0]),
                        "identifier": s[1],
                        "matched": (redact(s[2].decode("latin-1")) if redact else s[2].decode("latin-1"))[:300],
                    }
                    for s in m.strings[:40]
                ],
            }
            for m in matches
        ]
        return {
            "engine": "yara-python",
            "matched": rows,
            "matched_count": len(rows),
            "scanned_bytes": len(data),
        }

    if rules and not status["available"]:
        return {
            "engine": "pattern-fallback",
            "matched": [],
            "matched_count": 0,
            "scanned_bytes": len(data),
            "status": "UNAVAILABLE",
            "reason": "Regras YARA fornecidas, mas yara-python não está instalado. Nenhuma correspondência foi avaliada.",
            "limitations": ["Instalar yara-python para avaliar regras YARA nativas; fallback não interpreta sintaxe YARA."],
        }

    rows: list[dict[str, Any]] = []
    text = data.decode("latin-1", "replace")
    for item in patterns or []:
        name = str(item.get("name", "unnamed"))[:120]
        expression = str(item.get("regex", ""))[:2000]
        if not expression:
            continue
        try:
            found = list(re.finditer(expression, text, re.IGNORECASE))[:200]
        except re.error as exc:
            rows.append({"pattern": name, "error": f"INVALID_REGEX:{exc}"})
            continue
        hits = []
        for match in found:
            value = match.group(0)[:300]
            hits.append(
                {
                    "offset": hex(match.start()),
                    "value": redact(value) if redact else value,
                }
            )
        rows.append({"pattern": name, "count": len(found), "hits": hits})
    return {
        "engine": "pattern-fallback",
        "scanned_bytes": len(data),
        "patterns": rows,
        "matched_count": sum(1 for r in rows if r.get("count")),
        "limitations": [
            "Fallback regex não é YARA; não avalia condições, metadados ou módulos YARA."
        ],
    }
