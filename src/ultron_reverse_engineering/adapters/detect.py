"""Detecção de formato em puro Python (somente leitura, sem executar alvo)."""

from __future__ import annotations

import struct
import zipfile
from pathlib import Path
from typing import Any


def detect(path: Path) -> dict[str, Any]:
    with path.open("rb") as handle:
        head = handle.read(4096)
    result: dict[str, Any] = {
        "magic": head[:16].hex(),
        "format": "UNKNOWN",
        "details": {},
    }
    if head[:2] == b"MZ":
        result["format"] = "PE"
        pe_offset = struct.unpack_from("<I", head, 0x3C)[0] if len(head) >= 0x40 else 0
        if 0 < pe_offset < 4096 and head[pe_offset : pe_offset + 4] == b"PE\0\0":
            machine = struct.unpack_from("<H", head, pe_offset + 4)[0]
            sections = struct.unpack_from("<H", head, pe_offset + 6)[0]
            result["details"] = {
                "machine": hex(machine),
                "architecture": "x86-64" if machine == 0x8664 else ("x86" if machine == 0x14C else hex(machine)),
                "sections": sections,
                "pe_offset": pe_offset,
            }
        return result
    if head[:4] == b"\x7fELF":
        result["format"] = "ELF"
        result["details"] = {
            "class": "ELF64" if head[4] == 2 else "ELF32",
            "endianness": "LE" if head[5] == 1 else "BE",
            "machine": hex(struct.unpack_from("<H", head, 18)[0]) if len(head) >= 20 else None,
        }
        return result
    if head[:4] in (b"dex\n", b"dey\n"):
        result["format"] = "DEX"
        result["details"] = {"version": head[4:8].decode("ascii", "replace")}
        return result
    if head[:4] == b"\xca\xfe\xba\xbe":
        result["format"] = "JAVA_CLASS_OR_FAT_JAR"
        return result
    if head[:4] == b"\xfe\xed\xfa\xce" or head[:4] == b"\xce\xfa\xed\xfe":
        result["format"] = "MACHO"
        return result
    if head[:4] == b"\0asm":
        result["format"] = "WASM"
        result["details"] = {"version": struct.unpack_from("<I", head, 4)[0] if len(head) >= 8 else None}
        return result
    if head[:2] == b"PK":
        result["format"] = "ZIP"
        try:
            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
                if "AndroidManifest.xml" in names:
                    result["format"] = "APK"
                    result["details"] = {
                        "classes_dex": sorted(n for n in names if n == "classes.dex" or n.startswith("classes") and n.endswith(".dex")),
                        "entry_count": len(names),
                        "has_resources": "resources.arsc" in names,
                    }
                elif "META-INF/MANIFEST.MF" in names:
                    result["format"] = "JAR"
                    result["details"] = {"entry_count": len(names)}
        except zipfile.BadZipFile:
            pass
        return result
    return result
