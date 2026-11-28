"""Distribui a skill Ultron RE e registra o MCP nos harnesses autorizados.

Idempotente, com backup de cada arquivo modificado. Não altera APRENDIZADOS.md
(escrita exclusiva do Hermes) nem serviços produtivos.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SOURCE = Path(r"E:\IA LOCAL\skills-compartilhadas\ultron-reverse-engineering\SKILL.md")
BACKUPS = REPO / "backups" / "skill-distribution"
PYTHON = r"C:\Users\Afranio\AppData\Local\Programs\Python\Python312\python.exe"
SERVER = r"E:\IA LOCAL\GitHub\ultron-reverse-engineering\mcp_server.py"
SRC_DIR = r"E:\IA LOCAL\GitHub\ultron-reverse-engineering\src"
KEY = "ultron-reverse-engineering"

SKILL_DIRS = [
    Path(r"C:\Users\Afranio\.codex\skills"),
    Path(r"C:\Users\Afranio\.gemini\skills"),
    Path(r"C:\Users\Afranio\.copilot\skills"),
    Path(r"C:\Users\Afranio\.agents\skills"),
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
    codex = Path(r"C:\Users\Afranio\.codex\config.toml")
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
    copilot = Path(r"C:\Users\Afranio\.copilot\mcp-config.json")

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
    gemini = Path(r"C:\Users\Afranio\.gemini\config\config.json")
    grant = "read_file(E:/IA LOCAL/skills-compartilhadas/ultron-reverse-engineering/SKILL.md)"

    def gemini_mutate(node) -> None:
        if isinstance(node, dict):
            for value in node.values():
                gemini_mutate(value)
        elif isinstance(node, list):
            if any(isinstance(x, str) and x.startswith("read_file(E:/IA LOCAL/skills-compartilhadas/") for x in node):
                if grant not in node:
                    node.append(grant)
            else:
                for value in node:
                    gemini_mutate(value)

    if write_json(gemini, gemini_mutate):
        changes.append(f"gemini_grant:{gemini}")

    # 5) Ultron Next — índice nativo (arquivo plano workspace/skills/<slug>.md)
    workspace = Path(r"C:\Users\Afranio\AppData\Local\UltronCommander\workspace\skills")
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

    # 6) Recibo de implantação na biblioteca compartilhada
    receipt = Path(r"E:\IA LOCAL\skills-compartilhadas\DEPLOYMENT-RECEIPT-20261128-ULTRON-RE.md")
    receipt.write_text(
        "# Deployment Receipt — ultron-reverse-engineering\n\n"
        f"- Data: {dt.datetime.now(dt.timezone.utc).isoformat()}\n"
        "- Origem: E:\\IA LOCAL\\GitHub\\ultron-reverse-engineering (release v0.1.0)\n"
        f"- SKILL.md SHA-256: `{digest}`\n"
        "- Destinatários: OpenCode, Hermes, Codex, Gemini CLI, GitHub Copilot, Ultron Next (índice nativo)\n"
        "- MCP registrado em: opencode.json, Hermes config.yaml, Codex config.toml, Copilot mcp-config.json\n"
        "- Verificador: OpenCode (execução headless) — receipts/W09-hermes-result.json\n"
        "- Nota: APRENDIZADOS.md não foi alterado (escrita exclusiva do Hermes).\n",
        encoding="utf-8",
    )
    changes.append(f"deployment_receipt:{receipt}")

    # 7) Aviso no Handoff para ChatGPT (somente leitura, sem escrita em APRENDIZADOS)
    inbox = Path(r"E:\IA LOCAL\knowledge\hermes\handoffs\handoff_hermes\inbox")
    if inbox.is_dir():
        note = inbox / "20261128_ULTRON_RE_SKILL.md"
        note.write_text(
            "# Ultron RE skill disponível\n\n"
            "Skill: `E:\\IA LOCAL\\skills-compartilhadas\\ultron-reverse-engineering\\SKILL.md`\n"
            "MCP: `ultron-reverse-engineering` (15 ferramentas `reverse_*`)\n"
            "Somente leitura; artefatos próprios/autorizados. Release v0.1.0.\n",
            encoding="utf-8",
        )
        changes.append(f"chatgpt_handoff:{note}")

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
