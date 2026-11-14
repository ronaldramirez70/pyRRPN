"""
tests/test_stack.py — Tests de core/stack.py (Fase 17.1)
========================================================

Cubre strings en el stack. Sin PySide6.

Ejecutar:
    python -m unittest tests.test_stack -v
"""

import unittest

from core.stack import Stack


class TestStackStrings(unittest.TestCase):

    def test_push_float(self):
        """push(5.0) → X=5.0."""
        s = Stack()
        s.push(5.0)
        self.assertEqual(s.X, 5.0)

    def test_push_str(self):
        """push('A') → X='A'."""
        s = Stack()
        s.push("A")
        self.assertEqual(s.X, "A")

    def test_is_str(self):
        """is_str() devuelve True para str, False para float."""
        s = Stack()
        s.push(5.0)
        self.assertFalse(s.is_str())
        s.push("A")
        self.assertTrue(s.is_str())

    def test_binary_op_con_str_falla(self):
        """binary_op con str en X o Y → ValueError."""
        s = Stack()
        s.push("A")
        s.push(5.0)  # X=5.0, Y="A"
        with self.assertRaises(ValueError):
            s.binary_op(lambda y, x: y + x)


if __name__ == "__main__":
    unittest.main()
