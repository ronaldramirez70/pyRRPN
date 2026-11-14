# =========================================================
# pyRRPN - Test de XEQ CATALOG (Fase 8)
# Archivo: tests/test_catalog.py
# =========================================================

import io
import os
import sys
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow           # ← verificar
from core.modules.math_module import PyMATH     # ← verificar


class TestCatalog(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})   # ← verificar
        self.pymath = self.w.pymodules["PyMATH"]
    
    def tearDown(self):
        self.w.close()

    def _capture(self, fn):
        old = sys.stdout
        sys.stdout = buf = io.StringIO()
        try:
            fn()
        finally:
            sys.stdout = old
        return buf.getvalue()

    def test_catalog_con_matrices_y_regs(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.matrix_regs[1] = "M0"
        out = self._capture(self.w.catalog_pymodules)

        # Verifica categorías
        self.assertIn("PyMATH", out)
        self.assertIn("Aritmética:", out)
        self.assertIn("Matrices:", out)

        # Verifica comandos clave
        self.assertIn("DET", out)
        self.assertIn("SIMEQ", out)
        self.assertIn("MSTO", out)

        # Verifica estado de matrices y regs
        self.assertIn("M0 (2x2)", out)
        self.assertIn("reg 01 → M0", out)


if __name__ == "__main__":
    unittest.main()
