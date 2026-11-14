import unittest
from tests.test_output_sequence import make_math_with_bridge
from core.matrix import Matrix


class TestVcol(unittest.TestCase):

    def test_vcol_emite_output(self):
        m = make_math_with_bridge()
        m.matrices["M0"] = Matrix(3, 3, [
            [1, 2, 3], [4, 5, 6], [7, 8, 9]
        ], name="M0")
        m.vcol()
        m._pending_input(0.0)   # M0
        m._pending_input(2.0)   # columna 2
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["a12", "a22", "a32"])
        self.assertEqual(m.output_state["values"], [2.0, 5.0, 8.0])

    def test_vcol_columna_fuera_de_rango(self):
        m = make_math_with_bridge()
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.vcol()
        m._pending_input(0.0)
        m._pending_input(5.0)   # columna 5 inválida
        self.assertIsNone(m._pending)


class TestVmat(unittest.TestCase):

    def test_vmat_emite_output(self):
        m = make_math_with_bridge()
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.vmat()
        m._pending_input(0.0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["a11", "a12", "a21", "a22"])
        self.assertEqual(m.output_state["values"], [1.0, 2.0, 3.0, 4.0])

    def test_vmat_avanza_con_rs(self):
        m = make_math_with_bridge()
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.vmat()
        m._pending_input(0.0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)


class TestPvt(unittest.TestCase):

    def test_pvt_triangular_superior(self):
        m = make_math_with_bridge()
        m.matrices["M0"] = Matrix(2, 2, [[2, 1], [1, 3]], name="M0")
        m.pvt()
        m._pending_input(0.0)
        self.assertEqual(m._pending, "OUTPUT")
        # Triangular superior: a21 debe ser 0
        m0 = m.matrices["M0"]
        self.assertAlmostEqual(m0.get(1, 0), 0.0, places=9)
        # a11, a12, a22 no nulos
        self.assertAlmostEqual(m0.get(0, 0), 2.0, places=9)

    def test_pvt_singular(self):
        m = make_math_with_bridge()
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [2, 4]], name="M0")
        m.pvt()
        m._pending_input(0.0)
        self.assertIsNone(m._pending)   # sin OUTPUT por singular

    def test_pvt_intercambia_filas(self):
        m = make_math_with_bridge()
        # Pivote 0 en (0,0): debe intercambiar con fila 1
        m.matrices["M0"] = Matrix(2, 2, [[0, 1], [1, 0]], name="M0")
        m.pvt()
        m._pending_input(0.0)
        self.assertEqual(m._pending, "OUTPUT")
        m0 = m.matrices["M0"]
        # Tras pivotear: (0,0) != 0, (1,0) == 0
        self.assertNotAlmostEqual(m0.get(0, 0), 0.0)
        self.assertAlmostEqual(m0.get(1, 0), 0.0, places=9)


if __name__ == "__main__":
    unittest.main()
