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
        _, ctx, _ = _run([Instruction(Op.ISG, "01"), Instruction(Op.END)], registers={1: 1.00500})
        self.assertAlmostEqual(ctx.registers[1], 2.00500, places=5)

        # Contador negativo: -3.01000 con ii=01, ccc=000 -> -2.01000 (<= 0 -> no salta)
        _, ctx, _ = _run(
            [Instruction(Op.ISG, "01"), Instruction(Op.PUSH, "42"), Instruction(Op.END)],
            registers={1: -3.00001},
        )
        self.assertAlmostEqual(ctx.registers[1], -2.00001, places=5)
        self.assertEqual(ctx.stack.X, 42.0)

    def test_pr_rp_respect_angle_mode_deg(self):
        # Y=theta=30 DEG, X=r=10 -> X = 10*cos(30) = 8.660254, Y = 10*sin(30) = 5.0
        _, ctx, _ = _run(
            [Instruction(Op.PUSH, "30"), Instruction(Op.PUSH, "10"), Instruction(Op.P_R), Instruction(Op.END)],
            angle_mode="DEG",
        )
        self.assertAlmostEqual(ctx.stack.X, 8.660254, places=5)
        self.assertAlmostEqual(ctx.stack.Y, 5.0, places=5)

        # Inverso R_P en DEG: Y=y=5, X=x=8.660254 -> X=r=10, Y=theta=30
        _, ctx, _ = _run(
            [Instruction(Op.PUSH, "5"), Instruction(Op.PUSH, "8.6602540378"), Instruction(Op.R_P), Instruction(Op.END)],
            angle_mode="DEG",
        )
        self.assertAlmostEqual(ctx.stack.X, 10.0, places=5)
        self.assertAlmostEqual(ctx.stack.Y, 30.0, places=5)

    def test_flag25_ignores_one_error_and_clears_itself(self):
        # Con Flag 25 activo, GTO inexistente se ignora, limpia Flag 25 y continúa
        _, ctx, res = _run(
            [
                Instruction(Op.FLAG, "SF:25"),
                Instruction(Op.GTO, "NOEXISTE"),
                Instruction(Op.PUSH, "88"),
                Instruction(Op.END),
            ]
        )
        self.assertEqual(res.status, "completed")
        self.assertFalse(ctx.flags[25])
        self.assertEqual(ctx.stack.X, 88.0)

        # Un segundo error sin reactivar Flag 25 sí detiene con status="error"
        _, _, res2 = _run(
            [
                Instruction(Op.FLAG, "SF:25"),
                Instruction(Op.GTO, "NOEXISTE_1"),
                Instruction(Op.GTO, "NOEXISTE_2"),
                Instruction(Op.END),
            ]
        )
        self.assertEqual(res2.status, "error")

    def test_flag21_pauses_aview_and_resumes_on_next_line(self):
        shown = []
        p = Program()
        p.append(Instruction(Op.AVIEW))
        p.append(Instruction(Op.PUSH, "42"))
        p.append(Instruction(Op.END))
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={21: True},
            alpha_buffer="PAUSA",
            dispatch=lambda lbl, _c: None,
            on_display=lambda msg: shown.append(msg),
        )
        res1 = p.run(ctx)
        self.assertEqual(res1.status, "halted")
        self.assertEqual(shown, ["AVIEW: PAUSA"])
        self.assertEqual(p.pc, 1)

        # Reanudar tras la pausa
        p._halted = False
        res2 = p.run(ctx)
        self.assertEqual(res2.status, "completed")
        self.assertEqual(ctx.stack.X, 42.0)

    def test_vm_alpha_respects_24_char_limit(self):
        _, ctx, _ = _run(
            [
                Instruction(Op.ALPHA, "A" * 20),
                Instruction(Op.ALPHA_APPEND, "1234567890"),
                Instruction(Op.ARCL, "01"),
                Instruction(Op.END),
            ],
            registers={1: 99.0},
        )
        self.assertEqual(len(ctx.alpha_buffer), 24)
        self.assertEqual(ctx.alpha_buffer, "A" * 20 + "1234")

    def test_arcl_respects_display_mode_and_fix_digits(self):
          p = Program()
          p.append(Instruction(Op.ARCL, "01"))
          p.append(Instruction(Op.END))
          ctx = VMContext(
              stack=Stack(),
              registers={1: 3.14159},
              flags={28: True},  # coma decimal
              alpha_buffer="PI=",
              dispatch=lambda lbl, _c: None,
              display_mode="FIX",
              fix_digits=2,
          )
          res = p.run(ctx)
          self.assertEqual(res.status, "completed")
          self.assertEqual(ctx.alpha_buffer, "PI=3,14")


class TestXromProgramGuard(unittest.TestCase):
    def test_interactive_pymath_blocked_inside_program(self):
        import os
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtWidgets import QApplication
        from core.modules.math_module import PyMATH
        from gui.mainwindow import MainWindow

        app = QApplication.instance() or QApplication([])
        w = MainWindow(pymodules={"PyMATH": PyMATH})
        try:
            p = Program()
            p.append(Instruction(Op.XEQ, "MATRIX"))
            p.append(Instruction(Op.END))
            res = p.run(w.vm_context)
            self.assertEqual(res.status, "error")
            self.assertIn("not supported inside program", res.error)
            self.assertIsNone(w.pymodules["PyMATH"]._pending)

            # Con Flag 25 activo, el error se ignora y limpia Flag 25
            p2 = Program()
            p2.append(Instruction(Op.FLAG, "SF:25"))
            p2.append(Instruction(Op.XEQ, "CMATRIX"))
            p2.append(Instruction(Op.PUSH, "77"))
            p2.append(Instruction(Op.END))
            res2 = p2.run(w.vm_context)
            self.assertEqual(res2.status, "completed")
            self.assertFalse(w.flags_numeric[25])
            self.assertEqual(w.stack.X, 77.0)
        finally:
            w.close()


if __name__ == "__main__":
    unittest.main()
