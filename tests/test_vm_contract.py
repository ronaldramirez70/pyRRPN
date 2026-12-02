# tests/test_vm_contract.py
"""Tests de contrato de la VM (Fase 22).

Verifican efectos colaterales EXACTOS (stack, registers, flags, pc, halted,
call_stack) y status, no solo comportamiento observacional.

Referencia: docs/CONTRATO_VM.md v1.1.
"""

import unittest

from core.program import (
    Program, Instruction, Op, VMContext, StepResult, RunResult,
)
from core.stack import Stack

from tests.helpers import make_ctx, run_program, instr
import unittest



# ---------------------------------------------------------------------------
# Helpers (locales a este archivo, no comparten con test_vm_full.py)
# ---------------------------------------------------------------------------

def make_ctx(stack=None, registers=None, flags=None, alpha_buffer="",
             dispatch=None, unary_dispatch=None, binary_dispatch=None):
    return VMContext(
        stack=stack if stack is not None else Stack(),
        registers=registers if registers is not None else {},
        flags=flags if flags is not None else {},
        alpha_buffer=alpha_buffer,
        dispatch=dispatch if dispatch is not None else (lambda label, _ctx: None),
        unary_dispatch=unary_dispatch,
        binary_dispatch=binary_dispatch,
    )


def instr(op, arg=None):
    return Instruction(op, arg)


def run_program(instructions, ctx=None, max_steps=10_000):
    p = Program()
    for i in instructions:
        p.append(i)
    ctx = ctx or make_ctx()
    result = p.run(ctx, max_steps=max_steps)
    return p, ctx, result


# ===========================================================================
# Sección 1 — VMContext
# ===========================================================================

class TestVMContextContract(unittest.TestCase):
    """Contrato de VMContext: campos, tipos, invariantes."""

    def test_vmcontext_tiene_campos_requeridos(self):
        ctx = make_ctx()
        self.assertTrue(hasattr(ctx, "stack"))
        self.assertTrue(hasattr(ctx, "registers"))
        self.assertTrue(hasattr(ctx, "flags"))
        self.assertTrue(hasattr(ctx, "alpha_buffer"))
        self.assertTrue(hasattr(ctx, "dispatch"))
        self.assertTrue(hasattr(ctx, "unary_dispatch"))
        self.assertTrue(hasattr(ctx, "binary_dispatch"))

    def test_vmcontext_unary_binary_default_none(self):
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, _ctx: None,
        )
        self.assertIsNone(ctx.unary_dispatch)
        self.assertIsNone(ctx.binary_dispatch)

    def test_vmcontext_registers_acepta_str_keys(self):
        ctx = make_ctx(registers={10: 42.0, "X": "A", "Y": "B"})
        self.assertEqual(ctx.registers[10], 42.0)
        self.assertEqual(ctx.registers["X"], "A")
        self.assertEqual(ctx.registers["Y"], "B")

    def test_vmcontext_flags_dict_int_bool(self):
        ctx = make_ctx(flags={1: True, 22: False})
        self.assertIs(ctx.flags[1], True)
        self.assertIs(ctx.flags[22], False)


# ===========================================================================
# Sección 2 — Program
# ===========================================================================

