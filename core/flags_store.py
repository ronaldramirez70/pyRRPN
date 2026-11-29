# =========================================================
# pyRRPN - Persistencia de flags numéricos 00-10 (sin Qt)
# Archivo: core/flags_store.py
# =========================================================

import json
from pathlib import Path
from typing import Dict, Optional


def load_numeric_flags(path: Path, flags_numeric: Dict[int, bool]) -> None:
    """Carga flags 00-10 desde `path` (JSON) hacia `flags_numeric`."""
    try:
        text = path.read_text(encoding="utf-8")
    except (FileNotFoundError, OSError):
        return
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        return
    flags = data.get("flags", {})
    if not isinstance(flags, dict):
        return
    for i in range(11):
        key = f"{i:02d}"
        if key in flags:
            flags_numeric[i] = bool(flags[key])


def save_numeric_flags(path: Path, flags_numeric: Dict[int, bool]) -> Optional[str]:
    """Guarda flags 00-10 en `path` (crea dir si falta).

    Devuelve None si tuvo éxito, o el mensaje de error si falló por OSError.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "version": 1,
        "flags": {f"{i:02d}": bool(flags_numeric.get(i, False)) for i in range(11)},
    }
    try:
        path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return None
    except OSError as exc:
        return str(exc)
