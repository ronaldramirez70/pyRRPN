# =========================================================
# pyRRPN - Tests de XTOA (puros + integración GUI)
# Archivo: tests/test_xtoa.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.alpha_ops import ALPHA_MAX, xtoa_append
from core.program import Instruction, Op
from gui.mainwindow import MainWindow


class TestXtoaPure(unittest.TestCase):
    def test_numeric_ascii_and_special_codes(self):
        alpha, tone = xtoa_append(65.0, "")
        self.assertEqual(alpha, "A")
        self.assertFalse(tone)

        alpha, tone = xtoa_append(1, alpha)
        self.assertEqual(alpha, "A\u25b6")
        self.assertFalse(tone)

    def test_string_x_appends_like_arcl(self):
        alpha, tone = xtoa_append("HOLA", "^")
        self.assertEqual(alpha, "^HOLA")
        self.assertFalse(tone)

    def test_code_zero_and_overflow_emit_tone7(self):
        alpha, tone = xtoa_append(0, "ABC")
        self.assertEqual(alpha, "ABC")
        self.assertTrue(tone)

        alpha, tone = xtoa_append("XYZ", "A" * (ALPHA_MAX - 1))
        self.assertEqual(alpha, "A" * (ALPHA_MAX - 1) + "X")
        self.assertEqual(len(alpha), ALPHA_MAX)
        self.assertTrue(tone)

    def test_out_of_range_is_noop(self):
        self.assertEqual(xtoa_append(-5, "AB"), ("AB", False))
        self.assertEqual(xtoa_append(300, "AB"), ("AB", False))


class TestXtoaGui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow()

    def tearDown(self):
        self.w.close()

    def _run_xeq(self, label: str):
        self.w.entry = label
        self.w.execute_xeq()

    def test_consecutive_xeq_xtoa_accumulates_without_pop(self):
        self.w.stack.push(65.0)
        self._run_xeq("XTOA")
        self.assertEqual(self.w.stack.X, 65.0)
        self.assertEqual(self.w.alpha_buffer, "A")

        self.w.stack.push(66.0)
        self._run_xeq("XTOA")
        self.assertEqual(self.w.stack.X, 66.0)
        self.assertEqual(self.w.alpha_buffer, "AB")

    def test_xeq_xtoa_in_prgm_records_instruction(self):
        self.w.press_key("teclaprgm")
        self._run_xeq("XTOA")
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program._instructions[0], Instruction(Op.XEQ, "XTOA"))


if __name__ == "__main__":
    unittest.main()
