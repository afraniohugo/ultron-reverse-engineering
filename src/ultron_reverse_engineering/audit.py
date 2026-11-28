"""Trilha de auditoria JSONL com corrente SHA-256 (tamper-evident).

Múltiplos processos MCP podem existir simultaneamente no host. A corrente é
protegida por lock interprocessos (msvcrt no Windows, fcntl em POSIX) e a
cauda da corrente é relida dentro do lock antes de cada gravação.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator


class AuditLog:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock_path = Path(str(self.path) + ".lock")
        with self.lock_path.open("a+b") as handle:
            handle.write(b"\0")
            handle.flush()
        self._thread_lock = threading.Lock()

    @contextmanager
    def _cross_process_lock(self) -> Iterator[None]:
        with self.lock_path.open("a+b") as handle:
            handle.seek(0)
            locked = False
            deadline = time.monotonic() + 15.0
            while not locked:
                try:
                    self._platform_lock(handle)
                    locked = True
                except OSError:
                    if time.monotonic() >= deadline:
                        raise TimeoutError("AUDIT_LOCK_TIMEOUT")
                    time.sleep(0.01)
            try:
                yield
            finally:
                if locked:
                    try:
                        self._platform_unlock(handle)
                    except OSError:
                        pass

    @staticmethod
    def _platform_lock(handle: Any) -> None:
        try:
            import msvcrt

            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except ImportError:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

    @staticmethod
    def _platform_unlock(handle: Any) -> None:
        try:
            import msvcrt

            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        except ImportError:
            import fcntl

            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _last(self) -> tuple[str, int]:
        prev = "0" * 64
        count = 0
        if self.path.is_file():
            with self.path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if line:
                        try:
                            record = json.loads(line)
                            prev = record.get("hash", prev)
                            count += 1
                        except json.JSONDecodeError:
                            continue
        return prev, count

    def record(
        self,
        *,
        tool: str,
        decision: str,
        target: str | None,
        sha256: str | None,
        engine: str,
        ok: bool,
        duration_ms: int,
        error: str | None = None,
        evidence_digest: str | None = None,
        authorization: str = "own",
    ) -> dict[str, Any]:
        entry: dict[str, Any] = {
            "ts": dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"),
            "tool": tool,
            "decision": decision,
            "target": Path(target).name if target else None,
            "sha256": sha256,
            "engine": engine,
            "ok": bool(ok),
            "duration_ms": int(duration_ms),
            "authorization": authorization,
            "error": (error or "")[:500] or None,
            "evidence_digest": evidence_digest,
        }
        with self._thread_lock, self._cross_process_lock():
            prev, count = self._last()
            entry["seq"] = count + 1
            entry["prev_hash"] = prev
            canonical = json.dumps(entry, sort_keys=True, ensure_ascii=False).encode("utf-8")
            entry["hash"] = hashlib.sha256(canonical).hexdigest()
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
                handle.flush()
        return entry

    def verify(self) -> dict[str, Any]:
        prev = "0" * 64
        count = 0
        broken_at: int | None = None
        with self._cross_process_lock():
            if self.path.is_file():
                with self.path.open("r", encoding="utf-8") as handle:
                    for idx, line in enumerate(handle, 1):
                        if not line.strip():
                            continue
                        record = json.loads(line)
                        stated = record.pop("hash", None)
                        canonical = json.dumps(record, sort_keys=True, ensure_ascii=False).encode("utf-8")
                        expected = hashlib.sha256(canonical).hexdigest()
                        if record.get("prev_hash") != prev or stated != expected:
                            broken_at = idx
                            break
                        prev = stated
                        count += 1
        return {"entries": count, "chain_intact": broken_at is None, "broken_at": broken_at, "head": prev}
