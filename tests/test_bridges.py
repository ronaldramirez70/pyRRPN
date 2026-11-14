# =========================================================
# pyRRPN - Tests de infraestructura de puentes
# Archivo: tests/test_bridges.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.bridges import AVAILABLE_BRIDGES
from core.bridges.base_bridge import BaseBridge


class FakeWindow:
    pass


class TestBridgesInfrastructure(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_available_bridges_es_dict(self):
        self.assertIsInstance(AVAILABLE_BRIDGES, dict)
        self.assertGreater(len(AVAILABLE_BRIDGES), 0)

    def test_todos_heredan_de_base_bridge(self):
        for name, cls in AVAILABLE_BRIDGES.items():
            self.assertTrue(
                issubclass(cls, BaseBridge),
                f"{name} no hereda de BaseBridge",
            )

    def test_todos_tienen_name_y_requires(self):
        for name, cls in AVAILABLE_BRIDGES.items():
            self.assertTrue(hasattr(cls, "NAME"), f"{name} no tiene NAME")
            self.assertTrue(hasattr(cls, "requires"), f"{name} no tiene requires")
            inst = cls(FakeWindow())
            self.assertIsInstance(inst.requires(), list)
            self.assertIsInstance(inst.available(), bool)
            self.assertEqual(inst.NAME, name)

    def test_mainwindow_carga_bridges(self):
        from gui.mainwindow import MainWindow
        from core.modules.math_module import PyMATH
        w = MainWindow(pymodules={"PyMATH": PyMATH})
        try:
            self.assertIsInstance(w.bridges, dict)
            self.assertIsInstance(w.bridges_available, dict)
            self.assertEqual(set(w.bridges.keys()), set(AVAILABLE_BRIDGES.keys()))
            self.assertEqual(set(w.bridges_available.keys()), set(AVAILABLE_BRIDGES.keys()))
        finally:
            w.close()


if __name__ == "__main__":
    unittest.main()
