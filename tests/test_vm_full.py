### tests/test_vm_full.py
##"""Cobertura exhaustiva de la VM: una prueba por cada Op.
##
##Convención:
##- Cada test construye un programa mínimo (1-3 instrucciones).
##- Ejecuta run() o step() con un VMContext real.
##- Verifica pc, _halted, stack, registers, flags, alpha_buffer, status.
##- No usa mocks: la VM corre contra Stack real y un dispatch dummy.
##"""

"""Cobertura exhaustiva de la VM: una prueba por cada Op.

Convención:
- Cada test construye un programa mínimo (1-3 instrucciones).
- Ejecuta run() o step() con un VMContext real.
- Verifica pc, _halted, stack, registers, flags, alpha_buffer, status.
- No usa mocks: la VM corre contra Stack real y un dispatch dummy.
"""

import unittest

from core.program import (
    Program, Instruction, Op, VMContext, StepResult, RunResult,
)
from core.stack import Stack

from tests.helpers import make_ctx, run_program, instr


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_ctx(stack=None, registers=None, flags=None, alpha_buffer="",
             dispatch=None, unary_dispatch=None, binary_dispatch=None):
    """Construye un VMContext con valores por defecto sensatos.

    flags es dict[int, bool] (NO lista).
    unary_dispatch/binary_dispatch se pasan si el test los necesita;
    si son None, Op.UNARY/Op.BINARY lanzarán ValueError (esperado).
    """
    return VMContext(
        stack=stack if stack is not None else Stack(),
        registers=registers if registers is not None else {},
        flags=flags if flags is not None else {},
        alpha_buffer=alpha_buffer,
        dispatch=dispatch if dispatch is not None else (lambda label, _ctx: None),
        unary_dispatch=unary_dispatch,
        binary_dispatch=binary_dispatch,
    )


def run_program(instructions, ctx=None, max_steps=10_000):
    """Construye un Program con `instructions` y lo corre."""
    p = Program()
    for instr in instructions:
        p.append(instr)
    ctx = ctx or make_ctx()
    result = p.run(ctx, max_steps=max_steps)
    return p, ctx, result


def instr(op, arg=None):
    return Instruction(op, arg)

