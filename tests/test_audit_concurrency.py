"""Prova de integridade da auditoria sob escrita concorrente de múltiplos processos."""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

WRITER = r"""
import sys
sys.path.insert(0, r'{src}')
from ultron_reverse_engineering.audit import AuditLog
log = AuditLog(r'{path}')
for i in range(12):
    log.record(tool='concurrent_probe', decision='ALLOWED', target='sample.exe',
               sha256='0'*64, engine='test', ok=True, duration_ms=i)
"""


def test_multiprocess_audit_chain_remains_intact() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "audit.jsonl"
        script = WRITER.format(src=str(ROOT / "src"), path=str(path))
        procs = [
            subprocess.Popen(
                [sys.executable, "-c", script],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            for _ in range(4)
        ]
        for proc in procs:
            assert proc.wait(timeout=60) == 0, proc.stderr.read().decode("utf-8", "replace")
        from ultron_reverse_engineering.audit import AuditLog

        status = AuditLog(path).verify()
        assert status["chain_intact"] is True, status
        assert status["entries"] == 48, status
