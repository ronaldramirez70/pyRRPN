# =========================================================
# pyRRPN - Tests de integración
# Archivo: tests/test_integration.py
# Versión: 1.0.0
# Fecha: 2026-11-01
#
# Secuencias encadenadas que prueban la calculadora como
# un usuario real: pila, registros, flags, XEQ, módulos.
# =========================================================


import io
import os
import sys
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow           # ← verificar
from core.modules.math_module import PyMATH     # ← verificar


class TestIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})   # ← verificar
        # RESET TEST FLAGS: CLEAN STATE
        for i in range(56):
            self.w.flags_numeric[i] = False
        self.pymath = self.w.pymodules["PyMATH"]
        self.w.display = type("FakeLabel", (), {"setText": lambda self, t: None})()
        self.w.annunciators = type("FakeLabel", (), {"setText": lambda self, t: None})()

    # =====================================================
    # HELPERS
    # =====================================================

    def press(self, *keys):
        for k in keys:
            self.w.press_key(k)

    def X(self):
        return self.w.stack.X

    def Y(self):
        return self.w.stack.Y

    def Z(self):
        return self.w.stack.Z

    def T(self):
        return self.w.stack.T

    def type_number(self, s):
        mapa = {
            "0": "tecla82", "1": "tecla72", "2": "tecla73", "3": "tecla74",
            "4": "tecla62", "5": "tecla63", "6": "tecla64",
            "7": "tecla52", "8": "tecla53", "9": "tecla54",
            ".": "tecla83",
        }
        for ch in s:
            self.press(mapa[ch])

    def xeq(self, label):
        self.press("tecla32")  # XEQ
        self.press("teclaalpha")  # ALPHA
        mapa = {
            "A": "tecla11", "B": "tecla12", "C": "tecla13",
            "D": "tecla14", "E": "tecla15", "F": "tecla21",
            "G": "tecla22", "H": "tecla23", "I": "tecla24",
            "J": "tecla25", "K": "tecla32", "L": "tecla33",
            "M": "tecla34", "N": "tecla41", "O": "tecla42",
            "P": "tecla43", "Q": "tecla51", "R": "tecla52",
            "S": "tecla53", "T": "tecla54", "U": "tecla61",
            "V": "tecla62", "W": "tecla63", "X": "tecla64",
            "Y": "tecla71", "Z": "tecla72", "=": "tecla73",
            "?": "tecla74", ":": "tecla81", " ": "tecla82",
            ",": "tecla83",
            "0": "tecla82", "1": "tecla72", "2": "tecla73",
            "3": "tecla74", "4": "tecla62", "5": "tecla63",
            "6": "tecla64", "7": "tecla52", "8": "tecla53",
            "9": "tecla54",
        }
        for ch in label:
            if ch in mapa:
                self.press(mapa[ch])
        self.press("teclaalpha")  # ALPHA (ejecuta)

    # =====================================================
    # 1. ARITMÉTICA ENCADENADA + STO/RCL
    # =====================================================

    def test_aritmetica_encadenada_sto_rcl(self):
        # 5 ENTER 3 + STO 01 RCL 01 × 2 =
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.press("tecla61")  # +
        self.assertEqual(self.X(), 8.0)
        self.press("tecla33")  # STO
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 8.0)
        self.press("tecla34")  # RCL
        self.type_number("01")
        self.assertEqual(self.X(), 8.0)
        self.type_number("2")
        self.press("tecla71")  # *
        self.assertEqual(self.X(), 16.0)

    # =====================================================
    # 2. TRIGONOMETRÍA DEG vs RAD
    # =====================================================

    def test_trig_deg(self):
        self.xeq("DEG")
        self.type_number("90")
        self.press("tecla23")  # SIN
        self.assertAlmostEqual(self.X(), 1.0)

    def test_trig_rad(self):
        self.xeq("RAD")
        self.xeq("PI")
        self.type_number("2")
        self.press("tecla81")  # /
        self.press("tecla23")  # SIN
        self.assertAlmostEqual(self.X(), 1.0)

    # =====================================================
    # 3. FLAGS ENCADENADOS
    # =====================================================

    def test_flags_encadenados(self):
        # SF 01 SF 02 CF 01
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("01")
        self.assertTrue(self.w.flags_numeric[1])
        self.press("tecla31")
        self.press("tecla52")  # SF
        self.type_number("02")
        self.assertTrue(self.w.flags_numeric[2])
        self.press("tecla31")
        self.press("tecla53")  # CF
        self.type_number("01")
        self.assertFalse(self.w.flags_numeric[1])
        self.assertTrue(self.w.flags_numeric[2])

    # =====================================================
    # 4. PILA COMPLETA
    # =====================================================

    def test_pila_completa(self):
        # 1 ENTER 2 ENTER 3 ENTER 4 + + +
        for n in ("1", "2", "3"):
            self.type_number(n)
            self.press("tecla41")  # ENTER
        self.type_number("4")
        self.press("tecla61")  # +
        self.assertEqual(self.X(), 7.0)
        self.press("tecla61")  # +
        self.assertEqual(self.X(), 9.0)
        self.press("tecla61")  # +
        self.assertEqual(self.X(), 10.0)

    # =====================================================
    # 5. MÓDULOS
    # =====================================================

    def test_modulo_matriz(self):
        self.type_number("3")
        self.press("tecla41")  # ENTER
        self.xeq("MATRIZ")
        self.assertAlmostEqual(self.X(), 1.0)

    def test_modulo_triang(self):
        self.type_number("3")
        self.press("tecla41")  # ENTER
        self.type_number("4")
        self.press("tecla41")  # ENTER
        self.xeq("TRIANG")
        self.assertAlmostEqual(self.X(), 5.0)

    # =====================================================
    # 6. XEQ CON FUNCIONES INTERNAS Y DE MÓDULO
    # =====================================================

    def test_xeq_sin(self):
        self.type_number("0")
        self.xeq("SIN")
        self.assertAlmostEqual(self.X(), 0.0)

    def test_xeq_clst(self):
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.xeq("CLST")
        self.assertEqual((self.X(), self.Y(), self.Z(), self.T()), (0, 0, 0, 0))

    def test_xeq_fact(self):
        self.type_number("5")
        self.xeq("FACT")
        self.assertEqual(self.X(), 120.0)

    # =====================================================
    # 7. PENDING_OP ENCADENADO
    # =====================================================

    def test_pending_encadenado(self):
        # 5 ENTER STO 01 RCL 01 STO 02 RCL 02
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.press("tecla33")  # STO
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 5.0)
        self.press("tecla34")  # RCL
        self.type_number("01")
        self.assertEqual(self.X(), 5.0)
        self.press("tecla33")  # STO
        self.type_number("02")
        self.assertEqual(self.w.registers[2], 5.0)
        self.press("tecla34")  # RCL
        self.type_number("02")
        self.assertEqual(self.X(), 5.0)

    # =====================================================
    # 8. LASTX TRAS OPERACIONES
    # =====================================================

    def test_lastx_tras_operacion(self):
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.press("tecla61")  # +
        self.press("tecla31")  # SHIFT
        self.press("tecla83")  # LASTX
        self.assertEqual(self.X(), 3.0)
        self.assertEqual(self.Y(), 8.0)

    # =====================================================
    # 9. CHS + OPERACIONES
    # =====================================================

    def test_chs_operacion(self):
        self.type_number("5")
        self.press("tecla42")  # CHS
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.press("tecla61")  # +
        self.assertEqual(self.X(), -2.0)

    # =====================================================
    # 10. ALPHA + XEQ
    # =====================================================

    def test_alpha_xeq(self):
        self.xeq("DEG")
        self.assertEqual(self.w.angle_mode, "DEG")
        self.xeq("RAD")
        self.assertEqual(self.w.angle_mode, "RAD")


if __name__ == "__main__":
    unittest.main()
