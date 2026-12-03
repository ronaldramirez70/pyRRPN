# =========================================================
# pyRRPN - Tests puros de core/pending_executor.py (sin Qt)
# Archivo: tests/test_pending_executor.py
# =========================================================

import unittest

from core.pending_executor import build_prgm_pending_instruction
from core.program import Instruction, Op


class TestPendingExecutorPure(unittest.TestCase):
    def test_build_prgm_pending_instruction(self):
        self.assertEqual(build_prgm_pending_instruction("STO", 5), Instruction(Op.STO, "05"))
        self.assertEqual(build_prgm_pending_instruction("SF", 9), Instruction(Op.FLAG, "SF:09"))
        self.assertEqual(build_prgm_pending_instruction("FC?C", 22), Instruction(Op.FLAG, "FC?C:22"))
        self.assertEqual(build_prgm_pending_instruction("RTN", 0), Instruction(Op.RTN))
        self.assertEqual(build_prgm_pending_instruction("FIX", 4), Instruction(Op.XEQ, "FIX 04"))
        self.assertEqual(build_prgm_pending_instruction("SCI", 2), Instruction(Op.XEQ, "SCI 02"))
        self.assertEqual(build_prgm_pending_instruction("ENG", 3), Instruction(Op.XEQ, "ENG 03"))
        self.assertIsNone(build_prgm_pending_instruction("GTO_LINE", 2))




class _FakeStack:
    def __init__(self, x=0.0):
        self.X = x
        self.pushed = []

    def push(self, val):
        self.pushed.append(val)
        self.X = val


class _FakeProgram:
    def __init__(self, labels=None):
        self.labels = labels or {}
        self.pc = 0

    def find_label(self, lbl):
        return self.labels.get(lbl)


class _FakeWin:
    def __init__(self):
        self.flag_prgm = False
        self.program = _FakeProgram({"03": 7})
        self.registers = {1: -3.9, 3: 10.0}
        self.stack = _FakeStack(5.0)
        self.flags_numeric = {}
        self.entry = ""
        self.display_mode = "FIX"
        self.fix_digits = 2
        self.last_display = ""
        self.logs = []
        self.xeq_calls = []
        self.saved_flags = 0
        self.synced_angle = 0

    def format_number(self, v):
        return f"{v:.2f}"

    def _set_display(self, text):
        self.last_display = text

    def _clear_entry(self):
        self.entry = ""

    def refresh(self):
        pass

    def _log(self, msg):
        self.logs.append(msg)

    def _sync_angle_from_flags(self):
        self.synced_angle += 1

    def _save_flags(self):
        self.saved_flags += 1

    def _execute_xeq_label(self, lbl):
        self.xeq_calls.append(lbl)


class TestPendingExecutorIndInteractive(unittest.TestCase):
    def test_ind_abs_and_interactive_ops(self):
        from core.pending_executor import execute_pending_op

        win = _FakeWin()
        execute_pending_op(win, "ST+ IND", 1)
        self.assertEqual(win.registers[3], 15.0)
        execute_pending_op(win, "ST- IND", 1)
        self.assertEqual(win.registers[3], 10.0)
        execute_pending_op(win, "ST* IND", 1)
        self.assertEqual(win.registers[3], 50.0)
        execute_pending_op(win, "ST/ IND", 1)
        self.assertEqual(win.registers[3], 10.0)

        execute_pending_op(win, "VIEW IND", 1)
        self.assertEqual(win.last_display, "10.00")

        execute_pending_op(win, "ARCL IND", 1)
        self.assertEqual(win.entry, "10.00")
        execute_pending_op(win, "ASTO IND", 1)
        self.assertEqual(win.registers[3], "10.00")
        self.assertEqual(win.entry, "")

        execute_pending_op(win, "STO IND", 1)
        self.assertEqual(win.registers[3], 5.0)
        win.stack.X = 0.0
        execute_pending_op(win, "RCL IND", 1)
        self.assertEqual(win.stack.X, 5.0)

        win.registers[2] = -42.6
        execute_pending_op(win, "SF IND", 2)
        self.assertTrue(win.flags_numeric[42])
        self.assertEqual(win.synced_angle, 1)
        execute_pending_op(win, "CF IND", 2)
        self.assertFalse(win.flags_numeric[42])

        execute_pending_op(win, "GTO IND", 1)
        self.assertEqual(win.program.pc, 7)
        execute_pending_op(win, "XEQ IND", 1)
        self.assertEqual(win.xeq_calls, ["03"])




