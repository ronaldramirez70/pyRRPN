"""Pruebas unitarias para core/hp48_transforms.py y Laplace en hp48_symbolic."""

import unittest

from core.hp48_objects import HP48Array, HP48Complex
from core.hp48_symbolic import sym_ilaplace, sym_laplace
from core.hp48_transforms import fft, ifft, vector_cross, vector_dot, vector_norm


class TestHP48Transforms(unittest.TestCase):
    def test_vector_dot_cross_norm(self):
        u = HP48Array([1.0, 2.0, 3.0])
        v = HP48Array([4.0, 5.0, 6.0])
        self.assertEqual(vector_dot(u, v), 32.0)

        i_vec = HP48Array([1.0, 0.0, 0.0])
        j_vec = HP48Array([0.0, 1.0, 0.0])
        self.assertEqual(vector_cross(i_vec, j_vec).rows, [0.0, 0.0, 1.0])
        self.assertAlmostEqual(vector_norm(HP48Array([3.0, 4.0])), 5.0, places=6)

    def test_fft_and_ifft_roundtrip(self):
        x = HP48Array([1.0, 0.0, 1.0, 0.0])
        xf = fft(x)
        self.assertEqual(xf.rows, [2.0, 0.0, 2.0, 0.0])
        xr = ifft(xf)
        self.assertEqual(xr.rows, [1.0, 0.0, 1.0, 0.0])

        # Longitud arbitraria (N=3)
        x3 = HP48Array([1.0, 2.0, 3.0])
        xr3 = ifft(fft(x3))
        for a, b in zip(xr3.rows, [1.0, 2.0, 3.0]):
            self.assertAlmostEqual(float(a), b, places=6)

    def test_laplace_and_ilaplace(self):
        l1 = sym_laplace("EXP(-2*T)")
        self.assertIn("S", l1)
        inv = sym_ilaplace("1/(S+2)")
        self.assertIn("EXP", inv)
        self.assertIn("T", inv)


if __name__ == "__main__":
    unittest.main()
