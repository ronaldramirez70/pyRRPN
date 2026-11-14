# =========================================================
# pyRRPN - Registro de PyModules (auto-discovery + fallback)
# Archivo: core/modules/__init__.py
# =========================================================

import importlib
import sys
from pathlib import Path

from core.modules.base import PyModule


# Lista estática de módulos conocidos (fallback para PyInstaller).
# Si agregás un nuevo *_module.py, agregalo acá también.
KNOWN_MODULES = [
    "core.modules.math_module",
]


def _discover_from_fs():
    """Escanea core/modules/*_module.py (funciona en desarrollo)."""
    modules = {}
    package_dir = Path(__file__).parent

    for path in package_dir.glob("*_module.py"):
        module_name = f"core.modules.{path.stem}"
        try:
            mod = importlib.import_module(module_name)
        except Exception as e:
            print(f"⚠️  No se pudo importar {module_name}: {e}")
            continue

        for attr_name in dir(mod):
            attr = getattr(mod, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, PyModule)
                and attr is not PyModule
                and getattr(attr, "NAME", None)
                and attr.NAME != "BASE"
            ):
                modules[attr.NAME] = attr

    return modules


def _discover_from_list():
    """Carga módulos desde KNOWN_MODULES (fallback para .exe)."""
    modules = {}
    for module_name in KNOWN_MODULES:
        try:
            mod = importlib.import_module(module_name)
        except Exception as e:
            print(f"⚠️  No se pudo importar {module_name}: {e}")
            continue

        for attr_name in dir(mod):
            attr = getattr(mod, attr_name)
            if (
                isinstance(attr, type)
                and issubclass(attr, PyModule)
                and attr is not PyModule
                and getattr(attr, "NAME", None)
                and attr.NAME != "BASE"
            ):
                modules[attr.NAME] = attr

    return modules


def discover_pymodules():
    """Descubre PyModules. En .exe usa KNOWN_MODULES como fallback."""
    if getattr(sys, "frozen", False):
        # Ejecutándose como .exe de PyInstaller:
        # glob no encuentra archivos, usar lista estática
        print("PyModules: usando fallback estático (frozen)")
        return _discover_from_list()

    # Desarrollo: escanear filesystem
    return _discover_from_fs()


AVAILABLE_PYMODULES = discover_pymodules()