class TestStackAddressingPending(unittest.TestCase):
    def test_input_controller_stack_and_ind_stack_sequences(self):
        from core.input_controller import InputController, ExecutePendingOp, SetDisplay

        ic = InputController()
        ic.state.pending = "STO"
        ic.state.pending_required = 2
        a1 = ic.handle_pending_key("tecla83")  # .
        self.assertIsInstance(a1[0], SetDisplay)
        self.assertEqual(a1[0].text, "STO . _")
        a2 = ic.handle_pending_key("tecla72")  # Z
        self.assertEqual(a2[0], ExecutePendingOp("STO", "Z"))

        # STO IND . X
        ic.state.pending = "STO"
        ic.state.pending_required = 2
        ic.handle_pending_key("tecla31")       # SHIFT -> STO IND
        a3 = ic.handle_pending_key("tecla83")  # .
        self.assertEqual(a3[0].text, "STO IND . _")
        a4 = ic.handle_pending_key("tecla64")  # X
        self.assertEqual(a4[0], ExecutePendingOp("STO IND", "X"))

    def test_execute_pending_op_stack_direct_and_ind(self):
        from core.pending_executor import execute_pending_op

        win = _FakeWin()
        win.stack.X = 3.0
        win.stack.Z = 99.0
        win.stack.lastx = -3.8
        execute_pending_op(win, "STO", "Z")
        self.assertEqual(win.stack.Z, 3.0)
        execute_pending_op(win, "RCL IND", "L")  # |int(-3.8)| = 3 -> R03 = 10.0
        self.assertEqual(win.stack.X, 10.0)
        self.assertEqual(build_prgm_pending_instruction("STO IND", "Z"), Instruction(Op.STO_IND, "Z"))




class TestRemainingIndOpcodes(unittest.TestCase):
    def test_prgm_build_and_hp41_roundtrip(self):
        from core.hp41_translator import _instruction_to_hp41, _line_to_instruction

        cases = [
            ("FIX IND", 2, Op.FIX_IND, "02", "FIX IND 02"),
            ("SCI IND", "X", Op.SCI_IND, "X", "SCI IND X"),
            ("ENG IND", 3, Op.ENG_IND, "03", "ENG IND 03"),
            ("ISG IND", 1, Op.ISG_IND, "01", "ISG IND 01"),
            ("DSE IND", 4, Op.DSE_IND, "04", "DSE IND 04"),
            ("TONE IND", 5, Op.TONE_IND, "05", "TONE IND 05"),
            ("SREG IND", 6, Op.SREG_IND, "06", "SREG IND 06"),
            ("X<> IND", 7, Op.X_SWAP_IND, "07", "X<> IND 07"),
        ]
        for op_name, arg, expected_op, expected_arg, hp41_txt in cases:
            instr = build_prgm_pending_instruction(op_name, arg)
            self.assertEqual(instr, Instruction(expected_op, expected_arg))
            self.assertEqual(_instruction_to_hp41(instr), hp41_txt)
            self.assertEqual(_line_to_instruction(hp41_txt), instr)

    def test_vm_and_interactive_remaining_ind(self):
        from core.pending_executor import execute_pending_op
        from core.program import Program, VMContext
        from core.stack import Stack

        xeq_calls = []
        ctx = VMContext(
            stack=Stack(),
            registers={1: -2.9, 2: 1.00301, 5: 7.0, 9: 42.0},
            flags={},
            alpha_buffer="",
            dispatch=lambda lbl, _c: xeq_calls.append(lbl),
        )
        ctx.stack.X = 11.0
        prog = Program()
        for ins in (
            Instruction(Op.FIX_IND, "1"),
            Instruction(Op.ISG_IND, "1"),
            Instruction(Op.TONE_IND, "5"),
            Instruction(Op.X_SWAP_IND, "5"),
        ):
            prog.append(ins)
        prog.run(ctx)
        self.assertEqual(ctx.display_mode, "FIX")
        self.assertEqual(ctx.fix_digits, 2)
        self.assertEqual(xeq_calls, ["TONE 07"])
        self.assertEqual(ctx.stack.X, 0.0)
        self.assertEqual(ctx.registers[7], 11.0)

        win = _FakeWin()
        win.registers[1] = 3
        win.registers[3] = 25.0
        win.stack.X = 99.0
        execute_pending_op(win, "FIX IND", 1)
        self.assertEqual((win.display_mode, win.fix_digits), ("FIX", 3))
        execute_pending_op(win, "X<> IND", 1)
        self.assertEqual(win.stack.X, 25.0)
        self.assertEqual(win.registers[3], 99.0)




