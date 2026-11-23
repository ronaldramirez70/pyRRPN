"""Tests del adaptador HP41Adapter (v1.9.0)."""

import unittest
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from gui.hp41_adapter import HP41Adapter
from core.modules.math_module import PyMATH


class _FakeLabel:
    def __init__(self):
        self._text = ""
    def setText(self, text):
        self._text = text
    def text(self):
        return self._text


class TestHP41Adapter(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.mw = MainWindow(pymodules={"PyMATH": PyMATH})
        self.mw.display = _FakeLabel()
        self.mw.annunciators = _FakeLabel()
        self.adapter = HP41Adapter(self.mw)

    def test_adapter_get_display(self):
        self.mw.display.setText("1.2345")
        self.assertEqual(self.adapter.get_display(), "1.2345")

    def test_adapter_get_annunciators(self):
        self.mw.annunciators.setText("DEG PRGM")
        self.assertEqual(self.adapter.get_annunciators(), "DEG PRGM")

    def test_adapter_press_key(self):
        self.adapter.press_key("tecla11")

    
if __name__ == "__main__":
    unittest.main()
