# =========================================================
# pyRRPN - Tests de funciones hiperbólicas (Fase 10a)
# Archivo: tests/test_hyperbolic.py
# =========================================================

import math
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH


class TestHyperbolic(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def test_sinh(self):
        self.w.stack.X = 2.0
        self.pymath.sinh()
        self.assertAlmostEqual(self.w.stack.X, math.sinh(2.0))

    def test_cosh(self):
        self.w.stack.X = 2.0
        self.pymath.cosh()
        self.assertAlmostEqual(self.w.stack.X, math.cosh(2.0))

    def test_tanh(self):
        self.w.stack.X = 1.0
        self.pymath.tanh()
        self.assertAlmostEqual(self.w.stack.X, math.tanh(1.0))

    def test_asinh(self):
        self.w.stack.X = 2.0
        self.pymath.asinh()
        self.assertAlmostEqual(self.w.stack.X, math.asinh(2.0))

    def test_acosh(self):
        self.w.stack.X = 2.0
        self.pymath.acosh()
        self.assertAlmostEqual(self.w.stack.X, math.acosh(2.0))

    def test_acosh_dominio_invalido(self):
        self.w.stack.X = 0.5
        self.pymath.acosh()
        self.assertTrue(math.isnan(self.w.stack.X))

    def test_atanh(self):
        self.w.stack.X = 0.5
        self.pymath.atanh()
        self.assertAlmostEqual(self.w.stack.X, math.atanh(0.5))

    def test_atanh_dominio_invalido(self):
        self.w.stack.X = 2.0
        self.pymath.atanh()
        self.assertTrue(math.isnan(self.w.stack.X))


if __name__ == "__main__":
    unittest.main()
