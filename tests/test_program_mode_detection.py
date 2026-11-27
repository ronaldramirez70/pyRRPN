# =========================================================
# pyRRPN - Tests del detector _is_program_mode() (XROM)
# Archivo: tests/test_program_mode_detection.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH


class TestProgramModeDetection(unittest.TestCase):
    """v1.11.0: Verifica que _is_program_mode() detecta correctamente
    si la operación se ejecuta desde un programa o desde teclado.
    """

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.m = self.w.pymodules["PyMATH"]

    def tearDown(self):
        self.w.close()

    def test_math_pac_functions_set_exists(self):
        """El set MATH_PAC_FUNCTIONS existe y contiene las 19 operaciones."""
        self.assertTrue(hasattr(PyMATH, "MATH_PAC_FUNCTIONS"))
        self.assertEqual(len(PyMATH.MATH_PAC_FUNCTIONS), 19)

    def test_math_pac_functions_contains_cplus(self):
        """C+ está en el set Math Pac."""
        self.assertIn("C+", PyMATH.MATH_PAC_FUNCTIONS)

    def test_math_pac_functions_contains_cinv(self):
        """CINV está en el set Math Pac."""
        self.assertIn("CINV", PyMATH.MATH_PAC_FUNCTIONS)

    def test_math_pac_functions_contains_sinz(self):
        """SINZ está en el set Math Pac."""
        self.assertIn("SINZ", PyMATH.MATH_PAC_FUNCTIONS)

    def test_math_pac_functions_contains_zw(self):
        """ZW está en el set Math Pac."""
        self.assertIn("ZW", PyMATH.MATH_PAC_FUNCTIONS)

    def test_detector_keyboard_mode_no_vm_context(self):
        """Si no hay vm_context, el detector retorna False (modo teclado)."""
        # Simular ausencia de vm_context
        original = getattr(self.w, 'vm_context', None)
        try:
            if hasattr(self.w, 'vm_context'):
                delattr(self.w, 'vm_context')
            self.assertFalse(self.m._is_program_mode())
        finally:
            if original is not None:
                self.w.vm_context = original

    def test_detector_keyboard_mode_executing_false(self):
        """Si vm_context.executing es False, el detector retorna False (teclado)."""
        if hasattr(self.w, 'vm_context') and self.w.vm_context is not None:
            self.w.vm_context.executing = False
            self.assertFalse(self.m._is_program_mode())

    def test_detector_program_mode_executing_true(self):
        """Si vm_context.executing es True, el detector retorna True (programa)."""
        if hasattr(self.w, 'vm_context') and self.w.vm_context is not None:
            self.w.vm_context.executing = True
            try:
                self.assertTrue(self.m._is_program_mode())
            finally:
                self.w.vm_context.executing = False

    def test_detector_returns_false_by_default(self):
        """Por defecto (sin ejecutar programa), el detector retorna False."""
        self.assertFalse(self.m._is_program_mode())






    if __name__ == "__main__":
        unittest.main()
