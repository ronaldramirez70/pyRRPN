# =========================================================
# pyRRPN - Registro de puentes
# Archivo: core/bridges/__init__.py
# =========================================================

from core.bridges.base_bridge import BaseBridge
from core.bridges.math_bridge import MathBridge

AVAILABLE_BRIDGES = {
    "PyMATH": MathBridge,
}

__all__ = ["BaseBridge", "MathBridge", "AVAILABLE_BRIDGES"]
