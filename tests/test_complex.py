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
        # Convención HP-41C: y ENTER x
        # 1er complejo (3+4i): 4 ENTER 3 → T=4.0, Z=3.0
        # 2do complejo (1+2i): 2 ENTER 1 → Y=2.0, X=1.0
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.cadd()
        # Resultado: (3+4i) + (1+2i) = 4 + 6i
        # Salida: Y=Real, X=Imag
        self.assertEqual(self.w.stack.Y, 4.0)
        self.assertEqual(self.w.stack.X, 6.0)

    def test_csub(self):
        # (3+4i) - (1+2i) = 2 + 2i
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.csub()
        self.assertEqual(self.w.stack.Y, 2.0)
        self.assertEqual(self.w.stack.X, 2.0)

    def test_cmul(self):
        # (3+4i) * (1+2i) = -5 + 10i
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.cmul()
        self.assertEqual(self.w.stack.Y, -5.0)
        self.assertEqual(self.w.stack.X, 10.0)

    def test_cdiv(self):
        # (3+4i) / (2+1i) = 2 + 1i
        # 1er (3+4i): T=4.0, Z=3.0
        # 2do (2+1i): Y=1.0, X=2.0
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.pymath.cdiv()
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.X, 1.0)

    def test_cdiv_division_por_cero(self):
        self.pymath.cplx_z = (1.0, 2.0)
        self.pymath.cplx_t = (0.0, 0.0)
        self.pymath.cdiv()
        self.assertTrue(math.isnan(self.pymath.cplx_z[0]))

    def test_cinv(self):
        # 1/(1+2i) = (1-2i)/5 = 0.2 - 0.4i
        # Convención HP-41C: Y=imag=2.0, X=real=1.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.cinv()
        # Resultado en pila: Y=real=0.2, X=imag=-0.4
        self.assertAlmostEqual(self.w.stack.Y, 0.2)
        self.assertAlmostEqual(self.w.stack.X, -0.4)

    def test_magz(self):
        # |3+4i| = 5
        # Convención HP-41C: Y=imag=4.0, X=real=3.0
        self.w.stack.Y = 4.0
        self.w.stack.X = 3.0
        self.pymath.magz()
        # Resultado en X (magnitud es real)
        self.assertAlmostEqual(self.w.stack.X, 5.0)


if __name__ == "__main__":
    unittest.main()
