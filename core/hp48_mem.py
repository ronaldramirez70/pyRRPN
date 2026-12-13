"""Gestion de memoria y directorios jerarquicos HP-48GX (capa CORE pura)."""

from __future__ import annotations

import zlib
from typing import Any, Dict, Iterable, List, Tuple, Union

from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Directory,
    HP48List,
    HP48Program,
    HP48String,
)
from core.hp48_rpl import hp48_object_type


def get_current_dir(root: HP48Directory, path: List[str]) -> HP48Directory:
    cur = root
    for seg in path[1:]:
        nxt = cur.entries.get(seg)
        if not isinstance(nxt, HP48Directory):
            raise KeyError(f"Directorio inexistente: {seg}")
        cur = nxt
    return cur


def resolve_var(root: HP48Directory, path: List[str], name: str) -> Tuple[bool, Any]:
    """Busca una variable en el directorio actual y hacia arriba hasta HOME."""
    chain: List[HP48Directory] = [root]
    cur = root
    for seg in path[1:]:
        nxt = cur.entries.get(seg)
        if not isinstance(nxt, HP48Directory):
            break
        chain.append(nxt)
        cur = nxt
    for d in reversed(chain):
        if name in d.entries:
            return True, d.entries[name]
    return False, None


def build_visible_env(root: HP48Directory, path: List[str]) -> Dict[str, Any]:
    """Construye el entorno visible desde HOME hasta el directorio actual."""
    env: Dict[str, Any] = dict(root.entries)
    cur = root
    for seg in path[1:]:
        nxt = cur.entries.get(seg)
        if not isinstance(nxt, HP48Directory):
            break
        env.update(nxt.entries)
        cur = nxt
    return env


def vars_list(root: HP48Directory, path: List[str]) -> List[str]:
    return list(get_current_dir(root, path).entries.keys())


def tvars_list(
    root: HP48Directory,
    path: List[str],
    type_codes: Union[int, float, Iterable[Union[int, float]]],
) -> List[str]:
    if isinstance(type_codes, (int, float)):
        wanted = {int(type_codes)}
    else:
        wanted = {int(x) for x in type_codes}
    cur = get_current_dir(root, path)
    return [k for k, v in cur.entries.items() if int(hp48_object_type(v)) in wanted]


def crdir(root: HP48Directory, path: List[str], name: str) -> HP48Directory:
    if not name or not name.isidentifier() or name == "HOME":
        raise ValueError(f"Nombre de directorio invalido: {name}")
    cur = get_current_dir(root, path)
    if name in cur.entries:
        raise ValueError(f"Ya existe la entrada: {name}")
    sub = HP48Directory()
    cur.entries[name] = sub
    return sub


def pgdir(root: HP48Directory, path: List[str], name: str) -> None:
    cur = get_current_dir(root, path)
    if name not in cur.entries:
        raise KeyError(f"Directorio inexistente: {name}")
    if not isinstance(cur.entries[name], HP48Directory):
        raise ValueError(f"'{name}' no es un directorio (use PURGE)")
    del cur.entries[name]


def updir(path: List[str]) -> List[str]:
    if len(path) > 1:
        return list(path[:-1])
    return ["HOME"]


def home_path() -> List[str]:
    return ["HOME"]


def enter_dir(root: HP48Directory, path: List[str], name: str) -> List[str]:
    cur = get_current_dir(root, path)
    nxt = cur.entries.get(name)
    if not isinstance(nxt, HP48Directory):
        raise KeyError(f"No es un directorio: {name}")
    return [*path, name]


def eval_path_list(root: HP48Directory, names: List[str]) -> List[str]:
    if not names:
        return ["HOME"]
    segs = list(names)
    if segs[0] == "HOME":
        segs = segs[1:]
    new_path = ["HOME"]
    cur = root
    for seg in segs:
        nxt = cur.entries.get(seg)
        if not isinstance(nxt, HP48Directory):
            raise KeyError(f"Ruta invalida en segmento: {seg}")
        new_path.append(seg)
        cur = nxt
    return new_path


def order_vars(cur_dir: HP48Directory, order_names: List[str]) -> None:
    reordered: Dict[str, Any] = {}
    for name in order_names:
        if name in cur_dir.entries and name not in reordered:
            reordered[name] = cur_dir.entries[name]
    for name, val in cur_dir.entries.items():
        if name not in reordered:
            reordered[name] = val
    cur_dir.entries = reordered


def object_bytes(obj: Any) -> int:
    if isinstance(obj, (int, float)):
        return 8
    if isinstance(obj, (complex, HP48Complex)):
        return 16
    if isinstance(obj, HP48Binary):
        return 13
    if isinstance(obj, HP48String):
        return 5 + len(obj.text.encode("utf-8"))
    if isinstance(obj, str):
        return 5 + len(obj.encode("utf-8"))
    if isinstance(obj, HP48Algebraic):
        return 5 + len(obj.expr.encode("utf-8"))
    if isinstance(obj, HP48Program):
        return 5 + len(obj.body.encode("utf-8"))
    if isinstance(obj, HP48List):
        return 5 + sum(object_bytes(x) for x in obj.items)
    if isinstance(obj, HP48Array):
        flat = [
            x
            for row in (obj.rows if obj.rows and isinstance(obj.rows[0], list) else [obj.rows])
            for x in row
        ]
        return 5 + sum(object_bytes(x) for x in flat)
    if isinstance(obj, HP48Directory):
        total = 5
        for k, v in obj.entries.items():
            total += 2 + len(k.encode("utf-8")) + object_bytes(v)
        return total
    if isinstance(obj, dict):
        return 5 + sum(2 + len(str(k).encode("utf-8")) + object_bytes(v) for k, v in obj.items())
    return 16


def object_checksum(obj: Any) -> int:
    raw = repr(obj).encode("utf-8")
    return zlib.crc32(raw) & 0xFFFF


def mem_free_bytes(root: HP48Directory, total_ram: int = 131072) -> int:
    used = object_bytes(root)
    return max(0, total_ram - used)
