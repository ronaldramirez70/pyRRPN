# =========================================================
# pyRRPN - Tests de funciones complejas avanzadas (Fase 10c)
# Archivo: tests/test_complex_functions.py
# =========================================================

import cmath
import math
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH


class TestComplexFunctions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def _set_z(self, re, im):
            """Configura complejo en pila: Y=imag, X=real (convención HP-41C)"""
            self.w.stack.Y = float(im)
            self.w.stack.X = float(re)

    def _set_t(self, re, im):
        self.pymath.cplx_t = (re, im)

    # ---- ZN ----

    def test_zn(self):
        # (1+1i)^2 = 2i
        self.w.stack.Z = 1.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.pymath.zn()
        self.assertAlmostEqual(self.w.stack.X, 0.0)   # real
        self.assertAlmostEqual(self.w.stack.Y, 2.0)   # imag

    def test_zn_zero(self):
        self.w.stack.Z = 0.0
        self.w.stack.Y = 0.0
        self.w.stack.X = 5.0
        self.pymath.zn()
        self.assertAlmostEqual(self.w.stack.X, 0.0)
        self.assertAlmostEqual(self.w.stack.Y, 0.0)

    

    # ---- Z1/N ----

    def test_z1n_cubica_de_8(self):
        self.w.stack.Z = 0.0
        self.w.stack.Y = 8.0
        self.w.stack.X = 3.0
        self.pymath.z1n()
        self.assertAlmostEqual(self.w.stack.X, 2.0)
        self.assertAlmostEqual(self.w.stack.Y, 0.0)

    

    # ---- EZ ----

    def test_ez(self):
        self._set_z(0.0, math.pi)
        self.pymath.ez()
        self.assertAlmostEqual(self.pymath.cplx_z[0], -1.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

    # ---- LNZ ----

    def test_lnz(self):
        self._set_z(math.e, 0.0)
        self.pymath.lnz()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 1.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

    # ---- AZ ----


    def test_az(self):
        # 2^(3+0i) = 8
        self.w.stack.Z = 0.0
        self.w.stack.Y = 3.0
        self.w.stack.X = 2.0
        self.pymath.az()
        self.assertAlmostEqual(self.w.stack.X, 8.0)
        self.assertAlmostEqual(self.w.stack.Y, 0.0)

    

    # ---- LOGZ ----

    def test_logz(self):
        # log_10(100) = 2
        # Convención HP-41C: Z=imag=0.0, Y=real=100.0, X=base=10.0
        self.w.stack.Z = 0.0
        self.w.stack.Y = 100.0
        self.w.stack.X = 10.0
        self.pymath.logz()
        # Resultado en pila: Y=real=2.0, X=imag=0.0
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.X, 0.0)

    
    # ---- ZW ----

    def test_zw(self):
        # (1+1i)^(1+1i)
        self.w.stack.T = 1.0
        self.w.stack.Z = 1.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 1.0
        self.pymath.zw()
        expected = cmath.exp(complex(1, 1) * cmath.log(complex(1, 1)))
        self.assertAlmostEqual(self.w.stack.X, expected.real)
        self.assertAlmostEqual(self.w.stack.Y, expected.imag)

    # ---- Z1/W ----

    def test_z1w(self):
        # 2^(1/2) = √2
        self.w.stack.T = 0.0
        self.w.stack.Z = 2.0
        self.w.stack.Y = 0.0
        self.w.stack.X = 2.0
        self.pymath.z1w()
        self.assertAlmostEqual(self.w.stack.X, math.sqrt(2.0))
        self.assertAlmostEqual(self.w.stack.Y, 0.0)



    # ---- SINZ ----

    def test_sinz(self):
        self._set_z(0.0, 0.0)
        self.pymath.sinz()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 0.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

    # ---- COSZ ----

    def test_cosz(self):
        self._set_z(0.0, 0.0)
        self.pymath.cosz()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 1.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

    # ---- TANZ ----

    def test_tanz(self):
        self._set_z(0.0, 0.0)
        self.pymath.tanz()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 0.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)


if __name__ == "__main__":
    unittest.main()