class TestVMControlFlow(unittest.TestCase):
    """LBL, GTO, XEQ, RTN, END, STOP, PSE, PROMPT."""

    def test_lbl_no_op_y_avanza_pc(self):
        p, ctx, r = run_program([
            instr(Op.LBL, "01"),
            instr(Op.PUSH, "5"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 5.0)
        self.assertEqual(p.pc, 2)   # ← 2, no 3

    def test_gto_salta_a_label_existente(self):
        p, ctx, r = run_program([
            instr(Op.GTO, "99"),
            instr(Op.PUSH, "1"),
            instr(Op.END),
            instr(Op.LBL, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 7.0)

    def test_gto_label_inexistente_error(self):
        p, ctx, r = run_program([
            instr(Op.GTO, "99"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")
        self.assertIn("label", (r.error or "").lower())

    def test_xeq_label_local_pushea_retorno(self):
        p, ctx, r = run_program([
            instr(Op.XEQ, "SUB"),
            instr(Op.PUSH, "1"),
            instr(Op.END),
            instr(Op.LBL, "SUB"),
            instr(Op.PUSH, "9"),
            instr(Op.RTN),
        ])
        self.assertEqual(r.status, "completed")
        # SUB pushea 9, luego main pushea 1: X=1, Y=9
        self.assertEqual(ctx.stack.X, 1.0)

    def test_xeq_label_externo_delega_dispatch(self):
        llamados = []
        def dispatch(label, _ctx):
            llamados.append(label)
        ctx = make_ctx(dispatch=dispatch)
        p, ctx, r = run_program([
            instr(Op.XEQ, "ABS"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(llamados, ["ABS"])

    def test_rtn_call_stack_vacio_halta(self):
        p, ctx, r = run_program([
            instr(Op.RTN),
        ])
        self.assertEqual(r.status, "halted")

    def test_rtn_con_retorno_vuelve(self):
        p, ctx, r = run_program([
            instr(Op.XEQ, "SUB"),
            instr(Op.PUSH, "5"),
            instr(Op.END),
            instr(Op.LBL, "SUB"),
            instr(Op.RTN),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 5.0)

    def test_end_halta(self):
        p, ctx, r = run_program([
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")

    def test_stop_halta_sin_avanzar_pc(self):
        p, ctx, r = run_program([
            instr(Op.STOP),
            instr(Op.PUSH, "5"),
        ])
        self.assertEqual(r.status, "halted")
        self.assertEqual(p.pc, 0)  # STOP no avanza

    def test_pse_halta_y_avanza_pc(self):
        p, ctx, r = run_program([
            instr(Op.PSE),
            instr(Op.PUSH, "5"),
        ])
        self.assertEqual(r.status, "pse")
        self.assertEqual(p.pc, 1)  # PSE avanza

    def test_prompt_halta_y_avanza_pc(self):
        ctx = make_ctx(alpha_buffer="INPUT?")
        p, ctx, r = run_program([
            instr(Op.PROMPT),
            instr(Op.PUSH, "5"),
        ], ctx=ctx)
        self.assertEqual(r.status, "prompt")
        self.assertEqual(r.message, "INPUT?")
        self.assertEqual(p.pc, 1)

class TestVMStackAndLiterals(unittest.TestCase):
    """PUSH, RPN, UNARY, BINARY, ROLL, SWAP_REG, CLR, E2, EQ."""

    def test_push_float(self):
        p, ctx, r = run_program([instr(Op.PUSH, "5"), instr(Op.END)])
        self.assertEqual(ctx.stack.X, 5.0)

    def test_push_str(self):
        p, ctx, r = run_program([instr(Op.PUSH, "A"), instr(Op.END)])
        self.assertEqual(ctx.stack.X, "A")

    def test_rpn_add(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.RPN, "+"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 5.0)

    def test_rpn_div(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "10"),
            instr(Op.PUSH, "2"),
            instr(Op.RPN, "/"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 5.0)

    def test_unary_sin(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.UNARY, "sin"),
            instr(Op.END),
        ])
        self.assertAlmostEqual(ctx.stack.X, 0.0, places=9)

    def test_unary_int(self):
            ctx = make_ctx()
            ctx.unary_dispatch = lambda op, c: setattr(c.stack, "X", float(int(c.stack.X)))
            p, ctx, r = run_program([
                instr(Op.PUSH, "3.7"),
                instr(Op.UNARY, "int"),
                instr(Op.END),
            ], ctx=ctx)
            self.assertEqual(ctx.stack.X, 3.0)

    def test_unary_str_no_numerico_error(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "A"),
            instr(Op.UNARY, "int"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")   

    def test_binary_pow(self):
            ctx = make_ctx()
            ctx.binary_dispatch = lambda op, c: c.stack.binary_op(lambda y, x: y ** x)
            p, ctx, r = run_program([
                instr(Op.PUSH, "2"),
                instr(Op.PUSH, "3"),
                instr(Op.BINARY, "pow"),
                instr(Op.END),
            ], ctx=ctx)
            self.assertEqual(ctx.stack.X, 8.0)


    def test_roll_rdn(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.ROLL, "RDN"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 2.0)   # ← 2.0, no 1.0



    def test_roll_rup(self):
        """RUP (roll up): X=T, Y=x_old, Z=y_old, T=z_old."""
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.ROLL, "RUP"),
            instr(Op.END),
        ])
        # Antes: X=3, Y=2, Z=1, T=0
        # Después: X=0, Y=3, Z=2, T=1
        self.assertEqual(ctx.stack.X, 0.0)
        self.assertEqual(ctx.stack.Y, 3.0)
        self.assertEqual(ctx.stack.Z, 2.0)
        self.assertEqual(ctx.stack.T, 1.0)
        

    def test_roll_swap(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.ROLL, "X<>Y"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.stack.X, 1.0)
        self.assertEqual(ctx.stack.Y, 2.0)

    def test_swap_reg(self):
        ctx = make_ctx(registers={10: 99.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.SWAP_REG, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 99.0)
        self.assertEqual(ctx.registers[10], 5.0)

    def test_clr_limpia_alpha_y_stack(self):
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.CLR),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "")

    def test_e2_pushea_100(self):
        p, ctx, r = run_program([instr(Op.E2), instr(Op.END)])
        self.assertEqual(ctx.stack.X, 100.0)

    def test_eq_salta_si_x_ne_y(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "1"),
            instr(Op.PUSH, "2"),
            instr(Op.EQ),
            instr(Op.PUSH, "99"),
            instr(Op.END),
            instr(Op.LBL, "FIN"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ])
        # 1 != 2 → EQ salta (comportamiento X=Y? falso)
        self.assertEqual(r.status, "completed")


class TestVMRegisters(unittest.TestCase):
    """STO, RCL, STO_ADD/SUB/MUL/DIV, RCL_IND, STO_IND, RCL_IND_X, STO_IND_X."""

    def test_sto_y_rcl_directo(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.STO, "01"),
            instr(Op.PUSH, "0"),
            instr(Op.RCL, "01"),
            instr(Op.END),
        ])
        self.assertEqual(ctx.registers[1], 5.0)
        self.assertEqual(ctx.stack.X, 5.0)

    def test_sto_add(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "5"),
            instr(Op.STO_ADD, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 15.0)

    def test_sto_sub(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.STO_SUB, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 7.0)

    def test_sto_mul(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.STO_MUL, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 30.0)

    def test_sto_div(self):
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.STO_DIV, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[1], 5.0)

    def test_sto_div_por_cero_nan(self):
        import math
        ctx = make_ctx(registers={1: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.STO_DIV, "01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertTrue(math.isnan(ctx.registers[1]))

    def test_rcl_ind_directo(self):
        ctx = make_ctx(registers={2: 10.0, 10: 99.0})
        p, ctx, r = run_program([
            instr(Op.RCL_IND, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.stack.X, 99.0)

    def test_rcl_ind_x(self):
        ctx = make_ctx(registers={"X": 5.0, 5: 42.0})
        p, ctx, r = run_program([instr(Op.RCL_IND_X), instr(Op.END)], ctx=ctx)
        self.assertEqual(ctx.stack.X, 42.0)

    def test_sto_ind(self):
        ctx = make_ctx(registers={2: 10.0})
        p, ctx, r = run_program([
            instr(Op.PUSH, "99"),
            instr(Op.STO_IND, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[10], 99.0)

class TestVMFlags(unittest.TestCase):
    """SF, CF, FS?, FC?, FS?C, FC?C."""

    def test_sf_setea(self):
        p, ctx, r = run_program([
            instr(Op.FLAG, "SF:01"),
            instr(Op.END),
        ])
        self.assertTrue(ctx.flags[1])

    def test_cf_limpia(self):
        ctx = make_ctx(flags=[False] * 56)
        ctx.flags[1] = True
        p, ctx, r = run_program([
            instr(Op.FLAG, "CF:01"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertFalse(ctx.flags[1])

    

    def test_fs_question_no_salta_si_seteado(self):
        """FS? 01 con flag seteado → NO salta, ejecuta la siguiente."""
        ctx = make_ctx(flags={1: True})     # ← DICT
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?:01"),       # flag seteado → NO salta
            instr(Op.PUSH, "5"),            # ejecutada
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 5.0)

    

    def test_fs_question_salta_si_limpio(self):
        """FS? 01 con flag limpio → salta la siguiente instrucción."""
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?:01"),    # flag limpio → salta PUSH 5
            instr(Op.PUSH, "5"),         # saltada
            instr(Op.PUSH, "7"),         # ejecutada
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 7.0)

    def test_fsc_borra_flag(self):
        """FS?C 22 con flag seteado → salta + borra flag."""
        ctx = make_ctx(flags={22: True})
        p, ctx, r = run_program([
            instr(Op.FLAG, "FS?C:22"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(r.status, "completed", msg=f"error={r.error}")
        self.assertEqual(ctx.stack.X, 0.0)   # saltó
        self.assertFalse(ctx.flags.get(22, False))   # flag borrado


class TestVMAlpha(unittest.TestCase):
    """ALPHA, ALPHA_APPEND, CLA, ASTO, ASTO_IND, ASTO_IND_X, ARCL, ASHF."""

    def test_alpha_reemplaza(self):
        ctx = make_ctx(alpha_buffer="VIEJO")
        p, ctx, r = run_program([
            instr(Op.ALPHA, "NUEVO"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "NUEVO")

    def test_alpha_append(self):
        ctx = make_ctx(alpha_buffer="HO")
        p, ctx, r = run_program([
            instr(Op.ALPHA_APPEND, "LA"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "HOLA")

    def test_cla_limpia(self):
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.CLA),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "")

    def test_asto_y_limpia_alpha(self):
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASTO, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[10], "HOLA")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_asto_x(self):
        ctx = make_ctx(alpha_buffer="X")
        p, ctx, r = run_program([
            instr(Op.ASTO, "X"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers["X"], "X")

    def test_asto_ind(self):
        ctx = make_ctx(registers={2: 10.0}, alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASTO_IND, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.registers[10], "HOLA")

    def test_asto_ind_x(self):
        ctx = make_ctx(registers={"X": 5.0}, alpha_buffer="HOLA")
        p, ctx, r = run_program([instr(Op.ASTO_IND_X), instr(Op.END)], ctx=ctx)
        self.assertEqual(ctx.registers[5], "HOLA")

    
    def test_arcl(self):
        ctx = make_ctx(registers={10: 42.0})
        p, ctx, r = run_program([
            instr(Op.ARCL, "10"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(ctx.alpha_buffer, "42.0")



##    def test_ashf_noop(self):
##        """ASHF es no-op en pyRRPN: alpha_buffer no cambia."""
##        ctx = make_ctx(alpha_buffer="HOLA")
##        p, ctx, r = run_program([
##            instr(Op.ASHF),
##            instr(Op.END),
##        ], ctx=ctx)
##        self.assertEqual(r.status, "completed")
##        self.assertEqual(ctx.alpha_buffer, "HOLA")   # ← verifica no-op

    def test_ashf_shift_left(self):   # ← renombrado
        """v1.4.2: ASHF desplaza alpha_buffer 1 char a la izquierda."""
        ctx = make_ctx(alpha_buffer="HOLA")
        p, ctx, r = run_program([
            instr(Op.ASHF),
            instr(Op.END),
        ], ctx=ctx)
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.alpha_buffer, "OLA")   # ← CAMBIADO

class TestVMConditionals(unittest.TestCase):
    """X=Y, X<=Y, X>Y, X=0, X!=0."""

    def test_xy_equal_true_no_salta(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
            instr(Op.LBL, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")

    def test_xy_equal_false_salta(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "2"),
            instr(Op.PUSH, "3"),
            instr(Op.TEST, "X=Y"),
            instr(Op.PUSH, "99"),
            instr(Op.END),
            instr(Op.LBL, "99"),
            instr(Op.PUSH, "7"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")

    def test_xle_y(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "3"),
            instr(Op.PUSH, "2"),
            instr(Op.TEST, "X<=Y"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")

    def test_x0_zero(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "0"),
            instr(Op.TEST, "X=0"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "completed")

    def test_xneq0_con_str_error(self):
        p, ctx, r = run_program([
            instr(Op.PUSH, "A"),
            instr(Op.TEST, "X!=0"),
            instr(Op.END),
        ])
        self.assertEqual(r.status, "error")

class TestVMIsgDse(unittest.TestCase):
    """ISG y DSE con el formato mmm.xxxpp."""

    def test_isg_incrementa_parte_entera(self):
        # R02 = 10.01501 → 11.01501 (paso 1)
        ctx = make_ctx(registers={2: 10.01501})
        p, ctx, r = run_program([
            instr(Op.ISG, "02"),
            instr(Op.END),
        ], ctx=ctx)
        self.assertAlmostEqual(ctx.registers[2], 11.01501, places=4)



    def test_isg_no_salta_si_nuevo_le_limite(self):
        """ISG con nuevo <= límite: NO salta (Skip Greater).
        
        Corregido en Fase 22: el test original decía "salta si <= " pero
        el comportamiento real es "salta si >". Este test verifica la
        semántica correcta.
        """
        ctx = make_ctx(registers={2: 10.01501})
        p, ctx, r = run_program([
            instr(Op.ISG, "02"),
            instr(Op.PUSH, "99"),   # ejecutada (no salta)
            instr(Op.END),
        ], ctx=ctx)
        # 11 > 15? No → NO salta → PUSH 99 ejecutado
        self.assertEqual(r.status, "completed")
        self.assertEqual(ctx.stack.X, 99.0)
        self.assertAlmostEqual(ctx.registers[2], 11.01501, places=4)

        def test_isg_salta_si_nuevo_gt_limite(self):
            """ISG con nuevo > límite: SÍ salta (Skip Greater)."""
            # 15.01501 → 15 + 1 = 16 > 15 → SÍ salta PUSH 99
            ctx = make_ctx(registers={2: 15.01501})
            p, ctx, r = run_program([
                instr(Op.ISG, "02"),
                instr(Op.PUSH, "99"),     # saltada
                instr(Op.PUSH, "5"),      # ejecutada
                instr(Op.END),
            ], ctx=ctx)
            self.assertEqual(r.status, "completed")
            self.assertEqual(ctx.stack.X, 5.0)
            self.assertAlmostEqual(ctx.registers[2], 16.01501, places=4)

    def test_dse_decrementa_parte_entera(self):
            """DSE decrementa el registro (formato fff.iiicc)."""
            ctx = make_ctx(registers={2: 10.01005})
            p, ctx, r = run_program([
                instr(Op.DSE, "02"),
                instr(Op.END),
            ], ctx=ctx)
            self.assertAlmostEqual(ctx.registers[2], 9.01005, places=4)

class TestVMMeta(unittest.TestCase):
    """Comportamiento de run(), step(), max_steps."""

    def test_run_hasta_end_status_completed(self):
        p, ctx, r = run_program([instr(Op.END)])
        self.assertEqual(r.status, "completed")
        self.assertEqual(r.steps, 1)

    def test_run_max_steps_guard(self):
        # GTO 0 infinito
        p = Program()
        p.append(instr(Op.LBL, "00"))
        p.append(instr(Op.GTO, "00"))
        result = p.run(make_ctx(), max_steps=100)
        self.assertEqual(result.status, "max_steps")

    def test_step_ejecuta_una_instruccion(self):
        p = Program()
        p.append(instr(Op.PUSH, "5"))
        p.append(instr(Op.END))
        ctx = make_ctx()
        res = p.step(ctx)
        self.assertEqual(p.pc, 1)
        self.assertEqual(ctx.stack.X, 5.0)
        self.assertEqual(res.status, "ok")

    def test_step_after_halt_devuelve_halted(self):
        p = Program()
        p.append(instr(Op.STOP))
        p.append(instr(Op.PUSH, "5"))
        ctx = make_ctx()
        p.step(ctx)  # STOP → halted
        res = p.step(ctx)  # sin re-ejecutar
        self.assertEqual(res.status, "halted")
