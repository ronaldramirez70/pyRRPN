# =========================================================
# pyRRPN - Tests de indirección IND y GTO . nnn / GTO . .
# Archivo: tests/test_vm_indirection_and_gto.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.hp41_translator import from_hp41, to_hp41
from core.program import Instruction, Op, Program, VMContext
from core.stack import Stack
from gui.mainwindow import MainWindow


class TestVmIndirection(unittest.TestCase):
    def _run_hp41(self, source: str, *, registers=None, flags=None):
        p1 = from_hp41(source)
        p2 = from_hp41(to_hp41(p1))
        self.assertEqual(p1._instructions, p2._instructions)
        shown = []
        ctx = VMContext(
            stack=Stack(),
            registers=registers if registers is not None else {},
            flags=flags if flags is not None else {},
            alpha_buffer="",
            dispatch=lambda lbl, _c: None,
            on_display=lambda m: shown.append(m),
        )
        res = p1.run(ctx)
        return p1, ctx, res, shown

    def test_ind_arithmetic_flags_view_and_gto_xeq(self):
        source = """
        LBL "MAIN"
        5
        ST+ IND 01
        2
        ST* IND 01
        4
        ST/ IND 01
        SF IND 02
        FS? IND 02
        XEQ IND 03
        VIEW IND 01
        GTO IND 04
        999
        LBL 10
        111
        RTN
        LBL 20
        END
        """
        regs = {1: 10.0, 2: 3.0, 3: 10.0, 4: 20.0, 10: 6.0}
        _, ctx, res, shown = self._run_hp41(source, registers=regs)
        self.assertEqual(res.status, "completed")
        # ((6 + 5) * 2) / 4 = 5.5
        self.assertAlmostEqual(ctx.registers[10], 5.5)
        self.assertTrue(ctx.flags[3])
        self.assertEqual(ctx.stack.X, 111.0)
        self.assertTrue(any("VIEW 10 = 5.5" in m for m in shown))


class TestGtoDotNavigation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow()

    def tearDown(self):
        self.w.close()

    def test_gto_dot_nnn_and_gto_dot_dot_in_prgm(self):
        p = Program()
        for v in ("1", "2", "3", "4"):
            p.append(Instruction(Op.PUSH, v))
        self.w.program = p
        self.w.flag_prgm = True
        self.w.program.pc = 0

        # GTO . 002 -> pc = 2
        self.w.press_key("tecla31")
        self.w.press_key("tecla34")  # GTO
        self.w.press_key("tecla83")  # .
        self.assertEqual(self.w.pending, "GTO_DOT")
        self.w.press_key("tecla82")  # 0
        self.w.press_key("tecla82")  # 0
        self.w.press_key("tecla73")  # 2
        self.assertEqual(self.w.program.pc, 2)

        # GTO . . -> pc = size (4)
        self.w.press_key("tecla31")
        self.w.press_key("tecla34")  # GTO
        self.w.press_key("tecla83")  # .
        self.w.press_key("tecla83")  # .
        self.assertEqual(self.w.program.pc, 4)


if __name__ == "__main__":
    unittest.main()
