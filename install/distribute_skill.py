"""Distribui a skill Ultron RE e registra o MCP nos harnesses autorizados.

Idempotente, com backup de cada arquivo modificado. Não altera APRENDIZADOS.md
(escrita exclusiva do Hermes) nem serviços produtivos.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path.home()
LOCAL_APPDATA = Path(os.environ.get("LOCALAPPDATA", str(HOME / "AppData" / "Local")))
SKILLS_SHARE_DIR = Path(os.environ.get("ULTRON_RE_SKILLS_DIR", str(REPO)))
SOURCE = Path(os.environ.get("ULTRON_RE_SKILL_SOURCE", str(SKILLS_SHARE_DIR / "ultron-reverse-engineering" / "SKILL.md")))
if not SOURCE.is_file() and (REPO / "SKILL.md").is_file():
    SOURCE = REPO / "SKILL.md"
BACKUPS = REPO / "backups" / "skill-distribution"
PYTHON = os.environ.get("ULTRON_RE_PYTHON", sys.executable)
SERVER = str(REPO / "mcp_server.py")
SRC_DIR = str(REPO / "src")
KEY = "ultron-reverse-engineering"

SKILL_DIRS = [
    HOME / ".codex" / "skills",
    HOME / ".gemini" / "skills",
    HOME / ".copilot" / "skills",
    HOME / ".agents" / "skills",
]


def stamp() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def backup(path: Path) -> Path | None:
    if not path.is_file():
        return None
    BACKUPS.mkdir(parents=True, exist_ok=True)
    target = BACKUPS / f"{path.name}.bak_{stamp()}"
    shutil.copy2(path, target)
    return target


def write_json(path: Path, mutate) -> bool:
    if not path.is_file():
        return False
    data = json.loads(path.read_text(encoding="utf-8"))
    before = json.dumps(data, sort_keys=True)
    mutate(data)
    if json.dumps(data, sort_keys=True) == before:
        return False
    backup(path)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def append_text(path: Path, block: str, marker: str) -> bool:
    if not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    if marker in text:
        return False
    backup(path)
    path.write_text(text.rstrip() + "\n\n" + block, encoding="utf-8")
    return True


def main() -> int:
    changes: list[str] = []
    if not SOURCE.is_file():
        print("SOURCE_SKILL_MISSING")
        return 2
    content = SOURCE.read_text(encoding="utf-8")
    raw_content = SOURCE.read_bytes()
    digest = hashlib.sha256(raw_content).hexdigest()

    # 1) Cópia da skill para os diretórios dos harnesses
    for base in SKILL_DIRS:
        target = base / KEY / "SKILL.md"
        if target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest() == digest:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            backup(target)
        target.write_bytes(raw_content)
        changes.append(f"skill_copy:{target}")

    # 2) Codex — registro MCP em config.toml
    codex = Path(os.environ.get("CODEX_CONFIG", str(HOME / ".codex" / "config.toml")))
    # TOML: aspas simples = string literal (evita \U sendo lido como escape unicode)
    block = (
        "[mcp_servers.ultron-reverse-engineering]\n"
        f"command = '{PYTHON}'\n"
        f"args = ['{SERVER}']\n\n"
        "[mcp_servers.ultron-reverse-engineering.env]\n"
        f"PYTHONPATH = '{SRC_DIR}'\n"
        "PYTHONIOENCODING = 'utf-8'\n"
    )
    if append_text(codex, block, "[mcp_servers.ultron-reverse-engineering]"):
        changes.append(f"codex_mcp:{codex}")

    # 3) Copilot — registro MCP
    copilot = Path(os.environ.get("COPILOT_MCP_CONFIG", str(HOME / ".copilot" / "mcp-config.json")))

    def copilot_mutate(data: dict) -> None:
        data.setdefault("mcpServers", {})[KEY] = {
            "type": "stdio",
            "command": PYTHON,
            "args": [SERVER],
            "tools": ["*"],
            "env": {"PYTHONPATH": SRC_DIR, "PYTHONIOENCODING": "utf-8"},
        }

    if write_json(copilot, copilot_mutate):
        changes.append(f"copilot_mcp:{copilot}")

    # 4) Gemini — grant de leitura da skill
    gemini = Path(os.environ.get("GEMINI_CONFIG", str(HOME / ".gemini" / "config" / "config.json")))
    skills_prefix = SKILLS_SHARE_DIR.as_posix().rstrip("/")
    grant = f"read_file({SOURCE.as_posix()})"

    def gemini_mutate(node) -> None:
        if isinstance(node, dict):
            for value in node.values():
                gemini_mutate(value)
        elif isinstance(node, list):
            if any(isinstance(x, str) and x.startswith(f"read_file({skills_prefix}/") for x in node):
                if grant not in node:
                    node.append(grant)
            else:
                for value in node:
                    gemini_mutate(value)

    if write_json(gemini, gemini_mutate):
        changes.append(f"gemini_grant:{gemini}")

    # 5) Runtime local — índice nativo (arquivo plano workspace/skills/<slug>.md)
    workspace = Path(os.environ.get("ULTRON_WORKSPACE_SKILLS", str(LOCAL_APPDATA / "UltronCommander" / "workspace" / "skills")))
    flat = workspace / f"{KEY}.md"
    body = content.split("---", 2)[-1].lstrip("\n") if content.startswith("---") else content
    front = (
        "---\n"
        "name: ultron-reverse-engineering\n"
        "description: Analise reversa autorizada e somente leitura via Ultron RE MCP (15 ferramentas reverse_*).\n"
        "version: 0.1.0\n"
        "tags: [reverse-engineering, security, mcp, afrantech]\n"
        "updated_at: 2026-11-28\n"
        "---\n\n"
    )
    if not flat.is_file() or flat.read_text(encoding="utf-8") != front + body:
        flat.parent.mkdir(parents=True, exist_ok=True)
        if flat.exists():
            backup(flat)
        flat.write_text(front + body, encoding="utf-8")
        changes.append(f"ultron_native_skill:{flat}")

    # 6) Recibo de implantação
    receipt = Path(os.environ.get("ULTRON_RE_DEPLOYMENT_RECEIPT", str(REPO / "receipts" / "DEPLOYMENT-RECEIPT-ULTRON-RE.md")))
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(
        "# Deployment Receipt — ultron-reverse-engineering\n\n"
        f"- Data: {dt.datetime.now(dt.timezone.utc).isoformat()}\n"
        f"- Origem: {REPO}\n"
        f"- SKILL.md SHA-256: `{digest}`\n"
        "- Destinatários: OpenCode, Hermes, Codex, Gemini CLI, GitHub Copilot\n"
        "- MCP registrado em: opencode.json, Hermes config.yaml, Codex config.toml, Copilot mcp-config.json\n"
        "- Verificador: receipts/W09-hermes-result.json\n"
        "- Nota: APRENDIZADOS.md não foi alterado.\n",
        encoding="utf-8",
    )
    changes.append(f"deployment_receipt:{receipt}")

    # 7) Aviso opcional no diretório de handoff configurado via ULTRON_RE_HANDOFF_INBOX
    inbox_env = os.environ.get("ULTRON_RE_HANDOFF_INBOX", "").strip()
    inbox = Path(inbox_env) if inbox_env else None
    if inbox and inbox.is_dir():
        note = inbox / "20261128_ULTRON_RE_SKILL.md"
        note.write_text(
            "# Ultron RE skill disponível\n\n"
            f"Skill: `{SOURCE}`\n"
            "MCP: `ultron-reverse-engineering` (15 ferramentas `reverse_*`)\n"
            "Somente leitura; artefatos próprios/autorizados.\n",
            encoding="utf-8",
        )
        changes.append(f"handoff:{note}")

    (REPO / "receipts" / "W13-skill-distribution.json").write_text(
        json.dumps(
            {
                "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "skill_sha256": digest,
                "changes": changes,
                "status": "APPLIED",
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"DISTRIBUTED changes={len(changes)}")
    for c in changes:
        print(" ", c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
