# =========================================================
# pyRRPN - Tests de MathBridge
# Archivo: tests/test_math_bridge.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from core.bridges.math_bridge import MathBridge
from core.matrix import Matrix


class FakeStack:
    X = Y = Z = T = 0.0


class FakeWindow:
    def __init__(self):
        self.stack = FakeStack()


class TestMathBridge(unittest.TestCase):

    def setUp(self):
        self.w = FakeWindow()
        self.bridge = MathBridge(self.w)

    def test_available(self):
        self.assertTrue(self.bridge.available())

    def test_det(self):
        A = Matrix(2, 2, [[1, 2], [3, 4]])
        self.assertAlmostEqual(self.bridge.det(A), -2.0)

    def test_inv(self):
        A = Matrix(2, 2, [[1, 2], [3, 4]])
        inv = self.bridge.inv(A)
        self.assertIsNotNone(inv)
        self.assertAlmostEqual(inv.get(0, 0), -2.0)
        self.assertAlmostEqual(inv.get(1, 1), -0.5)

    def test_solve(self):
        import numpy as np
        A = np.array([[2, 3], [4, 5]], dtype=float)
        b = np.array([8, 14], dtype=float)
        x = self.bridge.solve(A, b)
        self.assertIsNotNone(x)
        self.assertAlmostEqual(x[0], 1.0)
        self.assertAlmostEqual(x[1], 2.0)

    def test_solve_singular(self):
        import numpy as np
        A = np.array([[1, 2], [2, 4]], dtype=float)
        b = np.array([3, 6], dtype=float)
        x = self.bridge.solve(A, b)
        self.assertIsNone(x)


if __name__ == "__main__":
    unittest.main()
