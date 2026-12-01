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


if __name__ == "__main__":
    unittest.main()
