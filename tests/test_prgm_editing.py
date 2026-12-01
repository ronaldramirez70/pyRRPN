# =========================================================
# pyRRPN - Tests de edición e instrucciones PRGM (PR B)
# Archivo: tests/test_prgm_editing.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.program import Instruction, Op, Program
from gui.mainwindow import MainWindow


class TestProgramEditPure(unittest.TestCase):
    def test_insert_after_pc_and_delete_at_pc(self):
        p = Program()
        p.insert_after_pc(Instruction(Op.PUSH, "1.0"))
        p.insert_after_pc(Instruction(Op.PUSH, "3.0"))
        self.assertEqual(p.pc, 1)

        # Navegar a línea 0 e insertar en medio
        p.pc = 0
        p.insert_after_pc(Instruction(Op.PUSH, "2.0"))
        self.assertEqual(p.pc, 1)
        self.assertEqual(
            [i.arg for i in p._instructions],
            ["1.0", "2.0", "3.0"],
        )

        # Borrar línea 1 ('2.0') -> pc retrocede a 0
        removed = p.delete_at_pc()
        self.assertEqual(removed, Instruction(Op.PUSH, "2.0"))
        self.assertEqual(p.pc, 0)
        self.assertEqual([i.arg for i in p._instructions], ["1.0", "3.0"])


class TestPrgmKeyboardEditing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow()

    def tearDown(self):
        self.w.close()

    def test_insert_in_middle_and_delete_with_backspace(self):
        self.w.press_key("teclaprgm")
        # 1 ENTER, 3 ENTER
        self.w.press_key("tecla72")
        self.w.press_key("tecla41")
        self.w.press_key("tecla74")
        self.w.press_key("tecla41")
        self.assertEqual(self.w.program.size, 2)

        # BST a línea 0, insertar PUSH 2.0
        self.w.press_key("tecla31")
        self.w.press_key("tecla35")
        self.assertEqual(self.w.program.pc, 0)
        self.w.press_key("tecla73")
        self.w.press_key("tecla41")
        self.assertEqual(
            [i.arg for i in self.w.program._instructions],
            ["1.0", "2.0", "3.0"],
        )

        # While typing: tecla44 borra solo el dígito, NO la instrucción
        self.w.press_key("tecla52")  # '7'
        self.assertTrue(self.w.typing)
        self.w.press_key("tecla44")  # backspace del entry
        self.assertFalse(self.w.typing)
        self.assertEqual(self.w.program.size, 3)

        # Sin typing: tecla44 borra la instrucción actual ('2.0')
        self.w.press_key("tecla44")
        self.assertEqual(
            [i.arg for i in self.w.program._instructions],
            ["1.0", "3.0"],
        )

    def test_record_test_trig_lastx_pr_rp_rtn_stop_end(self):
        self.w.press_key("teclaprgm")

        # cos, SHIFT+cos (acos), SHIFT+- (X=Y?), SHIFT+. (LASTX), SHIFT+5 (P_R), R/S (STOP), SHIFT+R/S (END)
        self.w.press_key("tecla24")                 # UNARY cos
        self.w.press_key("tecla31")
        self.w.press_key("tecla24")                 # UNARY acos
        self.w.press_key("tecla31")
        self.w.press_key("tecla51")                 # TEST X=Y
        self.w.press_key("tecla31")
        self.w.press_key("tecla83")                 # LASTX
        self.w.press_key("tecla31")
        self.w.press_key("tecla63")                 # P_R
        self.w.press_key("tecla31")
        self.w.press_key("tecla43")                 # RTN
        self.w.press_key("tecla84")                 # STOP
        self.w.press_key("tecla31")
        self.w.press_key("tecla84")                 # END

        expected = [
            Instruction(Op.UNARY, "cos"),
            Instruction(Op.UNARY, "acos"),
            Instruction(Op.TEST, "X=Y"),
            Instruction(Op.LASTX),
            Instruction(Op.P_R),
            Instruction(Op.RTN),
            Instruction(Op.STOP),
            Instruction(Op.END),
        ]
        self.assertEqual(self.w.program._instructions, expected)


if __name__ == "__main__":
    unittest.main()
