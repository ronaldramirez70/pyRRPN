from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Directory,
    HP48Library,
    HP48List,
    HP48Program,
    HP48String,
)
from core.hp48_units import HP48UnitValue

STATE_VERSION = 1


def encode_hp48_value(obj: Any) -> Any:
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, complex):
        return {"__hp48_type__": "complex_py", "re": float(obj.real), "im": float(obj.imag)}
    if isinstance(obj, HP48Binary):
        return {"__hp48_type__": "binary", "value": int(obj.value)}
    if isinstance(obj, HP48Complex):
        return {"__hp48_type__": "complex", "re": float(obj.re), "im": float(obj.im)}
    if isinstance(obj, HP48String):
        return {"__hp48_type__": "string", "text": obj.text}
    if isinstance(obj, HP48Algebraic):
        return {"__hp48_type__": "algebraic", "expr": obj.expr}
    if isinstance(obj, HP48Program):
        return {"__hp48_type__": "program", "body": obj.body}
    if isinstance(obj, HP48UnitValue):
        return {"__hp48_type__": "unit", "value": float(obj.value), "unit": obj.unit}
    if isinstance(obj, HP48List):
        return {"__hp48_type__": "list", "items": [encode_hp48_value(x) for x in obj.items]}
    if isinstance(obj, HP48Array):
        return {"__hp48_type__": "array", "rows": encode_hp48_value(obj.rows)}
    if isinstance(obj, HP48Directory):
        return {
            "__hp48_type__": "directory",
            "entries": {str(k): encode_hp48_value(v) for k, v in obj.entries.items()},
        }
    if isinstance(obj, HP48Library):
        return {
            "__hp48_type__": "library",
            "lib_id": int(obj.lib_id),
            "title": obj.title,
            "version": obj.version,
            "commands": {str(k): encode_hp48_value(v) for k, v in obj.commands.items()},
        }
    if isinstance(obj, list):
        return [encode_hp48_value(x) for x in obj]
    if isinstance(obj, tuple):
        return {"__hp48_type__": "tuple", "items": [encode_hp48_value(x) for x in obj]}
    if isinstance(obj, dict):
        return {
            "__hp48_type__": "dict",
            "items": [[encode_hp48_value(k), encode_hp48_value(v)] for k, v in obj.items()],
        }
    return str(obj)


def decode_hp48_value(data: Any) -> Any:
    if data is None or isinstance(data, (bool, int, float, str)):
        return data
    if isinstance(data, list):
        return [decode_hp48_value(x) for x in data]
    if isinstance(data, dict):
        tag = data.get("__hp48_type__")
        if tag == "complex_py":
            return complex(float(data.get("re", 0.0)), float(data.get("im", 0.0)))
        if tag == "binary":
            return HP48Binary(int(data.get("value", 0)))
        if tag == "complex":
            return HP48Complex(float(data.get("re", 0.0)), float(data.get("im", 0.0)))
        if tag == "string":
            return HP48String(str(data.get("text", "")))
        if tag == "algebraic":
            return HP48Algebraic(str(data.get("expr", "")))
        if tag == "program":
            return HP48Program(str(data.get("body", "")))
        if tag == "unit":
            return HP48UnitValue(float(data.get("value", 0.0)), str(data.get("unit", "")))
        if tag == "list":
            return HP48List([decode_hp48_value(x) for x in data.get("items", [])])
        if tag == "array":
            return HP48Array(decode_hp48_value(data.get("rows", [])))
        if tag == "directory":
            raw_entries = data.get("entries", {})
            return HP48Directory({str(k): decode_hp48_value(v) for k, v in raw_entries.items()})
        if tag == "library":
            raw_cmds = data.get("commands", {})
            return HP48Library(
                lib_id=int(data.get("lib_id", 0)),
                title=str(data.get("title", "LIB")),
                commands={str(k): decode_hp48_value(v) for k, v in raw_cmds.items()},
                version=str(data.get("version", "1.0")),
            )
        if tag == "tuple":
            return tuple(decode_hp48_value(x) for x in data.get("items", []))
        if tag == "dict":
            return {decode_hp48_value(k): decode_hp48_value(v) for k, v in data.get("items", [])}
        return {str(k): decode_hp48_value(v) for k, v in data.items()}
    return data


def serialize_hp48_state(state: Dict[str, Any]) -> str:
    payload = {"version": STATE_VERSION, "state": encode_hp48_value(state)}
    return json.dumps(payload, indent=2, ensure_ascii=False)


def deserialize_hp48_state(raw: str) -> Optional[Dict[str, Any]]:
    try:
        payload = json.loads(raw)
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    st = payload.get("state")
    if not isinstance(st, dict):
        return None
    decoded = decode_hp48_value(st)
    return decoded if isinstance(decoded, dict) else None


def save_hp48_state(path: Path | str, state: Dict[str, Any]) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".tmp")
    tmp.write_text(serialize_hp48_state(state), encoding="utf-8")
    os.replace(tmp, target)
    return target


def load_hp48_state(path: Path | str) -> Optional[Dict[str, Any]]:
    target = Path(path)
    if not target.exists():
        return None
    try:
        return deserialize_hp48_state(target.read_text(encoding="utf-8"))
    except Exception:
        return None
