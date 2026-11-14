# =========================================================
# pyRRPN - Tests de MSOLVE y SIMEQ (Fase 7)
# Archivo: tests/test_matrix_solve.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow           # ← verificar
from core.modules.math_module import PyMATH     # ← verificar


class TestMatrixSolve(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})   # ← verificar
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    # ---- MSOLVE ----

    def test_msolve_2x2(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[2, 3], [4, 5]], name="M0")
        self.pymath.matrices["M1"] = Matrix(2, 1, [[8], [14]], name="M1")
        self.pymath.msolve()
        self.pymath._pending_input(0.0)  # A=M0
        self.pymath._pending_input(1.0)  # b=M1
        self.assertAlmostEqual(self.w.stack.X, 1.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0)

    def test_msolve_3x3(self):
        from core.matrix import Matrix
        A = [[1, 1, 1], [0, 2, 5], [2, 5, -1]]
        self.pymath.matrices["M0"] = Matrix(3, 3, A, name="M0")
        self.pymath.matrices["M1"] = Matrix(3, 1, [[6], [19], [9]], name="M1")  # ← corregido
        self.pymath.msolve()
        self.pymath._pending_input(0.0)
        self.pymath._pending_input(1.0)
        self.assertAlmostEqual(self.w.stack.X, 1.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.Z, 3.0)

    def test_msolve_dimensiones_incompatibles(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(3, 3, [[1, 0, 0], [0, 1, 0], [0, 0, 1]], name="M0")
        self.pymath.matrices["M1"] = Matrix(2, 1, [[1], [2]], name="M1")
        self.pymath.msolve()
        self.pymath._pending_input(0.0)
        self.pymath._pending_input(1.0)
        self.assertIsNone(self.pymath._pending)

    def test_msolve_singular(self):
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [2, 4]], name="M0")
        self.pymath.matrices["M1"] = Matrix(2, 1, [[3], [6]], name="M1")
        self.pymath.msolve()
        self.pymath._pending_input(0.0)
        self.pymath._pending_input(1.0)
        self.assertTrue(self.w.stack.X != self.w.stack.X)  # nan != nan

    # ---- SIMEQ ----

    def test_simeq_2x2(self):
        self.pymath.simeq()
        self.pymath._pending_input(2.0)   # N=2
        self.pymath._pending_input(2.0)   # a11
        self.pymath._pending_input(3.0)   # a12
        self.pymath._pending_input(4.0)   # a21
        self.pymath._pending_input(5.0)   # a22
        self.pymath._pending_input(8.0)   # b1
        self.pymath._pending_input(14.0)  # b2
        self.assertAlmostEqual(self.w.stack.X, 1.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0)

    def test_simeq_3x3(self):
        self.pymath.simeq()
        self.pymath._pending_input(3.0)   # N=3
        for v in [1, 1, 1, 0, 2, 5, 2, 5, -1]:
            self.pymath._pending_input(float(v))
        for v in [6, 19, 9]:             # ← corregido
            self.pymath._pending_input(float(v))
        self.assertAlmostEqual(self.w.stack.X, 1.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.Z, 3.0)

    def test_simeq_singular(self):
        self.pymath.simeq()
        self.pymath._pending_input(2.0)   # N=2
        for v in [1, 2, 2, 4]:
            self.pymath._pending_input(float(v))
        for v in [3, 6]:
            self.pymath._pending_input(float(v))
        self.assertTrue(self.w.stack.X != self.w.stack.X)  # nan


if __name__ == "__main__":
    unittest.main()
