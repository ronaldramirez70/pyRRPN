# =========================================================
# pyRRPN - Tests de comandos de matriz (Fase 4)
# Archivo: tests/test_matrix_commands.py
# =========================================================

import io
import os
import sys
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow           # ← verificar
from core.modules.math_module import PyMATH     # ← verificar


class TestMatrixCommands(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})   # ← verificar
        self.pymath = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def _type_number(self, n):
        for d in str(n):
            self.w.press_key(f"tecla{7 + int(d)}")  # 0→82, 1→72, ...
        self.w.press_key("tecla41")

    def test_xeq_mlist_vacio(self):
        # Sin matrices, MLIST no rompe
        self.pymath.mlist()
        self.assertEqual(self.pymath.matrices, {})

    def test_xeq_mlist_con_matriz(self):
        # Crear M0 2x2
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.mlist()
        self.assertIn("M0", self.pymath.matrices)

    def test_xeq_mview(self):
        # Crear M0 2x2 y cargarla en stack
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.mview()
        self.pymath._pending_input(0.0)  # índice 0 → M0
        self.assertAlmostEqual(self.w.stack.X, 1.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0)
        self.assertAlmostEqual(self.w.stack.Z, 3.0)
        self.assertAlmostEqual(self.w.stack.T, 4.0)

    def test_xeq_mdel(self):
        # Crear M0, borrarla, verificar
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.mdel()
        self.pymath._pending_input(0.0)
        self.assertNotIn("M0", self.pymath.matrices)

    def test_xeq_medit(self):
        # Crear M0, editar M0[0][0] = 5
        from core.matrix import Matrix
        self.pymath.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        self.pymath.medit()
        self.pymath._pending_input(0.0)   # M0
        self.pymath._pending_input(0.0)   # i=0
        self.pymath._pending_input(0.0)   # j=0
        self.pymath._pending_input(5.0)   # v=5
        self.assertEqual(self.pymath.matrices["M0"].get(0, 0), 5.0)


if __name__ == "__main__":
    unittest.main()
