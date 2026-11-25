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
    """v1.10.0: flag 9 = modo complejo (Y=real, X=imag)."""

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
        self.assertEqual(self.w.stack.Y, 3.0)   # real
        self.assertEqual(self.w.stack.X, 4.0)   # imag
        self.assertEqual(self.m.cplx_z, (3.0, 4.0))

    # ---------- unarias con flag ----------

    def test_sinz_flag_on(self):
        self.w.flags_numeric[9] = True
        self.w.stack.Y = 0.0    # real
        self.w.stack.X = 2.0    # imag → z = 2i
        self.m.sinz()
        # sin(2i) = i·sinh(2) → real 0, imag sinh(2)
        self.assertAlmostEqual(self.w.stack.Y, 0.0, places=6)
        self.assertAlmostEqual(self.w.stack.X, math.sinh(2.0), places=6)

    def test_sinz_flag_off(self):
        self.w.flags_numeric[9] = False
        self.m.cplx_z = (0.0, math.pi / 2)
        self.m.sinz()
        # flag off → _start_output (RE/IM)
        self.assertIsNotNone(self.m.output_state)
        self.assertEqual(self.m.output_state["labels"], ["RE", "IM"])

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
        self.assertTrue(math.isnan(self.w.stack.X))   # nan == nan es False
        self.assertEqual(self.w.stack.Y, before_y)


     # ---------- binarias con flag ----------

    def test_cadd_flag_on(self):
        self.w.flags_numeric[9] = True
        self.m.cplx_z = (1.0, 2.0)
        self.m.cplx_t = (3.0, 4.0)
        self.m.cadd()
        self.assertEqual(self.w.stack.Y, 4.0)   # real
        self.assertEqual(self.w.stack.X, 6.0)   # imag

    def test_cadd_flag_off(self):
        self.w.flags_numeric[9] = False
        self.m.cplx_z = (1.0, 2.0)
        self.m.cplx_t = (3.0, 4.0)
        self.m.cadd()
        self.assertIsNotNone(self.m.output_state)
        self.assertEqual(self.m.output_state["labels"], ["RE", "IM"])

    # ---------- deuda v1.10.x: zn sin flag ----------

    def test_zn_sin_flag(self):
        self.w.flags_numeric[9] = True   # aunque esté on, zn NO debe usar dispatch
        self.m.cplx_z = (0.0, 0.0)       # z=0
        self.w.stack.X = 2               # n=2
        self.m.zn()
        # zn con z=0 y n>0 → cplx_z=(0,0) vía _emit_complex (no dispatch)
        self.assertIsNotNone(self.m.output_state)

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


