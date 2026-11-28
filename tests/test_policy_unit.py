"""Testes portáteis de política, resiliência e detecção (sem motores locais)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ultron_reverse_engineering.adapters import detect  # noqa: E402
from ultron_reverse_engineering.policy import SecurityPolicy  # noqa: E402
from ultron_reverse_engineering.resilience import CircuitBreaker, CircuitOpen, retry  # noqa: E402


def test_redact_secret_assignment() -> None:
    policy = SecurityPolicy()
    text = 'password = "SuperSecret123456" e api_key: "ABCDEFGH12345678"'
    out = policy.redact(text)
    assert "SuperSecret123456" not in out
    assert "ABCDEFGH12345678" not in out
    assert "[REDACTED:" in out


def test_circuit_breaker_transitions() -> None:
    cb = CircuitBreaker("unit", failure_threshold=2, recovery_timeout_s=0.01)
    cb.acquire()
    cb.on_failure()
    cb.acquire()
    cb.on_failure()
    with pytest.raises(CircuitOpen):
        cb.acquire()
    time.sleep(0.02)
    cb.acquire()
    cb.on_success()
    assert cb.state == "CLOSED"


def test_retry_backoff_calls_twice() -> None:
    calls = {"n": 0}

    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            raise TimeoutError("transient")
        return "ok"

    assert retry(flaky, attempts=2, base_delay_s=0.01, max_delay_s=0.02) == "ok"
    assert calls["n"] == 2


def test_detect_pe_elf_apk_from_magic(tmp_path: Path) -> None:
    pe = tmp_path / "sample.exe"
    pe.write_bytes(b"MZ" + b"\x00" * 0x3A + bytes([0x40, 0, 0, 0]) + b"PE\0\0" + b"\x00" * 64)
    assert detect.detect(pe)["format"] == "PE"
    elf = tmp_path / "sample.elf"
    elf.write_bytes(b"\x7fELF\x02\x01\x01" + b"\x00" * 40)
    assert detect.detect(elf)["format"] == "ELF"
