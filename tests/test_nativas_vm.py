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
    ctx.stack.unary_op(OPERATORS[op], ctx.angle_mode)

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

    def test_deg_ejecuta_sin(self):
        """XEQ DEG + SIN(90) → 1.0 (DEG mode). [PENDIENTE: deuda de diseño]"""
        prog = from_hp41("DEG\nSIN\n")
        ctx = _new_ctx()
        ctx.stack.push(90.0)
        r = prog.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"error: {r.error}")
        self.assertAlmostEqual(ctx.stack.X, 1.0, places=10)

    def test_matriz_trig(self):
        """Matriz DEG/RAD/GRAD para SIN (plan v1.7.0 §4).

        Verifica que SIN respeta angle_mode en la VM pura.
        """
        import math
        casos = [
            ("DEG",  0,           0.0),
            ("DEG",  30,          0.5),
            ("DEG",  90,          1.0),
            ("DEG",  180,         0.0),
            ("DEG",  270,        -1.0),
            ("DEG",  360,         0.0),
            ("RAD",  0,           0.0),
            ("RAD",  math.pi/2,   1.0),
            ("RAD",  math.pi,     0.0),
            ("GRAD", 100,         1.0),
        ]
        for angle_mode, x, esperado in casos:
            with self.subTest(mode=angle_mode, x=x):
                ctx = _new_ctx(angle_mode=angle_mode)
                ctx.stack.push(x)
                _unary("sin", ctx)   # aplica SIN con ctx.angle_mode
                self.assertAlmostEqual(
                    ctx.stack.X, esperado, places=10,
                    msg=f"{angle_mode} SIN({x}) = {ctx.stack.X}, esperado {esperado}"
                )




if __name__ == "__main__":
    unittest.main()
