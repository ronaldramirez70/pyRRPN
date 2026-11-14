"""Smoke test para HEXDEC2 (VM pura, sin GUI).

Verifica que:
1. `hexdec2.hp41` se importa correctamente.
2. `INITHEX` carga los caracteres hex en R00..R15.
3. `HEXDEC2` convierte decimal→hex para 5 valores representativos.
4. El resultado está en R['X'] como string.

NO usa GUI ni Qt. Corre en <100ms.
"""

import unittest

from core.program import VMContext
from core.hp41_translator import load_hp41
from core.stack import Stack
from core.operators import OPERATORS


def _unary(op, ctx):
    ctx.stack.unary_op(OPERATORS[op])

def _binary(op, ctx):
    ctx.stack.binary_op(OPERATORS[op])


class TestHexdec2Smoke(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """Carga el programa y hace el setup una sola vez."""
        cls.program = load_hp41('config/programs/hexdec2.hp41')

    def _new_ctx(self):
        return VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer='',
            dispatch=lambda l, c: None,
            unary_dispatch=_unary,
            binary_dispatch=_binary,
        )

    def _run_setup(self, ctx):
        """Ejecuta INITHEX para cargar R00..R15."""
        self.program.pc = self.program.find_label('INITHEX')
        self.program._halted = False
        return self.program.run(ctx)

    def _convert(self, n):
        """Convierte n → hex usando HEXDEC2. Retorna el string hex."""
        ctx = self._new_ctx()
        self._run_setup(ctx)
        ctx.stack.push(float(n))
        self.program.pc = self.program.find_label('HEXDEC2')
        self.program._halted = False
        r = self.program.run(ctx)
        self.assertIn(r.status, ('halted', 'completed'),
                      msg=f"status inesperado: {r.status}, error={r.error}")
        return ctx.registers.get('X')

    # ------------------------------------------------------------------
    # Smoke tests (5 valores representativos)
    # ------------------------------------------------------------------

    def test_smoke_255_ff(self):
        """255 → 'FF' (máximo de 2 dígitos)."""
        self.assertEqual(self._convert(255), 'FF')

    def test_smoke_0_00(self):
        """0 → '00' (mínimo)."""
        self.assertEqual(self._convert(0), '00')

    def test_smoke_232_e8(self):
        """232 → 'E8' (dígito alto E, bajo 8)."""
        self.assertEqual(self._convert(232), 'E8')

    def test_smoke_16_10(self):
        """16 → '10' (dígito bajo 0)."""
        self.assertEqual(self._convert(16), '10')

    def test_smoke_10_0a(self):
        """10 → '0A' (dígito alto 0, bajo A)."""
        self.assertEqual(self._convert(10), '0A')


if __name__ == "__main__":
    unittest.main()
