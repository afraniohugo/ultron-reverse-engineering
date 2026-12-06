"""Gera tools.mjs patchado para o Ultron Next (somente leitura da origem)."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

_PROGRAM_DATA = os.environ.get("ProgramData", r"C:\ProgramData")
SOURCE = Path(
    os.environ.get(
        "ULTRON_RUNTIME_TOOLS_MJS",
        str(Path(_PROGRAM_DATA) / "UltronCommander" / "app" / "ultron-next" / "src" / "tools.mjs"),
    )
)
OUTPUT = Path(__file__).resolve().parent / "tools.patched.mjs"

IMPORT_ANCHOR = 'import { androidToolSpecs } from "./android.mjs";\n'
IMPORT_LINE = 'import { reverseToolSpecs, REVERSE_SCOPES } from "./reverse-engineering.mjs";\n'

SCOPE_ANCHOR = "export const TOOL_SCOPES = Object.freeze({\n"
SCOPE_LINE = "  ...REVERSE_SCOPES,\n"

TOOLS_ANCHOR = '    spec(\n      "delegate_call",\n'
TOOLS_LINE = "    ...reverseToolSpecs(spec),\n\n"


def main() -> int:
    text = SOURCE.read_text(encoding="utf-8")
    if "reverseToolSpecs" in text:
        print("ALREADY_PATCHED")
        OUTPUT.write_text(text, encoding="utf-8")
        return 0
    for anchor, name in ((IMPORT_ANCHOR, "import"), (SCOPE_ANCHOR, "scope"), (TOOLS_ANCHOR, "tools")):
        if anchor not in text:
            print(f"ANCHOR_MISSING:{name}")
            return 2
    text = text.replace(IMPORT_ANCHOR, IMPORT_ANCHOR + IMPORT_LINE, 1)
    # Insere scopes logo no inicio do objeto, antes da primeira entrada.
    text = text.replace(SCOPE_ANCHOR, SCOPE_ANCHOR + SCOPE_LINE, 1)
    text = text.replace(TOOLS_ANCHOR, TOOLS_LINE + TOOLS_ANCHOR, 1)
    OUTPUT.write_text(text, encoding="utf-8")
    print(f"PATCHED -> {OUTPUT} bytes={len(text.encode('utf-8'))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
