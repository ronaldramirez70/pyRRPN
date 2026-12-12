from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Optional, Tuple

from core.hp48_objects import (
    HP48Program,
    format_hp48_object,
    parse_hp48_object,
)

_HP_HEADER_RE = re.compile(r"^%%HP:\s*([^;]*);\s*", re.IGNORECASE)
_MODE_MAP = {"D": "DEG", "R": "RAD", "G": "GRAD"}
_REV_MODE_MAP = {"DEG": "D", "RAD": "R", "GRAD": "G"}


def _full_num_fmt(v: float) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return repr(float(v))


def serialize_hp48_file(obj: Any, angle_mode: str = "DEG") -> str:
    """Serializa un objeto o programa HP-48GX a formato texto .hp48."""
    mode_code = _REV_MODE_MAP.get((angle_mode or "DEG").upper(), "D")
    header = f"%%HP: T(3)A({mode_code})F(.);"
    body = format_hp48_object(obj, _full_num_fmt)
    return f"{header}\n{body}\n"


def deserialize_hp48_file(text: str) -> Tuple[Any, Optional[str]]:
    """Lee texto .hp48 y retorna (objeto_hp48, angle_mode_o_None)."""
    raw = (text or "").lstrip("\ufeff").strip()
    if not raw:
        raise ValueError("Archivo HP-48 vacio")
    detected_mode: Optional[str] = None
    m = _HP_HEADER_RE.match(raw)
    if m:
        hdr = m.group(1)
        am = re.search(r"A\(([DRG])\)", hdr, re.IGNORECASE)
        if am:
            detected_mode = _MODE_MAP.get(am.group(1).upper())
        raw = raw[m.end():].strip()
    if not raw:
        raise ValueError("Archivo HP-48 sin contenido tras cabecera")
    obj = parse_hp48_object(raw)
    if isinstance(obj, str):
        raise ValueError(f"Objeto HP-48 no reconocido: {raw[:60]}")
    return obj, detected_mode


def save_hp48_file(obj: Any, path: Path | str, angle_mode: str = "DEG") -> Path:
    p = Path(path)
    p.write_text(serialize_hp48_file(obj, angle_mode=angle_mode), encoding="utf-8")
    return p


def load_hp48_file(path: Path | str) -> Tuple[Any, Optional[str]]:
    p = Path(path)
    return deserialize_hp48_file(p.read_text(encoding="utf-8"))
