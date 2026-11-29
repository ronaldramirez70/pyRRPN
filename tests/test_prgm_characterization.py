# =========================================================
# pyRRPN - Tests de caracterización PRGM (Fase 0)
# Archivo: tests/test_prgm_characterization.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.program import Instruction, Op, Program
from gui.mainwindow import MainWindow


class TestPrgmCharacterization(unittest.TestCase):
    """Red de seguridad previa al refactor de press_key()."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow()

    def tearDown(self):
        self.w.close()

    def _enter_prgm_with_program(self, instructions):
        p = Program()
        for inst in instructions:
            p.append(inst)
        p.pc = 0
        self.w.program = p
        self.w.flag_prgm = True

    def test_shift_sst_executes_bst_and_wraps_circularly_to_end(self):
        """En PRGM, desde pc=0, SHIFT + SST (BST) gira circularmente a la última línea."""
        self._enter_prgm_with_program([
            Instruction(Op.LBL, "A"),
            Instruction(Op.UNARY, "sqrt"),
            Instruction(Op.RTN),
        ])
        self.w.program.pc = 0

        self.w.press_key("tecla31")  # SHIFT
        self.assertTrue(self.w.flag_shift)

        self.w.press_key("tecla35")  # SST con shift -> BST
        self.assertFalse(self.w.flag_shift)
        self.assertEqual(self.w.program.pc, 2)
        self.assertTrue(self.w.display.text().startswith("02 "))

    def test_sst_wraps_circularly_from_end_to_00(self):
        """En PRGM, desde la última línea, SST gira circularmente a pc=0 (00)."""
        self._enter_prgm_with_program([
            Instruction(Op.LBL, "A"),
            Instruction(Op.UNARY, "sqrt"),
            Instruction(Op.RTN),
        ])
        self.w.program.pc = 2

        self.w.press_key("tecla35")  # SST
        self.assertEqual(self.w.program.pc, 0)
        self.assertTrue(self.w.display.text().startswith("00 "))

    def test_shift_sst_bst_steps_back_without_executing(self):
        """En PRGM, SHIFT + SST retrocede PC de 2 a 1 sin alterar el stack."""
        self._enter_prgm_with_program([
            Instruction(Op.PUSH, "9.0"),
            Instruction(Op.UNARY, "sqrt"),
            Instruction(Op.RTN),
        ])
        self.w.program.pc = 2
        x_before = self.w.stack.X

        self.w.press_key("tecla31")  # SHIFT
        self.w.press_key("tecla35")  # BST

        self.assertEqual(self.w.program.pc, 1)
        self.assertEqual(self.w.stack.X, x_before)
        self.assertTrue(self.w.display.text().startswith("01 "))

    def test_prgm_record_alpha_lbl_via_pending_lbl_then_alpha(self):
        """PRGM: SHIFT + tecla33 (LBL) -> ALPHA -> letras -> ENTER graba LBL alfabético."""
        self.w.press_key("teclaprgm")
        self.assertTrue(self.w.flag_prgm)

        self.w.press_key("tecla31")     # SHIFT
        self.w.press_key("tecla33")     # LBL (pending="LBL")
        self.assertEqual(self.w.pending, "LBL")

        self.w.press_key("teclaalpha")  # cambia a _pending_lbl_alpha
        self.assertTrue(self.w.flag_alpha)
        self.assertEqual(self.w._pending_lbl_alpha, "")

        self.w.press_key("tecla11")     # A
        self.w.press_key("tecla12")     # B
        self.assertEqual(self.w.display.text(), "LBL AB_")

        self.w.press_key("tecla41")     # ENTER confirma LBL
        self.assertIsNone(self.w._pending_lbl_alpha)
        self.assertFalse(self.w.flag_alpha)
        self.assertEqual(self.w.program.size, 1)
        self.assertEqual(self.w.program._instructions[0], Instruction(Op.LBL, "AB"))
        
        
    def test_prgm_record_alpha_lbl_with_alpha_already_active(self):
        """PRGM con ALPHA activo: SHIFT + tecla33 activa captura LBL y ALPHA la cierra."""
        self.w.press_key("teclaprgm")
        self.w.press_key("teclaalpha")  # ALPHA on
        self.assertTrue(self.w.flag_alpha)

        self.w.press_key("tecla31")     # SHIFT (en alpha)
        self.w.press_key("tecla33")     # _handle_sto_lbl_prgm (prioridad sobre ALPHA)
        self.assertEqual(self.w._pending_lbl_alpha, "")
        self.assertEqual(self.w.display.text(), "LBL _")

        self.w.press_key("tecla11")     # A
        self.w.press_key("teclaalpha")  # confirma LBL
        self.assertIsNone(self.w._pending_lbl_alpha)
        self.assertFalse(self.w.flag_alpha)
        self.assertEqual(self.w.program._instructions[0], Instruction(Op.LBL, "A"))

    def test_prgm_record_enter_numeric_and_bare_enter(self):
        """PRGM: ENTER con typing graba Op.PUSH; ENTER sin typing graba Op.ENTER."""
        self.w.press_key("teclaprgm")

        self.w.press_key("tecla62")  # 4
        self.w.press_key("tecla73")  # 2
        self.assertTrue(self.w.typing)
        self.w.press_key("tecla41")  # ENTER -> PUSH 42.0

        self.assertFalse(self.w.typing)
        self.w.press_key("tecla41")  # ENTER sin typing -> Op.ENTER

        self.assertEqual(self.w.program.size, 2)
        self.assertEqual(self.w.program._instructions[0], Instruction(Op.PUSH, "42.0"))
        self.assertEqual(self.w.program._instructions[1], Instruction(Op.ENTER, None))

    def test_prgm_record_unary_and_shifted_unary(self):
        """PRGM: tecla13 graba UNARY sqrt; SHIFT + tecla13 graba UNARY square."""
        self.w.press_key("teclaprgm")

        self.w.press_key("tecla13")  # sqrt
        self.w.press_key("tecla31")  # SHIFT
        self.w.press_key("tecla13")  # square

        self.assertFalse(self.w.flag_shift)
        self.assertEqual(self.w.program.size, 2)
        self.assertEqual(self.w.program._instructions[0], Instruction(Op.UNARY, "sqrt"))
        self.assertEqual(self.w.program._instructions[1], Instruction(Op.UNARY, "square"))


if __name__ == "__main__":
    unittest.main()
