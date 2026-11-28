"""Ponte CLI somente leitura para as ferramentas Ultron RE.

Destinada a harnesses que já possuem execução local autorizada (ex.: ChatGPT
via `ultron_shell`, Codex Work, terminal do Hermes), sem exigir registro de
MCP stdio adicional. A mesma política de allowlist, auditoria e redação é
aplicada porque as funções chamadas são as mesmas do servidor MCP.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from ultron_reverse_engineering import server  # noqa: E402

TOOLS = {
    "reverse_health": lambda a: server.reverse_health(),
    "reverse_detect_binary": lambda a: server.reverse_detect_binary(a.path, a.authorization),
    "reverse_analyze_executable": lambda a: server.reverse_analyze_executable(a.path, a.deep, a.authorization),
    "reverse_analyze_dll": lambda a: server.reverse_analyze_dll(a.path, a.authorization),
    "reverse_analyze_apk": lambda a: server.reverse_analyze_apk(a.path, a.decompile, a.authorization),
    "reverse_extract_strings": lambda a: server.reverse_extract_strings(a.path, a.min_length, a.limit, a.encoding, a.authorization),
    "reverse_list_imports": lambda a: server.reverse_list_imports(a.path, a.authorization),
    "reverse_list_exports": lambda a: server.reverse_list_exports(a.path, a.authorization),
    "reverse_list_permissions": lambda a: server.reverse_list_permissions(a.path, a.authorization),
    "reverse_list_functions": lambda a: server.reverse_list_functions(a.path, a.limit, a.authorization),
    "reverse_decompile_function": lambda a: server.reverse_decompile_function(a.path, a.function, a.engine, a.authorization),
    "reverse_dependency_analysis": lambda a: server.reverse_dependency_analysis(a.path, a.authorization),
    "reverse_compare_versions": lambda a: server.reverse_compare_versions(a.path, a.path_b, a.authorization),
    "reverse_yara_scan": lambda a: server.reverse_yara_scan(a.path, a.rules, None, a.authorization),
    "reverse_generate_report": lambda a: server.reverse_generate_report(a.path, a.format, a.authorization),
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Ponte CLI do Ultron Reverse Engineering MCP")
    parser.add_argument("--tool", required=True, choices=sorted(TOOLS))
    parser.add_argument("--path")
    parser.add_argument("--path-b")
    parser.add_argument("--function")
    parser.add_argument("--engine", default="auto")
    parser.add_argument("--format", default="md")
    parser.add_argument("--min-length", type=int, default=6)
    parser.add_argument("--limit", type=int, default=200)
    parser.add_argument("--encoding", default="both")
    parser.add_argument("--rules")
    parser.add_argument("--deep", action="store_true")
    parser.add_argument("--decompile", action="store_true")
    parser.add_argument("--authorization", default="own")
    args = parser.parse_args()

    needs_path = args.tool != "reverse_health"
    if needs_path and not args.path:
        print(json.dumps({"ok": False, "error": "MISSING_PATH"}, ensure_ascii=False))
        return 2
    if args.tool == "reverse_compare_versions" and not args.path_b:
        print(json.dumps({"ok": False, "error": "MISSING_PATH_B"}, ensure_ascii=False))
        return 2
    if args.tool == "reverse_decompile_function" and not args.function:
        print(json.dumps({"ok": False, "error": "MISSING_FUNCTION"}, ensure_ascii=False))
        return 2
    try:
        result = TOOLS[args.tool](args)
    except Exception as exc:  # noqa: BLE001
        result = {"ok": False, "tool": args.tool, "error": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(result, ensure_ascii=False, default=str))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
