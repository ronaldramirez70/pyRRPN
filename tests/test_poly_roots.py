# =========================================================
# pyRRPN - Tests de POLY y ROOTS
# Archivo: tests/test_poly_roots.py
# =========================================================

import unittest

from tests.test_output_sequence import make_math_with_bridge


class TestPoly(unittest.TestCase):

    def test_poly_cuadratica_raices_reales(self):
        """x² - 5x + 6 = 0 → raíces 2 y 3."""
        m = make_math_with_bridge()
        m.poly()
        m._pending_input(2.0)    # grado 2
        m._pending_input(1.0)    # a2
        m._pending_input(-5.0)   # a1
        m._pending_input(6.0)    # a0
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["r1", "r2"])
        vals = sorted(m.output_state["values"])
        self.assertAlmostEqual(vals[0], 2.0, places=6)
        self.assertAlmostEqual(vals[1], 3.0, places=6)

    def test_poly_avanza_con_rs(self):
        m = make_math_with_bridge()
        m.poly()
        m._pending_input(2.0)
        m._pending_input(1.0)
        m._pending_input(-5.0)
        m._pending_input(6.0)
        self.assertEqual(m.output_state["index"], 0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)

    def test_poly_guarda_coeffs_para_roots(self):
        m = make_math_with_bridge()
        m.poly()
        m._pending_input(2.0)
        m._pending_input(1.0)
        m._pending_input(-5.0)
        m._pending_input(6.0)
        self.assertEqual(m.poly_coeffs, [1.0, -5.0, 6.0])


class TestRoots(unittest.TestCase):

    def test_roots_filtra_intervalo(self):
        """x² - 5x + 6, raíces 2 y 3; intervalo [2.5, 4] → solo 3."""
        m = make_math_with_bridge()
        # Cargar polinomio primero
        m.poly()
        m._pending_input(2.0)
        m._pending_input(1.0)
        m._pending_input(-5.0)
        m._pending_input(6.0)
        # Ahora ROOTS
        m.roots()
        m._pending_input(2.5)   # A
        m._pending_input(4.0)   # B
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(len(m.output_state["values"]), 1)
        self.assertAlmostEqual(m.output_state["values"][0], 3.0, places=6)

    def test_roots_sin_polinomio(self):
        m = make_math_with_bridge()
        m.roots()
        self.assertIsNone(m._pending)   # error, no hay polinomio
