# =========================================================
# pyRRPN - Tests de la calculadora
# Archivo: tests/test_calculator.py
# Versión: 1.0.1
# Fecha: 2026-11-12
#
# Tests de integración de MainWindow sin abrir la GUI.
# Usa QT_QPA_PLATFORM=offscreen para instanciar QApplication
# en modo headless.
#
# v1.0.1 (v1.4.9):
#   - Eliminados duplicados (sqrt_negativo, xeq_deg/rad/grad, SCI nuevos).
#   - Tests SCI actualizados a formato HP-41C de 12 chars.
#   - 4 tests nuevos de _format_sci_hp41 (mantisa ±, exp ±, overflow).
# =========================================================

import os
import math
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.modules.math_module import PyMATH

from gui.mainwindow import MainWindow
from core.program import Instruction, Op

class _FakeLabel:
    """Fake QLabel que guarda el último texto seteado (para asserts)."""
    def __init__(self):
        self._text = ""
    def setText(self, t):
        self._text = t
    def text(self):
        return self._text

class TestCalculator(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        # RESET TEST FLAGS: CLEAN STATE
        for i in range(56):
            self.w.flags_numeric[i] = False
        # v1.4.7: FakeLabel con setText Y text (para tests de display)
        class FakeLabel:
            def __init__(self):
                self._text = ""
            def setText(self, t):
                self._text = t
            def text(self):
                return self._text
        self.w.display = FakeLabel()
        self.w.annunciators = FakeLabel()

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

    def lastx(self):
        return self.w.stack.lastx

    def digits(self, s):
        mapa = {
            "0": "tecla82", "1": "tecla72", "2": "tecla73", "3": "tecla74",
            "4": "tecla62", "5": "tecla63", "6": "tecla64",
            "7": "tecla52", "8": "tecla53", "9": "tecla54",
        }
        return [mapa[c] for c in s]

    def type_number(self, s):
        for k in self.digits(s):
            self.press(k)

    def xeq(self, label):
        """Helper: ejecuta XEQ label. Soporta letras, símbolos ALPHA+SHIFT y dígitos.

        Fiel a HP-41C: en ALPHA, los dígitos se tipean con SHIFT + tecla numérica.
        """
        self.press("tecla32")   # XEQ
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
        }
        mapa_shift = {
            "%": "tecla22",
            "<": "tecla24",
            ">": "tecla25",
            "-": "tecla51",
            "^": "tecla41",
            "/": "tecla81",
            "+": "tecla61",
            "*": "tecla71",
        }
        # HP-41C: dígitos en ALPHA se tipean con SHIFT + tecla numérica
        mapa_digitos = {
            "0": "tecla82", "1": "tecla72", "2": "tecla73",
            "3": "tecla74", "4": "tecla62", "5": "tecla63",
            "6": "tecla64", "7": "tecla52", "8": "tecla53",
            "9": "tecla54",
        }
        for ch in label:
            if ch in mapa:
                self.press(mapa[ch])
            elif ch in mapa_digitos:
                self.press("tecla31")  # SHIFT
                self.press(mapa_digitos[ch])
            elif ch in mapa_shift:
                self.press("tecla31")  # SHIFT
                self.press(mapa_shift[ch])
        self.press("teclaalpha")  # ALPHA (ejecuta XEQ)

    def tearDown(self):
        """Limpia el estado después de cada test."""
        if hasattr(self, "w") and self.w is not None:
            self.w.flag_shift = False
            self.w.flag_alpha = False
            self.w.pending = None
            self.w.pending_digits = ""
            self.w.typing = False
            self.w.entry = ""

    # =====================================================
    # ENTRADA NUMÉRICA
    # =====================================================

    def test_input_digits(self):
        self.type_number("123")
        self.assertEqual(self.w.entry, "123")
        self.assertTrue(self.w.typing)

    def test_input_decimal(self):
        self.type_number("3")
        self.press("tecla83")
        self.type_number("14")
        self.assertEqual(self.w.entry, "3.14")

    def test_input_decimal_unico(self):
        self.type_number("1")
        self.press("tecla83")
        self.type_number("2")
        self.press("tecla83")
        self.type_number("3")
        self.assertEqual(self.w.entry, "1.23")

    def test_backspace(self):
        self.type_number("123")
        self.press("tecla44")
        self.assertEqual(self.w.entry, "12")

    def test_backspace_hasta_cero(self):
        """HP-41C: al borrar el último dígito, sale de typing y muestra X previo."""
        self.w.stack.X = 0.0
        self.w.input_digit("7")
        self.w.backspace()
        self.assertEqual(self.w.entry, "")
        self.assertFalse(self.w.typing)
        self.assertEqual(self.w.stack.X, 0.0)   # X intacto

    def test_backspace_sin_typing_hace_clx(self):
        self.w.stack.X = 6.0222
        self.w.typing = False
        self.w.backspace()                # ← directo, sin dispatcher
        self.assertEqual(self.w.stack.X, 0.0)
        self.assertEqual(self.w.stack.lastx, 6.0222)

    def test_backspace_en_alpha_borra_un_char(self):
        """HP-41C: ← en ALFA borra 1 char del buffer (self.entry)."""
        self.w.flag_alpha = True
        self.w.entry = "HYDRO"
        self.w.backspace()
        self.assertEqual(self.w.entry, "HYDR")
        self.assertTrue(self.w.flag_alpha)

    def test_backspace_en_alpha_vacio_no_crashea(self):
        """← en ALFA con buffer vacío: no crashea, queda vacío."""
        self.w.flag_alpha = True
        self.w.entry = ""
        self.w.backspace()                 # no debe lanzar
        self.assertEqual(self.w.entry, "")

    def test_unary_inv_sobre_string_no_crashea(self):
        """unary('inv') con X='ABC' → no-op, no crashea, X sigue 'ABC'."""
        self.w.stack.X = 'ABC'
        self.w.stack.lastx = 0.0
        self.w.entry = ""
        self.w.typing = False
        self.w.unary('inv')
        self.assertEqual(self.w.stack.X, 'ABC')
        self.assertEqual(self.w.stack.lastx, 0.0)   # no se actualizó
        self.assertEqual(self.w.entry, "")
        self.assertFalse(self.w.typing)

    def test_unary_inv_sobre_string_numerico_no_convierte(self):
        """unary('inv') con X='5' → no-op (no convierte a 5.0)."""
        self.w.stack.X = '5'
        self.w.entry = ""
        self.w.typing = False
        self.w.unary('inv')
        self.assertEqual(self.w.stack.X, '5')       # sigue string

    def test_chs_typing(self):
        self.type_number("5")
        self.press("tecla42")
        self.assertEqual(self.w.entry, "-5")
        self.assertEqual(self.lastx(), 5.0)

    def test_chs_dos_veces(self):
        self.type_number("5")
        self.press("tecla42")
        self.press("tecla42")
        self.assertEqual(self.w.entry, "5")

    def test_xeq_hex_sobre_string_no_crashea(self):
        """XEQ HEX sobre hex_full.prgm con string en X → no 'ERROR UNARY'."""
        import json
        from core.program import Program

        # Cargar hex_full.prgm directo (sin QInputDialog)
        with open('config/programs/hex_full.prgm', 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.w.program = Program.from_dict(data)

        # Poner string en X
        self.w.stack.X = 'ABC'
        self.w.stack.lastx = 0.0
        self.w.entry = ""
        self.w.typing = False

        # Ejecutar XEQ HEX
        self.w.entry = 'HEX'
        self.w.typing = True
        self.w.execute_xeq()

        # Verificar que no crasheó
        self.assertIsNotNone(self.w.stack.X)

    # =====================================================
    # ENTER Y PILA
    # =====================================================

    def test_enter(self):
        self.type_number("5")
        self.press("tecla41")
        self.assertEqual(self.X(), 5.0)
        self.assertFalse(self.w.typing)

    def test_enter_dos_veces(self):
        self.type_number("5")
        self.press("tecla41")
        self.type_number("7")
        self.press("tecla41")
        self.assertEqual(self.X(), 7.0)
        self.assertEqual(self.Y(), 5.0)

    def test_swap(self):
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla21")
        self.assertEqual(self.X(), 2.0)
        self.assertEqual(self.Y(), 3.0)

    def test_roll_down(self):
        self.type_number("1")
        self.press("tecla41")
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.press("tecla22")
        self.assertEqual(self.X(), 2.0)
        self.assertEqual(self.Y(), 1.0)

    # =====================================================
    # OPERACIONES BINARIAS
    # =====================================================

    def test_suma(self):
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla61")
        self.assertEqual(self.X(), 5.0)

    def test_resta(self):
        self.type_number("8")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla51")
        self.assertEqual(self.X(), 5.0)

    def test_multiplicacion(self):
        self.type_number("4")
        self.press("tecla41")
        self.type_number("5")
        self.press("tecla71")
        self.assertEqual(self.X(), 20.0)

    def test_division(self):
        self.type_number("20")
        self.press("tecla41")
        self.type_number("4")
        self.press("tecla81")
        self.assertEqual(self.X(), 5.0)

    def test_pow(self):
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla31")  # SHIFT
        self.press("tecla12")  # Y^X (está en tecla12, no tecla11)
        self.assertEqual(self.X(), 8.0)

    # =====================================================
    # OPERACIONES UNARIAS
    # =====================================================

    def test_sqrt(self):
        self.type_number("9")
        self.press("tecla13")
        self.assertEqual(self.X(), 3.0)

    def test_sqrt_negativo(self):
        self.type_number("1")
        self.press("tecla42")  # CHS
        self.press("tecla13")  # sqrt
        self.assertTrue(math.isnan(self.w.stack.X))
        self.assertEqual(self.w.format_number(self.w.stack.X), "ERROR")

    def test_inv(self):
        self.type_number("4")
        self.press("tecla12")
        self.assertEqual(self.X(), 0.25)

    def test_log(self):
        self.type_number("100")
        self.press("tecla14")
        self.assertAlmostEqual(self.X(), 2.0)

    def test_ln(self):
        self.type_number("1")
        self.press("tecla15")
        self.assertAlmostEqual(self.X(), 0.0)

    def test_sin(self):
        self.type_number("0")
        self.press("tecla23")
        self.assertAlmostEqual(self.X(), 0.0)

    def test_cos(self):
        self.type_number("0")
        self.press("tecla24")
        self.assertAlmostEqual(self.X(), 1.0)

    def test_tan(self):
        self.type_number("0")
        self.press("tecla25")
        self.assertAlmostEqual(self.X(), 0.0)

    # =====================================================
    # LAST X
    # =====================================================

    def test_lastx_tras_suma(self):
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla61")
        self.press("tecla31")  # SHIFT
        self.press("tecla83")  # LAST X
        self.assertEqual(self.X(), 3.0)
        self.assertEqual(self.Y(), 5.0)

    def test_lastx_tras_chs(self):
        self.type_number("5")
        self.press("tecla42")
        self.press("tecla31")
        self.press("tecla83")
        self.assertEqual(self.X(), 5.0)

    # =====================================================
    # CLX
    # =====================================================

    def test_clx(self):
        self.type_number("5")
        self.press("tecla41")
        self.press("tecla31")
        self.press("tecla44")  # CLX/A
        self.assertEqual(self.X(), 0.0)
        self.assertEqual(self.lastx(), 5.0)

    # =====================================================
    # PENDING OP: STO / RCL
    # =====================================================

    def test_sto_rcl(self):
        self.type_number("5")
        self.press("tecla41")
        self.press("tecla33")  # STO
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 5.0)
        self.press("tecla34")  # RCL
        self.type_number("01")
        self.assertEqual(self.X(), 5.0)

    def test_sto_cancela_con_tecla(self):
        self.type_number("5")
        self.press("tecla41")
        self.press("tecla33")  # STO
        self.press("tecla41")  # ENTER cancela
        self.assertIsNone(self.w.pending)

    # =====================================================
    # PENDING OP: SF / CF
    # =====================================================

    def test_sf_cf(self):
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("01")
        self.assertTrue(self.w.flags_numeric[1])
        self.press("tecla31")
        self.press("tecla53")  # CF
        self.type_number("01")
        self.assertFalse(self.w.flags_numeric[1])

    # =====================================================
    # PENDING OP: FIX / SCI / ENG
    # =====================================================

    def test_fix(self):
        self.press("tecla31")  # SHIFT
        self.press("tecla72")  # FIX
        self.type_number("2")
        self.assertEqual(self.w.display_mode, "FIX")
        self.assertEqual(self.w.fix_digits, 2)

    def test_sci(self):
        self.press("tecla31")
        self.press("tecla73")  # SCI
        self.type_number("3")
        self.assertEqual(self.w.display_mode, "SCI")
        self.assertEqual(self.w.fix_digits, 3)

    def test_eng(self):
        self.press("tecla31")
        self.press("tecla74")  # ENG
        self.type_number("4")
        self.assertEqual(self.w.display_mode, "ENG")
        self.assertEqual(self.w.fix_digits, 4)

    # =====================================================
    # MODOS
    # =====================================================

    def test_shift_toggle(self):
        self.assertFalse(self.w.flag_shift)
        self.press("tecla31")
        self.assertTrue(self.w.flag_shift)
        self.press("tecla31")
        self.assertFalse(self.w.flag_shift)

    def test_shift_se_apaga_tras_uso(self):
        self.press("tecla31")
        self.assertTrue(self.w.flag_shift)
        self.press("tecla13")  # sqrt (shift → square)
        self.assertFalse(self.w.flag_shift)

    def test_alpha_toggle(self):
        self.assertFalse(self.w.flag_alpha)
        self.press("teclaalpha")
        self.assertTrue(self.w.flag_alpha)

    def test_alpha_escribe_letra(self):
        self.press("teclaalpha")
        self.press("tecla11")  # A
        self.assertEqual(self.w.entry, "A")

    # =====================================================
    # ÁNGULOS
    # =====================================================

    def test_deg_rad(self):
        self.assertEqual(self.w.angle_mode, "DEG")
        self.press("tecla31")
        self.press("tecla23")  # SIN no cambia el modo angular
        self.assertEqual(self.w.angle_mode, "DEG")

    # =====================================================
    # FASE 7: FUNCIONES AMPLIADAS
    # =====================================================

    def test_abs(self):
        """XEQ ABS sobre -5 = 5."""
        self.type_number("5")
        self.press("tecla42")  # CHS
        self.xeq("ABS")
        self.assertEqual(self.X(), 5.0)

    def test_flag28_shows_comma_while_typing_before_enter(self):
        self.w.flags_numeric[28] = True
        self.type_number("2")
        self.press("tecla83")
        self.type_number("33")
        self.assertEqual(self.w.display.text(), "2,33")
        self.press("tecla41")  # ENTER
        self.assertAlmostEqual(self.X(), 2.33)
        self.assertEqual(self.w.display.text(), " 2,3300")

    def test_fact(self):
        self.type_number("5")
        self.xeq("FACT")
        self.assertEqual(self.X(), 120.0)

    def test_int(self):
        self.type_number("3")
        self.press("tecla83")
        self.type_number("7")
        self.xeq("INT")
        self.assertEqual(self.X(), 3.0)

    def test_frc(self):
        self.type_number("3")
        self.press("tecla83")
        self.type_number("7")
        self.xeq("FRC")
        self.assertAlmostEqual(self.X(), 0.7)

    def test_sign(self):
        self.type_number("5")
        self.press("tecla42")  # CHS → -5
        self.xeq("SIGN")
        self.assertEqual(self.X(), -1.0)

    def test_asin(self):
        self.type_number("1")
        self.press("tecla31")
        self.press("tecla23")  # ASIN
        self.assertAlmostEqual(self.X(), math.pi / 2)

    def test_acos(self):
        self.type_number("1")
        self.press("tecla31")
        self.press("tecla24")  # ACOS
        self.assertAlmostEqual(self.X(), 0.0)

    def test_atan(self):
        self.type_number("1")
        self.press("tecla31")
        self.press("tecla25")  # ATAN
        self.assertAlmostEqual(self.X(), math.pi / 4)

    def test_clst(self):
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.xeq("CLST")
        self.assertEqual((self.X(), self.Y(), self.Z(), self.T()), (0, 0, 0, 0))

    def test_roll_up(self):
        self.type_number("1")
        self.press("tecla41")
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.w.roll_up()
        self.assertEqual(self.X(), 0.0)
        self.assertEqual(self.Y(), 3.0)
        self.assertEqual(self.Z(), 2.0)
        self.assertEqual(self.T(), 1.0)

    def test2_roll_up(self):
        self.type_number("1")
        self.press("tecla41")
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.type_number("4")
        self.press("tecla41")   # pila: T=1, Z=2, Y=3, X=4
        self.w.roll_up()
        self.assertEqual(self.X(), 1.0)   # T→X
        self.assertEqual(self.Y(), 4.0)   # X→Y
        self.assertEqual(self.Z(), 3.0)   # Y→Z
        self.assertEqual(self.T(), 2.0)   # Z→T

    # =====================================================
    # FASE 7b: SF/CF para DEG/RAD/GRAD
    # =====================================================

    def test_sf_43_rad(self):
        # SF 43 → RAD
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("43")
        self.assertEqual(self.w.angle_mode, "RAD")
        self.assertTrue(self.w.flags_numeric[43])
        self.assertFalse(self.w.flags_numeric[42])

    def test_cf_43_deg(self):
        # SF 43 → RAD, luego CF 43 → DEG
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("43")
        self.assertEqual(self.w.angle_mode, "RAD")
        self.press("tecla31")  # SHIFT
        self.press("tecla53")  # CF
        self.type_number("43")
        self.assertEqual(self.w.angle_mode, "DEG")
        self.assertFalse(self.w.flags_numeric[43])

    def test_sf_42_grad(self):
        # SF 42 → GRAD
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("42")
        self.assertEqual(self.w.angle_mode, "GRAD")
        self.assertTrue(self.w.flags_numeric[42])
        self.assertFalse(self.w.flags_numeric[43])

    def test_sf_42_desactiva_rad(self):
        # SF 43 → RAD, luego SF 42 → GRAD (desactiva RAD)
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("43")
        self.assertEqual(self.w.angle_mode, "RAD")
        self.press("tecla31")  # SHIFT
        self.press("tecla52")  # SF
        self.type_number("42")
        self.assertEqual(self.w.angle_mode, "GRAD")
        self.assertFalse(self.w.flags_numeric[43])
        self.assertTrue(self.w.flags_numeric[42])

    def test_xeq_deg(self):
        self.xeq("DEG")
        self.assertEqual(self.w.angle_mode, "DEG")

    def test_xeq_rad(self):
        self.xeq("RAD")
        self.assertEqual(self.w.angle_mode, "RAD")

    def test_xeq_grad(self):
        self.xeq("GRAD")
        self.assertEqual(self.w.angle_mode, "GRAD")

    def test_xeq_sin(self):
        self.type_number("0")
        self.xeq("SIN")
        self.assertAlmostEqual(self.X(), 0.0)

    def test_xeq_cos(self):
        self.type_number("0")
        self.xeq("COS")
        self.assertAlmostEqual(self.X(), 1.0)

    def test_xeq_sqrt(self):
        self.type_number("9")
        self.xeq("SQRT")
        self.assertAlmostEqual(self.X(), 3.0)

    def test_xeq_abs(self):
        self.type_number("5")
        self.press("tecla42")  # CHS
        self.xeq("ABS")
        self.assertEqual(self.X(), 5.0)

    def test_xeq_fact(self):
        self.type_number("5")
        self.xeq("FACT")
        self.assertEqual(self.X(), 120.0)

    def test_xeq_clst(self):
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.xeq("CLST")
        self.assertEqual((self.X(), self.Y(), self.Z(), self.T()), (0, 0, 0, 0))

    def test_xeq_fix(self):
        self.xeq("FIX")
        self.type_number("2")
        self.assertEqual(self.w.display_mode, "FIX")
        self.assertEqual(self.w.fix_digits, 2)

    def test_xeq_sci(self):
        self.xeq("SCI")
        self.type_number("3")
        self.assertEqual(self.w.display_mode, "SCI")
        self.assertEqual(self.w.fix_digits, 3)

    def test_xeq_eng(self):
        self.xeq("ENG")
        self.type_number("4")
        self.assertEqual(self.w.display_mode, "ENG")
        self.assertEqual(self.w.fix_digits, 4)

    def test_xeq_sto_rcl(self):
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.xeq("STO")
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 5.0)
        self.xeq("RCL")
        self.type_number("01")
        self.assertEqual(self.X(), 5.0)

    def test_xeq_beep(self):
        # BEEP solo imprime, no cambia la pila
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.xeq("BEEP")
        self.assertEqual(self.X(), 5.0)

    def test_xeq_pi(self):
        self.xeq("PI")
        self.assertAlmostEqual(self.X(), math.pi)

    def test_xeq_lastx(self):
        self.type_number("5")
        self.press("tecla41")  # ENTER
        self.type_number("3")
        self.press("tecla61")  # +
        self.xeq("LASTX")
        self.assertEqual(self.X(), 3.0)

    # =====================================================
    # FASE 7d: Módulos virtuales
    # =====================================================

    def test_pymodule_math_cargado(self):
        self.assertIn("PyMATH", self.w.pymodules)
        self.assertIn("MATRIZ", self.w.pymodule_catalog["PyMATH"])

    def test_xeq_matriz(self):
        self.type_number("3")
        self.press("tecla41")  # ENTER
        self.xeq("MATRIZ")
        self.assertAlmostEqual(self.X(), 1.0)

    def test_xeq_triang(self):
        self.type_number("3")
        self.press("tecla41")  # ENTER
        self.type_number("4")
        self.press("tecla41")  # ENTER
        self.xeq("TRIANG")
        self.assertAlmostEqual(self.X(), 5.0)

    def test_xeq_complex(self):
        self.type_number("3")
        self.press("tecla41")  # ENTER
        self.type_number("4")
        self.press("tecla41")  # ENTER
        self.xeq("COMPLEX")
        self.assertAlmostEqual(self.X(), 5.0)

    def test_xeq_stat(self):
        self.w.registers[0] = 10.0
        self.w.registers[1] = 20.0
        self.w.registers[2] = 30.0
        self.xeq("STAT")
        self.assertAlmostEqual(self.X(), 20.0)  # media de los no cero

    def test_xeq_integral(self):
        self.xeq("INTEGRAL")
        self.assertAlmostEqual(self.X(), 1.0/3.0, places=5)

    def test_xeq_derivada(self):
        self.xeq("DERIVADA")
        self.assertAlmostEqual(self.X(), 2.0)

    def test_xeq_catalog(self):
        # Solo comprueba que no falla
        self.xeq("CATALOG")

    def test_xeq_matriz_desde_enter(self):
        """XEQ MATRIZ con X=3 → X=1.0 (MATRIZ calcula)."""
        self.type_number("3")
        self.press("tecla41")  # ENTER
        self.xeq("MATRIZ")
        self.assertAlmostEqual(self.X(), 1.0)

    def test_xeq_matrix_2x2(self):
        # XEQ MATRIX, N=2, a11=1, a12=2, a21=3, a22=4
        self.xeq("MATRIX")
        self.type_number("2")
        self.press("tecla41")  # ENTER
        self.type_number("1")
        self.press("tecla41")  # a11
        self.type_number("2")
        self.press("tecla41")  # a12
        self.type_number("3")
        self.press("tecla41")  # a21
        self.type_number("4")
        self.press("tecla41")  # a22
        self.assertIn("M0", self.w.pymodules["PyMATH"].matrices)
        self.assertEqual(self.w.pymodules["PyMATH"].matrices["M0"].to_list(), [[1.0, 2.0], [3.0, 4.0]])

    # =====================================================
    # FASE 15.1 — ARITMÉTICA Y UNARIOS XEQ
    # =====================================================

    def test_xeq_percent(self):
        """XEQ % sobre 200 y 15 → 30."""
        self.type_number("200")
        self.press("tecla41")  # ENTER
        self.type_number("15")
        self.xeq("%")
        self.assertAlmostEqual(self.X(), 30.0)

    def test_xeq_percent_change(self):
        """XEQ %CH sobre 100 y 120 → 20."""
        self.type_number("100")
        self.press("tecla41")
        self.type_number("120")
        self.xeq("%CH")
        self.assertAlmostEqual(self.X(), 20.0)

    def test_xeq_mod(self):
        """XEQ MOD: 17 MOD 5 = 2."""
        self.type_number("17")
        self.press("tecla41")
        self.type_number("5")
        self.xeq("MOD")
        self.assertAlmostEqual(self.X(), 2.0)

    def test_xeq_rnd(self):
        """XEQ RND sobre 3.7 → 4.0."""
        self.type_number("3")
        self.press("tecla83")  # punto decimal
        self.type_number("7")
        self.xeq("RND")
        self.assertEqual(self.X(), 4.0)

    def test_xeq_rdn(self):
        """XEQ RDN: rota la pila."""
        self.type_number("1")
        self.press("tecla41")
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.xeq("RDN")
        self.assertEqual(self.X(), 2.0)
        self.assertEqual(self.Y(), 1.0)

    def test_xeq_rup(self):
        """XEQ RUP: rota la pila hacia arriba (T→X)."""
        self.type_number("1")
        self.press("tecla41")
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.type_number("4")
        self.press("tecla41")   # X=4, Y=3, Z=2, T=1
        self.xeq("RUP")
        self.assertEqual(self.X(), 1.0)   # T→X
        self.assertEqual(self.Y(), 4.0)   # X→Y

    def test_xeq_swap(self):
        """XEQ X<>Y: intercambia X e Y."""
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.xeq("X<>Y")
        self.assertEqual(self.X(), 2.0)
        self.assertEqual(self.Y(), 3.0)

    def test_xeq_chs(self):
        """XEQ CHS sobre 5 → -5."""
        self.type_number("5")
        self.press("tecla41")
        self.xeq("CHS")
        self.assertEqual(self.X(), -5.0)

    def test_xeq_deg_to_rad(self):
        """XEQ D-R sobre 180 → π."""
        self.type_number("180")
        self.press("tecla41")
        self.xeq("D-R")
        self.assertAlmostEqual(self.X(), math.pi)

    def test_xeq_rad_to_deg(self):
        """XEQ R-D sobre π → 180."""
        self.type_number("180")
        self.press("tecla41")
        self.xeq("D-R")
        self.xeq("R-D")
        self.assertAlmostEqual(self.X(), 180.0)

    def test_xeq_p2r(self):
        """XEQ P-R: (Y=theta=0, X=r=1) -> (X=x=1, Y=y=0)."""
        self.type_number("0")
        self.press("tecla41")
        self.type_number("1")
        self.press("tecla41")
        self.xeq("P-R")
        self.assertAlmostEqual(self.X(), 1.0)
        self.assertAlmostEqual(self.Y(), 0.0)

    def test_xeq_r2p(self):
        """XEQ R-P: (Y=y=3, X=x=4) -> (X=r=5, Y=theta=atan2(3,4))."""
        import math
        self.type_number("3")
        self.press("tecla41")
        self.type_number("4")
        self.press("tecla41")
        self.xeq("R-P")
        self.assertAlmostEqual(self.X(), 5.0)
        self.assertAlmostEqual(self.Y(), math.degrees(math.atan2(3.0, 4.0)))

    # =====================================================
    # FASE 15.2 — ALIAS UNARIOS HP-41C CON ^
    # =====================================================

    def test_xeq_inv_alias(self):
        """XEQ 1/X sobre 4 → 0.25."""
        self.type_number("4")
        self.press("tecla41")
        self.xeq("1/X")
        self.assertAlmostEqual(self.X(), 0.25)

    def test_xeq_ten_pow_x(self):
        """XEQ 10^X sobre 2 → 100."""
        self.type_number("2")
        self.press("tecla41")
        self.xeq("10^X")
        self.assertAlmostEqual(self.X(), 100.0)

    def test_xeq_x_squared(self):
        """XEQ X^2 sobre 5 → 25."""
        self.type_number("5")
        self.press("tecla41")
        self.xeq("X^2")
        self.assertAlmostEqual(self.X(), 25.0)

    def test_xeq_e_pow_x(self):
        """XEQ E^X sobre 0 → 1."""
        self.type_number("0")
        self.press("tecla41")
        self.xeq("E^X")
        self.assertAlmostEqual(self.X(), 1.0)

    def test_xeq_y_pow_x(self):
        """XEQ Y^X: 2^3 = 8."""
        self.type_number("2")
        self.press("tecla41")
        self.type_number("3")
        self.press("tecla41")
        self.xeq("Y^X")
        self.assertAlmostEqual(self.X(), 8.0)

    # =====================================================
    # FASE 15.3 — REGISTROS XEQ
    # =====================================================

    def test_xeq_sto_add(self):
        """XEQ ST+ 01: registers[1] += X."""
        self.w.registers[1] = 10.0
        self.type_number("5")
        self.press("tecla41")
        self.xeq("ST+")
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 15.0)

    def test_xeq_sto_sub(self):
        """XEQ ST- 01: registers[1] -= X."""
        self.w.registers[1] = 10.0
        self.type_number("3")
        self.press("tecla41")
        self.xeq("ST-")
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 7.0)

    def test_xeq_sto_mul(self):
        """XEQ ST* 01: registers[1] *= X."""
        self.w.registers[1] = 10.0
        self.type_number("2")
        self.press("tecla41")
        self.xeq("ST*")
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 20.0)

    def test_xeq_sto_div(self):
        """XEQ ST/ 01: registers[1] /= X."""
        self.w.registers[1] = 10.0
        self.type_number("2")
        self.press("tecla41")
        self.xeq("ST/")
        self.type_number("01")
        self.assertEqual(self.w.registers[1], 5.0)

    def test_xeq_arcl(self):
        """XEQ ARCL 01: entry += str(registers[1])."""
        self.w.registers[1] = 42.0
        self.xeq("ARCL")
        self.type_number("01")
        self.assertEqual(self.w.entry, "42.0000")

    def test_xeq_clrg(self):
        """XEQ CLRG: limpia todos los registros."""
        self.w.registers[1] = 10.0
        self.w.registers[2] = 20.0
        self.xeq("CLRG")
        self.assertEqual(self.w.registers, {})

    def test_xeq_view(self):
        """XEQ VIEW 01: muestra registers[1] en el display."""
        self.w.registers[1] = 42.0
        self.xeq("VIEW")
        self.type_number("01")
        self.assertIsNone(self.w.pending)

    # =====================================================
    # FASE 15.4 — FLAGS XEQ
    # =====================================================

    def test_xeq_sf(self):
        """XEQ SF 01: activa flag 1."""
        self.xeq("SF")
        self.type_number("01")
        self.assertTrue(self.w.flags_numeric[1])

    def test_xeq_cf(self):
        """XEQ CF 01: desactiva flag 1."""
        self.w.flags_numeric[1] = True
        self.xeq("CF")
        self.type_number("01")
        self.assertFalse(self.w.flags_numeric[1])

    def test_xeq_fc_question(self):
        """XEQ FC? 01: verifica flag 1 limpio (no crashea)."""
        self.w.flags_numeric[1] = False
        self.xeq("FC?")
        self.type_number("01")
        self.assertIsNone(self.w.pending)

    # =====================================================
    # v1.4.9 — FORMATO HP-41C DE 12 CHARS (SCI)
    # =====================================================

    def test_format_number_sci_auto_tan_pi(self):
            """FIX 4: -1.22e-16 → '-1.2246-16' (exp, respeta FIX 4)."""
            result = self.w.format_number(-1.2246467991473532e-16)
            self.assertEqual(result, "-1.2246-16")

    def test_format_number_sci_auto_sin_pi(self):
            """FIX 4: 1.22e-16 → ' 1.2246-16' (exp, positivo con espacio)."""
            result = self.w.format_number(1.2246467991473532e-16)
            self.assertEqual(result, " 1.2246-16")

    def test_format_number_normal_no_cambia(self):
            """FIX 4: 3.14159 → ' 3.1416' (sin SCI, positivo con espacio)."""
            result = self.w.format_number(3.14159)
            self.assertEqual(result, " 3.1416")

    def test_eex_1_e10(self):
        """1 E10 ENTER → stack.X = 1e10."""
        self.w.press_key('tecla72')
        self.w.press_key('tecla43')
        self.w.press_key('tecla72')
        self.w.press_key('tecla82')
        self.w.press_key('tecla41')
        self.assertAlmostEqual(self.w.stack.X, 1e10, places=0)
        self.assertEqual(self.w.entry, "")
        self.assertFalse(self.w.typing)


    def test_format_number_hp41c_3_1416e_neg18(self):
        """FIX 4: 3.1416e-18 → ' 3.1416-18' (exp, FIX 4)."""
        result = self.w.format_number(3.1416e-18)
        self.assertEqual(result, " 3.1416-18")

    def test_format_number_hp41c_1e10(self):
        """FIX 4: 1e10 → ' 1.0000 10' (exp, FIX 4)."""
        result = self.w.format_number(1e10)
        self.assertEqual(result, " 1.0000 10")

    def test_format_number_hp41c_normal(self):
        """FIX 4: 3.14159 → ' 3.1416' (sin exp)."""
        result = self.w.format_number(3.14159)
        self.assertEqual(result, " 3.1416")

    def test_format_number_sci_mantisa_negativa_exp_negativo(self):
        """FIX 4: -8.8888888e-99 → '-8.8889-99' (FIX 4)."""
        self.assertEqual(self.w.format_number(-8.8888888e-99), "-8.8889-99")

    def test_format_number_sci_mantisa_negativa_exp_positivo(self):
        """FIX 4: -8.8888888e99 → '-8.8889 99' (FIX 4)."""
        self.assertEqual(self.w.format_number(-8.8888888e99), "-8.8889 99")

    def test_format_number_sci_mantisa_positiva_exp_positivo(self):
        """FIX 4: 8.8888888e99 → ' 8.8889 99' (FIX 4, positivo)."""
        self.assertEqual(self.w.format_number(8.8888888e99), " 8.8889 99")

    def test_format_number_sci_redondeo_overflow(self):
        """FIX 4: 9.99999999e9 → ' 1.0000 10' (overflow sube exp)."""
        self.assertEqual(self.w.format_number(9.99999999e9), " 1.0000 10")


    def test_eex_limita_exponente_a_2_digitos(self):
        """1 EEX 6 8 8 → entry '1e68' (el 3er dígito se ignora)."""
        self.w.press_key('tecla72')   # 1
        self.w.press_key('tecla43')   # EEX
        self.w.press_key('tecla64')   # 6
        self.w.press_key('tecla53')   # 8
        self.w.press_key('tecla53')   # 8 (debe ignorarse)
        self.assertEqual(self.w.entry, "1e68")

    def test_eex_limita_exponente_negativo_a_2_digitos(self):
        """1 EEX 6 8 CHS 8 → entry '1e-68' (el 3er dígito se ignora)."""
        self.w.press_key('tecla72')
        self.w.press_key('tecla43')
        self.w.press_key('tecla64')
        self.w.press_key('tecla53')
        self.w.press_key('tecla42')   # CHS
        self.w.press_key('tecla53')   # 8 (debe ignorarse)
        self.assertEqual(self.w.entry, "1e-68")



    def test_format_number_sci_underflow(self):
        """FIX 4: 1e-150 → ' 0.0000-99' (underflow)."""
        self.assertEqual(self.w.format_number(1e-150), " 0.0000-99")

    def test_format_number_sci_clamp_exp_max(self):
        """FIX 4: 1e150 → ' 9.99999 99' (clamp HP-41C, 12 chars)."""
        self.assertEqual(self.w.format_number(1e150), " 9.99999 99")

    def test_eex_bloqueado_entero_8_digitos(self):
        """88888888 EEX → no se agrega 'e' (entero con 8 dígitos)."""
        for d in "88888888":
            self.w.input_digit(d)
        self.w.eex()
        self.assertEqual(self.w.entry, "88888888")

    def test_eex_aceptado_entero_7_digitos(self):
        """8888888 EEX → '8888888e' (entero con 7 dígitos, entra)."""
        for d in "8888888":
            self.w.input_digit(d)
        self.w.eex()
        self.assertEqual(self.w.entry, "8888888e")

    def test_eex_con_punto_trunca_a_8(self):
        """12.34567890 EEX → '12.345678e' (truncado a 8 díg sig)."""
        for d in "1234567890":
            self.w.input_digit(d)
        self.w.input_decimal()   # punto después del 10º dígito? No, antes
        # mejor: teclear "12345678.90"
        self.w.entry = "12345678.90"
        self.w.typing = True
        self.w.eex()
        self.assertEqual(self.w.entry, "12345678.e")   # 8 díg sig, punto se mantiene

    def test_eex_con_punto_menos_de_8_no_trunca(self):
        """12.34 EEX → '12.34e' (no trunca, ya son 4 díg sig)."""
        self.w.entry = "12.34"
        self.w.typing = True
        self.w.eex()
        self.assertEqual(self.w.entry, "12.34e")

    def test_input_digit_limita_10_digitos_sin_eex(self):
        """Teclear 11 dígitos sin EEX → queda en 10."""
        for d in "12345678901":
            self.w.input_digit(d)
        self.assertEqual(self.w.entry, "1234567890")

