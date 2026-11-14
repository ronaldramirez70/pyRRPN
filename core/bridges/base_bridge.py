# =========================================================
# pyRRPN - BaseBridge
# Archivo: core/bridges/base_bridge.py
# =========================================================

class BaseBridge:

    NAME = "BASE"
    VERSION = "1.0"

    def __init__(self, main_window):
        self.w = main_window

    def requires(self):
        """Lista de dependencias externas (nombres de módulos importables)."""
        return []

    def available(self):
        """True si todas las dependencias de requires() están instaladas."""
        import importlib
        for mod in self.requires():
            try:
                importlib.import_module(mod)
            except ImportError:
                return False
        return True

    def __repr__(self):
        return f"<{type(self).__name__} {self.NAME} disponible={self.available()}>"
