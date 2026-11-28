"""Testes de homologação das 15 ferramentas e da política de segurança."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("PYTHONPATH", str(ROOT / "src"))

from ultron_reverse_engineering.server import (  # noqa: E402
    mcp,
    reverse_analyze_apk,
    reverse_analyze_dll,
    reverse_analyze_executable,
    reverse_compare_versions,
    reverse_dependency_analysis,
    reverse_detect_binary,
    reverse_decompile_function,
    reverse_extract_strings,
    reverse_generate_report,
    reverse_health,
    reverse_list_exports,
    reverse_list_functions,
    reverse_list_imports,
    reverse_list_permissions,
    reverse_yara_scan,
)
from ultron_reverse_engineering.audit import AuditLog  # noqa: E402
from ultron_reverse_engineering.resilience import CircuitBreaker, CircuitOpen  # noqa: E402

SAMPLES = ROOT / "samples"
EXE = str(SAMPLES / "hello_v1.exe")
EXE2 = str(SAMPLES / "hello_v2.exe")
APK = str(SAMPLES / "FalaZe_Monitor_TAG03_v1.0.apk")


def test_health_exposes_fifteen_tools():
    result = reverse_health()
    assert result["ok"] is True
    assert len(result["data"]["tools"]) == 15
    assert result["data"]["mode"] == "read-only"
    assert any(e["status"] == "INSTALLED" for e in result["data"]["engines"])


def test_detect_pe_and_apk():
    exe = reverse_detect_binary(EXE)
    apk = reverse_detect_binary(APK)
    assert exe["ok"] and exe["data"]["detection"]["format"] == "PE"
    assert apk["ok"] and apk["data"]["detection"]["format"] == "APK"
    assert exe["sha256"] and len(exe["sha256"]) == 64


def test_analyze_executable_and_dll():
    exe = reverse_analyze_executable(EXE)
    dll = reverse_analyze_dll(EXE)
    assert exe["ok"] and "metadata" in exe["data"]
    assert dll["ok"] and "imports" in dll["data"] and "exports" in dll["data"]


def test_strings_imports_exports_functions():
    assert reverse_extract_strings(EXE, limit=20)["data"]["extraction"]["returned"] > 0
    assert reverse_list_imports(EXE)["ok"]
    assert reverse_list_exports(EXE)["ok"]
    functions = reverse_list_functions(EXE, limit=50)
    assert functions["ok"] and functions["data"]["functions"]


def test_decompile_function_fallback():
    result = reverse_decompile_function(EXE, "main", engine="rizin")
    assert result["ok"] and "decompilation" in result["data"]


def test_dependency_and_compare_versions():
    dep = reverse_dependency_analysis(EXE)
    assert dep["ok"] and "imports" in dep["data"]
    cmp_result = reverse_compare_versions(EXE, EXE2)
    assert cmp_result["ok"] and "diff" in cmp_result["data"]


def test_apk_analysis_and_permissions():
    analysis = reverse_analyze_apk(APK)
    permissions = reverse_list_permissions(APK)
    assert analysis["ok"] and analysis["data"]["manifest"]["engine"] == "apktool"
    assert permissions["ok"] and isinstance(permissions["data"]["permissions"]["permissions"], list)


def test_yara_fallback_and_redaction():
    result = reverse_yara_scan(
        EXE,
        rules="rule demo { strings: $a = \"Ultron RE sample\" condition: $a }",
        patterns=[{"name": "sample_marker", "regex": "Ultron RE sample"}],
    )
    assert result["ok"]
    scan = result["data"]["scan"]
    assert scan["engine"] in ("yara-python", "pattern-fallback")
    if scan["engine"] == "pattern-fallback":
        assert "Nenhuma correspondência foi avaliada" in scan["reason"]


def test_report_generation():
    result = reverse_generate_report(EXE)
    assert result["ok"]
    report_path = Path(result["data"]["path"])
    assert report_path.is_file()
    assert "Ultron Reverse Engineering" in report_path.read_text(encoding="utf-8")


def test_deny_outside_allowlist():
    result = reverse_detect_binary(r"C:\Windows\System32\notepad.exe")
    assert result["ok"] is False
    assert result["decision"] == "OUTSIDE_ALLOWED_ROOTS"
    assert result["data"] is None


def test_redaction_of_secret_assignment():
    from ultron_reverse_engineering.policy import SecurityPolicy

    policy = SecurityPolicy()
    masked = policy.redact('api_key = "ABCDEFGH12345678"')
    assert "[REDACTED:" in masked
    assert "ABCDEFGH12345678" not in masked


def test_audit_chain_intact():
    assert AuditLog(ROOT / "audit" / "reverse-audit.jsonl").verify()["chain_intact"] is True


def test_circuit_breaker_opens_and_recovers():
    breaker = CircuitBreaker("test", failure_threshold=2, recovery_timeout_s=0.01)
    breaker.acquire()
    breaker.on_failure()
    breaker.acquire()
    breaker.on_failure()
    with pytest.raises(CircuitOpen):
        breaker.acquire()
    import time

    time.sleep(0.02)
    breaker.acquire()
    breaker.on_success()
    assert breaker.state == "CLOSED"
