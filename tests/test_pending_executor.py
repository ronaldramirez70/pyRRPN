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
        self.assertIsNone(build_prgm_pending_instruction("FIX", 4))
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


if __name__ == "__main__":
    unittest.main()
