"""Gestion de puertos de memoria y librerias HP-48GX (capa CORE pura)."""

from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional, Tuple

from core.hp48_mem import object_bytes
from core.hp48_objects import HP48Algebraic, HP48Directory, HP48Library, HP48String

_PORT_REF_RE = re.compile(r"^:([0-9]+):([A-Za-z_][A-Za-z0-9_]*)$")


class HP48PortStore:
    """Almacen de puertos (0: IRAM, 1-2: tarjetas) y librerias adjuntas."""

    def __init__(self, port_capacity: int = 131072) -> None:
        self.port_capacity: int = int(port_capacity)
        self.ports: Dict[int, Dict[str, Any]] = {0: {}, 1: {}, 2: {}}
        self.attached: Dict[int, HP48Library] = {}


def parse_port_ref(obj: Any) -> Optional[Tuple[int, str]]:
    """Extrae (port, name) de referencias tipo ':0:VAR' o '" :1:LIB "'."""
    if isinstance(obj, HP48Algebraic):
        raw = obj.expr.strip()
    elif isinstance(obj, HP48String):
        raw = obj.text.strip()
    elif isinstance(obj, str):
        raw = obj.strip()
    else:
        return None
    m = _PORT_REF_RE.match(raw)
    if not m:
        return None
    return int(m.group(1)), m.group(2)


def store_to_port(store: HP48PortStore, port: int, name: str, obj: Any) -> None:
    if port not in store.ports:
        store.ports[port] = {}
    store.ports[port][name] = obj


def recall_from_port(store: HP48PortStore, port: int, name: str) -> Any:
    if port not in store.ports or name not in store.ports[port]:
        raise KeyError(f"Objeto no encontrado en puerto {port}: {name}")
    return store.ports[port][name]


def purge_from_port(store: HP48PortStore, port: int, name: str) -> bool:
    if port in store.ports and name in store.ports[port]:
        del store.ports[port][name]
        return True
    return False


def pvars(store: HP48PortStore, port: int) -> Tuple[List[str], int]:
    entries = store.ports.get(port, {})
    used = sum(object_bytes(v) for v in entries.values())
    free = max(0, store.port_capacity - used)
    return list(entries.keys()), free


def libs_list(store: HP48PortStore) -> List[Tuple[str, int, int]]:
    out: List[Tuple[str, int, int]] = []
    for port in sorted(store.ports.keys()):
        for name, obj in store.ports[port].items():
            if isinstance(obj, HP48Library):
                out.append((obj.title or name, obj.lib_id, port))
    return out


def find_library(store: HP48PortStore, lib_id: int) -> Optional[Tuple[int, str, HP48Library]]:
    for port in sorted(store.ports.keys()):
        for name, obj in store.ports[port].items():
            if isinstance(obj, HP48Library) and obj.lib_id == int(lib_id):
                return port, name, obj
    return None


def attach_library(store: HP48PortStore, lib_id: int) -> HP48Library:
    found = find_library(store, int(lib_id))
    if found is None:
        raise KeyError(f"Libreria {lib_id} no encontrada en puertos")
    _, _, lib = found
    store.attached[lib.lib_id] = lib
    return lib


def detach_library(store: HP48PortStore, lib_id: int) -> bool:
    return store.attached.pop(int(lib_id), None) is not None


def attached_library_titles(store: HP48PortStore) -> List[str]:
    return [lib.title for lib in store.attached.values()]


def get_attached_by_title(store: HP48PortStore, title: str) -> Optional[HP48Library]:
    for lib in store.attached.values():
        if lib.title == title:
            return lib
    return None


def archive_home(root: HP48Directory) -> HP48Directory:
    return copy.deepcopy(root)


def restore_home(backup: Any) -> HP48Directory:
    if not isinstance(backup, HP48Directory):
        raise ValueError("El objeto de respaldo no es un directorio HOME valido")
    return copy.deepcopy(backup)
