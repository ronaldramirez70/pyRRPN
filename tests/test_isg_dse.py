"""Tests de verificación para ISG/DSE en la VM.

Objetivo: confirmar si la interpretación de fff.iiicc es correcta.
Convención HP-41C:
  - fff = parte entera (contador)
  - ii  = primeros 2 decimales (incremento)
  - ccc = últimos 3 decimales (control)

Ejemplo: R00 = 5.02003 → fff=5, ii=02, ccc=003
"""

import unittest

from core.program import Instruction, Op, Program, VMContext
from core.stack import Stack


def make_ctx(registers=None):
    """Crea un VMContext mínimo para tests."""
    return VMContext(
        stack=Stack(),
        registers=registers if registers is not None else {},
        flags={i: False for i in range(56)},
        alpha_buffer="",
        dispatch=lambda label, ctx: None,
        unary_dispatch=lambda op, ctx: None,
        binary_dispatch=lambda op, ctx: None,
        on_display=lambda msg: None,
    )


def make_program(*instructions):
    """Construye un Program con las instrucciones dadas."""
    prog = Program()
    for instr in instructions:
        prog.append(instr)
    return prog


class TestIsgDseInterpretacion(unittest.TestCase):
    """Verifica que ISG/DSE interpreten bien fff.iiicc."""

    def test_isg_interpreta_ii_ccc_correctamente(self):
        """R00=5.02003 (fff=5, ii=02, ccc=003).

        ISG: nuevo_fff = 5 + 2 = 7.
        7 > 3 (ccc) → skip.
        Registro debe quedar en 7.02003.
        """
        ctx = make_ctx({0: 5.00302})
        prog = make_program(
            Instruction(Op.ISG, "00"),
            Instruction(Op.PUSH, "99"),
            Instruction(Op.PUSH, "77"),
        )
        prog.step(ctx)   # ejecuta solo ISG

        # Registro
        self.assertAlmostEqual(
            ctx.registers[0], 7.00302, places=5,
            msg="ISG debe sumar ii=02 a fff=5 → 7.02003",
        )
        # Skip: pc debe ser 2 (saltó PUSH 99 en pc=1)
        self.assertEqual(
            prog.pc, 2,
            msg="ISG debe saltar la instrucción siguiente (7 > 3)",
        )

    def test_isg_no_salta(self):
        """R00=1.02003 (fff=1, ii=02, ccc=003).

        ISG: nuevo_fff = 1 + 2 = 3.
        3 > 3? NO → no skip.
        """
        ctx = make_ctx({0: 1.00302})
        prog = make_program(
            Instruction(Op.ISG, "00"),
            Instruction(Op.PUSH, "99"),
        )
        prog.step(ctx)

        self.assertAlmostEqual(ctx.registers[0], 3.00302, places=5)
        self.assertEqual(
            prog.pc, 1,
            msg="ISG no debe saltar (3 no es > 3); pc avanza normal a 1",
        )

    def test_dse_interpreta_ii_ccc_correctamente(self):
        """R00=5.02003 (fff=5, ii=02, ccc=003).

        DSE: nuevo_fff = 5 - 2 = 3.
        3 < 3? NO → no skip.
        """
        ctx = make_ctx({0: 5.00202})
        prog = make_program(
            Instruction(Op.DSE, "00"),
            Instruction(Op.PUSH, "99"),
        )
        prog.step(ctx)

        self.assertAlmostEqual(ctx.registers[0], 3.00202, places=5)
        self.assertEqual(
            prog.pc, 1,
            msg="DSE no debe saltar (3 no es < 3)",
        )

    def test_dse_salta(self):
        """R00=0.02000 (fff=0, ii=02, ccc=000).

        DSE: nuevo_fff = 0 - 2 = -2.
        -2 < 0? SÍ → skip.
        """
        ctx = make_ctx({0: 0.00002})
        prog = make_program(
            Instruction(Op.DSE, "00"),
            Instruction(Op.PUSH, "99"),
            Instruction(Op.PUSH, "77"),
        )
        prog.step(ctx)

        self.assertAlmostEqual(
            ctx.registers[0], -2.00002, places=5,
            msg="DSE debe restar ii=02 a fff=0 → -2.02000",
        )
        self.assertEqual(
            prog.pc, 2,
            msg="DSE debe saltar (-2 < 0)",
        )

    def test_isg_ccc_cero_siempre_salta(self):
        """R00=5.02000 (fff=5, ii=02, ccc=000).

        ISG: nuevo_fff = 5 + 2 = 7.
        7 > 0? SÍ → skip.
        """
        ctx = make_ctx({0: 5.00002})
        prog = make_program(
            Instruction(Op.ISG, "00"),
            Instruction(Op.PUSH, "99"),
            Instruction(Op.PUSH, "77"),
        )
        prog.step(ctx)

        self.assertAlmostEqual(ctx.registers[0], 7.00002, places=5)
        self.assertEqual(
            prog.pc, 2,
            msg="ISG con ccc=0 siempre salta (7 > 0)",
        )


if __name__ == "__main__":
    unittest.main()
