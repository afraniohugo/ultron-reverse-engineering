"""Resiliência: circuit breaker, backoff, concorrência e timeout.

Implementação própria, determinística e sem dependências externas.
"""

from __future__ import annotations

import random
import threading
import time
from typing import Any, Callable, TypeVar

T = TypeVar("T")


class CircuitOpen(Exception):
    pass


class CircuitBreaker:
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"

    def __init__(
        self,
        name: str,
        failure_threshold: int = 3,
        recovery_timeout_s: float = 30.0,
        half_open_max_calls: int = 1,
    ) -> None:
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout_s = recovery_timeout_s
        self.half_open_max_calls = half_open_max_calls
        self._state = self.CLOSED
        self._failures = 0
        self._opened_at = 0.0
        self._half_calls = 0
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            self._maybe_half_open()
            return self._state

    def _maybe_half_open(self) -> None:
        if self._state == self.OPEN and time.monotonic() - self._opened_at >= self.recovery_timeout_s:
            self._state = self.HALF_OPEN
            self._half_calls = 0

    def acquire(self) -> None:
        with self._lock:
            self._maybe_half_open()
            if self._state == self.OPEN:
                raise CircuitOpen(f"circuit OPEN for {self.name}")
            if self._state == self.HALF_OPEN:
                if self._half_calls >= self.half_open_max_calls:
                    raise CircuitOpen(f"circuit HALF_OPEN budget exhausted for {self.name}")
                self._half_calls += 1

    def on_success(self) -> None:
        with self._lock:
            self._state = self.CLOSED
            self._failures = 0
            self._half_calls = 0

    def on_failure(self) -> None:
        with self._lock:
            self._failures += 1
            if self._state == self.HALF_OPEN or self._failures >= self.failure_threshold:
                self._state = self.OPEN
                self._opened_at = time.monotonic()
                self._half_calls = 0

    def snapshot(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "state": self.state,
            "failures": self._failures,
            "recovery_timeout_s": self.recovery_timeout_s,
        }


class BreakerRegistry:
    def __init__(self) -> None:
        self._items: dict[str, CircuitBreaker] = {}
        self._lock = threading.Lock()

    def get(self, name: str) -> CircuitBreaker:
        with self._lock:
            if name not in self._items:
                self._items[name] = CircuitBreaker(name)
            return self._items[name]

    def snapshots(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            return {name: cb.snapshot() for name, cb in self._items.items()}


class ConcurrencyLimiter:
    def __init__(self, max_concurrency: int) -> None:
        self._sem = threading.BoundedSemaphore(max(1, max_concurrency))

    def __enter__(self) -> "ConcurrencyLimiter":
        self._sem.acquire()
        return self

    def __exit__(self, *_: Any) -> None:
        self._sem.release()


def retry(
    fn: Callable[[], T],
    *,
    attempts: int = 2,
    base_delay_s: float = 0.25,
    max_delay_s: float = 2.0,
    jitter: float = 0.2,
    retryable: tuple[type[BaseException], ...] = (TimeoutError, OSError),
) -> T:
    """Backoff exponencial com jitter. Não repete erros de política nem circuito."""
    for attempt in range(max(1, attempts)):
        try:
            return fn()
        except retryable:
            if attempt >= attempts - 1:
                raise
            delay = min(max_delay_s, base_delay_s * (2 ** attempt))
            time.sleep(delay * (1 + random.uniform(-jitter, jitter)))
    raise RuntimeError("unreachable")
