# =========================================================
# pyRRPN - Tests del modo complejo (flag 9) + ERROR Z ARG
# Archivo: tests/test_complex_mode.py
# =========================================================

import math
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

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


class TestComplexMode(unittest.TestCase):
    """v1.10.x: flag 9 = modo complejo. Convención: Entrada Y=imag, X=real. Salida X=real, Y=imag."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.m = self.w.pymodules["PyMATH"]
        # Flag 9 off por defecto
        self.w.flags_numeric[9] = False

    def tearDown(self):
        self.w.close()

    # ---------- flag ----------

    def test_flag_off_por_defecto(self):
        self.assertFalse(self.m._complex_mode())

    def test_flag_on(self):
        self.w.flags_numeric[9] = True
        self.assertTrue(self.m._complex_mode())

    # ---------- annunciator Z ----------

    def test_annunciator_z_off(self):
        self.w.flags_numeric[9] = False
        self.w.refresh_annunciators()
        self.assertNotIn("Z", self.w.annunciators.text())

    def test_annunciator_z_on(self):
        self.w.flags_numeric[9] = True
        self.w.refresh_annunciators()
        self.assertIn("Z", self.w.annunciators.text())

    # ---------- pila ----------

    def test_emit_complex_to_stack(self):
        self.m._emit_complex_to_stack((3.0, 4.0))
        self.assertEqual(self.w.stack.X, 3.0)   # real
        self.assertEqual(self.w.stack.Y, 4.0)   # imag

    # ---------- unarias con flag ----------

    def test_sinz_flag_off(self):
        self.w.flags_numeric[9] = False
        self.w.stack.Y = math.pi / 2   # imag
        self.w.stack.X = 0.0           # real
        self.m.sinz()
        self.assertAlmostEqual(self.w.stack.X, 0.0, places=6)
        self.assertAlmostEqual(self.w.stack.Y, math.sinh(math.pi / 2), places=6)

    def test_sinz_flag_on(self):
        self.w.flags_numeric[9] = True
        self.w.stack.Y = 2.0   # imag
        self.w.stack.X = 0.0   # real
        self.m.sinz()
        self.assertAlmostEqual(self.w.stack.X, 0.0, places=6)
        self.assertAlmostEqual(self.w.stack.Y, math.sinh(2.0), places=6)

    # ---------- ERROR Z ARG ----------

    def test_error_z_arg_pila_vacia(self):
        self.w.flags_numeric[9] = True
        self.w.stack.X = float("nan")
        self.w.stack.Y = float("nan")
        self.m.dispatch_complex("SINZ", __import__("cmath").sin)
        self.assertEqual(self.w.display.text(), "ERROR Z ARG")

    def test_error_z_arg_no_toca_pila(self):
        self.w.flags_numeric[9] = True
        self.w.stack.X = float("nan")
        self.w.stack.Y = 1.0
        before_y = self.w.stack.Y
        self.m.dispatch_complex("SINZ", __import__("cmath").sin)
        self.assertTrue(math.isnan(self.w.stack.X))
        self.assertEqual(self.w.stack.Y, before_y)

    # ---------- binarias con flag ----------

    def _set_binary_operands(self, first, second):
        """Carga A y B como cuatro valores de la pila siguiendo convención HP-41C.
        first = (real1, imag1)
        second = (real2, imag2)
        """
        self.w.stack.T = float(first[1])   # imag1
        self.w.stack.Z = float(first[0])   # real1
        self.w.stack.Y = float(second[1])  # imag2
        self.w.stack.X = float(second[0])  # real2

    def test_cadd_flag_on(self):
        self.w.flags_numeric[9] = True
        self._set_binary_operands((3.0, 4.0), (1.0, 2.0))
        self.m.cadd()
        self.assertEqual((self.w.stack.X, self.w.stack.Y), (4.0, 6.0))

    def test_cadd_flag_off(self):
        self.w.flags_numeric[9] = False
        self._set_binary_operands((3.0, 4.0), (1.0, 2.0))
        self.m.cadd()
        self.assertEqual((self.w.stack.X, self.w.stack.Y), (4.0, 6.0))
        self.assertEqual(self.m.output_state["labels"], ["U", "V"])
        self.assertEqual(self.m.output_state["values"], [4.0, 6.0])
        self.assertEqual(self.m._pending, "OUTPUT")
        self.assertEqual(self.w.registers[0], 4.0)
        self.assertEqual(self.w.registers[1], 6.0)

    def test_cmul_flag_on(self):
        self.w.flags_numeric[9] = True
        # (3+4i)*(5+6i) = -9+38i
        self._set_binary_operands((3.0, 4.0), (5.0, 6.0))
        self.m.cmul()
        self.assertAlmostEqual(self.w.stack.X, -9.0)
        self.assertAlmostEqual(self.w.stack.Y, 38.0)

    def test_cdiv_flag_on_respects_rpn_order(self):
        self.w.flags_numeric[9] = True
        # (3+4i)/(5+6i) = (39+2i)/61
        self._set_binary_operands((3.0, 4.0), (5.0, 6.0))
        self.m.cdiv()
        self.assertAlmostEqual(self.w.stack.X, 39.0 / 61.0)
        self.assertAlmostEqual(self.w.stack.Y, 2.0 / 61.0)

    def test_binary_command_through_xeq_registry(self):
        self.w.flags_numeric[9] = True
        # Queremos (3+4i) - (5+6i) = -2 - 2i
        # push(4), push(3), push(6), push(5) deja: T=4, Z=3, Y=6, X=5
        for value in (4.0, 3.0, 6.0, 5.0):
            self.w.stack.push(value)
        self.w.entry = "C-"
        self.w.typing = False
        self.w.execute_xeq()
        self.assertEqual((self.w.stack.X, self.w.stack.Y), (-2.0, -2.0))
        self.assertEqual((self.w.stack.T, self.w.stack.Z), (0.0, 0.0))

    def test_binary_result_consumes_operands(self):
        self.w.flags_numeric[9] = True
        # (3+4i) - (5+6i) = -2 - 2i
        self._set_binary_operands((3.0, 4.0), (5.0, 6.0))
        self.m.csub()
        self.assertEqual(self.w.stack.T, 0.0)
        self.assertEqual(self.w.stack.Z, 0.0)
        self.assertEqual(self.w.stack.lastx, 5.0)  # lastx es el valor de X antes de la op
        self.assertEqual(self.m.cplx_z, (-2.0, -2.0))

    def test_csub_flag_on_respects_rpn_order(self):
        self.w.flags_numeric[9] = True
        self._set_binary_operands((3.0, 4.0), (5.0, 6.0))
        self.m.csub()
        self.assertEqual((self.w.stack.X, self.w.stack.Y), (-2.0, -2.0))

    def test_cdiv_flag_on_zero_divisor(self):
        self.w.flags_numeric[9] = True
        self._set_binary_operands((1.0, 2.0), (0.0, 0.0))
        self.m.cdiv()
        self.assertTrue(math.isnan(self.w.stack.X))
        self.assertTrue(math.isnan(self.w.stack.Y))

    def test_binary_complex_zero_operands_are_valid(self):
        self.w.flags_numeric[9] = True
        self._set_binary_operands((0.0, 0.0), (0.0, 0.0))
        self.m.cadd()
        self.assertEqual((self.w.stack.X, self.w.stack.Y), (0.0, 0.0))

    def test_csub_flag_on_through_real_keyboard_xeq(self):
        # Ejecuta C- mediante la secuencia real de teclas HP-41.
        self.w.flags_numeric[9] = True

        digit_keys = {
            "3": "tecla74",
            "4": "tecla62",
            "5": "tecla63",
            "6": "tecla64",
        }
        for digit in ("3", "4", "5", "6"):
            self.w.press_key(digit_keys[digit])
            self.w.press_key("tecla41")

        # XEQ C-: XEQ, ALPHA, C, SHIFT, alpha-shift "-", ALPHA.
        self.w.press_key("tecla32")
        self.w.press_key("teclaalpha")
        self.w.press_key("tecla13")
        self.w.press_key("tecla31")
        self.w.press_key("tecla51")
        self.w.press_key("teclaalpha")

        self.assertEqual((self.w.stack.X, self.w.stack.Y), (-2.0, -2.0))
        self.assertEqual((self.w.stack.T, self.w.stack.Z), (0.0, 0.0))
        self.assertEqual(self.m.cplx_z, (-2.0, -2.0))
        self.assertFalse(self.w.flag_alpha)

    # ---------- deuda v1.10.x: zn sin flag ----------

    def test_zn_sin_flag(self):
        # ZN ahora siempre usa la pila, no depende del flag
        self.w.flags_numeric[9] = True
        # 0^2 = 0
        # Convención HP-41C: Z=imag=0.0, Y=real=0.0, X=n=2
        self.w.stack.Z = 0.0
        self.w.stack.Y = 0.0
        self.w.stack.X = 2
        self.m.zn()
        # Resultado en pila: X=real=0.0, Y=imag=0.0
        self.assertAlmostEqual(self.w.stack.X, 0.0)
        self.assertAlmostEqual(self.w.stack.Y, 0.0)

    # ---------- persistencia ----------

    def test_persistencia_flags_json(self):
        import tempfile
        from pathlib import Path
        original = self.w._flags_path
        try:
            with tempfile.TemporaryDirectory() as tmp:
                self.w._flags_path = Path(tmp) / "flags.json"
                self.w.flags_numeric[9] = True
                self.w._save_flags()
                self.w.flags_numeric[9] = False
                self.w._load_flags()
                self.assertTrue(self.w.flags_numeric[9])
        finally:
            self.w._flags_path = original

    def test_cz_toggle_on(self):
        self.w.flags_numeric[9] = False
        self.w.toggle_complex_mode(save=False)
        self.assertTrue(self.w.flags_numeric[9])
        self.assertIn("Z", self.w.annunciators.text())

    def test_cz_toggle_off(self):
        self.w.flags_numeric[9] = True
        self.w.toggle_complex_mode(save=False)
        self.assertFalse(self.w.flags_numeric[9])
        self.assertNotIn("Z", self.w.annunciators.text())

    def test_cz_small_keys_count(self):
        from gui.hp41_window import HP41Preview
        self.assertEqual(len(HP41Preview.SMALL_KEYS), 5)

    def test_cz_small_key_cs(self):
        from gui.hp41_window import HP41Preview
        ids = [key_id for (_name, key_id) in HP41Preview.SMALL_KEYS]
        self.assertIn("cs", ids)
