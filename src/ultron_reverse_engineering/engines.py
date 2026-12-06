"""Registro de motores instalados, sonda de saúde e execução controlada.

Nenhum alvo de análise é executado como processo. Apenas binários de motores
conhecidos são invocados, sempre com o alvo como argumento de dados.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CREATE_NO_WINDOW = 0x08000000

# Sondas de versão são caras sob contenção de RAM. O cached TTL evita que cada
# chamada de reverse_health lance novamente todos os motores.
_VERSION_CACHE: dict[str, tuple[float, str | None]] = {}
_VERSION_TTL_S = 3600.0


def _candidates(
    env_var: str,
    which_names: tuple[str, ...],
    *defaults: str,
    dir_env: tuple[str, str] | None = None,
) -> list[str]:
    """Build deduplicated candidate executable paths from env, PATH, and defaults."""
    out: list[str] = []
    direct = os.environ.get(env_var, "").strip()
    if direct:
        out.append(direct)
    if dir_env:
        base_var, rel = dir_env
        base = os.environ.get(base_var, "").strip()
        if base:
            out.append(str(Path(base) / rel))
    for name in which_names:
        found = shutil.which(name)
        if found:
            out.append(found)
    out.extend(defaults)
    return list(dict.fromkeys(out))


ENGINE_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "ghidra",
        "name": "Ghidra",
        "license": "Apache-2.0",
        "role": "descompilação nativa / headless",
        "candidates": _candidates(
            "ULTRON_RE_GHIDRA_BIN",
            ("analyzeHeadless.bat", "analyzeHeadless"),
            r"E:\IA LOCAL\tools\ghidra\support\analyzeHeadless.bat",
            r"D:\IA_Local\ReverseEngineering\Tools\Ghidra\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat",
            dir_env=("GHIDRA_INSTALL_DIR", "support/analyzeHeadless.bat"),
        ),
        "version_args": ["-version"],
        "optionally_version_exit_zero": False,
    },
    {
        "id": "rizin",
        "name": "Rizin",
        "license": "LGPL-3.0",
        "role": "análise estática rápida / funções / imports / exports",
        "candidates": _candidates(
            "ULTRON_RE_RIZIN_BIN",
            ("rizin",),
            r"D:\IA_Local\ReverseEngineering\Tools\rizin\bin\rizin.exe",
        ),
        "version_args": ["-v"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "rz-bin",
        "name": "rz-bin",
        "license": "LGPL-3.0",
        "role": "metadados de binário em JSON",
        "candidates": _candidates(
            "ULTRON_RE_RZ_BIN",
            ("rz-bin",),
            r"D:\IA_Local\ReverseEngineering\Tools\rizin\bin\rz-bin.exe",
        ),
        "version_args": ["-v"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "jadx",
        "name": "JADX",
        "license": "Apache-2.0",
        "role": "descompilação Android DEX → Java",
        "candidates": _candidates(
            "ULTRON_RE_JADX_BIN",
            ("jadx", "jadx.bat"),
            r"D:\IA_Local\ReverseEngineering\Tools\Android\jadx\bin\jadx.bat",
        ),
        "version_args": ["--version"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "apktool",
        "name": "APKTool",
        "license": "Apache-2.0",
        "role": "decodificação estrutural de APK / manifest / permissões",
        "candidates": _candidates(
            "ULTRON_RE_APKTOOL_BIN",
            ("apktool", "apktool.bat"),
            r"E:\IA LOCAL\tools\apktool\apktool.bat",
        ),
        "version_args": ["-version"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "java",
        "name": "JDK 21",
        "license": "GPL-2.0-with-classpath-exception",
        "role": "runtime para JADX/APKTool/Ghidra",
        "candidates": _candidates(
            "ULTRON_RE_JAVA_BIN",
            ("java",),
            r"E:\IA LOCAL\tools\jdk21\bin\java.exe",
            dir_env=("JAVA_HOME", "bin/java.exe"),
        ),
        "version_args": ["-version"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "wabt",
        "name": "WABT",
        "license": "Apache-2.0",
        "role": "inspeção de WebAssembly",
        "candidates": _candidates(
            "ULTRON_RE_WABT_BIN",
            ("wasm-objdump",),
            r"D:\IA_Local\ReverseEngineering\Tools\wabt\bin\wasm-objdump.exe",
        ),
        "version_args": ["--version"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "tshark",
        "name": "Wireshark tshark",
        "license": "GPL-2.0+",
        "role": "capturas de rede registradas",
        "candidates": _candidates(
            "ULTRON_RE_TSHARK_BIN",
            ("tshark",),
            r"D:\IA_Local\ReverseEngineering\Tools\wireshark\tshark.exe",
        ),
        "version_args": ["-v"],
        "optionally_version_exit_zero": True,
    },
    {
        "id": "mingw-gcc",
        "name": "MinGW gcc",
        "license": "GPL-3.0",
        "role": "compilação de artefatos de teste próprios",
        "candidates": _candidates(
            "ULTRON_RE_GCC_BIN",
            ("gcc",),
            r"D:\IA_Local\ReverseEngineering\Tools\mingw\bin\gcc.exe",
        ),
        "version_args": ["--version"],
        "optionally_version_exit_zero": True,
    },
)


@dataclass(frozen=True)
class Engine:
    id: str
    name: str
    license: str
    role: str
    exe: str
    version_args: tuple[str, ...]
    available: bool


class EngineRegistry:
    """Descobre motores instalados sem modificar nada."""

    def __init__(self) -> None:
        self.engines: dict[str, Engine] = {}
        for spec in ENGINE_SPECS:
            exe = next((c for c in spec["candidates"] if Path(c).is_file()), None)
            self.engines[spec["id"]] = Engine(
                id=spec["id"],
                name=spec["name"],
                license=spec["license"],
                role=spec["role"],
                exe=exe or spec["candidates"][0],
                version_args=tuple(spec["version_args"]),
                available=exe is not None,
            )

    def get(self, engine_id: str) -> Engine:
        if engine_id not in self.engines:
            raise KeyError(f"UNKNOWN_ENGINE:{engine_id}")
        engine = self.engines[engine_id]
        if not engine.available:
            raise RuntimeError(f"ENGINE_UNAVAILABLE:{engine_id}")
        return engine

    def probe(self, timeout_ms: int = 20_000, force: bool = False) -> list[dict[str, Any]]:
        now = time.monotonic()
        rows: list[dict[str, Any]] = []
        for engine in self.engines.values():
            row: dict[str, Any] = {
                "id": engine.id,
                "name": engine.name,
                "license": engine.license,
                "role": engine.role,
                "available": engine.available,
                "path": engine.exe if engine.available else None,
                "version": None,
                "status": "INSTALLED" if engine.available else "UNAVAILABLE",
                "cached": False,
            }
            if not engine.available:
                rows.append(row)
                continue
            cached = _VERSION_CACHE.get(engine.id)
            if cached and not force and now - cached[0] < _VERSION_TTL_S:
                row.update({"version": cached[1], "status": "CACHED", "cached": True})
                rows.append(row)
                continue
            result = run_command(
                [engine.exe, *engine.version_args],
                timeout_ms=timeout_ms,
                max_output_chars=4_000,
            )
            if result["timed_out"]:
                if cached:
                    row.update(
                        {
                            "version": cached[1],
                            "status": "CACHED_TIMEOUT_FALLBACK",
                            "cached": True,
                            "note": "Sonda atual expirou; último valor verificado reaproveitado (TTL expirado).",
                        }
                    )
                else:
                    row["status"] = "VERSION_TIMEOUT"
            else:
                text = (result["stdout"] or result["stderr"] or "").strip()
                version = text.splitlines()[0][:240] if text else None
                _VERSION_CACHE[engine.id] = (now, version)
                row.update(
                    {
                        "version": version,
                        "status": "INSTALLED" if version else "PROBE_EMPTY",
                    }
                )
            rows.append(row)
        return rows


def run_command(
    argv: list[str],
    *,
    timeout_ms: int,
    max_output_chars: int = 400_000,
    cwd: str | None = None,
    env: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Executa um motor conhecido com timeout e console oculto."""
    safe_argv = [str(a) for a in argv]
    started = __import__("time").monotonic()
    try:
        proc = subprocess.run(
            safe_argv,
            # O stdin do servidor MCP é um pipe JSON-RPC que permanece aberto.
            # Sem DEVNULL, motores que consultam stdin herdariam o pipe e bloqueariam.
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=max(1, timeout_ms) / 1000.0,
            creationflags=CREATE_NO_WINDOW,
            cwd=cwd,
            env=env,
            check=False,
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        return {
            "argv0": Path(safe_argv[0]).name,
            "returncode": proc.returncode,
            "stdout": stdout[:max_output_chars],
            "stderr": stderr[:max_output_chars],
            "truncated": len(stdout) > max_output_chars or len(stderr) > max_output_chars,
            "timed_out": False,
            "duration_ms": int((__import__("time").monotonic() - started) * 1000),
        }
    except subprocess.TimeoutExpired:
        return {
            "argv0": Path(safe_argv[0]).name,
            "returncode": None,
            "stdout": "",
            "stderr": f"TIMEOUT after {timeout_ms} ms",
            "truncated": False,
            "timed_out": True,
            "duration_ms": int((__import__("time").monotonic() - started) * 1000),
        }
