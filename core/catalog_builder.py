# =========================================================
# pyRRPN - Constructores puros de catálogos (sin Qt)
# Archivo: core/catalog_builder.py
# =========================================================

from pathlib import Path
from typing import Any, Dict, List


_STANDARD_CATALOG_EXCLUDE = {
    "CATALOG", "CATALOG 1", "CATALOG 2", "CATALOG 3",
    "CATALOG 4", "CATALOG 5",
}


def build_programs_catalog(programs_dir: Path) -> List[str]:
    items: List[str] = []
    for path in sorted(programs_dir.glob("*.prgm")):
        try:
            n = path.read_text(encoding="utf-8").count('"op"')
        except OSError:
            n = -1
        items.append(f"{path.name} ({n})")
    return items


def build_extensions_catalog(
    pymodules: Dict[str, Any],
    pymodule_catalog: Dict[str, List[str]],
) -> List[str]:
    return [
        f"{name} ({len(pymodule_catalog.get(name, []))})"
        for name in pymodules
    ]


def build_standard_functions_catalog(xeq_registry: Dict[str, Any]) -> List[str]:
    return sorted(k for k in xeq_registry.keys() if k not in _STANDARD_CATALOG_EXCLUDE)


def build_registers_catalog(registers: Dict[Any, Any]) -> List[str]:
    return [
        f"{k!s:>2} = {registers[k]!r}"
        for k in sorted(registers, key=lambda k: (isinstance(k, str), str(k)))
    ]


def build_flags_catalog(flags_numeric: Dict[int, bool]) -> List[str]:
    return [f"{i:02d}" for i in range(56) if flags_numeric.get(i, False)]
