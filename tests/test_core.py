import unittest
import math
from core.stack import Stack
from core.operators import OPERATORS


class TestStack(unittest.TestCase):

    def setUp(self):
        self.s = Stack()

    def test_push_lift(self):
        self.s.push(1)
        self.s.push(2)
        self.s.push(3)
        self.s.push(4)
        self.assertEqual((self.s.X, self.s.Y, self.s.Z, self.s.T), (4, 3, 2, 1))
        self.s.push(5)
        self.assertEqual((self.s.X, self.s.Y, self.s.Z, self.s.T), (5, 4, 3, 2))

    def test_binary_op(self):
        self.s.push(2)
        self.s.push(3)
        self.s.binary_op(OPERATORS["+"])
        self.assertEqual(self.s.X, 5)
        self.assertEqual(self.s.lastx, 3)  # X anterior

    def test_swap(self):
        self.s.push(2)
        self.s.push(3)
        self.s.swap()
        self.assertEqual((self.s.X, self.s.Y), (2, 3))

    def test_drop(self):
        self.s.push(1)
        self.s.push(2)
        self.s.push(3)   # T=0, Z=1, Y=2, X=3
        self.s.drop()
        self.assertEqual((self.s.X, self.s.Y, self.s.Z, self.s.T), (2, 1, 0, 0))

    def test_dup(self):
        self.s.push(5)
        self.s.dup()
        self.assertEqual((self.s.X, self.s.Y), (5, 5))

    def test_last_x(self):
        self.s.lastx = 42
        self.s.last_x()
        self.assertEqual(self.s.X, 42)

    def test_lastx_after_binary(self):
        self.s.push(2)
        self.s.push(3)
        self.s.binary_op(OPERATORS["+"])
        self.assertEqual(self.s.X, 5)
        self.assertEqual(self.s.lastx, 3)
        self.s.last_x()
        self.assertEqual(self.s.X, 3)
        self.assertEqual(self.s.Y, 5)


class TestOperators(unittest.TestCase):

    def test_binarios(self):
        self.assertEqual(OPERATORS["+"](2, 3), 5)
        self.assertEqual(OPERATORS["-"](8, 3), 5)
        self.assertEqual(OPERATORS["*"](4, 5), 20)
        self.assertEqual(OPERATORS["/"](20, 4), 5)
        self.assertEqual(OPERATORS["/"](1, 0), float("inf"))
        self.assertEqual(OPERATORS["pow"](2, 3), 8)

    def test_unarios_normales(self):
        self.assertAlmostEqual(OPERATORS["sqrt"](9), 3)
        self.assertAlmostEqual(OPERATORS["inv"](4), 0.25)
        self.assertAlmostEqual(OPERATORS["log"](100), 2)
        self.assertAlmostEqual(OPERATORS["ln"](math.e), 1)
        self.assertAlmostEqual(OPERATORS["sin"](0), 0)
        self.assertAlmostEqual(OPERATORS["cos"](0), 1)
        self.assertAlmostEqual(OPERATORS["square"](3), 9)
        self.assertAlmostEqual(OPERATORS["exp10"](2), 100)

    def test_unarios_limite(self):
        self.assertTrue(math.isnan(OPERATORS["sqrt"](-1)))
        self.assertTrue(math.isnan(OPERATORS["log"](0)))
        self.assertTrue(math.isnan(OPERATORS["log"](-1)))
        self.assertTrue(math.isnan(OPERATORS["ln"](0)))
        self.assertTrue(math.isinf(OPERATORS["inv"](0)))
        self.assertTrue(math.isnan(OPERATORS["asin"](2)))
        self.assertTrue(math.isnan(OPERATORS["acos"](2)))
        self.assertTrue(math.isinf(OPERATORS["tan"](math.pi / 2)))
        self.assertTrue(math.isinf(OPERATORS["pow"](0, -1)))
        self.assertTrue(math.isinf(OPERATORS["exp"](1000)))


if __name__ == "__main__":
    unittest.main()
