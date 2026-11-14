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
        self.pymath.cplx_z = (re, im)

    def _set_t(self, re, im):
        self.pymath.cplx_t = (re, im)

    # ---- ZN ----

    def test_zn(self):
        self._set_z(1.0, 1.0)
        self.w.stack.X = 2.0
        self.pymath.zn()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 0.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 2.0)

    def test_zn_zero(self):
        self._set_z(0.0, 0.0)
        self.w.stack.X = 5.0
        self.pymath.zn()
        self.assertEqual(self.pymath.cplx_z, (0.0, 0.0))

    # ---- Z1/N ----

    def test_z1n_cubica_de_8(self):
        self._set_z(8.0, 0.0)
        self.w.stack.X = 3.0
        self.pymath.z1n()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 2.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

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
        self._set_z(3.0, 0.0)
        self.w.stack.Y = 2.0
        self.pymath.az()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 8.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

    # ---- LOGZ ----

    def test_logz(self):
        self._set_z(100.0, 0.0)
        self.w.stack.Y = 10.0
        self.pymath.logz()
        self.assertAlmostEqual(self.pymath.cplx_z[0], 2.0)
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

    # ---- ZW ----

    def test_zw(self):
        self._set_z(1.0, 1.0)
        self._set_t(1.0, 1.0)
        self.pymath.zw()
        expected = cmath.exp(complex(1, 1) * cmath.log(complex(1, 1)))
        self.assertAlmostEqual(self.pymath.cplx_z[0], expected.real)
        self.assertAlmostEqual(self.pymath.cplx_z[1], expected.imag)

    # ---- Z1/W ----

    def test_z1w(self):
        self._set_z(2.0, 0.0)
        self._set_t(2.0, 0.0)
        self.pymath.z1w()
        self.assertAlmostEqual(self.pymath.cplx_z[0], math.sqrt(2.0))
        self.assertAlmostEqual(self.pymath.cplx_z[1], 0.0)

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
