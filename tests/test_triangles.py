# =========================================================
# pyRRPN - Tests de triángulos (Fase 10d)
# Archivo: tests/test_triangles.py
# =========================================================

import math
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH


class TestTriangles(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    # ---- SSS ----

    def test_sss_3_4_5(self):
        # Triángulo rectángulo 3-4-5
        self.pymath.sss()
        self.pymath._sss_input(3.0)
        self.pymath._sss_input(4.0)
        self.pymath._sss_input(5.0)
        # A1 (opuesto a 3) = 36.87°, A2 (opuesto a 4) = 53.13°, A3 (opuesto a 5) = 90°
        self.assertAlmostEqual(self.w.stack.X, 36.87, places=1)
        self.assertAlmostEqual(self.w.stack.Y, 53.13, places=1)
        self.assertAlmostEqual(self.w.stack.Z, 90.0, places=1)
        self.assertAlmostEqual(self.w.stack.T, 6.0, places=2)

    def test_sss_no_triangulo(self):
        self.pymath.sss()
        self.pymath._sss_input(1.0)
        self.pymath._sss_input(2.0)
        self.pymath._sss_input(10.0)
        self.assertTrue(math.isnan(self.w.stack.X))

    # ---- SAA ----

    def test_saa(self):
        # A1=30°, A2=60°, S3=10 (opuesto a A3=90°)
        self.pymath.saa()
        self.pymath._saa_input(30.0)
        self.pymath._saa_input(60.0)
        self.pymath._saa_input(10.0)
        # A3 = 90°, S1 = 10·sin(30°)/sin(90°) = 5, S2 = 10·sin(60°)/sin(90°) ≈ 8.66
        self.assertAlmostEqual(self.w.stack.X, 5.0, places=2)
        self.assertAlmostEqual(self.w.stack.Y, 8.66, places=2)
        self.assertAlmostEqual(self.w.stack.Z, 90.0, places=2)

    # ---- ASA ----

    def test_asa(self):
        # A1=60°, S1=10, A2=60° → triángulo equilátero
        self.pymath.asa()
        self.pymath._asa_input(60.0)
        self.pymath._asa_input(10.0)
        self.pymath._asa_input(60.0)
        self.assertAlmostEqual(self.w.stack.X, 10.0, places=2)   # S2
        self.assertAlmostEqual(self.w.stack.Y, 10.0, places=2)   # S3
        self.assertAlmostEqual(self.w.stack.Z, 60.0, places=2)   # A3

    # ---- SAS ----

    def test_sas(self):
        # S1=2, A1=60°, S2=2 → triángulo equilátero
        self.pymath.sas()
        self.pymath._sas_input(2.0)
        self.pymath._sas_input(60.0)
        self.pymath._sas_input(2.0)
        self.assertAlmostEqual(self.w.stack.X, 2.0, places=2)    # S3
        self.assertAlmostEqual(self.w.stack.Y, 60.0, places=2)   # A2
        self.assertAlmostEqual(self.w.stack.Z, 60.0, places=2)   # A3
        self.assertAlmostEqual(self.w.stack.T, math.sqrt(3), places=2)  # área

    # ---- SSA ----

    def test_ssa(self):
        # S1=5, S2=7, A2=45° (opuesto a S2)
        self.pymath.ssa()
        self.pymath._ssa_input(5.0)
        self.pymath._ssa_input(7.0)
        self.pymath._ssa_input(45.0)
        # sin(A1) = 5·sin(45°)/7 ≈ 0.505 → A1 ≈ 30.3°
        self.assertAlmostEqual(self.w.stack.X, 30.3, places=1)

    def test_ssa_sin_solucion(self):
        # S1=10, S2=1, A2=45° → sin(A1) = 10·sin(45°)/1 > 1 → nan
        self.pymath.ssa()
        self.pymath._ssa_input(10.0)
        self.pymath._ssa_input(1.0)
        self.pymath._ssa_input(45.0)
        self.assertTrue(math.isnan(self.w.stack.X))

    # ---- SAA con A1+A2 >= 180° ----

    def test_saa_angulos_invalidos(self):
        self.pymath.saa()
        self.pymath._saa_input(100.0)
        self.pymath._saa_input(100.0)
        self.pymath._saa_input(10.0)
        self.assertTrue(math.isnan(self.w.stack.X))


if __name__ == "__main__":
    unittest.main()
