"""Pruebas unitarias para core/hp48_prob.py."""

import unittest

from core.hp48_prob import HP48RNG, comb, perm, utpc, utpf, utpn, utpt


class TestHP48Prob(unittest.TestCase):
    def test_comb_and_perm(self):
        self.assertEqual(comb(5, 2), 10.0)
        self.assertEqual(perm(5, 2), 20.0)
        self.assertEqual(comb(5, 6), 0.0)
        with self.assertRaises(ValueError):
            comb(-1, 2)

    def test_rng_seed_reproducible(self):
        rng = HP48RNG()
        rng.rdz(42.0)
        a = rng.rand()
        rng.rdz(42.0)
        b = rng.rand()
        self.assertEqual(a, b)
        self.assertTrue(0.0 <= a < 1.0)

    def test_upper_tail_distributions(self):
        # Normal estandar
        self.assertAlmostEqual(utpn(0.0, 1.0, 0.0), 0.5, places=10)
        self.assertAlmostEqual(utpn(0.0, 1.0, 1.95996398454), 0.025, places=6)
        # Chi-cuadrado df=2: P(X > x) = exp(-x/2)
        self.assertAlmostEqual(utpc(2.0, 4.0), 0.135335283237, places=7)
        # t-Student df=1 (Cauchy): P(T > 1) = 0.25, P(T > -1) = 0.75
        self.assertAlmostEqual(utpt(1.0, 1.0), 0.25, places=7)
        self.assertAlmostEqual(utpt(1.0, -1.0), 0.75, places=7)
        # F(2, 2): P(F > 1) = 0.5
        self.assertAlmostEqual(utpf(2.0, 2.0, 1.0), 0.5, places=7)


if __name__ == "__main__":
    unittest.main()
