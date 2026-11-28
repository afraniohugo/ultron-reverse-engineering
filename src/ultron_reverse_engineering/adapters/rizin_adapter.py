"""Adaptador Rizin/rz-bin: metadados, imports, exports, funções e pseudocódigo."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from ..engines import EngineRegistry, run_command
from . import native

RunCommand = Callable[..., dict[str, Any]]


def _json_payload(result: dict[str, Any]) -> Any:
    text = (result.get("stdout") or "").strip()
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _first_list(payload: Any) -> list[Any]:
    if isinstance(payload, dict):
        for value in payload.values():
            if isinstance(value, list):
                return value
        return []
    return payload if isinstance(payload, list) else []


def _checked(result: dict[str, Any], label: str) -> dict[str, Any]:
    if result["timed_out"]:
        raise TimeoutError(f"RIZIN_TIMEOUT:{label}")
    if result["returncode"] not in (0, None):
        raise RuntimeError(f"RIZIN_FAILED:{label}:{(result['stderr'] or '')[:200]}")
    return result


def info(path: Path, timeout_ms: int, *, registry: EngineRegistry | None = None) -> dict[str, Any]:
    try:
        return native.info(path)
    except native.UnsupportedFormat:
        pass
    exe = (registry or EngineRegistry()).get("rz-bin").exe
    result = _checked(
        run_command([exe, "-j", "-I", str(path)], timeout_ms=timeout_ms),
        "info",
    )
    payload = _json_payload(result)
    return {
        "engine": "rz-bin",
        "info": payload.get("info", payload) if isinstance(payload, dict) else payload,
    }


def imports(path: Path, timeout_ms: int, *, registry: EngineRegistry | None = None) -> dict[str, Any]:
    try:
        return native.imports(path)
    except native.UnsupportedFormat:
        pass
    exe = (registry or EngineRegistry()).get("rz-bin").exe
    result = _checked(run_command([exe, "-j", "-i", str(path)], timeout_ms=timeout_ms), "imports")
    rows = _first_list(_json_payload(result))
    return {
        "engine": "rz-bin",
        "count": len(rows),
        "imports": rows[:4000],
        "truncated_count": max(0, len(rows) - 4000),
    }


def exports(path: Path, timeout_ms: int, *, registry: EngineRegistry | None = None) -> dict[str, Any]:
    try:
        return native.exports(path)
    except native.UnsupportedFormat:
        pass
    exe = (registry or EngineRegistry()).get("rz-bin").exe
    result = _checked(run_command([exe, "-j", "-E", str(path)], timeout_ms=timeout_ms), "exports")
    rows = _first_list(_json_payload(result))
    return {
        "engine": "rz-bin",
        "count": len(rows),
        "exports": rows[:4000],
        "truncated_count": max(0, len(rows) - 4000),
    }


def functions(
    path: Path,
    timeout_ms: int,
    *,
    limit: int = 500,
    registry: EngineRegistry | None = None,
) -> dict[str, Any]:
    exe = (registry or EngineRegistry()).get("rizin").exe
    result = _checked(
        run_command([exe, "-q", "-N", "-c", "aaa; afl", str(path)], timeout_ms=timeout_ms),
        "functions",
    )
    rows: list[dict[str, Any]] = []
    for line in (result.get("stdout") or "").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith("0x"):
            rows.append({"address": parts[0], "name": parts[-1], "raw": line[:300]})
    return {
        "engine": "rizin",
        "count": len(rows),
        "functions": rows[: max(1, min(5000, limit))],
        "limitations": [
            "A lista depende da análise automática aaa; funções não detectadas permanecem desconhecidas."
        ],
    }


def pseudocode(
    path: Path,
    function: str,
    timeout_ms: int,
    *,
    registry: EngineRegistry | None = None,
) -> dict[str, Any]:
    exe = (registry or EngineRegistry()).get("rizin").exe
    target = function.strip()
    command = f"aaa; s {target}; pdc"
    result = _checked(
        run_command([exe, "-q", "-N", "-c", command, str(path)], timeout_ms=timeout_ms),
        "pseudocode",
    )
    text = result.get("stdout") or ""
    return {
        "engine": "rizin-pdc",
        "function": target,
        "decompilation": text[:100_000],
        "limitations": [
            "pdc é pseudocódigo heurístico do Rizin, não uma descompilação C completa como Ghidra."
        ],
    }


def linked_libraries(path: Path, timeout_ms: int, *, registry: EngineRegistry | None = None) -> dict[str, Any]:
    try:
        items = imports(path, timeout_ms, registry=registry)["imports"]
        libraries = sorted({str(i.get("library", i)) for i in items if i})
        return {"engine": "builtin-pe", "count": len(libraries), "libraries": libraries}
    except (native.UnsupportedFormat, RuntimeError, TimeoutError):
        pass
    exe = (registry or EngineRegistry()).get("rz-bin").exe
    result = _checked(run_command([exe, "-j", "-l", str(path)], timeout_ms=timeout_ms), "libs")
    rows = _first_list(_json_payload(result))
    return {
        "engine": "rz-bin",
        "count": len(rows),
        "libraries": rows[:2000],
    }
