"""Servidor MCP Ultron Reverse Engineering — 15 ferramentas reverse_*.

Toda chamada passa por validação de allowlist, trilha de auditoria, circuit
breaker, limitador de concorrência e redação de segredos antes de responder.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Callable

from mcp.server.fastmcp import FastMCP

from . import __version__
from .adapters import detect, jadx_adapter, apk_adapter, rea_adapter, rizin_adapter, strings_adapter, yara_adapter
from .audit import AuditLog
from .engines import EngineRegistry
from .policy import Decision, SecurityPolicy
from .resilience import CircuitOpen, ConcurrencyLimiter, BreakerRegistry, retry

mcp = FastMCP("ultron-reverse-engineering")

policy = SecurityPolicy()
audit = AuditLog(policy.config["audit_path"])
registry = EngineRegistry()
breakers = BreakerRegistry()
limiter = ConcurrencyLimiter(int(policy.config["max_concurrency"]))
TOOL_TIMEOUT = int(policy.config["default_timeout_ms"])
INSTANCE_ID = uuid.uuid4().hex[:12]
INSTANCE_STARTED = time.monotonic()
INSTANCE_STARTED_UTC = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _redact(value: Any) -> Any:
    if isinstance(value, str):
        return policy.redact(value)
    if isinstance(value, list):
        return [_redact(i) for i in value]
    if isinstance(value, dict):
        return {k: _redact(v) for k, v in value.items()}
    return value


def _envelope(
    *,
    tool: str,
    ok: bool,
    started: float,
    decision: str = "NO_TARGET",
    engine: str = "none",
    target: Path | None = None,
    sha256: str | None = None,
    data: Any = None,
    error: str | None = None,
    limitations: list[str] | None = None,
    audit_id: str | None = None,
) -> dict[str, Any]:
    return {
        "ok": ok,
        "tool": tool,
        "engine": engine,
        "decision": decision,
        "target": target.name if target else None,
        "sha256": sha256,
        "duration_ms": int((time.monotonic() - started) * 1000),
        "data": _redact(data),
        "error": policy.redact(error) if error else None,
        "limitations": limitations or [],
        "audit_id": audit_id,
    }


def _guarded(
    tool: str,
    target: str,
    authorization: str,
    engine: str,
    work: Callable[[Path], dict[str, Any]],
) -> dict[str, Any]:
    started = time.monotonic()
    decision = policy.validate(target, authorization)
    if not decision.allowed:
        entry = audit.record(
            tool=tool,
            decision=decision.reason,
            target=target,
            sha256=None,
            engine=engine,
            ok=False,
            duration_ms=int((time.monotonic() - started) * 1000),
            error=decision.reason,
            authorization=authorization,
        )
        return _envelope(
            tool=tool,
            ok=False,
            started=started,
            decision=decision.reason,
            engine=engine,
            error=f"ACESSO_NEGADO:{decision.reason}",
            limitations=["Nenhum arquivo foi lido. A política de allowlist é aplicada antes de qualquer análise."],
            audit_id=entry["hash"][:16],
        )
    path = Path(decision.path or target)
    breaker = breakers.get(engine)
    try:
        breaker.acquire()
        with limiter:
            data = retry(
                lambda: work(path),
                attempts=2,
                base_delay_s=0.5,
                max_delay_s=2.0,
            )
        breaker.on_success()
        digest = hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()
        entry = audit.record(
            tool=tool,
            decision="ALLOWED",
            target=str(path),
            sha256=decision.sha256,
            engine=engine,
            ok=True,
            duration_ms=int((time.monotonic() - started) * 1000),
            evidence_digest=digest,
            authorization=authorization,
        )
        data = dict(data)
        data.setdefault("limitations", [])
        return _envelope(
            tool=tool,
            ok=True,
            started=started,
            decision="ALLOWED",
            engine=engine,
            target=path,
            sha256=decision.sha256,
            data=data,
            audit_id=entry["hash"][:16],
        )
    except CircuitOpen as exc:
        entry = audit.record(
            tool=tool,
            decision="CIRCUIT_OPEN",
            target=str(path),
            sha256=decision.sha256,
            engine=engine,
            ok=False,
            duration_ms=int((time.monotonic() - started) * 1000),
            error=str(exc),
            authorization=authorization,
        )
        return _envelope(
            tool=tool,
            ok=False,
            started=started,
            decision="CIRCUIT_OPEN",
            engine=engine,
            target=path,
            sha256=decision.sha256,
            error=str(exc),
            limitations=["Circuit breaker aberto: a falha foi registrada; nova tentativa só após recuperação automática."],
            audit_id=entry["hash"][:16],
        )
    except Exception as exc:  # noqa: BLE001 - erro é tipado na resposta, nunca propagado cru
        breaker.on_failure()
        message = f"{type(exc).__name__}: {str(exc)[:400]}"
        entry = audit.record(
            tool=tool,
            decision="ALLOWED",
            target=str(path),
            sha256=decision.sha256,
            engine=engine,
            ok=False,
            duration_ms=int((time.monotonic() - started) * 1000),
            error=message,
            authorization=authorization,
        )
        return _envelope(
            tool=tool,
            ok=False,
            started=started,
            decision="ALLOWED",
            engine=engine,
            target=path,
            sha256=decision.sha256,
            error=message,
            limitations=["Falha registrada no circuit breaker correspondente; nenhum estado do alvo foi alterado."],
            audit_id=entry["hash"][:16],
        )


@mcp.tool(name="reverse_health", description="Saúde do MCP, dos motores instalados, dos circuit breakers e da trilha de auditoria.")
def reverse_health() -> dict[str, Any]:
    started = time.monotonic()
    engines = registry.probe()
    result = {
        "product": "ultron-reverse-engineering",
        "version": __version__,
        "mode": "read-only",
        "instance_id": INSTANCE_ID,
        "pid": os.getpid(),
        "started_utc": INSTANCE_STARTED_UTC,
        "uptime_s": int(time.monotonic() - INSTANCE_STARTED),
        "utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "policy": {
            "allowed_roots": [str(p) for p in policy.roots],
            "max_file_bytes": policy.config["max_file_bytes"],
            "max_concurrency": policy.config["max_concurrency"],
            "authorization_required": policy.config["authorization_required"],
        },
        "engines": engines,
        "circuit_breakers": breakers.snapshots(),
        "audit": audit.verify(),
        "tools": sorted(t.name for t in mcp._tool_manager.list_tools()) if hasattr(mcp, "_tool_manager") else [],
        "limitations": [
            "INSTALADO não significa homologado para produção; verify é somente leitura.",
            "Nenhum binário desconhecido é executado como processo.",
        ],
    }
    audit.record(
        tool="reverse_health",
        decision="NO_TARGET",
        target=None,
        sha256=None,
        engine="none",
        ok=True,
        duration_ms=int((time.monotonic() - started) * 1000),
        evidence_digest=hashlib.sha256(json.dumps(result, sort_keys=True, default=str).encode("utf-8")).hexdigest(),
    )
    return _envelope(tool="reverse_health", ok=True, started=started, engine="none", data=result)


@mcp.tool(name="reverse_detect_binary", description="Detecta o formato de um arquivo (PE, ELF, APK, DEX, JAR, WASM, Mach-O) sem executá-lo.")
def reverse_detect_binary(path: str, authorization: str = "own") -> dict[str, Any]:
    return _guarded(
        "reverse_detect_binary",
        path,
        authorization,
        "builtin-detect",
        lambda p: {"detection": detect.detect(p)},
    )


@mcp.tool(name="reverse_analyze_executable", description="Análise estática de executável: formato, metadados e, opcionalmente, análise profunda via REA/Ghidra.")
def reverse_analyze_executable(path: str, deep: bool = False, authorization: str = "own") -> dict[str, Any]:
    def work(p: Path) -> dict[str, Any]:
        data: dict[str, Any] = {
            "detection": detect.detect(p),
            "metadata": rizin_adapter.info(p, TOOL_TIMEOUT, registry=registry),
        }
        if deep:
            data["deep"] = rea_adapter.deep_overview(p, max(TOOL_TIMEOUT, 300_000))
            if not data["deep"].get("available"):
                data.setdefault("limitations", []).append(
                    "Análise profunda indisponível; metadados estáticos permanecem válidos."
                )
        return data

    return _guarded("reverse_analyze_executable", path, authorization, "rizin" if not deep else "rea-ghidra", work)


@mcp.tool(name="reverse_analyze_dll", description="Análise estática de biblioteca Windows: metadados, imports e exports.")
def reverse_analyze_dll(path: str, authorization: str = "own") -> dict[str, Any]:
    def work(p: Path) -> dict[str, Any]:
        return {
            "detection": detect.detect(p),
            "metadata": rizin_adapter.info(p, TOOL_TIMEOUT, registry=registry),
            "imports": rizin_adapter.imports(p, TOOL_TIMEOUT, registry=registry),
            "exports": rizin_adapter.exports(p, TOOL_TIMEOUT, registry=registry),
        }

    return _guarded("reverse_analyze_dll", path, authorization, "rz-bin", work)


@mcp.tool(name="reverse_analyze_apk", description="Análise estrutural autorizada de APK: manifest, permissões, componentes e contagem de classes.")
def reverse_analyze_apk(path: str, decompile: bool = False, authorization: str = "own") -> dict[str, Any]:
    def work(p: Path) -> dict[str, Any]:
        workspace = policy.safe_workspace("apkanalysis")
        data: dict[str, Any] = {
            "detection": detect.detect(p),
            "manifest": apk_adapter.decode(p, workspace, TOOL_TIMEOUT, registry=registry),
        }
        if decompile:
            data["decompilation"] = jadx_adapter.decompile_tree(p, workspace, max(TOOL_TIMEOUT, 300_000), registry=registry)
        return data

    return _guarded("reverse_analyze_apk", path, authorization, "apktool", work)


@mcp.tool(name="reverse_extract_strings", description="Extrai strings ASCII/UTF-16LE com limite, deslocamento e redação de segredos.")
def reverse_extract_strings(
    path: str,
    min_length: int = 6,
    limit: int = 200,
    encoding: str = "both",
    authorization: str = "own",
) -> dict[str, Any]:
    return _guarded(
        "reverse_extract_strings",
        path,
        authorization,
        "builtin-strings",
        lambda p: {
            "extraction": strings_adapter.extract(
                p,
                min_length=min_length,
                limit=limit,
                encoding=encoding,
                redact=policy.redact,
            )
        },
    )


@mcp.tool(name="reverse_list_imports", description="Lista funções/DLLs importadas por um executável ou biblioteca.")
def reverse_list_imports(path: str, authorization: str = "own") -> dict[str, Any]:
    return _guarded(
        "reverse_list_imports",
        path,
        authorization,
        "rz-bin",
        lambda p: {"imports": rizin_adapter.imports(p, TOOL_TIMEOUT, registry=registry)},
    )


@mcp.tool(name="reverse_list_exports", description="Lista símbolos exportados por um executável ou biblioteca.")
def reverse_list_exports(path: str, authorization: str = "own") -> dict[str, Any]:
    return _guarded(
        "reverse_list_exports",
        path,
        authorization,
        "rz-bin",
        lambda p: {"exports": rizin_adapter.exports(p, TOOL_TIMEOUT, registry=registry)},
    )


@mcp.tool(name="reverse_list_permissions", description="Lista permissões declaradas no manifest de um APK autorizado.")
def reverse_list_permissions(path: str, authorization: str = "own") -> dict[str, Any]:
    return _guarded(
        "reverse_list_permissions",
        path,
        authorization,
        "apktool",
        lambda p: {
            "permissions": apk_adapter.decode(p, policy.safe_workspace("apkperms"), TOOL_TIMEOUT, registry=registry)
        },
    )


@mcp.tool(name="reverse_list_functions", description="Lista funções detectadas em um binário nativo.")
def reverse_list_functions(path: str, limit: int = 300, authorization: str = "own") -> dict[str, Any]:
    return _guarded(
        "reverse_list_functions",
        path,
        authorization,
        "rizin",
        lambda p: {"functions": rizin_adapter.functions(p, max(TOOL_TIMEOUT, 240_000), limit=limit, registry=registry)},
    )


@mcp.tool(name="reverse_decompile_function", description="Descompila uma função nativa (Rizin pdc/REA Ghidra) ou classe Java (JADX).")
def reverse_decompile_function(
    path: str,
    function: str,
    engine: str = "auto",
    authorization: str = "own",
) -> dict[str, Any]:
    def work(p: Path) -> dict[str, Any]:
        detection = detect.detect(p)
        fmt = detection["format"]
        if fmt in ("APK", "DEX", "JAR", "JAVA_CLASS_OR_FAT_JAR"):
            data = jadx_adapter.decompile_class(
                p, policy.safe_workspace("decompile"), function, max(TOOL_TIMEOUT, 300_000), registry=registry
            )
            data.setdefault("limitations", []).append("Motor JADX selecionado automaticamente para artefato Java/Android.")
            return {"decompilation": data}
        if engine == "ghidra":
            deep = rea_adapter.decompile(p, function, max(TOOL_TIMEOUT, 600_000))
            data: dict[str, Any] = {"rea": deep}
            if not deep.get("available"):
                data["fallback"] = rizin_adapter.pseudocode(p, function, TOOL_TIMEOUT, registry=registry)
                data.setdefault("limitations", []).append(
                    "Ghidra/REA indisponível nesta chamada; pseudocódigo Rizin usado como fallback declarado."
                )
            return {"decompilation": data}
        return {"decompilation": rizin_adapter.pseudocode(p, function, max(TOOL_TIMEOUT, 240_000), registry=registry)}

    chosen = "jadx" if engine == "auto" else engine
    return _guarded("reverse_decompile_function", path, authorization, chosen, work)


@mcp.tool(name="reverse_dependency_analysis", description="Mapeia dependências estáticas: bibliotecas vinculadas, imports e metadados de formato.")
def reverse_dependency_analysis(path: str, authorization: str = "own") -> dict[str, Any]:
    def work(p: Path) -> dict[str, Any]:
        return {
            "detection": detect.detect(p),
            "metadata": rizin_adapter.info(p, TOOL_TIMEOUT, registry=registry),
            "libraries": rizin_adapter.linked_libraries(p, TOOL_TIMEOUT, registry=registry),
            "imports": rizin_adapter.imports(p, TOOL_TIMEOUT, registry=registry),
        }

    return _guarded("reverse_dependency_analysis", path, authorization, "rz-bin", work)


@mcp.tool(name="reverse_compare_versions", description="Compara duas versões de um artefato próprio: formato, imports, exports e funções.")
def reverse_compare_versions(path_a: str, path_b: str, authorization: str = "own") -> dict[str, Any]:
    started = time.monotonic()

    def summarize(p: Path) -> dict[str, Any]:
        imports = rizin_adapter.imports(p, TOOL_TIMEOUT, registry=registry)
        exports = rizin_adapter.exports(p, TOOL_TIMEOUT, registry=registry)
        functions = rizin_adapter.functions(p, max(TOOL_TIMEOUT, 240_000), limit=1000, registry=registry)
        return {
            "sha256": policy.sha256_file(p),
            "detection": detect.detect(p),
            "info": rizin_adapter.info(p, TOOL_TIMEOUT, registry=registry),
            "import_count": imports["count"],
            "export_count": exports["count"],
            "function_count": functions["count"],
            "import_names": sorted({str(i.get("name", i)) for i in imports["imports"]})[:2000],
            "export_names": sorted({str(i.get("name", i)) for i in exports["exports"]})[:2000],
        }

    decision_a = policy.validate(path_a, authorization)
    decision_b = policy.validate(path_b, authorization)
    if not (decision_a.allowed and decision_b.allowed):
        reason = decision_a.reason if not decision_a.allowed else decision_b.reason
        entry = audit.record(
            tool="reverse_compare_versions",
            decision=reason,
            target=path_a,
            sha256=None,
            engine="rz-bin",
            ok=False,
            duration_ms=int((time.monotonic() - started) * 1000),
            error=reason,
            authorization=authorization,
        )
        return _envelope(
            tool="reverse_compare_versions",
            ok=False,
            started=started,
            decision=reason,
            engine="rz-bin",
            error=f"ACESSO_NEGADO:{reason}",
            audit_id=entry["hash"][:16],
        )
    breaker = breakers.get("rz-bin")
    try:
        breaker.acquire()
        with limiter:
            left = summarize(Path(decision_a.path or path_a))
            right = summarize(Path(decision_b.path or path_b))
        breaker.on_success()
        data = {
            "a": left,
            "b": right,
            "diff": {
                "added_imports": sorted(set(left["import_names"]) - set(right["import_names"]))[:2000],
                "removed_imports": sorted(set(right["import_names"]) - set(left["import_names"]))[:2000],
                "added_exports": sorted(set(left["export_names"]) - set(right["export_names"]))[:2000],
                "removed_exports": sorted(set(right["export_names"]) - set(left["export_names"]))[:2000],
                "function_count_delta": left["function_count"] - right["function_count"],
            },
            "limitations": [
                " Comparação é estrutural; não prova equivalência funcional ou ausência de mudanças de comportamento."
            ],
        }
        digest = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()
        entry = audit.record(
            tool="reverse_compare_versions",
            decision="ALLOWED",
            target=path_a,
            sha256=decision_a.sha256,
            engine="rz-bin",
            ok=True,
            duration_ms=int((time.monotonic() - started) * 1000),
            evidence_digest=digest,
            authorization=authorization,
        )
        return _envelope(
            tool="reverse_compare_versions",
            ok=True,
            started=started,
            decision="ALLOWED",
            engine="rz-bin",
            target=Path(path_a),
            sha256=decision_a.sha256,
            data=data,
            audit_id=entry["hash"][:16],
        )
    except Exception as exc:  # noqa: BLE001
        breaker.on_failure()
        message = f"{type(exc).__name__}: {str(exc)[:400]}"
        entry = audit.record(
            tool="reverse_compare_versions",
            decision="ALLOWED",
            target=path_a,
            sha256=decision_a.sha256,
            engine="rz-bin",
            ok=False,
            duration_ms=int((time.monotonic() - started) * 1000),
            error=message,
            authorization=authorization,
        )
        return _envelope(
            tool="reverse_compare_versions",
            ok=False,
            started=started,
            decision="ALLOWED",
            engine="rz-bin",
            error=message,
            audit_id=entry["hash"][:16],
        )


@mcp.tool(name="reverse_yara_scan", description="Varre um arquivo com regras YARA nativas (se disponíveis) ou padrões regex declarados.")
def reverse_yara_scan(
    path: str,
    rules: str | None = None,
    patterns: list[dict[str, str]] | None = None,
    authorization: str = "own",
) -> dict[str, Any]:
    return _guarded(
        "reverse_yara_scan",
        path,
        authorization,
        "yara",
        lambda p: {
            "scan": yara_adapter.scan(
                p,
                rules=rules,
                patterns=patterns,
                redact=policy.redact,
            ),
            "engine_status": yara_adapter.engine_status(),
        },
    )


@mcp.tool(name="reverse_generate_report", description="Gera relatório técnico redigido em Markdown ou JSON, gravado somente no diretório de relatórios do MCP.")
def reverse_generate_report(path: str, format: str = "md", authorization: str = "own") -> dict[str, Any]:
    def work(p: Path) -> dict[str, Any]:
        detection = detect.detect(p)
        info = rizin_adapter.info(p, TOOL_TIMEOUT, registry=registry)
        imports = rizin_adapter.imports(p, TOOL_TIMEOUT, registry=registry)
        exports = rizin_adapter.exports(p, TOOL_TIMEOUT, registry=registry)
        strings = strings_adapter.extract(p, min_length=8, limit=60, redact=policy.redact)
        findings = {
            "tool": "reverse_generate_report",
            "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "target": p.name,
            "sha256": policy.sha256_file(p),
            "size_bytes": p.stat().st_size,
            "format": detection["format"],
            "detection": detection,
            "metadata": info,
            "import_count": imports["count"],
            "export_count": exports["count"],
            "string_sample": strings["strings"][:40],
            "limitations": [
                "Relatório estático: nenhuma execução do alvo foi observada.",
                "Valores sensíveis são substituídos por marcadores [REDACTED:*].",
            ],
        }
        fmt = "json" if format.lower() == "json" else "md"
        out_dir = Path(policy.config["reports_dir"]).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        safe_name = hashlib.sha256(str(p).encode("utf-8")).hexdigest()[:16]
        out = out_dir / f"reverse-report-{safe_name}.{fmt}"
        if fmt == "json":
            text = json.dumps(findings, ensure_ascii=False, indent=2, default=str)
        else:
            lines = [
                "# Relatório Ultron Reverse Engineering",
                "",
                f"- Alvo: `{findings['target']}`",
                f"- SHA-256: `{findings['sha256']}`",
                f"- Formato: {findings['format']}",
                f"- Gerado em: {findings['generated_utc']}",
                f"- Imports: {findings['import_count']} | Exports: {findings['export_count']}",
                "",
                "## Detecção",
                "",
                "```json",
                json.dumps(detection, ensure_ascii=False, indent=2),
                "```",
                "",
                "## Limitações",
                "",
            ]
            lines.extend(f"- {item}" for item in findings["limitations"])
            text = "\n".join(lines)
        text = policy.redact(text)
        out.write_text(text, encoding="utf-8")
        return {
            "report": findings,
            "path": str(out),
            "bytes": len(text.encode("utf-8")),
            "limitations": findings["limitations"],
        }

    return _guarded("reverse_generate_report", path, authorization, "mixed", work)
