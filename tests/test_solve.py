# =========================================================
# pyRRPN - Tests de SOLVE (brentq sobre polinomio)
# Archivo: tests/test_solve.py
# =========================================================

import unittest

from tests.test_output_sequence import make_math_with_bridge


class TestSolve(unittest.TestCase):

    def _cargar_poly(self, m, coeffs):
        """Carga un polinomio en m.poly_coeffs directamente."""
        m.poly_coeffs = list(coeffs)

    def test_solve_cuadratica_intervalo(self):
        """x² - 5x + 6, intervalo [1.5, 2.5] → raíz 2."""
        m = make_math_with_bridge()
        self._cargar_poly(m, [1.0, -5.0, 6.0])
        m.solve()
        m._pending_input(1.5)   # a
        m._pending_input(2.5)   # b
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["x"])
        self.assertAlmostEqual(m.output_state["values"][0], 2.0, places=6)

    def test_solve_otra_raiz(self):
        """x² - 5x + 6, intervalo [2.5, 3.5] → raíz 3."""
        m = make_math_with_bridge()
        self._cargar_poly(m, [1.0, -5.0, 6.0])
        m.solve()
        m._pending_input(2.5)
        m._pending_input(3.5)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertAlmostEqual(m.output_state["values"][0], 3.0, places=6)

    def test_solve_sin_polinomio(self):
        """SOLVE sin polinomio cargado → error, no OUTPUT."""
        m = make_math_with_bridge()
        m.poly_coeffs = None
        m.solve()
        self.assertIsNone(m._pending)

    def test_solve_sin_cambio_de_signo(self):
        """Intervalo donde f no cambia de signo → fallback o nan."""
        m = make_math_with_bridge()
        self._cargar_poly(m, [1.0, -5.0, 6.0])   # raíces en 2 y 3
        m.solve()
        m._pending_input(4.0)   # a (f(4)=2, positivo)
        m._pending_input(5.0)   # b (f(5)=6, positivo)
        # Sin cambio de signo, sin raíces en [4,5] → nan
        self.assertIsNone(m._pending)

    def test_solve_avanza_con_rs(self):
        """Un solo valor en OUTPUT, R/S avanza a fin."""
        m = make_math_with_bridge()
        self._cargar_poly(m, [1.0, -5.0, 6.0])
        m.solve()
        m._pending_input(1.5)
        m._pending_input(2.5)
        self.assertEqual(m.output_state["index"], 0)
        m._next_output()
        self.assertIsNone(m._pending)
        self.assertIsNone(m.output_state)
