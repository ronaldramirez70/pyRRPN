# =========================================================
# pyRRPN - Tests de tri?ngulos (modelo horario HP-41C)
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
        self.w.angle_mode = "DEG"
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def _assert_345_clockwise(self):
        labels = self.pymath.output_state["labels"]
        vals = self.pymath.output_state["values"]
        self.assertEqual(labels, ["S1", "A1", "S2", "A2", "S3", "A3", "AREA"])
        for got, exp in zip(vals, [3.0, 90.0, 4.0, 36.8698976, 5.0, 53.1301024, 6.0]):
            self.assertAlmostEqual(got, exp, places=4)

    def test_sss_3_4_5_clockwise(self):
        self.pymath.sss()
        for v in (3.0, 4.0, 5.0):
            self.pymath._sss_input(v)
        self._assert_345_clockwise()

    def test_sss_no_triangulo(self):
        self.pymath.sss()
        for v in (1.0, 2.0, 10.0):
            self.pymath._sss_input(v)
        self.assertTrue(math.isnan(self.w.stack.X))

    def test_saa_clockwise(self):
        self.pymath.saa()
        for v in (90.0, 36.8698976, 5.0):
            self.pymath._saa_input(v)
        self._assert_345_clockwise()

    def test_asa_clockwise(self):
        self.pymath.asa()
        for v in (90.0, 4.0, 36.8698976):
            self.pymath._asa_input(v)
        self._assert_345_clockwise()

    def test_sas_clockwise(self):
        self.pymath.sas()
        for v in (3.0, 90.0, 4.0):
            self.pymath._sas_input(v)
        self._assert_345_clockwise()

    def test_ssa_clockwise(self):
        self.pymath.ssa()
        for v in (3.0, 4.0, 36.8698976):
            self.pymath._ssa_input(v)
        self._assert_345_clockwise()

    def test_ssa_sin_solucion(self):
        self.pymath.ssa()
        for v in (1.0, 10.0, 45.0):
            self.pymath._ssa_input(v)
        self.assertTrue(math.isnan(self.w.stack.X))

    def test_saa_angulos_invalidos(self):
        self.pymath.saa()
        for v in (100.0, 100.0, 10.0):
            self.pymath._saa_input(v)
        self.assertTrue(math.isnan(self.w.stack.X))

    def test_sas_respects_rad_mode(self):
        self.w.angle_mode = "RAD"
        self.pymath.sas()
        for v in (3.0, math.pi / 2.0, 4.0):
            self.pymath._sas_input(v)
        vals = self.pymath.output_state["values"]
        self.assertAlmostEqual(vals[1], math.pi / 2.0, places=5)
        self.assertAlmostEqual(vals[3], math.atan2(3.0, 4.0), places=5)
        self.assertAlmostEqual(vals[4], 5.0, places=5)
        self.assertAlmostEqual(vals[6], 6.0, places=5)


    def test_sas_allows_xeq_hr_during_angle_prompt(self):
        self.w._execute_xeq_label("SAS")
        # S1 = 171.63
        for k in ("tecla72", "tecla52", "tecla72", "tecla83", "tecla64", "tecla74", "tecla84"):
            self.w.press_key(k)
        # A1 = 98.12 -> XEQ HR (98.2) -> R/S
        for k in ("tecla54", "tecla53", "tecla83", "tecla72", "tecla73"):
            self.w.press_key(k)
        self.w.set_pending("XEQ")
        self.w.entry = "HR"
        self.w.execute_xeq()
        self.assertAlmostEqual(self.w.stack.X, 98.2, places=6)
        self.w.press_key("tecla84")  # R/S toma 98.2 de X para A1
        # S2 = 297.35 -> R/S
        for k in ("tecla73", "tecla54", "tecla52", "tecla83", "tecla74", "tecla63", "tecla84"):
            self.w.press_key(k)
        vals = self.pymath.output_state["values"]
        self.assertAlmostEqual(vals[0], 171.63, places=4)
        self.assertAlmostEqual(vals[1], 98.2, places=4)
        self.assertAlmostEqual(vals[2], 297.35, places=4)
        self.assertAlmostEqual(vals[6], 25256.2094, places=3)


if __name__ == "__main__":
    unittest.main()