class TestFlagInteractiveYesNoAndAnnunciators(unittest.TestCase):
    def test_fsc_yes_no_display_and_annunciators(self):
        from core.input_controller import InputController, ExecutePendingOp, RefreshAnnunciators
        from core.pending_executor import execute_pending_op

        ic = InputController()
        ic.state.pending = "FS?C"
        ic.state.pending_required = 2
        ic.handle_pending_key("tecla82")  # 0
        actions = ic.handle_pending_key("tecla72")  # 1 -> FS?C 01
        self.assertEqual(actions, [ExecutePendingOp("FS?C", 1), RefreshAnnunciators()])
        self.assertEqual(build_prgm_pending_instruction("FS?C", 1), Instruction(Op.FLAG, "FS?C:01"))
        self.assertEqual(build_prgm_pending_instruction("FS?C IND", 2), Instruction(Op.FLAG_IND, "FS?C:02"))

        win = _FakeWin()
        win.ann_refreshes = 0
        win.refresh_annunciators = lambda: setattr(win, "ann_refreshes", win.ann_refreshes + 1)

        execute_pending_op(win, "SF", 0)
        self.assertTrue(win.flags_numeric[0])
        self.assertEqual(win.ann_refreshes, 1)

        execute_pending_op(win, "FS?", 0)
        self.assertEqual(win.last_display, "YES")
        execute_pending_op(win, "FC?", 0)
        self.assertEqual(win.last_display, "NO")

        execute_pending_op(win, "FS?C", 0)
        self.assertEqual(win.last_display, "YES")
        self.assertFalse(win.flags_numeric[0])
        self.assertEqual(win.ann_refreshes, 2)

        execute_pending_op(win, "FC?C", 0)
        self.assertEqual(win.last_display, "YES")




class TestStoArithAndCatalogInd(unittest.TestCase):
    def test_sto_arith_keyboard_and_catalog_ind(self):
        from core.input_controller import (
            ExecutePendingOp,
            InputController,
            RefreshAnnunciators,
            RefreshDisplay,
            SetDisplay,
        )
        from core.pending_executor import execute_pending_op

        ic = InputController()
        # STO + 0 2 -> ST+ 02
        ic.state.pending = "STO"
        ic.state.pending_required = 2
        a1 = ic.handle_pending_key("tecla61")  # +
        self.assertEqual(a1, [SetDisplay("ST+ _ _")])
        ic.handle_pending_key("tecla82")       # 0
        a2 = ic.handle_pending_key("tecla73")  # 2
        self.assertEqual(a2, [ExecutePendingOp("ST+", 2), RefreshDisplay()])

        # STO - SHIFT 0 3 -> ST- IND 03
        ic.state.pending = "STO"
        ic.state.pending_required = 2
        ic.handle_pending_key("tecla51")       # -
        a3 = ic.handle_pending_key("tecla31")  # SHIFT -> ST- IND
        self.assertEqual(a3, [SetDisplay("ST- IND _ _")])
        ic.handle_pending_key("tecla82")       # 0
        a4 = ic.handle_pending_key("tecla74")  # 3
        self.assertEqual(a4, [ExecutePendingOp("ST- IND", 3), RefreshDisplay()])

        # CATALOG SHIFT 0 1 -> CATALOG IND 01
        ic.state.pending = "CATALOG"
        ic.state.pending_required = 1
        a5 = ic.handle_pending_key("tecla31")
        self.assertEqual(a5, [SetDisplay("CATALOG IND _ _")])
        ic.handle_pending_key("tecla82")       # 0
        a6 = ic.handle_pending_key("tecla72")  # 1
        self.assertEqual(a6, [ExecutePendingOp("CATALOG IND", 1), RefreshAnnunciators()])

        # execute_pending_op("CATALOG IND", 1) con R01 = -2.7 -> catalog_extensions()
        win = _FakeWin()
        win.registers[1] = -2.7
        calls = []
        win.catalog_programs = lambda: calls.append(1)
        win.catalog_extensions = lambda: calls.append(2)
        win.catalog_standard_functions = lambda: calls.append(3)
        win.catalog_registers = lambda: calls.append(4)
        win.catalog_flags = lambda: calls.append(5)
        execute_pending_op(win, "CATALOG IND", 1)
        self.assertEqual(calls, [2])




class TestXeqEmptyEscape(unittest.TestCase):
    def test_xeq_backspace_on_empty_exits_pending_and_alpha(self):
        from core.input_controller import InputController, RefreshAnnunciators, RefreshDisplay

        ic = InputController()
        ic.state.pending = "XEQ"
        ic.state.flag_alpha = True
        ic.state.flag_shift = True
        ic.state.entry = ""
        actions = ic.handle_pending_key("tecla44")
        self.assertIsNone(ic.state.pending)
        self.assertFalse(ic.state.flag_alpha)
        self.assertFalse(ic.state.flag_shift)
        self.assertEqual(actions, [RefreshDisplay(), RefreshAnnunciators()])




class TestToneAudioDispatch(unittest.TestCase):
    def test_execute_pending_tone_and_tone_ind_call_play_tone(self):
        from core.pending_executor import execute_pending_op

        win = _FakeWin()
        played = []
        win.play_tone = lambda d: played.append(d)
        win.registers[2] = -7.8

        execute_pending_op(win, "TONE", 3)
        execute_pending_op(win, "TONE IND", 2)
        self.assertEqual(played, [3, 7])


if __name__ == "__main__":
    unittest.main()
