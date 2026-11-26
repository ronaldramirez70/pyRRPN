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
        # Preparar la pila RPN: T=3, Z=4 (primer complejo), Y=1, X=2 (segundo complejo)
        self.w.stack.T = 3.0
        self.w.stack.Z = 4.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.pymath.cadd()
        # Resultado esperado: (3+4i) + (1+2i) = 4+6i en Y, X
        self.assertEqual(self.w.stack.Y, 4.0)
        self.assertEqual(self.w.stack.X, 6.0)
        self.assertEqual(self.w.stack.T, 0.0)
        self.assertEqual(self.w.stack.Z, 0.0)

    def test_csub(self):
        self.w.stack.T = 3.0
        self.w.stack.Z = 4.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.pymath.csub()
        # (3+4i) - (1+2i) = 2+2i
        self.assertEqual(self.w.stack.Y, 2.0)
        self.assertEqual(self.w.stack.X, 2.0)

    def test_cmul(self):
        self.w.stack.T = 3.0
        self.w.stack.Z = 4.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.pymath.cmul()
        # (3+4i) * (1+2i) = (3-8) + (6+4)i = -5+10i
        self.assertEqual(self.w.stack.Y, -5.0)
        self.assertEqual(self.w.stack.X, 10.0)

    def test_cdiv(self):
        self.w.stack.T = 3.0
        self.w.stack.Z = 4.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.cdiv()
        # (3+4i) / (2+1i) = (3*2+4*1)/5 + (4*2-3*1)/5 i = 10/5 + 5/5 i = 2+1i
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.X, 1.0)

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
