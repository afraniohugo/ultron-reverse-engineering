"""Parser PE/ELF em Python puro: metadados, imports e exports sem subprocess.

Usado como caminho rápido e determinístico; rz-bin permanece como fallback.
Nenhuma escrita é feita no arquivo analisado.
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any


class UnsupportedFormat(Exception):
    pass


def _u16(data: bytes, off: int) -> int:
    return struct.unpack_from("<H", data, off)[0]


def _u32(data: bytes, off: int) -> int:
    return struct.unpack_from("<I", data, off)[0]


def _u64(data: bytes, off: int) -> int:
    return struct.unpack_from("<Q", data, off)[0]


def _cstring(data: bytes, off: int, limit: int = 4096) -> str:
    if off < 0 or off >= len(data):
        return ""
    end = data.find(b"\x00", off, min(len(data), off + limit))
    if end < 0:
        end = min(len(data), off + limit)
    return data[off:end].decode("utf-8", "replace")


class PE:
    def __init__(self, data: bytes) -> None:
        self.data = data
        if data[:2] != b"MZ":
            raise UnsupportedFormat("NOT_PE")
        pe = _u32(data, 0x3C)
        if pe + 24 > len(data) or data[pe : pe + 4] != b"PE\0\0":
            raise UnsupportedFormat("BAD_PE_SIGNATURE")
        self.pe = pe
        self.machine = _u16(data, pe + 4)
        self.section_count = _u16(data, pe + 6)
        self.timestamp = _u32(data, pe + 8)
        self.characteristics = _u16(data, pe + 22)
        opt_size = _u16(data, pe + 20)
        self.opt = pe + 24
        magic = _u16(data, self.opt)
        if magic == 0x10B:
            self.bits = 32
            self.image_base = _u32(data, self.opt + 28)
            dir_off = self.opt + 96
        elif magic == 0x20B:
            self.bits = 64
            self.image_base = _u64(data, self.opt + 24)
            dir_off = self.opt + 112
        else:
            raise UnsupportedFormat("BAD_OPTIONAL_MAGIC")
        self.entry_rva = _u32(data, self.opt + 16)
        self.section_alignment = _u32(data, self.opt + 32)
        self.size_of_image = _u32(data, self.opt + 56)
        self.size_of_headers = _u32(data, self.opt + 60)
        self.subsystem = _u16(data, self.opt + 68)
        self.dll_characteristics = _u16(data, self.opt + 70)
        self.rva_count = _u32(data, self.opt + (92 if self.bits == 32 else 108))
        self.dirs: list[tuple[int, int]] = []
        for i in range(min(self.rva_count, 16)):
            self.dirs.append((_u32(data, dir_off + i * 8), _u32(data, dir_off + i * 8 + 4)))
        self.sections: list[dict[str, Any]] = []
        sec = self.opt + opt_size
        for i in range(min(self.section_count, 96)):
            base = sec + i * 40
            if base + 40 > len(data):
                break
            name = data[base : base + 8].split(b"\x00")[0].decode("ascii", "replace")
            self.sections.append(
                {
                    "name": name,
                    "virtual_size": _u32(data, base + 8),
                    "virtual_address": _u32(data, base + 12),
                    "raw_size": _u32(data, base + 16),
                    "raw_offset": _u32(data, base + 20),
                }
            )

    def offset(self, rva: int) -> int | None:
        for sec in self.sections:
            va = sec["virtual_address"]
            span = max(sec["virtual_size"], sec["raw_size"])
            if va <= rva < va + span:
                return sec["raw_offset"] + (rva - va)
        if rva < self.size_of_headers:
            return rva
        return None

    def info(self) -> dict[str, Any]:
        arch = "x86-64" if self.machine == 0x8664 else ("x86" if self.machine == 0x14C else hex(self.machine))
        return {
            "engine": "builtin-pe",
            "info": {
                "arch": "x86" if self.bits == 32 else "x64",
                "bintype": "pe",
                "bits": self.bits,
                "class": "PE32+" if self.bits == 64 else "PE32",
                "machine": hex(self.machine),
                "architecture": arch,
                "os": "windows",
                "entrypoint": hex(self.entry_rva),
                "imagebase": hex(self.image_base),
                "sections": len(self.sections),
                "section_names": [s["name"] for s in self.sections],
                "subsystem": self.subsystem,
                "dll_characteristics": hex(self.dll_characteristics),
                "size_of_image": self.size_of_image,
                "timestamp": self.timestamp,
                "is_dll": bool(self.characteristics & 0x2000),
            },
        }

    def imports(self) -> dict[str, Any]:
        if len(self.dirs) < 2 or self.dirs[1][0] == 0:
            return {"engine": "builtin-pe", "count": 0, "imports": [], "limitations": ["Tabela de imports ausente ou vazia."]}
        rva, size = self.dirs[1]
        off = self.offset(rva)
        if off is None:
            return {"engine": "builtin-pe", "count": 0, "imports": [], "limitations": ["RVA de imports não mapeado."]}
        rows: list[dict[str, Any]] = []
        for idx in range(max(1, size // 20)):
            base = off + idx * 20
            if base + 20 > len(self.data):
                break
            original, _, _, name_rva, first = struct.unpack_from("<IIIII", self.data, base)
            if original == 0 and name_rva == 0 and first == 0:
                break
            dll = _cstring(self.data, self.offset(name_rva) or 0)
            thunk_rva = original or first
            t_off = self.offset(thunk_rva)
            if t_off is None:
                continue
            width = 4 if self.bits == 32 else 8
            names: list[str] = []
            ordinals: list[int] = []
            for pos in range(0, 4096, width):
                addr = t_off + pos
                if addr + width > len(self.data):
                    break
                value = _u32(self.data, addr) if width == 4 else _u64(self.data, addr)
                if value == 0:
                    break
                if value & (1 << (self.bits - 1)):
                    ordinals.append(value & 0xFFFF)
                else:
                    hint_off = self.offset(value)
                    if hint_off is not None:
                        names.append(_cstring(self.data, hint_off + 2))
            rows.append({"library": dll, "names": names[:500], "ordinals": ordinals[:500]})
        return {"engine": "builtin-pe", "count": len(rows), "imports": rows}

    def exports(self) -> dict[str, Any]:
        if len(self.dirs) < 1 or self.dirs[0][0] == 0:
            return {"engine": "builtin-pe", "count": 0, "exports": [], "limitations": ["Tabela de exports ausente ou vazia."]}
        off = self.offset(self.dirs[0][0])
        if off is None or off + 40 > len(self.data):
            return {"engine": "builtin-pe", "count": 0, "exports": [], "limitations": ["RVA de exports não mapeado."]}
        name_rva = _u32(self.data, off + 12)
        base = _u32(self.data, off + 16)
        func_count = _u32(self.data, off + 20)
        name_count = _u32(self.data, off + 24)
        addr_names = _u32(self.data, off + 28)
        addr_ords = _u32(self.data, off + 32)
        names_off = self.offset(addr_names)
        ords_off = self.offset(addr_ords)
        rows: list[dict[str, Any]] = []
        if names_off is not None and ords_off is not None:
            for i in range(min(name_count, 5000)):
                ptr = _u32(self.data, names_off + i * 4)
                str_off = self.offset(ptr)
                ordinal = _u16(self.data, ords_off + i * 2) + base
                rows.append(
                    {
                        "name": _cstring(self.data, str_off or 0) if str_off is not None else None,
                        "ordinal": ordinal,
                    }
                )
        return {
            "engine": "builtin-pe",
            "library": _cstring(self.data, self.offset(name_rva) or 0) if name_rva else None,
            "count": len(rows),
            "function_count": func_count,
            "exports": rows,
        }


class ELF:
    def __init__(self, data: bytes) -> None:
        self.data = data
        if data[:4] != b"\x7fELF":
            raise UnsupportedFormat("NOT_ELF")
        self.bits = 64 if data[4] == 2 else 32
        self.machine = _u16(data, 18)

    def info(self) -> dict[str, Any]:
        return {
            "engine": "builtin-elf",
            "info": {
                "bintype": "elf",
                "class": "ELF64" if self.bits == 64 else "ELF32",
                "bits": self.bits,
                "machine": hex(self.machine),
                "os": "linux",
                "entrypoint": None,
            },
        }

    def imports(self) -> dict[str, Any]:
        return {
            "engine": "builtin-elf",
            "count": 0,
            "imports": [],
            "limitations": ["Parser ELF nativo reporta apenas metadados; use rz-bin para tabela dinâmica completa."],
        }

    def exports(self) -> dict[str, Any]:
        return {
            "engine": "builtin-elf",
            "count": 0,
            "exports": [],
            "limitations": ["Parser ELF nativo reporta apenas metadados; use rz-bin para símbolos dinâmicos."],
        }


def parse(path: Path) -> PE | ELF:
    data = path.open("rb").read(64 * 1024 * 1024)
    if data[:2] == b"MZ":
        return PE(data)
    if data[:4] == b"\x7fELF":
        return ELF(data)
    raise UnsupportedFormat("UNSUPPORTED_NATIVE_FORMAT")


def info(path: Path) -> dict[str, Any]:
    return parse(path).info()


def imports(path: Path) -> dict[str, Any]:
    return parse(path).imports()


def exports(path: Path) -> dict[str, Any]:
    return parse(path).exports()
