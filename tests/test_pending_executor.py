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


if __name__ == "__main__":
    unittest.main()
