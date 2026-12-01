# =========================================================
# pyRRPN - Tests puros de matrices complejas con NumPy (sin Qt)
# Archivo: tests/test_complex_matrix.py
# =========================================================

import unittest

from core.complex_matrix import (
    cmatrix_add,
    cmatrix_conjugate,
    cmatrix_det,
    cmatrix_hermitian,
    cmatrix_inv,
    cmatrix_mul,
    cmatrix_solve,
    cmatrix_sub,
    cmatrix_transpose,
)
from core.matrix import Matrix


class TestComplexMatrixCore(unittest.TestCase):
    def test_add_sub_mul(self):
        A = Matrix(2, 2, [[1 + 2j, 3], [0, -1j]], name="CM0")
        B = Matrix(2, 2, [[2 - 1j, 1j], [4, 2 + 1j]], name="CM1")

        S = cmatrix_add(A, B, "CM2")
        self.assertEqual(S.get(0, 0), 3 + 1j)
        self.assertEqual(S.get(1, 1), 2 + 0j)

        D = cmatrix_sub(A, B, "CM3")
        self.assertEqual(D.get(0, 0), -1 + 3j)
        self.assertEqual(D.get(1, 0), -4 + 0j)

        P = cmatrix_mul(A, B, "CM4")
        # (1+2j)*(2-1j) + 3*4 = (4+3j) + 12 = 16+3j
        self.assertAlmostEqual(P.get(0, 0), 16 + 3j)

    def test_det_and_inv(self):
        A = Matrix(2, 2, [[1 + 1j, 0], [0, 2 - 1j]], name="CM0")
        det = cmatrix_det(A)
        # (1+1j)*(2-1j) = 3 + 1j
        self.assertAlmostEqual(det, 3 + 1j)

        inv = cmatrix_inv(A, "CM1")
        self.assertIsNotNone(inv)
        ident = cmatrix_mul(A, inv, "I")
        self.assertAlmostEqual(ident.get(0, 0), 1 + 0j)
        self.assertAlmostEqual(ident.get(0, 1), 0 + 0j)
        self.assertAlmostEqual(ident.get(1, 0), 0 + 0j)
        self.assertAlmostEqual(ident.get(1, 1), 1 + 0j)

    def test_singular_returns_none(self):
        S = Matrix(2, 2, [[1 + 1j, 2 + 2j], [2 + 2j, 4 + 4j]], name="CM0")
        self.assertIsNone(cmatrix_inv(S, "CM1"))

    def test_solve_complex_system(self):
        A = Matrix(2, 2, [[2 + 1j, 1], [1j, 3 - 1j]], name="CM0")
        z_true = Matrix(2, 1, [[1 - 2j], [3 + 1j]], name="Z")
        B = cmatrix_mul(A, z_true, "B")

        sol = cmatrix_solve(A, B, "SOL")
        self.assertIsNotNone(sol)
        self.assertEqual((sol.rows, sol.cols), (2, 1))
        self.assertAlmostEqual(sol.get(0, 0), 1 - 2j)
        self.assertAlmostEqual(sol.get(1, 0), 3 + 1j)

    def test_transpose_hermitian_conjugate(self):
        A = Matrix(2, 2, [[1 + 2j, 3 - 4j], [5j, 6]], name="CM0")
        T = cmatrix_transpose(A, "T")
        self.assertEqual(T.get(0, 1), 5j)
        self.assertEqual(T.get(1, 0), 3 - 4j)

        H = cmatrix_hermitian(A, "H")
        self.assertEqual(H.get(0, 0), 1 - 2j)
        self.assertEqual(H.get(0, 1), -5j)
        self.assertEqual(H.get(1, 0), 3 + 4j)

        C = cmatrix_conjugate(A, "C")
        self.assertEqual(C.get(0, 0), 1 - 2j)
        self.assertEqual(C.get(0, 1), 3 + 4j)

    def test_incompatible_dimensions_raise_value_error(self):
        A = Matrix(2, 3)
        B = Matrix(2, 2)
        with self.assertRaises(ValueError):
            cmatrix_add(A, B)
        with self.assertRaises(ValueError):
            cmatrix_det(A)

class TestComplexMatrixPyMath(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from core.modules.math_module import PyMATH
        from gui.mainwindow import MainWindow
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.m = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def _feed(self, *vals):
        for v in vals:
            self.m._pending_input(v)

    def test_cmatrix_cmdet_cminv_and_cmsolve(self):
        # Crear CM0 = [[1+1j, 0], [0, 2-1j]] usando flujo HP (imag ENTER real R/S)
        self.m.cmatrix()
        self._feed(2)
        self._feed(1 + 1j, 0 + 0j, 0 + 0j, 2 - 1j)
        self.assertIn("CM0", self.m.cmatrices)
        self.assertEqual(self.m.cmatrices["CM0"].get(0, 0), 1 + 1j)

        # CMDET CM0 -> (1+1j)*(2-1j) = 3 + 1j en pila (X=real, Y=imag)
        self.m.cmdet()
        self._feed(0)
        self.assertAlmostEqual(self.w.stack.X, 3.0)
        self.assertAlmostEqual(self.w.stack.Y, 1.0)

        # CMINV CM0 -> CM1
        self.m.cminv()
        self._feed(0)
        self.assertIn("CM1", self.m.cmatrices)
        self.assertEqual(self.m._pending, "OUTPUT")
        self.m._pending = None

        # CMVEC CM2 = [[1+0j], [0+1j]] y CMSOLVE CM0 * z = CM2 -> CM3
        self.m.cmvec()
        self._feed(2, 1 + 0j, 0 + 1j)
        self.m.cmsolve()
        self._feed(0, 2)
        self.assertIn("CM3", self.m.cmatrices)
        self.assertAlmostEqual(self.m.cmatrices["CM3"].get(0, 0), 1 / (1 + 1j))
        self.assertAlmostEqual(self.m.cmatrices["CM3"].get(1, 0), 1j / (2 - 1j))

    def test_cmatrix_keyboard_hp_stack_entry(self):
        # 2 ENTER (N=2), luego 1 ENTER 1 R/S -> 1+1j, etc.
        self.m.cmatrix()
        for k in ("tecla73", "tecla41"):  # 2 ENTER
            self.w.press_key(k)
        self.assertEqual(self.w.display.text(), "z11?")

        # 1 ENTER 1 R/S -> z11 = 1 + 1j
        for k in ("tecla72", "tecla41", "tecla72", "tecla84"):
            self.w.press_key(k)
        # 0 ENTER 0 R/S -> z12 = 0
        for k in ("tecla82", "tecla41", "tecla82", "tecla84"):
            self.w.press_key(k)
        # 0 ENTER 0 R/S -> z21 = 0
        for k in ("tecla82", "tecla41", "tecla82", "tecla84"):
            self.w.press_key(k)
        # -1 ENTER 2 R/S -> z22 = 2 - 1j
        for k in ("tecla72", "tecla42", "tecla41", "tecla73", "tecla84"):
            self.w.press_key(k)

        self.assertIn("CM0", self.m.cmatrices)
        self.assertEqual(self.m.cmatrices["CM0"].get(0, 0), 1 + 1j)
        self.assertEqual(self.m.cmatrices["CM0"].get(1, 1), 2 - 1j)
if __name__ == "__main__":
    unittest.main()
