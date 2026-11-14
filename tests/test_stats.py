"""
pyRRPN — Tests puros de core/stats.py (sin GUI).

Archivo: tests/test_stats.py
version: 1.0
Fase: 21

Verifica:
    - add(x, y) actualiza los 6 registros correctamente.
    - sub(x, y) desacumula.
    - mean_x / mean_y con n > 0.
    - sdev_x / sdev_y (desviación muestral) con n ≥ 2.
    - linear_regression devuelve (m, b) exactos para y = mx + b.
    - correlation devuelve 1.0 para datos perfectamente lineales.
    - set_base(10) mueve el bloque y limpia.
    - reset() limpia los 6 registros.

No depende de la GUI ni de MainWindow.
"""

import unittest
from core.stats import StatsBlock


class TestStatsBlock(unittest.TestCase):
    def setUp(self):
        self.s = StatsBlock()

    def test_add_un_par(self):
        self.s.add(2.0, 3.0)
        self.assertEqual(self.s.n, 1)
        self.assertEqual(self.s.registers[2], 2.0)
        self.assertEqual(self.s.registers[3], 4.0)
        self.assertEqual(self.s.registers[4], 3.0)
        self.assertEqual(self.s.registers[5], 9.0)
        self.assertEqual(self.s.registers[6], 6.0)

    def test_add_varios_y_mean(self):
        for x, y in [(1, 2), (2, 3), (3, 5), (4, 7), (5, 11)]:
            self.s.add(float(x), float(y))
        self.assertEqual(self.s.n, 5)
        self.assertAlmostEqual(self.s.mean_x(), 3.0)
        self.assertAlmostEqual(self.s.mean_y(), 5.6)

    def test_sub(self):
        self.s.add(2.0, 3.0)
        self.s.sub(2.0, 3.0)
        self.assertEqual(self.s.n, 0)
        for r in range(1, 7):
            self.assertEqual(self.s.registers[r], 0.0)

    def test_sdev(self):
        for x in [2, 4, 4, 4, 5, 5, 7, 9]:
            self.s.add(float(x), 0.0)
        self.assertAlmostEqual(self.s.sdev_x(), 2.13809, places=4)

    def test_regresion_lineal(self):
        for x in [1, 2, 3, 4, 5]:
            self.s.add(float(x), 2.0 * x + 1.0)
        m, b = self.s.linear_regression()
        self.assertAlmostEqual(m, 2.0, places=6)
        self.assertAlmostEqual(b, 1.0, places=6)
        self.assertAlmostEqual(self.s.correlation(), 1.0, places=6)

    def test_sreg_mueve_bloque(self):
        self.s.add(1.0, 1.0)
        self.s.set_base(10)
        self.assertEqual(self.s.n, 0)
        self.s.add(2.0, 2.0)
        self.assertEqual(self.s.registers[10], 1.0)
        self.assertEqual(self.s.registers[11], 2.0)

    def test_reset(self):
        self.s.add(1.0, 2.0)
        self.s.reset()
        self.assertEqual(self.s.n, 0)
        for r in range(1, 7):
            self.assertEqual(self.s.registers[r], 0.0)

    def test_mean_sin_datos(self):
        import math
        self.assertTrue(math.isnan(self.s.mean_x()))
        self.assertTrue(math.isnan(self.s.mean_y()))


if __name__ == "__main__":
    unittest.main()
