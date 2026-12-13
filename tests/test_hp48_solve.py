import math
import unittest

from core.hp48_objects import HP48Complex
from core.hp48_solve import (
    numeric_root,
    poly_eval,
    poly_from_roots,
    poly_roots,
    sym_isol,
    sym_quad,
)


class TestHP48Solve(unittest.TestCase):
    def test_poly_roots_coef_and_eval(self):
        roots = sorted(poly_roots([1.0, -5.0, 6.0]))
        self.assertAlmostEqual(roots[0], 2.0)
        self.assertAlmostEqual(roots[1], 3.0)

        cplx_roots = poly_roots([1.0, 0.0, 1.0])
        self.assertEqual(len(cplx_roots), 2)
        self.assertTrue(all(isinstance(r, HP48Complex) for r in cplx_roots))

        coeffs = poly_from_roots([2.0, 3.0])
        self.assertEqual(len(coeffs), 3)
        self.assertAlmostEqual(coeffs[0], 1.0)
        self.assertAlmostEqual(coeffs[1], -5.0)
        self.assertAlmostEqual(coeffs[2], 6.0)

        self.assertAlmostEqual(poly_eval([1.0, 0.0, -4.0], 3.0), 5.0)

    def test_numeric_root(self):
        r = numeric_root("X^2 - 2", "X", 1.0)
        self.assertAlmostEqual(r, math.sqrt(2.0), places=7)

        r_br = numeric_root("X^2 - 9 = 0", "X", [0.0, 5.0])
        self.assertAlmostEqual(r_br, 3.0, places=7)

    def test_isol_and_quad(self):
        iso = sym_isol("2*X + Y - 6 = 0", "X")
        self.assertEqual(iso, ["X=3 - Y/2"])
        q = sym_quad("X^2 + 2*X - 3", "X")
        self.assertEqual(set(q), {"-3", "1"})


if __name__ == "__main__":
    unittest.main()
