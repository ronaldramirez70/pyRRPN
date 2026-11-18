"""Tests de ejecución de las 11 nativas HP-41C en la VM (modelo HEXDEC2).

Cubre:
- AVIEW: on_display recibe el alpha_buffer.
- DEG/RAD/GRAD: setean ctx.angle_mode.
- DEG + SIN (integración): SKIPPED, deuda v1.7.0 (la GUI resuelve
  con MainWindow.to_radians(); la VM pura no consulta angle_mode).
"""

import unittest

from core.hp41_translator import from_hp41
from core.program import VMContext
from core.stack import Stack
from core.operators import OPERATORS


def _unary(op, ctx):
    ctx.stack.unary_op(OPERATORS[op])

def _binary(op, ctx):
    ctx.stack.binary_op(OPERATORS[op])


def _new_ctx(**kwargs):
    defaults = dict(
        stack=Stack(),
        registers={},
        flags={},
        alpha_buffer='',
        dispatch=lambda l, c: None,
        unary_dispatch=_unary,
        binary_dispatch=_binary,
    )
    defaults.update(kwargs)
    return VMContext(**defaults)


class TestNativasVM(unittest.TestCase):

    # ---------------------------------------------------------------
    # AVIEW
    # ---------------------------------------------------------------
    def test_aview_ejecuta(self):
        """AVIEW con alpha_buffer = 'HELLO' → on_display recibe 'AVIEW: HELLO'."""
        prog = from_hp41("AVIEW")
        displayed = []
        ctx = _new_ctx(
            alpha_buffer="HELLO",
            on_display=lambda s: displayed.append(s),
        )
        r = prog.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"error: {r.error}")
        self.assertEqual(displayed, ["AVIEW: HELLO"])

    # ---------------------------------------------------------------
    # DEG / RAD / GRAD (setean angle_mode)
    # ---------------------------------------------------------------
    def test_deg_setea_angle_mode(self):
        """XEQ DEG → ctx.angle_mode = 'DEG'."""
        prog = from_hp41("DEG")
        ctx = _new_ctx()
        self.assertEqual(ctx.angle_mode, "RAD")  # default
        r = prog.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"error: {r.error}")
        self.assertEqual(ctx.angle_mode, "DEG")

    def test_rad_setea_angle_mode(self):
        """XEQ RAD → ctx.angle_mode = 'RAD'."""
        prog = from_hp41("RAD")
        ctx = _new_ctx(angle_mode="DEG")
        r = prog.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"error: {r.error}")
        self.assertEqual(ctx.angle_mode, "RAD")

    def test_grad_setea_angle_mode(self):
        """XEQ GRAD → ctx.angle_mode = 'GRAD'."""
        prog = from_hp41("GRAD")
        ctx = _new_ctx(angle_mode="RAD")
        r = prog.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"error: {r.error}")
        self.assertEqual(ctx.angle_mode, "GRAD")

    # ---------------------------------------------------------------
    # Integración DEG + SIN (SKIPPED: deuda v1.7.0)
    # ---------------------------------------------------------------
    @unittest.skip("DEUDA v1.7.0: unificar angle_mode en VM "
                   "(SIN no consulta ctx.angle_mode). "
                   "Hoy la GUI resuelve con MainWindow.to_radians().")
    def test_deg_ejecuta_sin(self):
        """XEQ DEG + SIN(90) → 1.0 (DEG mode). [PENDIENTE: deuda de diseño]"""
        prog = from_hp41("DEG\nSIN\n")
        ctx = _new_ctx()
        ctx.stack.push(90.0)
        r = prog.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"error: {r.error}")
        self.assertAlmostEqual(ctx.stack.X, 1.0, places=10)


if __name__ == "__main__":
    unittest.main()
