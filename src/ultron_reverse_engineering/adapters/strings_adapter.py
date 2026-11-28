"""Extração de strings ASCII/UTF-16LE com limites e redação de segredos."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ASCII_RE = re.compile(rb"[\x20-\x7e]{4,}")
UTF16_RE = re.compile(rb"(?:[\x20-\x7e]\x00){4,}")


def extract(
    path: Path,
    *,
    min_length: int = 5,
    limit: int = 200,
    encoding: str = "both",
    redact: callable | None = None,
) -> dict[str, Any]:
    min_length = max(4, min(300, int(min_length)))
    limit = max(1, min(2000, int(limit)))
    data = path.read_bytes()
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    encodings = ("ascii", "utf-16le") if encoding == "both" else (encoding,)
    for enc in encodings:
        pattern = ASCII_RE if enc == "ascii" else UTF16_RE
        for match in pattern.finditer(data):
            raw = match.group()
            value = raw.decode("ascii") if enc == "ascii" else raw.decode("utf-16le")
            if len(value) < min_length:
                continue
            if redact:
                value = redact(value)
            key = f"{enc}:{value}"
            if key in seen:
                continue
            seen.add(key)
            rows.append({"offset": hex(match.start()), "encoding": enc, "value": value[:500]})
            if len(rows) >= limit:
                break
        if len(rows) >= limit:
            break
    return {
        "engine": "builtin-strings",
        "scanned_bytes": len(data),
        "returned": len(rows),
        "limit": limit,
        "strings": rows,
        "limitations": ["A amostragem é limitada e não prova ausência de outras strings."],
    }
