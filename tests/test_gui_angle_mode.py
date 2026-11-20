"""Tests de unificación de angle_mode entre GUI y VM (v1.8.0).

Verifican que:
- Cambiar el modo en la GUI (XEQ DEG/RAD/GRAD) actualiza vm_context.
- Cambiar vm_context.angle_mode se refleja en el annunciator.
- SIN en la GUI respeta el modo angular (delegación a core).
"""

import unittest
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH


class _FakeLabel:
    def __init__(self):
        self._text = ""

    def setText(self, text):
        self._text = text

    def text(self):
        return self._text


class TestUnifyAngleMode(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.w.display = _FakeLabel()
        self.w.annunciators = _FakeLabel()

    # ------------------------------------------------------------------
    # GUI → VM
    # ------------------------------------------------------------------
    def test_gui_deg_actualiza_vm(self):
        """XEQ DEG actualiza vm_context.angle_mode."""
        self.w.xeq_registry["DEG"]()
        self.assertEqual(self.w.vm_context.angle_mode, "DEG")

    def test_gui_rad_actualiza_vm(self):
        """XEQ RAD actualiza vm_context.angle_mode."""
        self.w.xeq_registry["RAD"]()
        self.assertEqual(self.w.vm_context.angle_mode, "RAD")

    def test_gui_grad_actualiza_vm(self):
        """XEQ GRAD actualiza vm_context.angle_mode."""
        self.w.xeq_registry["GRAD"]()
        self.assertEqual(self.w.vm_context.angle_mode, "GRAD")

    # ------------------------------------------------------------------
    # VM → GUI (annunciator)
    # ------------------------------------------------------------------
    def test_vm_deg_refleja_en_annunciator(self):
        """Cambiar vm_context.angle_mode se refleja en el annunciator."""
        self.w.vm_context.angle_mode = "DEG"
        self.w.refresh_annunciators()
        self.assertIn("DEG", self.w.annunciators.text())

    # ------------------------------------------------------------------
    # Integración: SIN respeta el modo
    # ------------------------------------------------------------------
    def test_unary_sin_respeta_modo(self):
        """GUI en DEG + X=90 + unary('sin') → 1.0."""
        self.w.vm_context.angle_mode = "DEG"
        self.w.stack.X = 90.0
        self.w.typing = False
        self.w.entry = ""
        self.w.unary("sin")
        self.assertAlmostEqual(self.w.stack.X, 1.0, places=10)


if __name__ == "__main__":
    unittest.main()
