# =========================================================
# pyRRPN - Tests de MSTO, MRCL, MLIST (Fase 5)
# Archivo: tests/test_matrix_io.py
# =========================================================

import io
import os
import sys
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow           # ← verificar
from core.modules.math_module import PyMATH     # ← verificar

class TestMatrixIO(unittest.TestCase):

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

    # ---- MSTO ----

    def test_msto_exito(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.msto()
        self.pymath._pending_input(0.0)   # M0
        self.pymath._pending_input(1.0)   # reg 1
        self.assertEqual(self.pymath.matrix_regs[1], "M0")

    def test_msto_matriz_no_existe(self):
        self.pymath.msto()
        self.pymath._pending_input(5.0)   # M5 (no existe)
        self.assertIsNone(self.pymath._pending)
        self.assertEqual(self.pymath.matrix_regs, {})

    # ---- MRCL ----

    def test_mrcl_exito(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.matrix_regs[1] = "M0"
        self.pymath.mrcl()
        self.pymath._pending_input(1.0)   # reg 1
        self.assertAlmostEqual(self.w.stack.X, 1.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.Z, 3.0)
        self.assertAlmostEqual(self.w.stack.T, 4.0)

    def test_mrcl_registro_vacio(self):
        self.w.stack.X = 42.0
        self.pymath.mrcl()
        self.pymath._pending_input(1.0)
        self.assertAlmostEqual(self.w.stack.X, 42.0)  # no toca stack

    # ---- MLIST ----

    def test_mlist_con_contenido(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.matrix_regs[1] = "M0"
        out = self._capture(self.pymath.mlist)
        self.assertIn("M0 (2x2)", out)
        self.assertIn("reg 01 → M0", out)


if __name__ == "__main__":
    unittest.main()
