# =========================================================
# pyRRPN - Cargador/escritor de config de módulos
# Archivo: gui/config_loader.py
# =========================================================

import json
import sys
from pathlib import Path


def _base_dir() -> Path:
    """Devuelve el directorio base de la app (compatible con PyInstaller)."""
    if getattr(sys, "frozen", False):
        # Ejecutándose como .exe de PyInstaller:
        # sys._MEIPASS = dist/pyRRPN/_internal
        # El config se incluye dentro de _internal/ vía --add-data
        return Path(sys._MEIPASS)
    # Ejecutándose como script: raíz del proyecto
    return Path(__file__).parent.parent


CONFIG_PATH = _base_dir() / "config" / "pymodules.json"

DEFAULT_CONFIG = {
    "enabled": ["PyMATH"],
    "disabled": [],
    "quiet": False,
    "vfd": {"enabled": True, "port": "COM3", "baud": 9600},
    "gui": "bmp",
    "matrix_menu": False,
}


def ensure_config():
    """Si config/pymodules.json no existe, lo crea con DEFAULT_CONFIG."""
    if CONFIG_PATH.exists():
        return False

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_CONFIG, f, indent=2, ensure_ascii=False)
    print(f"✓ Config creada: {CONFIG_PATH}")
    return True


def _merge_vfd(cfg: dict) -> dict:
    """Normaliza la sección vfd con defaults (para configs viejas sin vfd)."""
    vfd = cfg.get("vfd", {}) or {}
    return {
        "enabled": bool(vfd.get("enabled", True)),
        "port": str(vfd.get("port", "COM3")),
        "baud": int(vfd.get("baud", 9600)),
    }


def load_config():
    ensure_config()
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return {
            "enabled": list(data.get("enabled", [])),
            "disabled": list(data.get("disabled", [])),
            "quiet": bool(data.get("quiet", False)),
            "vfd": _merge_vfd(data),
            "gui": str(data.get("gui", "bmp")),
            "matrix_menu": bool(data.get("matrix_menu", False)),   # ← NUEVO
        }
    except Exception as e:
        print(f"⚠️  Error leyendo {CONFIG_PATH}: {e}, usando default")
        return dict(DEFAULT_CONFIG)


def save_config(enabled, disabled=None, quiet=False, vfd=None, gui="bmp", matrix_menu=False):   # ← NUEVO param
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(
            {
                "enabled": list(enabled),
                "disabled": list(disabled or []),
                "quiet": bool(quiet),
                "vfd": _merge_vfd({"vfd": vfd or {}}),
                "gui": str(gui),
                "matrix_menu": bool(matrix_menu),                    # ← NUEVO
            },
            f,
            indent=2,
            ensure_ascii=False,
        )
    print(f"✓ Config guardada: {CONFIG_PATH}")
