# =========================================================
# pyRRPN - Tests de TRANS (transformación de coordenadas 2D)
# Archivo: tests/test_trans.py
# =========================================================

import math
import unittest

from tests.test_output_sequence import make_math_with_bridge


class TestTrans(unittest.TestCase):

    def _run(self, m, x0, y0, a, x, y):
        m.trans()
        m._pending_input(float(x0))
        m._pending_input(float(y0))
        m._pending_input(float(a))
        m._pending_input(float(x))
        m._pending_input(float(y))

    def test_trans_rotacion_90_origen_0(self):
        """(1,0) rotado 90° con origen (0,0) → (0,1)."""
        m = make_math_with_bridge()
        self._run(m, 0, 0, 90, 1, 0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["X'", "Y'"])
        self.assertAlmostEqual(m.output_state["values"][0], 0.0, places=6)
        self.assertAlmostEqual(m.output_state["values"][1], 1.0, places=6)

    def test_trans_rotacion_0_traslacion(self):
        """(2,3) sin rotación con origen (10,20) → (12,23)."""
        m = make_math_with_bridge()
        self._run(m, 10, 20, 0, 2, 3)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertAlmostEqual(m.output_state["values"][0], 12.0, places=6)
        self.assertAlmostEqual(m.output_state["values"][1], 23.0, places=6)

    def test_trans_rotacion_90_traslacion(self):
        """(1,0) rotado 90° con origen (5,7) → (5,8)."""
        m = make_math_with_bridge()
        self._run(m, 5, 7, 90, 1, 0)
        self.assertAlmostEqual(m.output_state["values"][0], 5.0, places=6)
        self.assertAlmostEqual(m.output_state["values"][1], 8.0, places=6)

    def test_trans_avanza_con_rs(self):
        """Tras mostrar X', R/S debe avanzar a Y'."""
        m = make_math_with_bridge()
        self._run(m, 0, 0, 90, 1, 0)
        self.assertEqual(m.output_state["index"], 0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)
        # Verificar Y' = 1
        self.assertAlmostEqual(m.output_state["values"][1], 1.0, places=6)
        # Siguiente R/S → fin
        m._next_output()
        self.assertIsNone(m._pending)
        self.assertIsNone(m.output_state)

    def test_trans_180_grados(self):
        """(1,1) rotado 180° con origen (0,0) → (-1,-1)."""
        m = make_math_with_bridge()
        self._run(m, 0, 0, 180, 1, 1)
        self.assertAlmostEqual(m.output_state["values"][0], -1.0, places=6)
        self.assertAlmostEqual(m.output_state["values"][1], -1.0, places=6)


if __name__ == "__main__":
    unittest.main()
