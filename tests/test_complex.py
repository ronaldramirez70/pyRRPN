# =========================================================
# pyRRPN - Tests de pila compleja + aritmética (Fase 10b)
# Archivo: tests/test_complex.py
# =========================================================

import math
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH


class TestComplex(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def test_cin_cview(self):
        # Convención HP-41C: Y=re, X=im
        self.w.stack.Y = 3.0   # re
        self.w.stack.X = 4.0   # im
        self.pymath.cin()
        self.assertEqual(self.pymath.cplx_z, (3.0, 4.0))
        self.w.stack.Y = 0.0
        self.w.stack.X = 0.0
        self.pymath.cview()
        self.assertAlmostEqual(self.w.stack.Y, 3.0)   # re
        self.assertAlmostEqual(self.w.stack.X, 4.0)   # im

    def test_cadd(self):
        self.pymath.cplx_z = (1.0, 2.0)
        self.pymath.cplx_t = (3.0, 4.0)
        self.pymath.cadd()
        self.assertEqual(self.pymath.cplx_z, (4.0, 6.0))

    def test_csub(self):
        self.pymath.cplx_z = (3.0, 4.0)
        self.pymath.cplx_t = (1.0, 2.0)
        self.pymath.csub()
        self.assertEqual(self.pymath.cplx_z, (2.0, 2.0))

    def test_cmul(self):
        # (1+2i)(3+4i) = 3 + 4i + 6i + 8i² = 3 + 10i - 8 = -5 + 10i
        self.pymath.cplx_z = (1.0, 2.0)
        self.pymath.cplx_t = (3.0, 4.0)
        self.pymath.cmul()
        self.assertAlmostEqual(self.pymath.cplx_z[0], -5.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 10.0)

    def test_cdiv(self):
        # (1+2i) / (3+4i) = (1+2i)(3-4i)/25 = (3 - 4i + 6i - 8i²)/25 = (3 + 2i + 8)/25 = 11/25 + 2i/25
        self.pymath.cplx_z = (1.0, 2.0)
        self.pymath.cplx_t = (3.0, 4.0)
        self.pymath.cdiv()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 11.0/25.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 2.0/25.0)

    def test_cdiv_division_por_cero(self):
        self.pymath.cplx_z = (1.0, 2.0)
        self.pymath.cplx_t = (0.0, 0.0)
        self.pymath.cdiv()
        self.assertTrue(math.isnan(self.pymath.cplx_z[0]))

    def test_cinv(self):
        # 1/(1+2i) = (1-2i)/5 = 0.2 - 0.4i
        self.pymath.cplx_z = (1.0, 2.0)
        self.pymath.cinv()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 0.2)
        self.assertAlmostEqual(self.pymath.cplx_z[1], -0.4)

    def test_magz(self):
        # |3+4i| = 5
        self.pymath.cplx_z = (3.0, 4.0)
        self.pymath.magz()
        self.assertAlmostEqual(self.w.stack.X, 5.0)


if __name__ == "__main__":
    unittest.main()
