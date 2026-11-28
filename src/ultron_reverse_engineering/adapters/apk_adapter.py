"""Adaptador APKTool: manifest, permissões e estrutura (somente leitura)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ..engines import EngineRegistry, run_command

PERMISSION_RE = re.compile(r'<uses-permission(?:-sdk-\d+)?\s+android:name="([^"]+)"')
ACTIVITY_RE = re.compile(r"<activity\b")
SERVICE_RE = re.compile(r"<service\b")
RECEIVER_RE = re.compile(r"<receiver\b")
PROVIDER_RE = re.compile(r"<provider\b")
MANIFEST_TAG_RE = re.compile(r"<manifest\b[^>]*>")
SDK_RE = re.compile(r'android:(?:minSdkVersion|targetSdkVersion|compileSdkVersion)="([^"]+)"')


def decode(path: Path, work_dir: Path, timeout_ms: int, *, registry: EngineRegistry | None = None) -> dict[str, Any]:
    exe = (registry or EngineRegistry()).get("apktool").exe
    out = work_dir / "apktool"
    result = run_command(
        [exe, "d", "-f", "-o", str(out), str(path)],
        timeout_ms=timeout_ms,
        max_output_chars=20_000,
    )
    if result["timed_out"]:
        raise TimeoutError("APKTOOL_TIMEOUT")
    if result["returncode"] not in (0, None):
        raise RuntimeError(f"APKTOOL_FAILED:{(result['stderr'] or '')[:300]}")
    manifest_path = out / "AndroidManifest.xml"
    manifest = manifest_path.read_text(encoding="utf-8", errors="replace") if manifest_path.is_file() else ""
    tag_match = MANIFEST_TAG_RE.search(manifest)
    package = None
    if tag_match:
        pkg = re.search(r'\bpackage="([^"]+)"', tag_match.group())
        package = pkg.group(1) if pkg else None
    return {
        "engine": "apktool",
        "output_dir": str(out),
        "package": package,
        "permissions": sorted(set(PERMISSION_RE.findall(manifest))),
        "components": {
            "activities": len(ACTIVITY_RE.findall(manifest)),
            "services": len(SERVICE_RE.findall(manifest)),
            "receivers": len(RECEIVER_RE.findall(manifest)),
            "providers": len(PROVIDER_RE.findall(manifest)),
        },
        "sdk_declarations": sorted(set(SDK_RE.findall(manifest))),
        "manifest_bytes": len(manifest.encode("utf-8")),
        "limitations": [
            "Permissões declaradas não provam concessionamento em tempo de execução.",
            "A decodificação é gravada somente em diretório de trabalho isolado, nunca sobre o APK.",
        ],
    }
