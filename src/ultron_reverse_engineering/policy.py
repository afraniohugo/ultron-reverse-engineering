"""Política de segurança: allowlist, somente leitura, autorização e redação.

Nenhuma função deste módulo modifica o arquivo analisado. Caminhos são
normalizados com resolve(strict=True) para impedir escape por junction/symlink.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parents[2]


def _default_allowed_roots() -> list[str]:
    roots = [
        str(REPO_ROOT / "samples"),
        str(REPO_ROOT / "work"),
    ]
    for env_name, fallback in (
        ("ULTRON_RE_LAB_ROOT", "E:/IA LOCAL/lab"),
        ("ULTRON_RE_TOOLS_ROOT", "E:/IA LOCAL/tools"),
        ("ULTRON_RE_EXT_TOOLS_ROOT", "D:/IA_Local/ReverseEngineering/Tools"),
    ):
        val = os.environ.get(env_name, fallback).strip()
        if val:
            roots.append(str(Path(val)))
    extra = os.environ.get("ULTRON_RE_ALLOWED_ROOTS", "")
    for item in extra.split(os.pathsep):
        if item.strip():
            roots.append(str(Path(item.strip())))
    return roots


DEFAULT_CONFIG: dict = {
    "allowed_roots": _default_allowed_roots(),
    "max_file_bytes": 268_435_456,
    "max_output_chars": 400_000,
    "default_timeout_ms": 120_000,
    "max_concurrency": 2,
    "audit_path": str(REPO_ROOT / "audit" / "reverse-audit-v2.jsonl"),
    "reports_dir": str(REPO_ROOT / "reports"),
    "work_dir": str(REPO_ROOT / "work"),
    "authorization_required": False,
}

SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?i)(api[_-]?key|apikey|secret|password|passwd|pwd|token|bearer)\s*[=:]\s*['\"]?[A-Za-z0-9_\-./+=]{6,}"), "credential_assignment"),
    (re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"), "openai_key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"), "github_token"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b"), "google_key"),
    (re.compile(r"(?i)authorization\s*:\s*bearer\s+[A-Za-z0-9._\-]+"), "bearer_header"),
    (re.compile(r"(?i)(mongodb(?:\+srv)?|postgres(?:ql)?|mysql|redis)://[^\s'\"@]+:[^\s'\"@]+@"), "db_connection_string"),
)

AUTH_PATTERN = re.compile(r"^authorized_by:[A-Za-z0-9_.\-@]{1,96}$")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    path: str | None = None
    sha256: str | None = None
    size: int | None = None


class SecurityPolicy:
    """Carrega configuração e valida cada alvo antes de qualquer análise."""

    def __init__(self, config_path: str | Path | None = None) -> None:
        cfg = dict(DEFAULT_CONFIG)
        if config_path:
            p = Path(config_path)
            if p.is_file():
                cfg.update(json.loads(p.read_text(encoding="utf-8")))
        else:
            default_file = REPO_ROOT / "policy.json"
            if default_file.is_file():
                cfg.update(json.loads(default_file.read_text(encoding="utf-8")))
        self.config = cfg
        self.roots: tuple[Path, ...] = tuple(
            Path(r).resolve() for r in cfg["allowed_roots"] if Path(r).is_dir()
        )
        for key in ("reports_dir", "work_dir"):
            Path(cfg[key]).mkdir(parents=True, exist_ok=True)
        Path(cfg["audit_path"]).parent.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def sha256_file(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def validate(self, target: str, authorization: str = "own") -> Decision:
        """Valida um alvo. Nunca abre o arquivo para escrita."""
        if not isinstance(target, str) or not target.strip():
            return Decision(False, "EMPTY_PATH")
        candidate = Path(target)
        if not candidate.is_absolute():
            return Decision(False, "PATH_MUST_BE_ABSOLUTE")
        if self.config["authorization_required"] and authorization not in ("own",):
            if not AUTH_PATTERN.match(authorization):
                return Decision(False, "INVALID_AUTHORIZATION_FORMAT")
        try:
            resolved = candidate.resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            return Decision(False, f"PATH_UNRESOLVABLE:{type(exc).__name__}")
        if not resolved.is_file():
            return Decision(False, "NOT_A_REGULAR_FILE")
        if not any(_is_within(resolved, root) for root in self.roots):
            return Decision(False, "OUTSIDE_ALLOWED_ROOTS")
        size = resolved.stat().st_size
        if size == 0:
            return Decision(False, "EMPTY_FILE")
        if size > int(self.config["max_file_bytes"]):
            return Decision(False, "FILE_TOO_LARGE")
        return Decision(True, "ALLOWED", str(resolved), self.sha256_file(resolved), size)

    def redact(self, text: str) -> str:
        """Remove segredos conhecidos de qualquer texto antes de relatórios."""
        if not text:
            return text
        out = text
        for pattern, label in SECRET_PATTERNS:
            out = pattern.sub(f"[REDACTED:{label}]", out)
        return out[: int(self.config["max_output_chars"])]

    def safe_workspace(self, prefix: str) -> Path:
        """Diretório temporário de saída, nunca dentro do diretório do alvo."""
        import tempfile

        base = Path(self.config["work_dir"]).resolve()
        base.mkdir(parents=True, exist_ok=True)
        path = Path(tempfile.mkdtemp(prefix=f"{prefix}-", dir=str(base)))
        return path.resolve()


def _is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def summarize_paths(paths: Iterable[str]) -> list[str]:
    return [str(Path(p).name) for p in paths]