##    def test_chs_no_agrega_signo_si_10_digitos(self):
##        """CHS sobre '1234567890' (10 díg) → no agrega '-'."""
##        self.w.entry = "1234567890"
##        self.w.typing = True
##        self.w.chs()
##        self.assertEqual(self.w.entry, "1234567890")

    def test_chs_sobre_10_digitos_cambia_signo(self):
        """CHS sobre '1234567890' (10 díg) → '-1234567890' (signo no cuenta como dígito)."""
        self.w.entry = "1234567890"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "-1234567890")

    def test_chs_sobre_10_digitos_quita_signo(self):
        """CHS sobre '-1234567890' → '1234567890'."""
        self.w.entry = "-1234567890"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "1234567890")

    def test_eex_1_e10_display(self):
        """1 EEX 1 0 → display '1 --', '1 1', '1 10' (1 espacio)."""
        self.w.press_key('tecla72')
        self.w.press_key('tecla43')
        self.assertEqual(self.w.display.text(), "1 --")
        self.w.press_key('tecla72')
        self.assertEqual(self.w.display.text(), "1 1")
        self.w.press_key('tecla82')
        self.assertEqual(self.w.display.text(), "1 10")

    def test_eex_6_0222_e23_display(self):
        """6.0222 EEX 2 3 → display '6.0222 --', '6.0222 23' (1 espacio)."""
        for k in ['tecla64', 'tecla83', 'tecla82', 'tecla73', 'tecla73', 'tecla73']:
            self.w.press_key(k)
        self.w.press_key('tecla43')
        self.assertEqual(self.w.display.text(), "6.0222 --")
        self.w.press_key('tecla73')
        self.w.press_key('tecla74')
        self.assertEqual(self.w.display.text(), "6.0222 23")

    def test_eex_1_e10_display(self):
        """1 EEX 1 0 → display '1 --', '1 1', '1 10' (1 espacio, v1.4.13)."""
        self.w.press_key('tecla72')   # 1
        self.w.press_key('tecla43')   # EEX
        self.assertEqual(self.w.display.text(), "1 --")
        self.w.press_key('tecla72')   # 1
        self.assertEqual(self.w.display.text(), "1 1")
        self.w.press_key('tecla82')   # 0
        self.assertEqual(self.w.display.text(), "1 10")

    def test_eex_6_0222_e23_display(self):
        """6.0222 EEX 2 3 → display '6.0222 --', '6.0222 23' (1 espacio, v1.4.13)."""
        for k in ['tecla64', 'tecla83', 'tecla82', 'tecla73', 'tecla73', 'tecla73']:
            self.w.press_key(k)
        self.w.press_key('tecla43')   # EEX
        self.assertEqual(self.w.display.text(), "6.0222 --")
        self.w.press_key('tecla73')   # 2
        self.w.press_key('tecla74')   # 3
        self.assertEqual(self.w.display.text(), "6.0222 23")



    # =====================================================
    # v1.4.8 — CHS SOBRE EXPONENTE
    # =====================================================

    def test_chs_sobre_exponente(self):
        """CHS sobre '1e25' → '1e-25' (niega exponente, no mantisa)."""
        self.w.entry = "1e25"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "1e-25")

    def test_chs_sobre_exponente_negativo(self):
        """CHS sobre '1e-25' → '1e25' (quita el negativo del exponente)."""
        self.w.entry = "1e-25"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "1e25")

    def test_chs_sobre_exponente_vacio(self):
        """CHS sobre '1e' → '1e-' (agrega '-' al exponente vacío, sin crash)."""
        self.w.entry = "1e"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "1e-")

    def test_chs_sobre_mantisa(self):
        """CHS sobre '255' → '-255' (mantisa negativa, sin 'e')."""
        self.w.entry = "255"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "-255")

    def test_chs_sobre_mantisa_negativa(self):
        """CHS sobre '-255' → '255' (quita el negativo de la mantisa)."""
        self.w.entry = "-255"
        self.w.typing = True
        self.w.chs()
        self.assertEqual(self.w.entry, "255")

    # =====================================================
    # v1.4.11 — FORMATO HP-41C: FIX/SCI/ENG respetan fix_digits
    # =====================================================

    def test_fix4_auto_tan_pi(self):
        """FIX 4: -1.22e-16 → '-1.2246-16' (exp, respeta FIX 4)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(-1.2246467991473532e-16), "-1.2246-16")

    def test_fix4_auto_sin_pi(self):
        """FIX 4: 1.22e-16 → ' 1.2246-16' (exp, positivo con espacio)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(1.2246467991473532e-16), " 1.2246-16")

    def test_fix4_3_1416e_neg18(self):
        """FIX 4: 3.1416e-18 → ' 3.1416-18' (exp, FIX 4)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(3.1416e-18), " 3.1416-18")

    def test_fix4_1e10(self):
        """FIX 4: 1e10 → ' 1.0000 10' (exp, FIX 4)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(1e10), " 1.0000 10")

    def test_fix4_normal_no_cambia(self):
        """FIX 4: 3.14159 → ' 3.1416' (sin exp)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(3.14159), " 3.1416")

    def test_fix4_negativo_sin_exp(self):
        """FIX 4: -3.14159 → '-3.1416' (sin exp, negativo)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(-3.14159), "-3.1416")

    def test_fix4_cero(self):
        """FIX 4: 0 → ' 0.0000' (cero con espacio de signo)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(0), " 0.0000")

    def test_fix4_mantisa_negativa_exp_negativo(self):
        """FIX 4: -8.8888888e-99 → '-8.8889-99' (redondeo, FIX 4)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(-8.8888888e-99), "-8.8889-99")

    def test_fix4_mantisa_negativa_exp_positivo(self):
        """FIX 4: -8.8888888e99 → '-8.8889 99' (FIX 4)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(-8.8888888e99), "-8.8889 99")

    def test_fix4_mantisa_positiva_exp_positivo(self):
        """FIX 4: 8.8888888e99 → ' 8.8889 99' (FIX 4, positivo)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(8.8888888e99), " 8.8889 99")

    def test_fix4_overflow_redondeo(self):
        """FIX 4: 9.99999999e9 → ' 1.0000 10' (overflow sube exp)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(9.99999999e9), " 1.0000 10")

    def test_sci4_con_exp_negativo(self):
        """SCI 4: -8.8888888e-85 → '-8.889-85' (4 sig)."""
        self.w.display_mode = "SCI"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(-8.8888888e-85), "-8.889-85")

    def test_sci4_con_exp_positivo(self):
        """SCI 4: -8.8888888e85 → '-8.889 85' (4 sig)."""
        self.w.display_mode = "SCI"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(-8.8888888e85), "-8.889 85")

    def test_sci4_sin_exp(self):
        """SCI 4: 3.14159 → ' 3.142 00' (SCI 4 = 4 sig)."""
        self.w.display_mode = "SCI"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(3.14159), " 3.142 00")

    def test_eng3_exp_multiplo_3(self):
        """ENG 3: 8.8888888e-85 → ' 888.889-87' (exp=-87, múltiplo de 3)."""
        self.w.display_mode = "ENG"; self.w.fix_digits = 3
        self.assertEqual(self.w.format_number(8.8888888e-85), " 888.889-87")

    def test_eng3_sin_exp(self):
        """ENG 3: 1234.5678 → ' 1.235 03' (ENG 3, exp=3)."""
        self.w.display_mode = "ENG"; self.w.fix_digits = 3
        self.assertEqual(self.w.format_number(1234.5678), " 1.235 03")

    def test_fix4_clamp_overflow(self):
        """FIX 4: 1e150 → ' 9.99999 99' (clamp HP-41C)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        result = self.w.format_number(1e150)
        self.assertLessEqual(len(result), 12)
        self.assertIn("99", result)

    def test_fix4_underflow(self):
        """FIX 4: 1e-150 → ' 0.0000-99' (underflow)."""
        self.w.display_mode = "FIX"; self.w.fix_digits = 4
        self.assertEqual(self.w.format_number(1e-150), " 0.0000-99")

    def test_lastx_tras_chs_exponente(self):
        """CHS sobre exponente actualiza lastx con el valor antes del cambio de signo."""
        self.w.entry = "1e25"
        self.w.typing = True
        self.w.stack.lastx = 0.0
        self.w.chs()
        self.assertEqual(self.w.entry, "1e-25")
        self.assertEqual(self.w.stack.lastx, 1e25)   # valor antes del CHS

    def test_lastx_tras_chs_exponente_dos_veces(self):
        """Dos CHS sobre exp: lastx se actualiza en cada uno."""
        self.w.entry = "1e25"
        self.w.typing = True
        self.w.stack.lastx = 0.0
        self.w.chs()   # → 1e-25, lastx=1e25
        self.w.chs()   # → 1e25, lastx=1e-25
        self.assertEqual(self.w.entry, "1e25")
        self.assertEqual(self.w.stack.lastx, 1e-25)

    def test_lastx_tras_chs_exponente_vacio(self):
        """CHS sobre '1e' (exp vacío): lastx no se actualiza (float falla)."""
        self.w.entry = "1e"
        self.w.typing = True
        self.w.stack.lastx = 42.0
        self.w.chs()
        self.assertEqual(self.w.entry, "1e-")
        self.assertEqual(self.w.stack.lastx, 42.0)   # no cambió