class TestProgramContract(unittest.TestCase):
    """Contrato de Program: atributos, métodos, máquina de estados."""

    def test_program_init_vacio(self):
        p = Program()
        self.assertEqual(p.size, 0)
        self.assertEqual(p.pc, 0)
        self.assertFalse(p._halted)
        self.assertEqual(p._call_stack, [])

    def test_append_incrementa_size(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        self.assertEqual(p.size, 2)

    def test_clear_resetea_todo(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p._pc = 1
        p._halted = True
        p._call_stack = [1]
        p.clear()
        self.assertEqual(p.size, 0)
        self.assertEqual(p.pc, 0)
        self.assertFalse(p._halted)
        self.assertEqual(p._call_stack, [])

    def test_pc_setter_clampa(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.pc = 99
        self.assertEqual(p.pc, 1)   # size=1
        p.pc = -5
        self.assertEqual(p.pc, 0)

    def test_instruction_at_valido(self):
        p = Program()
        i = instr(Op.PUSH, "5")
        p.append(i)
        self.assertIs(p.instruction_at(0), i)

    def test_instruction_at_fuera_de_rango(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        self.assertIsNone(p.instruction_at(5))
        self.assertIsNone(p.instruction_at(-1))

    def test_find_label_existente(self):
        p = Program()
        p.append(instr(Op.LBL, "HEX"))
        p.append(instr(Op.END))
        self.assertEqual(p.find_label("HEX"), 0)

    def test_find_label_inexistente(self):
        p = Program()
        p.append(instr(Op.LBL, "HEX"))
        self.assertIsNone(p.find_label("OTRO"))

    def test_reset_no_toca_instructions(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        p._pc = 1
        p._halted = True
        p.reset()
        self.assertEqual(p.size, 2)   # no se borra
        self.assertEqual(p.pc, 0)
        self.assertFalse(p._halted)

    def test_step_devuelve_StepResult(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        res = p.step(make_ctx())
        self.assertIsInstance(res, StepResult)
        self.assertEqual(res.status, "ok")

    def test_step_halted_devuelve_halted(self):
        p = Program()
        p.append(instr(Op.STOP))
        p.step(make_ctx())
        res = p.step(make_ctx())   # _halted=True
        self.assertEqual(res.status, "halted")

    def test_step_end_completed(self):
        p = Program()
        p.append(instr(Op.END))
        res = p.step(make_ctx())
        self.assertEqual(res.status, "completed")

    def test_run_devuelve_RunResult(self):
        p = Program()
        p.append(instr(Op.END))
        res = p.run(make_ctx())
        self.assertIsInstance(res, RunResult)
        self.assertEqual(res.status, "completed")

    def test_run_max_steps(self):
        p = Program()
        p.append(instr(Op.LBL, "00"))
        p.append(instr(Op.GTO, "00"))
        res = p.run(make_ctx(), max_steps=10)
        self.assertEqual(res.status, "max_steps")

    def test_run_no_resetea_pc_ni_halted(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        p._pc = 1
        p._halted = True
        res = p.run(make_ctx())
        # con _halted=True, run() retorna halted sin ejecutar
        self.assertEqual(res.status, "halted")

    def test_to_dict_formato(self):
        p = Program()
        p.append(instr(Op.LBL, "HEX"))
        p.append(instr(Op.PUSH, "2.0"))
        p.append(instr(Op.END))
        d = p.to_dict()
        self.assertEqual(d["version"], 1)
        self.assertEqual(len(d["instructions"]), 3)
        self.assertEqual(d["instructions"][0], {"op": "LBL", "arg": "HEX"})

    def test_from_dict_roundtrip(self):
        p = Program()
        p.append(instr(Op.LBL, "HEX"))
        p.append(instr(Op.PUSH, "2.0"))
        p.append(instr(Op.END))
        d = p.to_dict()
        p2 = Program.from_dict(d)
        self.assertEqual(p2.size, p.size)

    def test_from_dict_invalid_no_dict(self):
        with self.assertRaises(ValueError):
            Program.from_dict([])

    def test_from_dict_missing_instructions(self):
        with self.assertRaises(ValueError):
            Program.from_dict({"version": 1})


# ===========================================================================
# Sección 3 — Stack
# ===========================================================================

class TestStackContract(unittest.TestCase):
    """Contrato de Stack: atributos, métodos, strings."""

    def test_stack_init_ceros(self):
        s = Stack()
        self.assertEqual(s.X, 0.0)
        self.assertEqual(s.Y, 0.0)
        self.assertEqual(s.Z, 0.0)
        self.assertEqual(s.T, 0.0)
        self.assertEqual(s.lastx, 0.0)

    def test_items_property(self):
        s = Stack()
        s.X, s.Y, s.Z, s.T = 1, 2, 3, 4
        self.assertEqual(s.items, [1, 2, 3, 4])

    def test_push_lift(self):
        s = Stack()
        s.X = 1.0
        s.push(2.0)
        self.assertEqual(s.X, 2.0)
        self.assertEqual(s.Y, 1.0)

    def test_push_float(self):
        s = Stack()
        s.push(5.0)
        self.assertEqual(s.X, 5.0)

    def test_push_str(self):
        s = Stack()
        s.push("A")
        self.assertEqual(s.X, "A")

    def test_push_str_no_convierte(self):
        s = Stack()
        s.push("123")
        self.assertEqual(s.X, "123")   # no 123.0

    def test_binary_op_suma(self):
        s = Stack()
        s.push(2.0)
        s.push(3.0)
        s.binary_op(lambda y, x: y + x)
        self.assertEqual(s.X, 5.0)
        self.assertEqual(s.lastx, 3.0)

    def test_binary_op_str_falla(self):
        s = Stack()
        s.push("A")
        s.push(2.0)
        with self.assertRaises(ValueError):
            s.binary_op(lambda y, x: y + x)

    def test_unary_op(self):
        s = Stack()
        s.push(5.0)
        s.unary_op(lambda x: -x)
        self.assertEqual(s.X, -5.0)
        self.assertEqual(s.lastx, 5.0)

    def test_unary_op_str_falla(self):
        s = Stack()
        s.push("A")
        with self.assertRaises(ValueError):
            s.unary_op(lambda x: x)

    def test_swap(self):
        s = Stack()
        s.X, s.Y = 1.0, 2.0
        s.swap()
        self.assertEqual(s.X, 2.0)
        self.assertEqual(s.Y, 1.0)

    def test_roll_down(self):
        s = Stack()
        s.X, s.Y, s.Z, s.T = 1, 2, 3, 4
        s.roll_down()
        self.assertEqual(s.X, 2)
        self.assertEqual(s.T, 1)

    def test_roll_up(self):
        s = Stack()
        s.X, s.Y, s.Z, s.T = 1, 2, 3, 4
        s.roll_up()
        self.assertEqual(s.X, 4)
        self.assertEqual(s.Y, 1)

# ===========================================================================
# Sección 4 — Op: control de flujo
# ===========================================================================

class TestOpControlFlowContract(unittest.TestCase):
    """Contrato de LBL, GTO, XEQ, RTN, END, STOP, PSE, PROMPT, TEST, EQ."""

    def test_LBL_no_op_avanza_pc(self):
        p, ctx, r = run_program([
            instr(Op.LBL, "00"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        # LBL es no-op, pc avanza +1
        self.assertEqual(p.size, 2)

    def test_GTO_salta_a_label(self):
        p, ctx, r = run_program([
            instr(Op.GTO, "02"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.LBL, "02"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 0.0)   # PUSH 99 no ejecutada

    def test_GTO_label_inexistente_error(self):
        p, ctx, r = run_program([
            instr(Op.GTO, "99"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("label not found", r.error)

    def test_XEQ_local_pushea_retorno(self):
        p, ctx, r = run_program([
            instr(Op.XEQ, "SUB"),
            instr(Op.END),
            instr(Op.LBL, "SUB"),
            instr(Op.RTN),
        ])
        self.assertEqual(r.status, "completed")
        # call_stack queda vacío después del RTN
        self.assertEqual(p._call_stack, [])

    def test_XEQ_externo_delega_dispatch(self):
        llamados = []
        def dispatch(label, _ctx):
            llamados.append(label)
        ctx = make_ctx(dispatch=dispatch)
        p, ctx, r = run_program([
            instr(Op.XEQ, "EXT"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(llamados, ["EXT"])

    def test_RTN_con_retorno_vuelve(self):
        p, ctx, r = run_program([
            instr(Op.XEQ, "SUB"),
            instr(Op.PUSH, "5"),
            instr(Op.END),
            instr(Op.LBL, "SUB"),
            instr(Op.RTN),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 5.0)

    def test_RTN_sin_retorno_halta(self):
        p, ctx, r = run_program([instr(Op.RTN)])
        self.assertEqual(r.status, "halted")

    def test_END_completed(self):
        p, ctx, r = run_program([instr(Op.END)])
        self.assertEqual(r.status, "completed")
        # END es terminal: pc queda en END, no avanza.
        self.assertEqual(p.pc, 0)
        self.assertTrue(p._halted)

    def test_STOP_halta_sin_avanzar_pc(self):
        p, ctx, r = run_program([
            instr(Op.STOP),
            instr(Op.PUSH, "5"),
        ])
        self.assertEqual(r.status, "halted")
        self.assertEqual(p.pc, 0)   # STOP no avanza

    def test_PSE_halta_y_avanza_pc(self):
        p, ctx, r = run_program([
            instr(Op.PSE),
            instr(Op.PUSH, "5"),
        ])
        self.assertEqual(r.status, "pse")
        self.assertEqual(p.pc, 1)   # PSE avanza

    def test_PROMPT_halta_y_avanza_pc(self):
        ctx = make_ctx(alpha_buffer="INPUT?")
        p, ctx, r = run_program([
            instr(Op.PROMPT),
            instr(Op.PUSH, "5"),
        ], ctx=ctx)
        self.assertEqual(r.status, "prompt")
        self.assertEqual(r.message, "INPUT?")
        self.assertEqual(p.pc, 1)

    def test_TEST_salta_si_false(self):
        # X=Y? con X!=Y → salta siguiente
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_no_salta_si_true(self):
        # X=Y? con X==Y → no salta
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),   # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_cond_desconocida_error(self):
        p, ctx, r = run_program([
            instr(Op.TEST, "X~Y"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown TEST condition", r.error)

    def test_EQ_equivalente_TEST_XY(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.EQ),          # X!=Y → salta
            instr(Op.PUSH, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 7.0)


# ===========================================================================
# Sección 5 — Op: stack y literales
# ===========================================================================

class TestOpStackContract(unittest.TestCase):
    """Contrato de PUSH, RPN, UNARY, BINARY."""

    def test_PUSH_float(self):
        p, ctx, r = run_program([instr(Op.PUSH, "5"), instr(Op.END)])
        self.assertEqual(ctx.stack.X, 5.0)

    def test_PUSH_str(self):
        p, ctx, r = run_program([instr(Op.PUSH, "A"), instr(Op.END)])
        self.assertEqual(ctx.stack.X, "A")

    def test_PUSH_str_numerico_convierte_float(self):
        p, ctx, r = run_program([instr(Op.PUSH, "5"), instr(Op.END)])
        self.assertEqual(ctx.stack.X, 5.0)
        self.assertIsInstance(ctx.stack.X, float)

    def test_RPN_suma(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.RPN, "+"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 5.0)
        self.assertEqual(ctx.stack.lastx, 3.0)

    def test_RPN_op_desconocido_error(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.RPN, "^"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown RPN op", r.error)

    def test_UNARY_ok(self):
        def ud(op, c):
            if op == "neg":
                c.stack.X = -c.stack.X
        ctx = make_ctx(unary_dispatch=ud)
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.UNARY, "neg"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, -5.0)

    def test_UNARY_no_inyectado_error(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.UNARY, "sin"),
            instr(Op.END),
        ])   # unary_dispatch=None
        self.assertEqual(r.status, "error")
        self.assertIn("unary_dispatch not injected", r.error)

    def test_BINARY_ok(self):
        def bd(op, c):
            if op == "add":
                c.stack.X = c.stack.Y + c.stack.X
        ctx = make_ctx(binary_dispatch=bd)
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.BINARY, "add"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 5.0)

    def test_BINARY_no_inyectado_error(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.BINARY, "pow"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("binary_dispatch not injected", r.error)


# ===========================================================================
# Sección 6 — Op: registros
# ===========================================================================

class TestOpRegistersContract(unittest.TestCase):
    """Contrato de STO, RCL, STO_ADD/SUB/MUL/DIV, indirectos, SWAP_REG."""

    def test_STO_directo(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.STO, "01"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.registers[1], 5.0)
        self.assertEqual(ctx.stack.X, 5.0)   # no consume stack

    def test_RCL_directo(self):
        ctx = make_ctx(registers={1: 5.0})
        p, ctx, r = run_program([
            instr(Op.RCL, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 5.0)

    def test_RCL_registro_vacio_devuelve_cero(self):
        p, ctx, r = run_program([
            instr(Op.RCL, "01"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 0.0)

    def test_STO_ADD(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.STO_ADD, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 15.0)

    def test_STO_SUB(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.STO_SUB, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 7.0)

    def test_STO_MUL(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.STO_MUL, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 30.0)

    def test_STO_DIV(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.STO_DIV, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 5.0)

    def test_STO_DIV_por_cero_nan(self):
        import math
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.STO_DIV, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertTrue(math.isnan(ctx.registers[1]))

    def test_RCL_IND(self):
        ctx = make_ctx(registers={2: 10.0, 10: 99.0})
        p, ctx, r = run_program([
            instr(Op.RCL_IND, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 99.0)

    def test_STO_IND(self):
        ctx = make_ctx(registers={2: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "99"),
            instr(Op.STO_IND, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[10], 99.0)

    def test_SWAP_REG(self):
        ctx = make_ctx(registers={10: 99.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.SWAP_REG, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 99.0)
        self.assertEqual(ctx.registers[10], 5.0)


# ===========================================================================
# Sección 7 — Op: flags
# ===========================================================================

class TestOpFlagsContract(unittest.TestCase):
    """Contrato de SF, CF, FS?, FC?, FS?C."""

    def test_SF_setea(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "SF:01"),
            instr(Op.END),
        ])
        self.assertTrue(ctx.flags[1])

    def test_CF_limpia(self):
        ctx = make_ctx(flags={1: True})
        p, ctx, r = run_program([
            instr(Op.FLAG, "CF:01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertFalse(ctx.flags[1])

    def test_FS_question_salta_si_limpio(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?:01"),   # flag limpio → salta
            instr(Op.PUSH, "99"),       # saltada
            instr(Op.PUSH, "7"),        # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_FS_question_no_salta_si_seteado(self):
        ctx = make_ctx(flags={1: True})
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?:01"),   # flag seteado → no salta
            instr(Op.PUSH, "5"),        # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 5.0)

    def test_FC_question_salta_si_seteado(self):
        ctx = make_ctx(flags={1: True})
        p, ctx, r = run_program([
            instr(Op.FLAG, "FC?:01"),   # flag seteado → salta
            instr(Op.PUSH, "99"),       # saltada
            instr(Op.PUSH, "7"),        # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 7.0)

    def test_FS_C_borra_flag_y_salta(self):
        ctx = make_ctx(flags={22: False})
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?C:22"),  # limpio → salta, borra
            instr(Op.PUSH, "99"),       # saltada
            instr(Op.PUSH, "7"),        # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        self.assertFalse(ctx.flags[22])   # siempre borra
        self.assertEqual(ctx.stack.X, 7.0)

    def test_FLAG_arg_invalido_error(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "SF01"),   # sin ":"
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("invalid FLAG arg", r.error)

    def test_FLAG_kind_desconocido_error(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "XX:01"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown FLAG kind", r.error)

# ===========================================================================
# Sección 8 — Op: Alpha
# ===========================================================================

class TestOpAlphaContract(unittest.TestCase):
    """Contrato de ALPHA, ALPHA_APPEND, CLA, ASTO, ASTO_IND, ASTO_IND_X,
    ARCL, ASHF."""

    def test_ALPHA_reemplaza(self):
        ctx = make_ctx(alpha_buffer="VIEJO")
        p, ctx, r = run_program([
            instr(Op.ALPHA, "NUEVO"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "NUEVO")

    def test_ALPHA_APPEND(self):
        ctx = make_ctx(alpha_buffer="HO")
        p, ctx, r = run_program([
            instr(Op.ALPHA_APPEND, "LA"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "HOLA")

    def test_CLA_limpia(self):
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.CLA),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "")

    def test_ASTO_guarda_y_limpia(self):
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASTO, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[10], "HOLA")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_ASTO_X(self):
        ctx = make_ctx(alpha_buffer="X")
        p, ctx, r = run_program([
            instr(Op.ASTO, "X"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers["X"], "X")

    def test_ASTO_IND(self):
        ctx = make_ctx(registers={2: 10.0}, alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASTO_IND, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[10], "HOLA")

    def test_ASTO_IND_X(self):
        ctx = make_ctx(registers={"X": 5.0}, alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASTO_IND_X),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[5], "HOLA")

    def test_ARCL(self):
        ctx = make_ctx(registers={10: 42.0})
        p, ctx, r = run_program([
            instr(Op.ARCL, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "42.0000")


    def test_ASHF_no_op(self):
        """v1.4.2: ASHF ya no es no-op; ahora hace shift-left."""
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASHF),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "OLA")   # ← CAMBIADO
        
# ===========================================================================
# Sección 9 — Op: Roll
# ===========================================================================

class TestOpRollContract(unittest.TestCase):
    """Contrato de RDN, RUP, X<>Y."""

    def test_RDN(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.ROLL, "RDN"),
            instr(Op.END),
        ])
        # Antes: X=3, Y=2, Z=1, T=0
        # Después: X=2, Y=1, Z=0, T=3
        self.assertEqual(ctx.stack.X, 2.0)
        self.assertEqual(ctx.stack.Y, 1.0)
        self.assertEqual(ctx.stack.Z, 0.0)
        self.assertEqual(ctx.stack.T, 3.0)

    def test_RUP(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.ROLL, "RUP"),
            instr(Op.END),
        ])
        # RUP: X=T(0), Y=1, Z=2, T=3
        self.assertEqual(ctx.stack.X, 0.0)

    def test_X_swap_Y(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.ROLL, "X<>Y"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 1.0)
        self.assertEqual(ctx.stack.Y, 2.0)

    def test_ROLL_arg_desconocido_error(self):
        p, ctx, r = run_program([
            instr(Op.ROLL, "XYZ"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown ROLL arg", r.error)


# ===========================================================================
# Sección 10 — Op: ISG / DSE
# ===========================================================================

class TestOpIsgDseContract(unittest.TestCase):
    """Contrato de ISG y DSE (formato fff.iiicc)."""

    def test_ISG_incrementa(self):
        ctx = make_ctx(registers={2: 10.01005})   # fff=10, ii=01, ccc=005
        p, ctx, r = run_program([
            instr(Op.ISG, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertAlmostEqual(ctx.registers[2], 11.01005, places=4)

    def test_ISG_no_salta_si_nuevo_le_limite(self):
        ctx = make_ctx(registers={2: 10.01015})   # fff=10, ii=01, ccc=005
        p, ctx, r = run_program([
            instr(Op.ISG, "02"),
            instr(Op.PUSH, "99"),   # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        # 11 > 5? Sí → salta. PERO: el test espera que NO salte.
        # Con ii=01, ccc=005: new=11, 11 > 5 → salta.
        # Para que NO salte, necesitamos ccc grande: 11 <= ccc.
        # Cambiamos a ccc=015 (ii=01, ccc=015): new=11, 11 > 15? No → no salta.
        self.assertEqual(ctx.stack.X, 99.0)

    def test_ISG_salta_si_nuevo_gt_limite(self):
        ctx = make_ctx(registers={2: 15.01005})   # fff=15, ii=01, ccc=005
        p, ctx, r = run_program([
            instr(Op.ISG, "02"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        # 16 > 5? Sí → salta → PUSH 7
        self.assertEqual(ctx.stack.X, 7.0)

    def test_DSE_decrementa(self):
        ctx = make_ctx(registers={2: 10.01005})   # fff=10, ii=01, ccc=005
        p, ctx, r = run_program([
            instr(Op.DSE, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertAlmostEqual(ctx.registers[2], 9.01005, places=4)

    def test_DSE_salta_si_nuevo_le_limite(self):
        ctx = make_ctx(registers={2: 6.01010})   # fff=6, ii=01, ccc=010
        p, ctx, r = run_program([
            instr(Op.DSE, "02"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        # 5 < 10? Sí → salta → PUSH 7
        self.assertEqual(ctx.stack.X, 7.0)

    def test_DSE_no_salta_si_nuevo_gt_limite(self):
        ctx = make_ctx(registers={2: 10.01005})   # fff=10, ii=01, ccc=005
        p, ctx, r = run_program([
            instr(Op.DSE, "02"),
            instr(Op.PUSH, "99"),   # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        # 9 < 5? No → no salta → PUSH 99
        self.assertEqual(ctx.stack.X, 99.0)


# ===========================================================================
# Sección 11 — Op: misc
# ===========================================================================

class TestOpMiscContract(unittest.TestCase):
    """Contrato de VIEW, CLR, E2."""

    def test_VIEW_emite_message(self):
        ctx = make_ctx(registers={10: 42.0})
        p = Program()
        p.append(instr(Op.VIEW, "10"))
        p.append(instr(Op.END))
        res = p.step(ctx)
        self.assertEqual(res.status, "ok")
        self.assertIn("VIEW", res.message)

    def test_CLR_limpia_alpha_y_stack(self):
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.CLR),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "")
        self.assertEqual(ctx.stack.X, 0.0)

    def test_E2_pushea_100(self):
        p, ctx, r = run_program([instr(Op.E2), instr(Op.END)])
        self.assertEqual(ctx.stack.X, 100.0)


# ===========================================================================
# Sección 12 — Invariantes globales (contrato §8)
# ===========================================================================

class TestInvariantesGlobales(unittest.TestCase):
    """Los 10 invariantes globales del contrato."""

    def test_inv1_pc_en_rango_despues_de_step(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        for _ in range(3):
            if p._halted:
                break
            p.step(make_ctx())
            self.assertGreaterEqual(p.pc, 0)
            self.assertLessEqual(p.pc, p.size)

    def test_inv3_run_no_resetea_pc_ni_halted(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        p._pc = 1
        p._halted = True
        res = p.run(make_ctx())
        self.assertEqual(res.status, "halted")   # sin ejecutar

    def test_inv4_step_nunca_lanza(self):
        p = Program()
        p.append(instr(Op.GTO, "NOEXISTE"))
        res = p.step(make_ctx())   # no debe lanzar
        self.assertEqual(res.status, "error")
        self.assertIsNotNone(res.error)

    def test_inv5_TEST_salta_si_false(self):
        # Ya cubierto en test_TEST_salta_si_false. Invariante explícita.
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_inv6_FS_C_borra_flag(self):
        # Ya cubierto en test_FS_C_borra_flag_y_salta. Invariante explícita.
        ctx = make_ctx(flags={22: True})
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?C:22"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertFalse(ctx.flags[22])

    def test_inv8_STOP_no_avanza_pc(self):
        p = Program()
        p.append(instr(Op.STOP))
        p.append(instr(Op.PUSH, "5"))
        p.step(make_ctx())
        self.assertEqual(p.pc, 0)

    def test_inv9_ISG_salta_gt_y_DSE_salta_le(self):
        # ISG salta si >, DSE salta si <=
        ctx_isg = make_ctx(registers={2: 15.01005})   # fff=15, ii=01, ccc=005
        p1, ctx_isg, r1 = run_program([
            instr(Op.ISG, "02"),
            instr(Op.PUSH, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ], ctx=ctx_isg)
        self.assertEqual(ctx_isg.stack.X, 7.0)   # ISG saltó

        ctx_dse = make_ctx(registers={2: 5.01010})   # fff=5, ii=01, ccc=010
        p2, ctx_dse, r2 = run_program([
            instr(Op.DSE, "02"),
            instr(Op.PUSH, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ], ctx=ctx_dse)
        self.assertEqual(ctx_dse.stack.X, 7.0)   # DSE saltó


# ===========================================================================
# Sección 13 — Errores (contrato §7)
# ===========================================================================

class TestErroresContrato(unittest.TestCase):
    """Verifica los mensajes de error del contrato §7."""

    def test_err_GTO_label_not_found(self):
        p, ctx, r = run_program([instr(Op.GTO, "XX"), instr(Op.END)])
        self.assertEqual(r.status, "error")
        self.assertIn("label not found", r.error)

    def test_err_TEST_unknown_condition(self):
        p, ctx, r = run_program([
            instr(Op.TEST, "X~Y"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown TEST condition", r.error)

    def test_err_FLAG_invalid_arg(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "SF01"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("invalid FLAG arg", r.error)

    def test_err_FLAG_unknown_kind(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "ZZ:01"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown FLAG kind", r.error)

    def test_err_UNARY_no_dispatch(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.UNARY, "sin"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unary_dispatch not injected", r.error)

    def test_err_BINARY_no_dispatch(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.BINARY, "pow"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("binary_dispatch not injected", r.error)

    def test_err_ROLL_unknown_arg(self):
        p, ctx, r = run_program([
            instr(Op.ROLL, "XYZ"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown ROLL arg", r.error)

    def test_err_RPN_unknown_op(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.RPN, "^"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("unknown RPN op", r.error)

    def test_err_from_dict_no_dict(self):
        with self.assertRaises(ValueError) as cm:
            Program.from_dict([])
        self.assertIn("must be a dict", str(cm.exception))

    def test_err_from_dict_missing_instructions(self):
        with self.assertRaises(ValueError) as cm:
            Program.from_dict({"version": 1})
        self.assertIn("missing 'instructions'", str(cm.exception))

# ===========================================================================
# Sección 14 — Op: TEST (10 condiciones)
# ===========================================================================

class TestOpTestContract(unittest.TestCase):
    """Contrato de Op.TEST con las 10 condiciones HP-41C."""

    def test_TEST_X_eq_Y_true(self):
        """X=Y? con X==Y → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_eq_Y_false(self):
        """X=Y? con X!=Y → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_neq_Y_true(self):
        """X!=Y? con X!=Y → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.TEST, "X!=Y"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_neq_Y_false(self):
        """X!=Y? con X==Y → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X!=Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)



    def test_TEST_X_le_Y_true(self):
        """X<=Y? con X<=Y → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),   # Y=3
            instr(Op.PUSH, "2"),   # X=2
            instr(Op.TEST, "X<=Y"), # 2 <= 3? True → no salta
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_le_Y_false(self):
        """X<=Y? con X>Y → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X<=Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_lt_Y_true(self):
        """X<Y? con X<Y → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X<Y"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_lt_Y_false(self):
        """X<Y? con X>=Y → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X<Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_ge_Y_true(self):
        """X>=Y? con X>=Y → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X>=Y"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_ge_Y_false(self):
        """X>=Y? con X<Y → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.TEST, "X>=Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)



    def test_TEST_X_gt_Y_true(self):
        """X>Y? con X>Y → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),   # Y=2
            instr(Op.PUSH, "3"),   # X=3
            instr(Op.TEST, "X>Y"), # 3 > 2? True → no salta
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_gt_Y_false(self):
        """X>Y? con X<=Y → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.TEST, "X>Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_eq_0_true(self):
        """X=0? con X==0 → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.TEST, "X=0"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_eq_0_false(self):
        """X=0? con X!=0 → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.TEST, "X=0"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_neq_0_true(self):
        """X!=0? con X!=0 → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.TEST, "X!=0"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_neq_0_false(self):
        """X!=0? con X==0 → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.TEST, "X!=0"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_lt_0_true(self):
        """X<0? con X<0 → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "-1"),
            instr(Op.TEST, "X<0"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_lt_0_false(self):
        """X<0? con X>=0 → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.TEST, "X<0"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_gt_0_true(self):
        """X>0? con X>0 → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.TEST, "X>0"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_gt_0_false(self):
        """X>0? con X<=0 → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.TEST, "X>0"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_le_0_true(self):
        """X<=0? con X<=0 → no salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.TEST, "X<=0"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 99.0)

    def test_TEST_X_le_0_false(self):
        """X<=0? con X>0 → salta."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.TEST, "X<=0"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_neq_Y_con_str(self):
        """X!=Y? con strings iguales → False (salta)."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "A"),
            instr(Op.PUSH, "A"),
            instr(Op.TEST, "X!=Y"),
            instr(Op.PUSH, "99"),   # saltada
            instr(Op.PUSH, "7"),    # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 7.0)

    def test_TEST_X_lt_Y_con_str_error(self):
        """X<Y? con strings → error (no soportado)."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "A"),
            instr(Op.PUSH, "B"),
            instr(Op.TEST, "X<Y"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("not supported for strings", r.error)

    def test_TEST_X_lt_0_con_str_error(self):
        """X<0? con string → error (no soportado)."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "A"),
            instr(Op.TEST, "X<0"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("not supported for strings", r.error)

# ===========================================================================
# Sección 15 — Op: VIEW y RCL con X/Y/Z/T/L
# ===========================================================================

class TestOpViewRclContract(unittest.TestCase):
    """Contrato de VIEW y RCL con claves X/Y/Z/T/L."""

    def test_VIEW_X_muestra_registro_X(self):
        """VIEW X retorna message con registers["X"]."""
        ctx = make_ctx(registers={"X": "LISTO"})
        p = Program()
        p.append(instr(Op.VIEW, "X"))
        p.append(instr(Op.END))
        res = p.step(ctx)   # ejecutar solo VIEW
        self.assertEqual(res.status, "ok")
        self.assertIn("LISTO", res.message)
        self.assertIn("X", res.message)

    def test_VIEW_nn_sigue_funcionando(self):
        """VIEW nn sigue funcionando con registros numéricos."""
        ctx = make_ctx(registers={10: 42.0})
        p = Program()
        p.append(instr(Op.VIEW, "10"))
        p.append(instr(Op.END))
        res = p.step(ctx)
        self.assertEqual(res.status, "ok")
        self.assertIn("42", res.message)

    def test_RCL_X_pushea_registro_X(self):
        """RCL X pushea registers["X"] al stack."""
        ctx = make_ctx(registers={"X": "LISTO"})
        p, ctx, r = run_program([
            instr(Op.RCL, "X"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, "LISTO")

    def test_RCL_X_float(self):
        """RCL X con float."""
        ctx = make_ctx(registers={"X": 3.14})
        p, ctx, r = run_program([
            instr(Op.RCL, "X"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 3.14)

    def test_RCL_Y(self):
        """RCL Y pushea registers["Y"]."""
        ctx = make_ctx(registers={"Y": "HOLA"})
        p, ctx, r = run_program([
            instr(Op.RCL, "Y"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, "HOLA")

    def test_RCL_nn_sigue_funcionando(self):
        """RCL nn sigue funcionando con registros numéricos."""
        ctx = make_ctx(registers={10: 99.0})
        p, ctx, r = run_program([
            instr(Op.RCL, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 99.0)

    def test_RCL_L(self):
        """RCL L pushea registers["L"] (LASTX)."""
        ctx = make_ctx(registers={"L": 42.0})
        p, ctx, r = run_program([
            instr(Op.RCL, "L"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 42.0)

# ===========================================================================
# Sección 16 — Op: ENTER
# ===========================================================================

class TestOpEnterContract(unittest.TestCase):
    """Contrato de ENTER: duplica X en Y, Z toma Y, T toma Z."""

    def test_ENTER_duplica_X_en_Y(self):
        """ENTER duplica X en Y, Z toma Y, T toma Z."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.ENTER),
            instr(Op.END),
        ])
        # Antes: X=3, Y=2, Z=1, T=0
        # Después: X=3, Y=3, Z=2, T=1
        self.assertEqual(ctx.stack.X, 3.0)
        self.assertEqual(ctx.stack.Y, 3.0)
        self.assertEqual(ctx.stack.Z, 2.0)
        self.assertEqual(ctx.stack.T, 1.0)

    def test_ENTER_con_string(self):
        """ENTER con string en X."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "LISTO"),
            instr(Op.ENTER),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, "LISTO")
        self.assertEqual(ctx.stack.Y, "LISTO")
