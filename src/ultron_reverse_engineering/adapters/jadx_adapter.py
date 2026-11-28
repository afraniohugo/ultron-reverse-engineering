"""Adaptador JADX: descompilação DEX/APK/JAR para código Java."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..engines import EngineRegistry, run_command


def decompile_tree(
    path: Path,
    work_dir: Path,
    timeout_ms: int,
    *,
    registry: EngineRegistry | None = None,
) -> dict[str, Any]:
    exe = (registry or EngineRegistry()).get("jadx").exe
    out = work_dir / "jadx"
    result = run_command(
        [exe, "-d", str(out), "--no-res", "--no-debug-info", str(path)],
        timeout_ms=timeout_ms,
        max_output_chars=20_000,
    )
    if result["timed_out"]:
        raise TimeoutError("JADX_TIMEOUT")
    if result["returncode"] not in (0, None):
        raise RuntimeError(f"JADX_FAILED:{(result['stderr'] or '')[:300]}")
    java_files = sorted(out.rglob("*.java")) if out.is_dir() else []
    return {
        "engine": "jadx",
        "output_dir": str(out),
        "class_count": len(java_files),
        "sample_classes": [str(p.relative_to(out)).replace("\\", "/") for p in java_files[:120]],
        "limitations": ["A descompilação é gravada somente em diretório de trabalho isolado."],
    }


def decompile_class(
    path: Path,
    work_dir: Path,
    class_name: str,
    timeout_ms: int,
    *,
    registry: EngineRegistry | None = None,
) -> dict[str, Any]:
    tree = decompile_tree(path, work_dir, timeout_ms, registry=registry)
    wanted = class_name.strip().replace("\\", "/").replace(".java", "")
    if not wanted:
        raise ValueError("EMPTY_CLASS_NAME")
    out = Path(tree["output_dir"])
    candidates = [
        p
        for p in out.rglob("*.java")
        if p.name == f"{wanted.split('/')[-1]}.java" and str(p.relative_to(out)).replace("\\", "/").endswith(f"{wanted}.java")
    ]
    if not candidates:
        candidates = [p for p in out.rglob("*.java") if p.name == f"{wanted.split('/')[-1]}.java"]
    if not candidates:
        return {
            "engine": "jadx",
            "class": class_name,
            "found": False,
            "sample_classes": tree["sample_classes"],
            "limitations": ["Classe não localizada na árvore descompilada; o nome pode estar ofuscado."],
        }
    source = candidates[0].read_text(encoding="utf-8", errors="replace")
    return {
        "engine": "jadx",
        "class": class_name,
        "found": True,
        "source_path": str(candidates[0].relative_to(out)).replace("\\", "/"),
        "source": source[:100_000],
        "truncated": len(source) > 100_000,
    }
