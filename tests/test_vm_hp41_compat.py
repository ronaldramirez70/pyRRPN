# =========================================================
# pyRRPN - Tests de compatibilidad HP-41C de la VM (PR A)
# Archivo: tests/test_vm_hp41_compat.py
# =========================================================

import unittest

from core.program import Instruction, Op, Program, VMContext
from core.stack import Stack


def _run(instructions, *, flags=None, registers=None, angle_mode="RAD"):
    p = Program()
    for i in instructions:
        p.append(i)
    ctx = VMContext(
        stack=Stack(),
        registers=registers if registers is not None else {},
        flags=flags if flags is not None else {},
        alpha_buffer="",
        dispatch=lambda lbl, _c: None,
        angle_mode=angle_mode,
    )
    res = p.run(ctx)
    return p, ctx, res


class TestVmHp41Compatibility(unittest.TestCase):
    def test_fc_and_fcc_do_if_clear_skip_if_set(self):
        # Flag limpio -> NO salta (ejecuta PUSH 99)
        _, ctx, _ = _run(
            [Instruction(Op.FLAG, "FC?:01"), Instruction(Op.PUSH, "99"), Instruction(Op.END)],
            flags={1: False},
        )
        self.assertEqual(ctx.stack.X, 99.0)

        # Flag seteado -> SÍ salta PUSH 99 (Y debe quedar en 0.0)
        _, ctx, _ = _run(
            [Instruction(Op.FLAG, "FC?:01"), Instruction(Op.PUSH, "99"), Instruction(Op.PUSH, "7"), Instruction(Op.END)],
            flags={1: True},
        )
        self.assertEqual(ctx.stack.X, 7.0)
        self.assertEqual(ctx.stack.Y, 0.0)

        # FC?C con flag seteado -> salta PUSH 99 y limpia el flag
        _, ctx, _ = _run(
            [Instruction(Op.FLAG, "FC?C:01"), Instruction(Op.PUSH, "99"), Instruction(Op.PUSH, "7"), Instruction(Op.END)],
            flags={1: True},
        )
        self.assertEqual(ctx.stack.X, 7.0)
        self.assertEqual(ctx.stack.Y, 0.0)
        self.assertFalse(ctx.flags[1])

    def test_isg_dse_default_step_1_and_negative_counter(self):
        # ii == 00 -> paso por defecto 1
        _, ctx, _ = _run([Instruction(Op.ISG, "01"), Instruction(Op.END)], registers={1: 1.00005})
        self.assertAlmostEqual(ctx.registers[1], 2.00005, places=5)

        # Contador negativo: -3.01000 con ii=01, ccc=000 -> -2.01000 (<= 0 -> no salta)
        _, ctx, _ = _run(
            [Instruction(Op.ISG, "01"), Instruction(Op.PUSH, "42"), Instruction(Op.END)],
            registers={1: -3.01000},
        )
        self.assertAlmostEqual(ctx.registers[1], -2.01000, places=5)
        self.assertEqual(ctx.stack.X, 42.0)

    def test_pr_rp_respect_angle_mode_deg(self):
        # r=10, theta=30 DEG -> Y = 10*cos(30) = 8.66025, X = 10*sin(30) = 5.0
        _, ctx, _ = _run(
            [Instruction(Op.PUSH, "10"), Instruction(Op.PUSH, "30"), Instruction(Op.P_R), Instruction(Op.END)],
            angle_mode="DEG",
        )
        self.assertAlmostEqual(ctx.stack.X, 5.0, places=5)
        self.assertAlmostEqual(ctx.stack.Y, 8.660254, places=5)

        # Inverso R_P en DEG -> r=10, theta=30
        _, ctx, _ = _run(
            [Instruction(Op.PUSH, "8.6602540378"), Instruction(Op.PUSH, "5"), Instruction(Op.R_P), Instruction(Op.END)],
            angle_mode="DEG",
        )
        self.assertAlmostEqual(ctx.stack.Y, 10.0, places=5)
        self.assertAlmostEqual(ctx.stack.X, 30.0, places=5)


if __name__ == "__main__":
    unittest.main()
