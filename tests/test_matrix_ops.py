# =========================================================
# pyRRPN - Tests de operaciones matriciales (Fase 6)
# Archivo: tests/test_matrix_ops.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow           # ← verificar
from core.modules.math_module import PyMATH     # ← verificar


class TestMatrixOps(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})   # ← verificar
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def _make_m0(self, data):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, data, name="M0")

    def test_mdet(self):
        self._make_m0([[1, 2], [3, 4]])
        self.pymath.mdet()
        self.pymath._pending_input(0.0)
        self.assertAlmostEqual(self.w.stack.X, -2.0)

    def test_minv_2x2(self):
        self._make_m0([[1, 2], [3, 4]])
        self.pymath.minv()
        self.pymath._pending_input(0.0)
        self.assertAlmostEqual(self.w.stack.X, -2.0)
        self.assertAlmostEqual(self.w.stack.Y, 1.0)
        self.assertAlmostEqual(self.w.stack.Z, 1.5)
        self.assertAlmostEqual(self.w.stack.T, -0.5)

    def test_madd(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.matrices["M1"] = Matrix(2, 2, [[5, 6], [7, 8]], name="M1")
        self.pymath.madd()
        self.pymath._pending_input(0.0)
        self.pymath._pending_input(1.0)
        self.assertIn("M2", self.pymath.matrices)
        self.assertEqual(self.pymath.matrices["M2"].to_list(), [[6, 8], [10, 12]])

    def test_msub(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[5, 6], [7, 8]], name="M0")
        self.pymath.matrices["M1"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M1")
        self.pymath.msub()
        self.pymath._pending_input(0.0)
        self.pymath._pending_input(1.0)
        self.assertEqual(self.pymath.matrices["M2"].to_list(), [[4, 4], [4, 4]])

    def test_mmul(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.matrices["M1"] = Matrix(2, 2, [[5, 6], [7, 8]], name="M1")
        self.pymath.mmul()
        self.pymath._pending_input(0.0)
        self.pymath._pending_input(1.0)
        self.assertEqual(self.pymath.matrices["M2"].to_list(), [[19, 22], [43, 50]])

    def test_mtrn(self):
        self._make_m0([[1, 2], [3, 4]])
        self.pymath.mtrn()
        self.pymath._pending_input(0.0)
        self.assertEqual(self.pymath.matrices["M1"].to_list(), [[1, 3], [2, 4]])


if __name__ == "__main__":
    unittest.main()
