"""Smoke test para HEXDEC2 en la GUI.

Verifica que:
1. `hexdec2.hp41` se carga en `MainWindow.program`.
2. `XEQ INITHEX` carga los caracteres hex.
3. `XEQ HEXDEC2` convierte decimal→hex para 5 valores.
4. `display.text()` muestra el resultado (no "DONE" ni vacío).
5. `R['X']` tiene el string hex.

NO abre ventana (MainWindow sin show()). Logs silenciados con quiet=True.
"""

import unittest

# QApplication ANTES de importar MainWindow
from PySide6.QtWidgets import QApplication
_app = QApplication.instance() or QApplication([])

from gui.mainwindow import MainWindow
from core.hp41_translator import load_hp41


# Mapeo de letras a teclaXX (modo ALPHA normal)
_ALPHA_KEY = {
    "A": "tecla11", "B": "tecla12", "C": "tecla13", "D": "tecla14", "E": "tecla15",
    "F": "tecla21", "G": "tecla22", "H": "tecla23", "I": "tecla24", "J": "tecla25",
    "K": "tecla32", "L": "tecla33", "M": "tecla34", "N": "tecla41", "O": "tecla42",
    "P": "tecla43", "Q": "tecla51", "R": "tecla52", "S": "tecla53", "T": "tecla54",
    "U": "tecla61", "V": "tecla62", "W": "tecla63", "X": "tecla64", "Y": "tecla71",
    "Z": "tecla72", "=": "tecla73", "?": "tecla74",
}

# Mapeo de dígitos a teclaXX en modo ALPHA (alpha_shift)
_ALPHA_SHIFT_DIGIT = {
    "0": ("tecla31", "tecla82"),
    "1": ("tecla31", "tecla72"),
    "2": ("tecla31", "tecla73"),
    "3": ("tecla31", "tecla74"),
    "4": ("tecla31", "tecla62"),
    "5": ("tecla31", "tecla63"),
    "6": ("tecla31", "tecla64"),
    "7": ("tecla31", "tecla52"),
    "8": ("tecla31", "tecla53"),
    "9": ("tecla31", "tecla54"),
}

# Mapeo de dígitos a teclaXX (modo numérico normal)
_DIGIT_KEY = {
    "0": "tecla82", "1": "tecla72", "2": "tecla73", "3": "tecla74",
    "4": "tecla62", "5": "tecla63", "6": "tecla64", "7": "tecla52",
    "8": "tecla53", "9": "tecla54",
}


class TestHexdec2GuiSmoke(unittest.TestCase):

    def setUp(self):
        self.win = MainWindow()
        self.win.quiet = True
        self.win.program = load_hp41('config/programs/hexdec2.hp41')
        self._xeq_alpha("INITHEX")

    def tearDown(self):
        self.win.close()
        self.win.deleteLater()

    def _press(self, key):
        self.win.press_key(key)

    def _xeq_alpha(self, label):
        self._press("tecla32")
        self._press("teclaalpha")
        for ch in label.upper():
            if ch in _ALPHA_KEY:
                self._press(_ALPHA_KEY[ch])
            elif ch in _ALPHA_SHIFT_DIGIT:
                for k in _ALPHA_SHIFT_DIGIT[ch]:
                    self._press(k)
            else:
                raise ValueError(f"carácter no soportado en ALPHA: {ch!r}")
        self._press("teclaalpha")

    def _convert(self, n):
        for ch in str(n):
            self._press(_DIGIT_KEY[ch])
        self._press("tecla41")
        self._xeq_alpha("HEXDEC2")
        return self.win.display.text(), self.win.registers.get('X')

    def test_smoke_255_ff(self):
        display, r_x = self._convert(255)
        self.assertEqual(display, 'FF')
        self.assertEqual(r_x, 'FF')

    def test_smoke_0_00(self):
        display, r_x = self._convert(0)
        self.assertEqual(display, '00')
        self.assertEqual(r_x, '00')

    def test_smoke_232_e8(self):
        display, r_x = self._convert(232)
        self.assertEqual(display, 'E8')
        self.assertEqual(r_x, 'E8')

    def test_smoke_16_10(self):
        display, r_x = self._convert(16)
        self.assertEqual(display, '10')
        self.assertEqual(r_x, '10')

    def test_smoke_10_0a(self):
        display, r_x = self._convert(10)
        self.assertEqual(display, '0A')
        self.assertEqual(r_x, '0A')


if __name__ == "__main__":
    unittest.main()
