import unittest
import os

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
        # Convención HP-41C: Y=imag, X=real
        self.w.stack.Y = 4.0   # imag
        self.w.stack.X = 3.0   # real
        self.pymath.cin()
        self.assertEqual(self.pymath.cplx_z, (3.0, 4.0))
        
        self.w.stack.Y = 0.0
        self.w.stack.X = 0.0
        self.pymath.cview()
        self.assertAlmostEqual(self.w.stack.X, 3.0)   # real
        self.assertAlmostEqual(self.w.stack.Y, 4.0)   # imag

    def test_cadd(self):
        # Convención HP-41C: y ENTER x
        # 1er complejo (3+4i): 4 ENTER 3 → T=4.0, Z=3.0
        # 2do complejo (1+2i): 2 ENTER 1 → Y=2.0, X=1.0
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.cadd()
        # (3+4i)+(1+2i)=4+6i → X=real, Y=imag
        self.assertEqual(self.w.stack.X, 4.0)
        self.assertEqual(self.w.stack.Y, 6.0)

    def test_csub(self):
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.csub()
        # (3+4i)-(1+2i)=2+2i
        self.assertEqual(self.w.stack.X, 2.0)
        self.assertEqual(self.w.stack.Y, 2.0)

    def test_cmul(self):
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 2.0
        self.w.stack.X = 1.0
        self.pymath.cmul()
        # (3+4i)*(1+2i)=-5+10i
        self.assertEqual(self.w.stack.X, -5.0)
        self.assertEqual(self.w.stack.Y, 10.0)

    def test_cdiv(self):
        # (3+4i)/(2+1i)=2+1i
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.pymath.cdiv()
        self.assertAlmostEqual(self.w.stack.X, 2.0)
        self.assertAlmostEqual(self.w.stack.Y, 1.0)

    def test_cdiv_division_por_cero(self):
        self.w.stack.T = 4.0
        self.w.stack.Z = 3.0
        self.w.stack.Y = 0.0
        self.w.stack.X = 0.0
        self.pymath.cdiv()
        import math
        self.assertTrue(math.isnan(self.w.stack.X))
        self.assertTrue(math.isnan(self.w.stack.Y))

    def test_cinv(self):
        # 1/(1+2i) = 0.2 - 0.4i
        self.w.stack.Y = 2.0   # imag
        self.w.stack.X = 1.0   # real
        self.pymath.cinv()
        self.assertAlmostEqual(self.w.stack.X, 0.2)
        self.assertAlmostEqual(self.w.stack.Y, -0.4)

    def test_magz(self):
        # |3+4i| = 5
        self.w.stack.Y = 4.0
        self.w.stack.X = 3.0
        self.pymath.magz()
        self.assertAlmostEqual(self.w.stack.X, 5.0)


if __name__ == "__main__":
    unittest.main()
