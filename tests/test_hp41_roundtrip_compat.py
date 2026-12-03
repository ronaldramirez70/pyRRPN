# =========================================================
# pyRRPN - Suite round-trip de programas HP-41C (PR C)
# Archivo: tests/test_hp41_roundtrip_compat.py
# =========================================================

import unittest

from core.hp41_translator import from_hp41, to_hp41
from core.math_engine import eval_unary
from core.program import VMContext
from core.stack import Stack


def _make_vm_ctx(*, flags=None, registers=None, angle_mode="RAD"):
    return VMContext(
        stack=Stack(),
        registers=registers if registers is not None else {},
        flags=flags if flags is not None else {},
        alpha_buffer="",
        dispatch=lambda lbl, _c: None,
        unary_dispatch=lambda op, c: c.stack.unary_op(
            lambda x: eval_unary(op, x, c.angle_mode)
        ),
        angle_mode=angle_mode,
    )


class TestHp41RoundTripCompatibility(unittest.TestCase):
    def _assert_roundtrip_stable(self, source: str):
        prog1 = from_hp41(source)
        exported = to_hp41(prog1)
        prog2 = from_hp41(exported)
        self.assertEqual(prog1._instructions, prog2._instructions)
        return prog1, exported

    def test_sum_1_to_5_with_isg_default_step_and_subroutine(self):
        """Suma 1..5 usando ISG con incremento implícito (ii=00 -> 1) y subrutina XEQ/RTN."""
        source = """
        ; Suma de 1 a 5
        LBL "SUM5"
        1.00005
        STO 01
        0
        STO 02
        LBL 01
        RCL 01
        INT
        XEQ "ACUM"
        ISG 01
        GTO 01
        RCL 02
        END
        LBL "ACUM"
        ST+ 02
        RTN
        """
        prog, _ = self._assert_roundtrip_stable(source)
        ctx = _make_vm_ctx()
        res = prog.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(ctx.stack.X, 15.0)
        self.assertAlmostEqual(ctx.registers[2], 15.0)

    def test_fc_and_fcc_control_flow_program(self):
        """Programa HP-41C con FC? y FC?C siguiendo Do-if-True / Skip-if-False."""
        source = """
        LBL "FLAGTST"
        FC? 01
        10
        FC?C 02
        20
        +
        END
        """
        prog, _ = self._assert_roundtrip_stable(source)

        # Flag 01 limpio (ejecuta 10) y Flag 02 seteado (salta 20, limpia Flag 02)
        ctx = _make_vm_ctx(flags={1: False, 2: True})
        res = prog.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(ctx.stack.X, 10.0)
        self.assertFalse(ctx.flags[2])

    def test_deg_polar_rectangular_roundtrip(self):
        """Conversión polar <-> rectangular en modo DEG."""
        source = """
        LBL "POLAR"
        DEG
        30
        10
        P-R
        R-P
        END
        """
        prog, _ = self._assert_roundtrip_stable(source)
        ctx = _make_vm_ctx()
        res = prog.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.angle_mode, "DEG")
        self.assertAlmostEqual(ctx.stack.Y, 30.0, places=5)
        self.assertAlmostEqual(ctx.stack.X, 10.0, places=5)

    def test_alpha_message_and_lastx_program(self):
        """Construcción ALPHA (CLA, >, ARCL, ASTO) + LASTX + SQRT."""
        source = """
        LBL "MSG"
        9
        SQRT
        LASTX
        +
        STO 01
        CLA
        "R="
        >OK
        ARCL 01
        ASTO 02
        END
        """
        prog, _ = self._assert_roundtrip_stable(source)
        ctx = _make_vm_ctx()
        res = prog.run(ctx)
        self.assertEqual(res.status, "completed")
        # sqrt(9) + LASTX(9) = 12.0
        self.assertAlmostEqual(ctx.registers[1], 12.0)
        self.assertEqual(ctx.registers[2], "R=OK12.0000")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_standard_pac_style_ind_flag25_and_aview_roundtrip(self):
        """Programa estilo HP-41C Standard Pac: IND + Flag 25 (error ignore) + AVIEW/Flag 21."""
        source = """
        LBL "STDPAC"
        10
        STO 01
        5
        STO 10
        3
        ST+ IND 01
        SF 25
        GTO "NO_EXISTE"
        SF 21
        CLA
        "VAL="
        ARCL IND 01
        AVIEW
        END
        """
        prog, _ = self._assert_roundtrip_stable(source)
        shown = []
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda lbl, _c: None,
            on_display=lambda m: shown.append(m),
        )
        res = prog.run(ctx)
        # Flag 21 activo pausa en AVIEW antes de END
        self.assertEqual(res.status, "halted")
        self.assertFalse(ctx.flags[25])
        self.assertAlmostEqual(ctx.registers[10], 8.0)
        self.assertEqual(shown, ["AVIEW: VAL=8.0000"])

        # Reanudar completa el programa en END
        prog._halted = False
        res2 = prog.run(ctx)
        self.assertEqual(res2.status, "completed")


    def test_exp10_alias_import_and_hex_original_roundtrip(self):
        from pathlib import Path
        from core.program import Op, load_program
        instr = from_hp41("EXP10").instruction_at(0)
        self.assertEqual((instr.op, instr.arg), (Op.UNARY, "exp10"))
        p = Path("config/programs/hex_original.prgm")
        if p.exists():
            prog = load_program(p)
            prog2 = from_hp41(to_hp41(prog))
            self.assertEqual(prog.size, prog2.size)
            prog3 = from_hp41(to_hp41(prog2))
            self.assertEqual(prog2._instructions, prog3._instructions)


if __name__ == "__main__":
    unittest.main()
