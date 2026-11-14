# =========================================================
# pyRRPN - Tests de Matrix
# Archivo: tests/test_matrix.py
# =========================================================

import unittest

from core.matrix import Matrix


class TestMatrix(unittest.TestCase):

    def test_create_vacia(self):
        m = Matrix(2, 2)
        self.assertEqual(m.rows, 2)
        self.assertEqual(m.cols, 2)
        self.assertEqual(m.data, [[0.0, 0.0], [0.0, 0.0]])

    def test_create_con_datos(self):
        m = Matrix(2, 2, [[1.0, 2.0], [3.0, 4.0]])
        self.assertEqual(m.get(0, 0), 1.0)
        self.assertEqual(m.get(1, 1), 4.0)

    def test_set_get(self):
        m = Matrix(2, 2)
        m.set(0, 0, 5.0)
        m.set(1, 1, 3.0)
        self.assertEqual(m.get(0, 0), 5.0)
        self.assertEqual(m.get(1, 1), 3.0)

    def test_to_list(self):
        m = Matrix(2, 2, [[1.0, 2.0], [3.0, 4.0]])
        self.assertEqual(m.to_list(), [[1.0, 2.0], [3.0, 4.0]])

    def test_to_list_copia_independiente(self):
        m = Matrix(2, 2, [[1.0, 2.0], [3.0, 4.0]])
        copia = m.to_list()
        copia[0][0] = 99.0
        self.assertEqual(m.get(0, 0), 1.0)

    def test_name(self):
        m = Matrix(2, 2, name="M5")
        self.assertEqual(m.name, "M5")


if __name__ == "__main__":
    unittest.main()