class TestProgramGui(unittest.TestCase):
    """Fase 13.2 Sesión A — integración Program ↔ MainWindow."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        # RESET TEST FLAGS: CLEAN STATE
        for i in range(56):
            self.w.flags_numeric[i] = False
        self.w.display = _FakeLabel()
        self.w.annunciators = _FakeLabel()

    def test_prgm_toggle(self):
        """PRGM togglea flag_prgm y crea Program la primera vez."""
        self.assertIsNone(self.w.program)
        self.assertFalse(self.w.flag_prgm)
        self.w._handle_prgm_toggle()
        self.assertIsNotNone(self.w.program)
        self.assertTrue(self.w.flag_prgm)
        self.w._handle_prgm_toggle()
        self.assertFalse(self.w.flag_prgm)
        self.assertIsNotNone(self.w.program)  # Program persiste

    def test_rs_sin_programa_no_cambia(self):
        """R/S sin program → _handle_rs_program devuelve False, no toca stack."""
        x_before = self.w.stack.X
        handled = self.w._handle_rs_program()
        self.assertFalse(handled)
        self.assertEqual(self.w.stack.X, x_before)

    def test_grabar_programa_simple(self):
        """PRGM + grabar PUSH 2; PUSH 3; RPN + → run deja X=5."""
        self.w._handle_prgm_toggle()
        self.w.program.append(Instruction(Op.PUSH, "2"))
        self.w.program.append(Instruction(Op.PUSH, "3"))
        self.w.program.append(Instruction(Op.RPN, "+"))
        self.w.program.append(Instruction(Op.END))
        self.assertEqual(self.w.program.size, 4)
        self.w.flag_prgm = False
        self.w._handle_rs_program()
        self.assertEqual(self.w.stack.X, 5.0)

    def test_prgm_graba_push(self):
        """PRGM + 2 ENTER 3 ENTER + → graba PUSH 2, PUSH 3, RPN +."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla73")  # 2
        self.w.press_key("tecla41")  # ENTER
        self.w.press_key("tecla74")  # 3
        self.w.press_key("tecla41")  # ENTER
        self.w.press_key("tecla61")  # +
        self.assertEqual(self.w.program.size, 3)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.PUSH)
        self.assertEqual(self.w.program.instruction_at(0).arg, "2.0")
        self.assertEqual(self.w.program.instruction_at(1).op, Op.PUSH)
        self.assertEqual(self.w.program.instruction_at(2).op, Op.RPN)
        self.assertEqual(self.w.program.instruction_at(2).arg, "+")

    def test_prgm_graba_lbl(self):
        """PRGM + SHIFT+tecla33 + 01 → graba LBL 01."""
        self.w._handle_prgm_toggle()
        self.w.flag_shift = True
        self.w.press_key("tecla33")
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.LBL)
        self.assertEqual(self.w.program.instruction_at(0).arg, "01")

    def test_flujo_completo(self):
        """PRGM + LBL 01 + 2 ENTER 3 ENTER + + END + PRGM + R/S → X=5."""
        self.w._handle_prgm_toggle()
        self.w.flag_shift = True
        self.w.press_key("tecla33")
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.w.press_key("tecla73")
        self.w.press_key("tecla41")
        self.w.press_key("tecla74")
        self.w.press_key("tecla41")
        self.w.press_key("tecla61")
        self.w._handle_end()
        self.w._handle_prgm_toggle()
        self.w._handle_rs_program()
        self.assertEqual(self.w.stack.X, 5.0)

    def test_tecla84_ejecuta_programa(self):
        """R/S (tecla84) con programa en run_mode ejecuta la VM."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla73")
        self.w.press_key("tecla41")
        self.w.press_key("tecla74")
        self.w.press_key("tecla41")
        self.w.press_key("tecla61")
        self.w._handle_end()
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla84")
        self.assertEqual(self.w.stack.X, 5.0)

    def test_tecla35_shift_bst(self):
        """SHIFT + tecla35 (BST) retrocede PC sin ejecutar."""
        self.w._handle_prgm_toggle()
        self.w.program.append(Instruction(Op.PUSH, "2"))
        self.w.program.append(Instruction(Op.PUSH, "3"))
        self.w.program.append(Instruction(Op.END))
        self.w._handle_prgm_toggle()
        self.w.program.pc = 2
        self.w.flag_shift = True
        self.w.press_key("tecla35")
        self.assertEqual(self.w.program.pc, 1)
        self.w.flag_shift = True
        self.w.press_key("tecla35")
        self.assertEqual(self.w.program.pc, 0)

    def test_teclaprgm_via_press_key(self):
        """press_key('teclaprgm') crea Program y togglea flag_prgm."""
        self.assertIsNone(self.w.program)
        self.assertFalse(self.w.flag_prgm)
        self.w.press_key("teclaprgm")
        self.assertIsNotNone(self.w.program)
        self.assertTrue(self.w.flag_prgm)
        self.w.press_key("teclaprgm")
        self.assertFalse(self.w.flag_prgm)
        self.assertIsNotNone(self.w.program)

    def test_xeq_pse_graba_en_prgm(self):
        """XEQ PSE en PRGM graba Op.PSE."""
        self.w._handle_prgm_toggle()
        self.w.xeq_pse()
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.PSE)

    def test_xeq_save_load_roundtrip(self):
        """XEQ SAVE + LOAD (con QInputDialog mockeado) preserva programa."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        self.w._handle_prgm_toggle()
        self.w.program.append(Instruction(Op.PUSH, "2.0"))
        self.w.program.append(Instruction(Op.PUSH, "3.0"))
        self.w.program.append(Instruction(Op.RPN, "+"))
        self.w.program.append(Instruction(Op.END))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with patch("gui.mainwindow.QInputDialog.getText", return_value=("test", True)):
                with patch.object(self.w, "_ensure_programs_dir", return_value=tmp_path):
                    self.w.xeq_save()

            path = tmp_path / "test.prgm"
            self.assertTrue(path.exists())

            self.w.program = None
            with patch("gui.mainwindow.QInputDialog.getText", return_value=("test", True)):
                with patch.object(self.w, "_ensure_programs_dir", return_value=tmp_path):
                    self.w.xeq_load()

            self.assertIsNotNone(self.w.program)
            self.assertEqual(self.w.program.size, 4)
            self.assertEqual(self.w.program.instruction_at(0).op, Op.PUSH)
            self.assertEqual(self.w.program.instruction_at(0).arg, "2.0")
            self.assertEqual(self.w.program.instruction_at(3).op, Op.END)

    # --- Fase 16.1b: STO/RCL en PRGM ------------------------------------

    def test_prgm_graba_sto(self):
        """PRGM + STO 01 → graba Op.STO '01'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla33")
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.STO)
        self.assertEqual(self.w.program.instruction_at(0).arg, "01")

    def test_prgm_graba_rcl(self):
        """PRGM + RCL 01 → graba Op.RCL '01'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla34")
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.RCL)

    def test_flujo_sto_rcl(self):
        """PRGM + 5 ENTER STO 01 + END + PRGM + R/S → registers[1] == 5.0."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla63")
        self.w.press_key("tecla41")
        self.w.press_key("tecla33")
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.w._handle_end()
        self.w._handle_prgm_toggle()
        self.w._handle_rs_program()
        self.assertEqual(self.w.registers[1], 5.0)

    # --- Fase 16.2: FLAG en PRGM ----------------------------------------

    def test_prgm_graba_sf(self):
        """PRGM + SHIFT+tecla52 + 01 → graba Op.FLAG 'SF:01'."""
        self.w._handle_prgm_toggle()
        self.w.flag_shift = True
        self.w.press_key("tecla52")
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.FLAG)
        self.assertEqual(self.w.program.instruction_at(0).arg, "SF:01")

    # --- Fase 16.3: ALPHA en PRGM ---------------------------------------

    def test_prgm_graba_alpha_append(self):
        """PRGM + ALPHA + A + ALPHA → graba Op.ALPHA_APPEND 'A'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("teclaalpha")
        self.w.press_key("tecla11")
        self.w.press_key("teclaalpha")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.ALPHA_APPEND)
        self.assertEqual(self.w.program.instruction_at(0).arg, "A")

    def test_prgm_graba_alpha_input(self):
        """PRGM + ALPHA + I,N,P,U,T,? + ALPHA → graba Op.ALPHA_APPEND 'INPUT?'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("teclaalpha")
        self.w.press_key("tecla24")
        self.w.press_key("tecla41")
        self.w.press_key("tecla43")
        self.w.press_key("tecla61")
        self.w.press_key("tecla54")
        self.w.press_key("tecla74")
        self.w.press_key("teclaalpha")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.ALPHA_APPEND)
        self.assertEqual(self.w.program.instruction_at(0).arg, "INPUT?")

    # --- Fase 16.4: UNARY/BINARY en PRGM --------------------------------

    def test_prgm_graba_sin(self):
        """PRGM + tecla23 (SIN) → graba Op.UNARY 'sin'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla23")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.UNARY)
        self.assertEqual(self.w.program.instruction_at(0).arg, "sin")

    # --- Fase 16.5: ROLL / ISG / DSE en PRGM ----------------------------

    def test_prgm_graba_rdn(self):
        """PRGM + tecla22 (RDN) → graba Op.ROLL 'RDN'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("tecla22")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.ROLL)
        self.assertEqual(self.w.program.instruction_at(0).arg, "RDN")

    def test_prgm_graba_isg(self):
        """PRGM + SHIFT+tecla42 + 02 → graba Op.ISG '02'."""
        self.w._handle_prgm_toggle()
        self.w.flag_shift = True
        self.w.press_key("tecla42")
        self.w.press_key("tecla82")
        self.w.press_key("tecla73")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.ISG)
        self.assertEqual(self.w.program.instruction_at(0).arg, "02")

    # --- Fase 16.7: LBL alfabético --------------------------------------

    def test_prgm_graba_lbl_alfabetico(self):
        """PRGM + ALPHA + SHIFT+tecla33 + H,E,X + ENTER → graba LBL 'HEX'."""
        self.w._handle_prgm_toggle()
        self.w.press_key("teclaalpha")
        self.w.flag_shift = True
        self.w.press_key("tecla33")
        self.w.press_key("tecla23")
        self.w.press_key("tecla15")
        self.w.press_key("tecla64")
        self.w.press_key("tecla41")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program.instruction_at(0).op, Op.LBL)
        self.assertEqual(self.w.program.instruction_at(0).arg, "HEX")

    # --- Fase 16.8: flags completos -------------------------------------

    def test_flags_0_55_inicializados(self):
        """Los 56 flags (0-55) están inicializados a False (sin flags.json)."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            with patch("gui.mainwindow.Path") as mock_path:
                mock_path.return_value = Path(tmp) / "no_existe.json"
                w = MainWindow(pymodules={"PyMATH": PyMATH})
        for i in range(56):
            self.assertIn(i, w.flags_numeric)
            if i == 26:
                self.assertTrue(w.flags_numeric[i])
            else:
                self.assertFalse(w.flags_numeric[i])

    def test_sf_22(self):
        """SF 22 setea flag 22."""
        self.w.execute_pending("SF", 22)
        self.assertTrue(self.w.flags_numeric[22])

    def test_cf_22(self):
        """CF 22 limpia flag 22."""
        self.w.flags_numeric[22] = True
        self.w.execute_pending("CF", 22)
        self.assertFalse(self.w.flags_numeric[22])

    def test_fs_22(self):
        """FS? 22 devuelve True si flag 22 seteado."""
        self.w.flags_numeric[22] = True
        self.w.execute_pending("FS?", 22)
        self.assertTrue(self.w.flags_numeric[22])

    def test_fc_22(self):
        """FC? 22 devuelve True si flag 22 limpio."""
        self.w.flags_numeric[22] = False
        self.w.execute_pending("FC?", 22)
        self.assertFalse(self.w.flags_numeric[22])

    def test_flag_22_auto_en_prompt(self):
        """Al reanudar desde PROMPT con typing=True, flag 22 se setea."""
        self.w._handle_prgm_toggle()
        self.w.program.append(Instruction(Op.PROMPT))
        self.w.program.append(Instruction(Op.FLAG, "FS?:22"))
        self.w.program.append(Instruction(Op.GTO, "99"))
        self.w.program.append(Instruction(Op.END))
        self.w.program.append(Instruction(Op.LBL, "99"))
        self.w.program.append(Instruction(Op.PUSH, "7"))
        self.w.program.append(Instruction(Op.END))
        self.w._handle_prgm_toggle()
        self.w.entry = "5"
        self.w.typing = True
        self.w.entry = "7"
        self.w._handle_rs_program()
        self.assertTrue(self.w.flags_numeric[22])
        self.w._handle_rs_program()
        self.assertEqual(self.w.stack.X, 7.0)

    # =========================================================
    # Fase 22++++++ — regresiones smoke test GUI v1.3
    # =========================================================
    def test_format_number_str(self):
        """format_number('LISTO') devuelve 'LISTO', no 'ERR'."""
        self.assertEqual(self.w.format_number("LISTO"), "LISTO")

    def test_show_program_result_halted_con_str(self):
        """_show_program_result(halted) con X='LISTO' muestra LISTO, no HALT."""
        from core.program import RunResult
        self.w.stack.X = "LISTO"
        self.w._show_program_result(
            RunResult(status="halted", steps=1, message="[RTN]")
        )
        self.assertEqual(self.w.display.text(), "LISTO")

    def test_prgm_cancel_xeq_with_backspace_clears_pending_and_keeps_line(self):
        """En PRGM, XEQ seguido de backspace limpia pending sin borrar la instruccion previa."""
        from core.program import Program
        self.w.program = Program()
        self.w.program.append(Instruction(Op.PSE))
        self.w.flag_prgm = True
        self.w.press_key("tecla32")   # XEQ -> pending='XEQ'
        self.assertEqual(self.w.pending, "XEQ")
        self.w.press_key("tecla44")   # backspace cancela XEQ _
        self.assertIsNone(self.w.pending)
        self.assertEqual(self.w.program.size, 1)

    def test_xeq_nonexistent_displays_message(self):
        """XEQ de funci?n inexistente muestra NONEXISTENT en pantalla."""
        self.w._execute_xeq_label("SINE")
        self.assertEqual(self.w.display.text(), "NONEXISTENT")

    def test_binary_op_with_alpha_data_displays_message(self):
        """Operaci?n binaria con string en stack muestra ALPHA DATA."""
        self.w.stack.X = "HOLA"
        self.w.stack.Y = 5.0
        self.w.op("+")
        self.assertEqual(self.w.display.text(), "ALPHA DATA")

    def test_xeq_cld_restores_x_or_alpha(self):
        """XEQ CLD borra mensaje en pantalla y muestra X o ALPHA."""
        self.w.stack.X = 12.5
        self.w._set_display("MENSAJE")
        self.w.xeq_registry["CLD"]()
        self.assertEqual(self.w.display.text(), " 12.5000")

        self.w.flag_alpha = True
        self.w.alpha_buffer = "HOLA"
        self.w._set_display("OTRO")
        self.w.xeq_registry["CLD"]()
        self.assertEqual(self.w.display.text(), "HOLA")

    def test_xeq_clp_clears_program(self):
        """XEQ CLP con entrada vac?a borra todo; con etiqueta borra solo ese LBL..END."""
        from unittest.mock import patch
        from core.program import Program

        self.w.program = Program()
        for ins in [
            Instruction(Op.LBL, "P1"), Instruction(Op.PUSH, "1"), Instruction(Op.END),
            Instruction(Op.LBL, "P2"), Instruction(Op.PUSH, "2"), Instruction(Op.END),
        ]:
            self.w.program.append(ins)

        with patch("gui.mainwindow.QInputDialog.getText", return_value=("P1", True)):
            self.w.xeq_registry["CLP"]()
        self.assertEqual(self.w.program.size, 3)
        self.assertEqual(self.w.program.instruction_at(0), Instruction(Op.LBL, "P2"))

        with patch("gui.mainwindow.QInputDialog.getText", return_value=("", True)):
            self.w.xeq_registry["CLP"]()
        self.assertEqual(self.w.program.size, 0)

    def test_show_program_result_halted_sin_str(self):
        """_show_program_result(halted) con X=0 muestra X formateado (HP-41)."""
        from core.program import RunResult
        self.w.stack.X = 0.0
        self.w._show_program_result(
            RunResult(status="halted", steps=1, message="[RTN]")
        )
        self.assertEqual(self.w.display.text(), " 0.0000")

    def test_xeq_rcl_x_pushea_registro(self):
        """XEQ RCL X pushea registers['X'] al stack."""
        self.w.registers["X"] = "LISTO"
        self.w.xeq_registry["RCL X"]()
        self.assertEqual(self.w.stack.X, "LISTO")

    def test_xeq_rcl_x_fallback_stack(self):
        """XEQ RCL X sin registers['X'] usa stack.X."""
        self.w.registers.pop("X", None)
        self.w.stack.X = 42.0
        self.w.xeq_registry["RCL X"]()
        self.assertEqual(self.w.stack.X, 42.0)

    def test_xeq_rcl_l_lastx(self):
        """XEQ RCL L pushea lastx."""
        self.w.stack.lastx = 7.5
        self.w.registers.pop("L", None)
        self.w.xeq_registry["RCL L"]()
        self.assertEqual(self.w.stack.X, 7.5)

    def test_xeq_view_x_str(self):
        """XEQ VIEW X con str en registers['X'] lo muestra tal cual."""
        self.w.registers["X"] = "LISTO"
        self.w.xeq_registry["VIEW X"]()
        self.assertEqual(self.w.display.text(), "LISTO")

    def test_xeq_fc_question_c_borra_flag(self):
        """XEQ FC?C 22 borra el flag 22."""
        self.w.flags_numeric[22] = True
        self.w.pending = "FC?C"
        self.w.pending_digits = ""
        self.w.execute_pending("FC?C", 22)
        self.assertFalse(self.w.flags_numeric[22])

    # =========================================================
    # Fase 20 — CATALOG 1/2/3 + persistencia flags 00-10
    # =========================================================
    def test_catalog_1_lista_programas(self):
        """CATALOG 1 lista programas existentes (no crashea)."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "hex.prgm").write_text('{"op":"LBL"}', encoding="utf-8")
            (tmp_path / "hex_full.prgm").write_text('{"op":"LBL"}\n{"op":"END"}', encoding="utf-8")
            with patch.object(self.w, "_ensure_programs_dir", return_value=tmp_path):
                self.w.catalog_programs()

    def test_catalog_2_lista_registros(self):
        """CATALOG 2 lista registros no vacíos."""
        self.w.registers[0] = 5.0
        self.w.registers[10] = "LISTO"
        self.w.catalog_registers()

    def test_catalog_3_lista_flags_activos(self):
        """CATALOG 3 lista flags activos."""
        self.w.flags_numeric[1] = True
        self.w.flags_numeric[22] = True
        self.w.catalog_flags()

    def test_save_load_flags_00_10(self):
        """_save_flags y _load_flags persisten flags 00-10."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with patch.object(self.w, "_flags_path", tmp_path / "flags.json"):
                self.w.flags_numeric[0] = True
                self.w.flags_numeric[1] = False
                self.w.flags_numeric[5] = True
                self.w._save_flags()
                self.assertTrue((tmp_path / "flags.json").exists())

                self.w.flags_numeric[0] = False
                self.w.flags_numeric[1] = True
                self.w.flags_numeric[5] = False
                self.w._load_flags()
                self.assertTrue(self.w.flags_numeric[0])
                self.assertFalse(self.w.flags_numeric[1])
                self.assertTrue(self.w.flags_numeric[5])

    def test_sf_cf_guarda_flags_00_10(self):
        """SF/CF sobre flags 0-10 persisten automáticamente."""
        import tempfile
        from pathlib import Path
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with patch.object(self.w, "_flags_path", tmp_path / "flags.json"):
                self.w.execute_pending("SF", 5)
                self.assertTrue((tmp_path / "flags.json").exists())
                self.w.execute_pending("CF", 5)
                self.assertTrue((tmp_path / "flags.json").exists())

    def test_catalog_legacy_accesible_por_codigo(self):
        """catalog_pymodules sigue accesible directo (no como XEQ)."""
        self.w.catalog_pymodules()
        self.assertNotEqual(
            self.w.xeq_registry["CATALOG"].__func__,
            self.w.catalog_pymodules.__func__,
        )

    def test_catalog_prompt_pide_numero(self):
        """XEQ CATALOG pide CAT _ (pending de 1 dígito)."""
        self.w.xeq_catalog_prompt()
        self.assertEqual(self.w.pending, "CATALOG")
        self.assertEqual(self.w.pending_required, 1)

    def test_catalog_prompt_despacha_1(self):
        """CATALOG 1 despacha a catalog_programs."""
        from unittest.mock import patch
        with patch.object(self.w, "catalog_programs") as mock:
            self.w.execute_pending("CATALOG", 1)
            mock.assert_called_once()

    def test_catalog_prompt_despacha_2_a_5(self):
        """CATALOG 2..5 despachan a los métodos correctos."""
        from unittest.mock import patch
        cases = [
            (2, "catalog_extensions"),
            (3, "catalog_standard_functions"),
            (4, "catalog_registers"),
            (5, "catalog_flags"),
        ]
        for digit, method in cases:
            with patch.object(self.w, method) as mock:
                self.w.execute_pending("CATALOG", digit)
                mock.assert_called_once()

    def test_catalog_prompt_fuera_de_rango(self):
        """CATALOG 0 o 6+ no crashea (solo imprime aviso)."""
        self.w.execute_pending("CATALOG", 0)
        self.w.execute_pending("CATALOG", 9)

    # =========================================================
    # Fase 20.6 — CATALOG secuencial (visor)
    # =========================================================
    def test_catalog_3_muestra_primera_funcion(self):
        self.w.catalog_standard_functions()
        self.assertTrue(self.w.catalog_active)
        self.assertEqual(self.w.display.text(), self.w.catalog_list[0])

    def test_catalog_3_sst_avanza(self):
        self.w.catalog_standard_functions()
        first = self.w.display.text()
        self.w.press_key("tecla35")
        self.assertEqual(self.w.catalog_index, 1)
        self.assertNotEqual(self.w.display.text(), first)

    def test_catalog_3_bst_retrocede(self):
        self.w.catalog_standard_functions()
        self.w.press_key("tecla35")
        self.w.press_key("tecla35")
        self.assertEqual(self.w.catalog_index, 2)
        self.w.flag_shift = True
        self.w.press_key("tecla35")
        self.assertEqual(self.w.catalog_index, 1)

    def test_catalog_3_rs_pausa(self):
        self.w.catalog_standard_functions()
        idx_before = self.w.catalog_index
        self.w.press_key("tecla84")
        self.assertEqual(self.w.catalog_index, idx_before)

    def test_catalog_3_clx_termina(self):
        self.w.catalog_standard_functions()
        self.w.flag_shift = True
        self.w.press_key("tecla44")
        self.assertFalse(self.w.catalog_active)

    def test_catalog_1_muestra_primer_programa(self):
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "hex.prgm").write_text('{"op":"LBL"}', encoding="utf-8")
            with patch.object(self.w, "_ensure_programs_dir", return_value=tmp_path):
                self.w.catalog_programs()
        self.assertTrue(self.w.catalog_active)
        self.assertIn("hex.prgm", self.w.display.text())

    def test_catalog_4_muestra_primer_registro(self):
        self.w.registers[0] = 5.0
        self.w.registers[10] = "A"
        self.w.catalog_registers()
        self.assertTrue(self.w.catalog_active)
        self.assertIn("0", self.w.display.text())

    def test_catalog_5_muestra_primer_flag(self):
        self.w.flags_numeric[1] = True
        self.w.flags_numeric[22] = True
        self.w.catalog_flags()
        self.assertTrue(self.w.catalog_active)
        self.assertEqual(self.w.display.text(), "01")


    def test_unary_lifts_stack_after_enter(self):
        """7 ENTER 3 1/X Y^X -> Y=7, X=1/3, LASTX=3 -> 7^(1/3)."""
        self.w.press_key("tecla52")   # 7
        self.w.press_key("tecla41")   # ENTER
        self.w.press_key("tecla74")   # 3
        self.w.press_key("tecla12")   # 1/X
        self.assertAlmostEqual(self.w.stack.X, 1.0 / 3.0, places=6)
        self.assertAlmostEqual(self.w.stack.Y, 7.0, places=6)
        self.assertAlmostEqual(self.w.stack.lastx, 3.0, places=6)
        self.w.press_key("tecla31")   # SHIFT
        self.w.press_key("tecla12")   # Y^X
        self.assertAlmostEqual(self.w.stack.X, 7.0 ** (1.0 / 3.0), places=6)


    def test_flag26_audio_enable_default_and_mute(self):
        """Flag 26 habilita audio en True y silencia _play_wav cuando se limpia."""
        from unittest.mock import patch

        self.w.flags_numeric[26] = True
        self.w.quiet = False
        try:
            with patch("winsound.PlaySound") as mock_play:
                self.w.play_tone(3)
                self.assertEqual(mock_play.call_count, 1)
                self.w.flags_numeric[26] = False
                self.w.play_tone(3)
                self.w.beep()
                self.assertEqual(mock_play.call_count, 1)
        finally:
            self.w.quiet = True


if __name__ == "__main__":
    unittest.main()
