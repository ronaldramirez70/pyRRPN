"""
tests/test_program.py — Tests de core/program.py (Fase 13.1)
============================================================

Cubre los 12 contratos de Fase 13.1. Sin PySide6 (regla de oro #13).

Ejecutar:
    python -m unittest tests.test_program -v
"""

import unittest


from core.program import Program, Instruction, Op, VMContext

from core.stack import Stack

import math


class FakeStack:
    """Stack fiel a core.stack.Stack para tests de la VM.

    FIX 13.2 (D11): la versión anterior exponía len/pop/push, que no
    existen en Stack real. Ahora refleja la interfaz de producción:
    atributos X/Y/Z/T + push() + binary_op().

    No importa core/stack.py para que estos tests sigan sin depender de
    la implementación real (regla de oro #13).
    """

    def __init__(self):
        self.X = 0.0
        self.Y = 0.0
        self.Z = 0.0
        self.T = 0.0
        self.lastx = 0.0



    def push(self, value):
        if callable(value):
            value = value()
        if isinstance(value, str):
            pass
        else:
            try:
                value = float(value)
            except (ValueError, TypeError):
                return
        self.T = self.Z
        self.Z = self.Y
        self.Y = self.X
        self.X = value
        


    def binary_op(self, op):
        """Misma semántica que Stack.binary_op: X = op(Y, X)."""
        if isinstance(self.X, str) or isinstance(self.Y, str):
            raise ValueError("binary_op: cannot operate on strings")
        self.lastx = self.X
        x = self.X
        y = self.Y
        try:
            self.X = op(y, x)
        except Exception as exc:  # noqa: BLE001
            raise ValueError(f"binary_op failed: {exc}") from exc
        self.Y = self.Z
        self.Z = self.T

    def make_ctx(registers=None, flags=None, alpha_buffer="", stack=None):
        """Crea un VMContext con FakeStack (consistente con el resto del archivo)."""
        return VMContext(
            stack=stack if stack is not None else FakeStack(),
            registers=registers if registers is not None else {},
            flags=flags if flags is not None else {},
            alpha_buffer=alpha_buffer,
            dispatch=lambda label, _ctx: None,
            unary_dispatch=None,
            binary_dispatch=None,
        )




    def is_str(self, reg="X"):
        return isinstance(getattr(self, reg), str)
    
    def roll_down(self):
        """RDN: X←Y, Y←Z, Z←T, T←X_old."""
        x, y, z, t = self.X, self.Y, self.Z, self.T
        self.X = y
        self.Y = z
        self.Z = t
        self.T = x

    def roll_up(self):
        """RUP: X←T, Y←X, Z←Y, T←Z."""
        x, y, z, t = self.X, self.Y, self.Z, self.T
        self.X = t
        self.Y = x
        self.Z = y
        self.T = z

    def swap(self):
        """X<>Y: intercambia X e Y."""
        self.X, self.Y = self.Y, self.X

    @property
    def items(self):
        """Vista de la pila para asserts cómodos: [X, Y, Z, T]."""
        return [self.X, self.Y, self.Z, self.T]



def make_dispatch(mapping=None):
    mapping = mapping or {}
    calls = []
    def dispatch(label, ctx):
        stack = ctx.stack
        calls.append((label, list(stack.items)))
        if label in mapping:
            mapping[label](ctx)
    return dispatch, calls

      


# ─── Helpers locales (agregados para ISG/DSE) ───
def make_ctx(registers=None, flags=None, alpha_buffer="", stack=None):
    """Crea un VMContext con FakeStack (consistente con el resto del archivo)."""
    return VMContext(
        stack=stack if stack is not None else FakeStack(),
        registers=registers if registers is not None else {},
        flags=flags if flags is not None else {},
        alpha_buffer=alpha_buffer,
        dispatch=lambda label, _ctx: None,
        unary_dispatch=None,
        binary_dispatch=None,
    )


def make_program(*instructions):
    """Construye un Program con las instrucciones dadas."""
    prog = Program()
    for instr in instructions:
        prog.append(instr)
    return prog




class TestProgramCore(unittest.TestCase):
    """12 contratos de Fase 13.1."""

    def test_append_lbl_gto(self):
        """LBL 01; PUSH 2; PUSH 3; +; RTN deja X=5."""
        p = Program()
        p.append(Instruction(Op.LBL, "01"))
        p.append(Instruction(Op.PUSH, "2"))
        p.append(Instruction(Op.PUSH, "3"))
        p.append(Instruction(Op.RPN, "+"))
        p.append(Instruction(Op.RTN))
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "halted")
        self.assertEqual(stack.X, 5.0)

    def test_run_to_end(self):
        """PUSH 2; PUSH 3; +; END → X=5, status completed."""
        p = Program()
        p.append(Instruction(Op.PUSH, "2"))
        p.append(Instruction(Op.PUSH, "3"))
        p.append(Instruction(Op.RPN, "+"))
        p.append(Instruction(Op.END))
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 5.0)

    def test_label_not_found(self):
        """GTO 99 sin LBL 99 → error 'label not found'."""
        p = Program()
        p.append(Instruction(Op.GTO, "99"))
        dispatch, _ = make_dispatch()
        res = p.step(self._ctx(dispatch=dispatch))
        self.assertEqual(res.status, "error")
        self.assertIn("label not found", res.error)

    def test_rtn_from_subroutine(self):
        """XEQ a etiqueta local ejecuta subrutina y retorna."""
        p = Program()
        p.append(Instruction(Op.GTO, "MAIN"))       # 0
        p.append(Instruction(Op.LBL, "SUB"))        # 1
        p.append(Instruction(Op.PUSH, "2"))         # 2
        p.append(Instruction(Op.RTN))               # 3
        p.append(Instruction(Op.LBL, "MAIN"))       # 4
        p.append(Instruction(Op.XEQ, "SUB"))        # 5
        p.append(Instruction(Op.END))               # 6
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 2.0)

    def test_stop_halts(self):
        """STOP detiene y no avanza PC; run() devuelve 'halted'."""
        p = Program()
        p.append(Instruction(Op.STOP))   # 0
        p.append(Instruction(Op.END))    # 1
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(dispatch=dispatch))
        self.assertEqual(res.status, "halted")
        self.assertEqual(p.pc, 0)

    def test_sst_steps(self):
        """Tres step() avanzan PC; END devuelve 'completed' (Fase 13.1)."""
        p = Program()
        p.append(Instruction(Op.LBL, "A"))
        p.append(Instruction(Op.LBL, "B"))
        p.append(Instruction(Op.END))
        dispatch, _ = make_dispatch()
        stack = FakeStack()
        p.step(self._ctx(stack, dispatch)); self.assertEqual(p.pc, 1)
        p.step(self._ctx(stack, dispatch)); self.assertEqual(p.pc, 2)
        res = p.step(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")   # FIX 13.1: antes "halted"

    def test_bst_does_not_execute(self):
        """Mover PC hacia atrás no ejecuta la instrucción."""
        p = Program()
        p.append(Instruction(Op.LBL, "A"))
        p.append(Instruction(Op.LBL, "B"))
        p.append(Instruction(Op.LBL, "C"))
        p.pc = 2
        p.pc = 1  # BST simulado
        self.assertEqual(p.pc, 1)
        self.assertEqual(p.instruction_at(1).op, Op.LBL)
        self.assertEqual(p.instruction_at(1).arg, "B")

    def test_max_steps_guard(self):
        """Loop infinito se corta con max_steps y status 'max_steps'."""
        p = Program()
        p.append(Instruction(Op.LBL, "00"))
        p.append(Instruction(Op.GTO, "00"))
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(dispatch=dispatch), max_steps=50)
        self.assertEqual(res.status, "max_steps")
        self.assertEqual(res.steps, 50)

    def test_xeq_dispatch_injected(self):
        """XEQ a label no local delega al dispatcher inyectado."""
        p = Program()
        p.append(Instruction(Op.XEQ, "FOO"))
        p.append(Instruction(Op.END))
        dispatch, calls = make_dispatch()
        res = p.run(self._ctx(dispatch=dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "FOO")

    def test_clear(self):
        """clear() vacía programa y resetea PC."""
        p = Program()
        p.append(Instruction(Op.LBL, "A"))
        p.append(Instruction(Op.END))
        p.clear()
        self.assertEqual(p.size, 0)
        self.assertEqual(p.pc, 0)
        
    def test_rpn_on_zero_stack(self):
            """RPN '+' sobre stack a cero (X=0, Y=0) → X=0, sin error.

            Nota (13.2): el Stack HP-41C real es de 4 registros fijos; no
            hay 'stack underflow'. El test original asumía un stack dinámico.
            """
            p = Program()
            p.append(Instruction(Op.RPN, "+"))
            p.append(Instruction(Op.END))
            dispatch, _ = make_dispatch()
            stack = FakeStack()
            res = p.run(self._ctx(stack, dispatch))
            self.assertEqual(res.status, "completed")
            self.assertEqual(stack.X, 0.0)

    def test_step_after_halt(self):
        """step() después de halt devuelve 'halted' sin re-ejecutar."""
        p = Program()
        p.append(Instruction(Op.END))
        dispatch, _ = make_dispatch()
        p.step(self._ctx(dispatch=dispatch))
        res = p.step(self._ctx(dispatch=dispatch))
        self.assertEqual(res.status, "halted")

    # --- Fase 13.2: Op.TEST --------------------------------------------

    def test_xy_equal_true(self):
        """X=Y? verdadero → NO salta (ejecuta GTO 99)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "2"))   # 0  X=2
        p.append(Instruction(Op.PUSH, "2"))   # 1  X=2, Y=2
        p.append(Instruction(Op.TEST, "X=Y")) # 2  true
        p.append(Instruction(Op.GTO, "99"))   # 3  se ejecuta
        p.append(Instruction(Op.END))         # 4
        p.append(Instruction(Op.LBL, "99"))   # 5
        p.append(Instruction(Op.PUSH, "7"))   # 6  X=7
        p.append(Instruction(Op.END))         # 7
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 7.0)

    def test_xy_equal_false_skips(self):
        """X=Y? falso → salta GTO 99, ejecuta PUSH 5."""
        p = Program()
        p.append(Instruction(Op.PUSH, "2"))   # 0  X=2
        p.append(Instruction(Op.PUSH, "3"))   # 1  X=3, Y=2
        p.append(Instruction(Op.TEST, "X=Y")) # 2  false
        p.append(Instruction(Op.GTO, "99"))   # 3  se salta
        p.append(Instruction(Op.PUSH, "5"))   # 4  X=5
        p.append(Instruction(Op.END))         # 5
        p.append(Instruction(Op.LBL, "99"))   # 6
        p.append(Instruction(Op.PUSH, "7"))   # 7  no se ejecuta
        p.append(Instruction(Op.END))         # 8
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 5.0)

    def test_x0_zero(self):
        """X=0? verdadero → NO salta."""
        p = Program()
        p.append(Instruction(Op.PUSH, "0"))   # 0  X=0
        p.append(Instruction(Op.TEST, "X=0")) # 1  true
        p.append(Instruction(Op.GTO, "99"))   # 2  se ejecuta
        p.append(Instruction(Op.END))         # 3
        p.append(Instruction(Op.LBL, "99"))   # 4
        p.append(Instruction(Op.PUSH, "9"))   # 5  X=9
        p.append(Instruction(Op.END))         # 6
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 9.0)

    def test_xle_y(self):
        """X<=Y? verdadero (X=2, Y=3 → 2 <= 3)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "3"))    # 0  X=3
        p.append(Instruction(Op.PUSH, "2"))    # 1  X=2, Y=3
        p.append(Instruction(Op.TEST, "X<=Y")) # 2  true (2 <= 3)
        p.append(Instruction(Op.GTO, "99"))    # 3  se ejecuta
        p.append(Instruction(Op.END))          # 4
        p.append(Instruction(Op.LBL, "99"))    # 5
        p.append(Instruction(Op.PUSH, "4"))    # 6  X=4
        p.append(Instruction(Op.END))          # 7
        stack = FakeStack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 4.0)

    # --- Fase 13.2 Paso 3: integración con Stack real (D10) -------------

    def test_integracion_stack_real(self):
        """Program corre contra core.stack.Stack (no FakeStack).

        Cierra D10: verifica que la interfaz usada por la VM
        (push, binary_op, X, Y) es la del Stack de producción.
        """
        from core.stack import Stack  # import local: solo este test depende del real

        p = Program()
        p.append(Instruction(Op.PUSH, "2"))
        p.append(Instruction(Op.PUSH, "3"))
        p.append(Instruction(Op.RPN, "+"))
        p.append(Instruction(Op.END))

        stack = Stack()
        dispatch, _ = make_dispatch()
        res = p.run(self._ctx(stack, dispatch))

        self.assertEqual(res.status, "completed")
        self.assertEqual(stack.X, 5.0)
        self.assertEqual(stack.Y, 0.0)  # tras +, Y = Z (que era 0)
        self.assertEqual(stack.lastx, 3.0)  # lastx = X antes de la op

    def test_pse_returns_pse_status(self):
        """Op.PSE devuelve status='pse' y avanza pc."""
        p = Program()
        p.append(Instruction(Op.PSE))
        p.append(Instruction(Op.END))
        dispatch, _ = make_dispatch()
        stack = FakeStack()
        res = p.step(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "pse")
        self.assertEqual(p.pc, 1)

    def test_prompt_returns_prompt_status(self):
        """Op.PROMPT devuelve status='prompt' y avanza pc."""
        p = Program()
        p.append(Instruction(Op.PROMPT))
        p.append(Instruction(Op.END))
        dispatch, _ = make_dispatch()
        stack = FakeStack()
        res = p.step(self._ctx(stack, dispatch))
        self.assertEqual(res.status, "prompt")
        self.assertEqual(p.pc, 1)

    # --- Fase 14: Persistencia -----------------------------------------

    def test_program_to_dict(self):
        """to_dict serializa op como .name y arg como str/None."""
        p = Program()
        p.append(Instruction(Op.LBL, "01"))
        p.append(Instruction(Op.PUSH, "2.0"))
        p.append(Instruction(Op.RPN, "+"))
        p.append(Instruction(Op.END))
        data = p.to_dict()
        self.assertEqual(data["version"], 1)
        self.assertEqual(len(data["instructions"]), 4)
        self.assertEqual(data["instructions"][0], {"op": "LBL", "arg": "01"})
        self.assertEqual(data["instructions"][2], {"op": "RPN", "arg": "+"})
        self.assertEqual(data["instructions"][3], {"op": "END", "arg": None})

    def test_program_from_dict(self):
        """from_dict reconstruye Program desde un dict."""
        data = {
            "version": 1,
            "instructions": [
                {"op": "LBL", "arg": "01"},
                {"op": "PUSH", "arg": "2.0"},
                {"op": "END", "arg": None},
            ],
        }
        p = Program.from_dict(data)
        self.assertEqual(p.size, 3)
        self.assertEqual(p.instruction_at(0).op, Op.LBL)
        self.assertEqual(p.instruction_at(0).arg, "01")
        self.assertEqual(p.instruction_at(2).op, Op.END)

    def test_save_load_roundtrip(self):
        """save_program → load_program preserva instrucciones."""
        import tempfile
        from pathlib import Path
        from core.program import save_program, load_program

        p = Program()
        p.append(Instruction(Op.LBL, "01"))
        p.append(Instruction(Op.PUSH, "2.0"))
        p.append(Instruction(Op.PUSH, "3.0"))
        p.append(Instruction(Op.RPN, "+"))
        p.append(Instruction(Op.END))

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub" / "test.prgm"  # subdir: verifica mkdir
            save_program(p, path)
            self.assertTrue(path.exists())

            p2 = load_program(path)
            self.assertEqual(p2.size, 5)
            for i in range(5):
                self.assertEqual(p2.instruction_at(i).op, p.instruction_at(i).op)
                self.assertEqual(p2.instruction_at(i).arg, p.instruction_at(i).arg)

    def test_from_dict_invalid(self):
        """from_dict lanza ValueError con dict inválido."""
        with self.assertRaises(ValueError):
            Program.from_dict({})  # falta instructions
        with self.assertRaises(ValueError):
            Program.from_dict({"instructions": [{"op": "INVALIDO"}]})
        with self.assertRaises(ValueError):
            Program.from_dict({"instructions": [{"op": "PUSH", "arg": 42}]})

    def _ctx(self, stack=None, dispatch=None, registers=None, flags=None):
        """Helper: construye un VMContext para tests."""
        if dispatch is None:
            dispatch, _ = make_dispatch()
        return VMContext(
            stack=stack or FakeStack(),
            registers=registers or {},
            flags=flags or {},
            alpha_buffer="",
            dispatch=dispatch,
        )
    # --- Fase 16.1b: Op.STO / Op.RCL ------------------------------------

    def test_sto_directo(self):
        """Op.STO '01' escribe stack.X en registers[1]."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.STO, "01"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.registers[1], 5.0)

    def test_rcl_directo(self):
        """Op.RCL '01' pushea registers[1] al stack."""
        p = Program()
        p.append(Instruction(Op.RCL, "01"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={1: 42.0})
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 42.0)

    def test_sto_add(self):
        """Op.STO_ADD '01' suma stack.X a registers[1]."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.STO_ADD, "01"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={1: 10.0})
        res = p.run(ctx)
        self.assertEqual(ctx.registers[1], 15.0)

    def test_sto_div_por_cero(self):
        """Op.STO_DIV '01' con X=0 → nan."""
        import math
        p = Program()
        p.append(Instruction(Op.PUSH, "0"))
        p.append(Instruction(Op.STO_DIV, "01"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={1: 10.0})
        res = p.run(ctx)
        self.assertTrue(math.isnan(ctx.registers[1]))

    # --- Fase 16.2: Op.FLAG ---------------------------------------------

    def test_sf(self):
        """Op.FLAG 'SF:01' activa flag 1."""
        p = Program()
        p.append(Instruction(Op.FLAG, "SF:01"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(flags={1: False})
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertTrue(ctx.flags[1])

    def test_cf(self):
        """Op.FLAG 'CF:01' desactiva flag 1."""
        p = Program()
        p.append(Instruction(Op.FLAG, "CF:01"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(flags={1: True})
        res = p.run(ctx)
        self.assertFalse(ctx.flags[1])

    def test_fs_question(self):
        """Op.FLAG 'FS?:01' salta si flag 1 está limpio."""
        p = Program()
        p.append(Instruction(Op.FLAG, "FS?:01"))   # 0
        p.append(Instruction(Op.PUSH, "7"))         # 1  no se ejecuta
        p.append(Instruction(Op.END))               # 2
        ctx = self._ctx(flags={1: False})
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 0.0)  # PUSH 7 no se ejecutó

##    def test_fc_question(self):
##        """Op.FLAG 'FC?:01' salta si flag 1 está LIMPIO."""
##        p = Program()
##        p.append(Instruction(Op.FLAG, "FC?:01"))
##        p.append(Instruction(Op.PUSH, "7"))
##        p.append(Instruction(Op.END))
##        ctx = self._ctx()
##        ctx.flags[1] = False   # flag LIMPIO → salta
##        res = p.run(ctx)
##        self.assertEqual(ctx.stack.X, 0.0)   # salta, no ejecuta PUSH 7
    def test_fc_question(self):
            """Op.FLAG 'FC?:01' ejecuta siguiente si flag 1 está limpio, salta si está seteado."""
            p = Program()
            p.append(Instruction(Op.FLAG, "FC?:01"))
            p.append(Instruction(Op.PUSH, "7"))
            p.append(Instruction(Op.END))
            ctx = self._ctx(flags={1: False})   # flag LIMPIO → ejecuta PUSH 7
            res = p.run(ctx)
            self.assertEqual(res.status, "completed")
            self.assertEqual(ctx.stack.X, 7.0)

    # --- Fase 16.3: Op.ALPHA / ALPHA_APPEND / CLA / ASTO ----------------

    def test_alpha_reemplaza(self):
        """Op.ALPHA 'A' setea alpha_buffer = 'A' (reemplaza)."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.alpha_buffer, "A")

    def test_alpha_append(self):
        """Op.ALPHA_APPEND 'B' agrega a alpha_buffer."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ALPHA_APPEND, "B"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.alpha_buffer, "AB")

    def test_cla(self):
        """Op.CLA limpia alpha_buffer."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.CLA))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.alpha_buffer, "")


    def test_asto(self):
        """Op.ASTO '10' guarda alpha_buffer en registers[10] y limpia."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "10"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], "A")
        self.assertEqual(ctx.alpha_buffer, "")

    # --- Fase 16.4: Op.UNARY / BINARY -----------------------------------

    def test_unary_sin(self):
        """Op.UNARY 'sin' aplica sin a stack.X."""
        p = Program()
        p.append(Instruction(Op.PUSH, "0"))
        p.append(Instruction(Op.UNARY, "sin"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.unary_dispatch = lambda op, c: c.stack.push(__import__("math").sin(c.stack.X))
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        # sin(0) = 0, pero después de PUSH 0, X=0. UNARY push sin(0)=0.
        self.assertAlmostEqual(ctx.stack.X, 0.0)

    def test_unary_int(self):
        """Op.UNARY 'int' aplica int a stack.X."""
        p = Program()
        p.append(Instruction(Op.PUSH, "3.7"))
        p.append(Instruction(Op.UNARY, "int"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.unary_dispatch = lambda op, c: c.stack.push(float(int(c.stack.X)))
        res = p.run(ctx)
        self.assertAlmostEqual(ctx.stack.X, 3.0)

    def test_binary_pow(self):
        """Op.BINARY 'pow' aplica Y^X."""
        p = Program()
        p.append(Instruction(Op.PUSH, "2"))
        p.append(Instruction(Op.PUSH, "3"))
        p.append(Instruction(Op.BINARY, "pow"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.binary_dispatch = lambda op, c: c.stack.binary_op(lambda y, x: y ** x)
        res = p.run(ctx)
        self.assertAlmostEqual(ctx.stack.X, 8.0)

    def test_binary_mod(self):
        """Op.BINARY 'mod' aplica Y % X."""
        p = Program()
        p.append(Instruction(Op.PUSH, "17"))
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.BINARY, "mod"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.binary_dispatch = lambda op, c: c.stack.binary_op(lambda y, x: y % x)
        res = p.run(ctx)
        self.assertAlmostEqual(ctx.stack.X, 2.0)

    # --- Fase 16.5: ROLL / ISG / DSE ------------------------------------

    def test_roll_rdn(self):
        """Op.ROLL 'RDN' rota la pila hacia abajo."""
        p = Program()
        p.append(Instruction(Op.ROLL, "RDN"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.stack.push(1.0)
        ctx.stack.push(2.0)
        ctx.stack.push(3.0)  # X=3, Y=2, Z=1
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 2.0)  # Y→X
        self.assertEqual(ctx.stack.Y, 1.0)  # Z→Y

    def test_roll_rup(self):
        """Op.ROLL 'RUP' rota la pila hacia arriba."""
        p = Program()
        p.append(Instruction(Op.ROLL, "RUP"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.stack.push(1.0)
        ctx.stack.push(2.0)
        ctx.stack.push(3.0)
        ctx.stack.push(4.0)  # X=4, Y=3, Z=2, T=1
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 1.0)  # T→X

    def test_roll_swap(self):
        """Op.ROLL 'X<>Y' intercambia X e Y."""
        p = Program()
        p.append(Instruction(Op.ROLL, "X<>Y"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.stack.push(1.0)
        ctx.stack.push(2.0)  # X=2, Y=1
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 1.0)
        self.assertEqual(ctx.stack.Y, 2.0)

    

    def test_isg_salta(self):
        """Op.ISG '02' incrementa y salta si nuevo > límite (Skip Greater)."""
        # Formato mmm.xxxpp: 15.01501 → valor=15, límite=15, paso=01
        # 15 + 1 = 16 > 15 → SALTA PUSH 99
        ctx = VMContext(
            stack=Stack(),
            registers={2: 15.01501},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, _ctx: None,
        )
        p = Program()
        p.append(Instruction(Op.ISG, "02"))
        p.append(Instruction(Op.PUSH, "99"))   # saltada
        p.append(Instruction(Op.PUSH, "7"))    # ejecutada
        p.append(Instruction(Op.END))
        r = p.run(ctx)
        self.assertAlmostEqual(ctx.registers[2], 16.01501, places=4)
        self.assertEqual(ctx.stack.X, 7.0)
    
    def test_isg_no_salta(self):
        """Op.ISG '02' NO salta si nuevo <= límite."""
        # 10.01501 → 10 + 1 = 11, 11 <= 15 → NO salta
        ctx = VMContext(
            stack=Stack(),
            registers={2: 10.01501},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, _ctx: None,
        )
        p = Program()
        p.append(Instruction(Op.ISG, "02"))
        p.append(Instruction(Op.PUSH, "99"))   # ejecutada
        p.append(Instruction(Op.END))
        r = p.run(ctx)
        self.assertAlmostEqual(ctx.registers[2], 11.01501, places=4)
        self.assertEqual(ctx.stack.X, 99.0)

    def test_dse(self):
        """Op.DSE '02' decrementa; salta si nuevo < límite (Skip Less)."""
        ctx = make_ctx()
        ctx.registers[2] = 6.01005   # fff=6, ii=01, ccc=005
        prog = make_program(Instruction(Op.DSE, "02"), Instruction(Op.PUSH, "99"))
        prog.step(ctx)
        self.assertAlmostEqual(ctx.registers[2], 5.01005, places=4)

        

    # --- Fase 16.6: Indirectos ------------------------------------------

    def test_rcl_ind(self):
        """Op.RCL_IND '02' lee registers[registers[2]]."""
        p = Program()
        p.append(Instruction(Op.RCL_IND, "02"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={2: 10, 10: 42.0})
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 42.0)

    def test_sto_ind(self):
        """Op.STO_IND '02' escribe stack.X en registers[registers[2]]."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.STO_IND, "02"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={2: 10})
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], 5.0)



    def test_asto_ind(self):
        """Op.ASTO_IND '02' guarda alpha_buffer en registers[registers[2]]."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO_IND, "02"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={2: 10})
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], "A")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_rcl_ind_indirecto_doble(self):
        """Op.RCL_IND '02' con registers[2]=0 → registers[0]."""
        p = Program()
        p.append(Instruction(Op.RCL_IND, "02"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={2: 0, 0: 99.0})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 99.0)

    # --- Fase 16.7: LBL alfabético + ASTO X ----------------------------

    def test_lbl_alfabetico(self):
        """Op.LBL 'HEX' se encuentra con find_label('HEX')."""
        p = Program()
        p.append(Instruction(Op.LBL, "HEX"))
        p.append(Instruction(Op.END))
        self.assertEqual(p.find_label("HEX"), 0)


    def test_asto_x(self):
        """Op.ASTO 'X' guarda alpha_buffer en registers['X']."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "X"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.registers["X"], "A")
        self.assertEqual(ctx.alpha_buffer, "")

    # --- Fase 17.2: registers unificado (float | str) -------------------

    def test_asto_en_registers(self):
        """Op.ASTO '10' guarda alpha_buffer en registers[10]."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "10"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], "A")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_rcl_devuelve_str(self):
        """Op.RCL '10' pushea el string de registers[10]."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "A"})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, "A")

    def test_rcl_ind_devuelve_str(self):
        """Op.RCL_IND '02' pushea registers[registers[02]] (string)."""
        p = Program()
        p.append(Instruction(Op.RCL_IND, "02"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={2: 10, 10: "A"})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, "A")

    def test_asto_x_en_registers(self):
        """Op.ASTO 'X' guarda alpha_buffer en registers['X']."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "X"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.registers["X"], "A")

    def test_mixto_float_str(self):
        """registers con float y str conviven."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.STO, "10"))
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "11"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], 5.0)
        self.assertEqual(ctx.registers[11], "A")

    # --- Fase 17.3: Op.TEST con strings ---------------------------------

    def test_test_xy_con_str(self):
        """X=Y? con dos strings iguales → True (no salta)."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))       # alpha_buffer = "A"
        # push "A" al stack (via RCL de registers)
        p.append(Instruction(Op.PUSH, "0"))        # dummy para tener algo en Y
        p.append(Instruction(Op.STO, "10"))        # registers[10] = 0
        # Ahora RCL_IND para pushear "A" desde registers
        # Pero necesitamos "A" en registers y "A" en stack.Y
        # Simplificamos: usamos RCL de un registro con "A" y otro con "A"
        p = Program()
        p.append(Instruction(Op.RCL, "10"))         # X = registers[10] = "A"
        p.append(Instruction(Op.RCL, "11"))         # X = "A", Y = "A"
        p.append(Instruction(Op.TEST, "X=Y"))       # true
        p.append(Instruction(Op.GTO, "99"))         # se ejecuta
        p.append(Instruction(Op.END))
        p.append(Instruction(Op.LBL, "99"))
        p.append(Instruction(Op.PUSH, "7"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "A", 11: "A"})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 7.0)  # PUSH 7 se ejecutó

    def test_test_xy_str_vs_float(self):
        """X=Y? con string y float → False (salta)."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))         # X = "A"
        p.append(Instruction(Op.PUSH, "5"))         # X = 5.0, Y = "A"
        p.append(Instruction(Op.TEST, "X=Y"))       # false
        p.append(Instruction(Op.GTO, "99"))         # se salta
        p.append(Instruction(Op.PUSH, "7"))         # X = 7.0
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "A"})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 7.0)  # PUSH 7 se ejecutó (GTO 99 saltado)

    def test_test_xley_con_str_falla(self):
        """X<=Y? con strings → error."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))         # X = "A"
        p.append(Instruction(Op.RCL, "11"))         # X = "A", Y = "A"
        p.append(Instruction(Op.TEST, "X<=Y"))      # ValueError
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "A", 11: "A"})
        res = p.run(ctx)
        self.assertEqual(res.status, "error")
        self.assertIn("not supported for strings", res.error)

    # --- Fase 17.4: UNARY/BINARY con strings ----------------------------

    def test_unary_str_numerico(self):
        """Op.UNARY 'int' con stack.X = '5' (str) → 5.0."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))       # X = "5" (str)
        p.append(Instruction(Op.UNARY, "int"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "5"})
        ctx.unary_dispatch = lambda op, c: c.stack.push(float(int(c.stack.X)))
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(ctx.stack.X, 5.0)

    def test_unary_str_no_numerico(self):
        """Op.UNARY 'int' con stack.X = 'A' (str) → error."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))       # X = "A" (str)
        p.append(Instruction(Op.UNARY, "int"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "A"})
        ctx.unary_dispatch = lambda op, c: c.stack.push(float(int(c.stack.X)))
        res = p.run(ctx)
        self.assertEqual(res.status, "error")
        self.assertIn("cannot convert", res.error)

    def test_binary_str_numerico(self):
        """Op.BINARY 'add' con stack.X = '3', stack.Y = '2' → 5.0."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))       # X = "3"
        p.append(Instruction(Op.RCL, "11"))       # X = "2", Y = "3"
        p.append(Instruction(Op.BINARY, "add"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "3", 11: "2"})
        ctx.binary_dispatch = lambda op, c: c.stack.binary_op(lambda y, x: y + x)
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(ctx.stack.X, 5.0)

    # --- Fase 17.5: Op.PUSH con strings --------------------------------

    def test_push_str(self):
        """Op.PUSH 'A' pushea el string 'A' al stack."""
        p = Program()
        p.append(Instruction(Op.PUSH, "A"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, "A")

    def test_push_float_str(self):
        """Op.PUSH '5' pushea 5.0 (float), no el string '5'."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 5.0)
        self.assertNotIsInstance(ctx.stack.X, str)

    # --- Fase 17.6: PROMPT muestra alpha_buffer -------------------------

    def test_prompt_muestra_alpha_buffer(self):
        """Op.PROMPT devuelve el alpha_buffer en message."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "INPUT?"))
        p.append(Instruction(Op.PROMPT))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.step(ctx)  # ALPHA
        res = p.step(ctx)  # PROMPT
        self.assertEqual(res.status, "prompt")
        self.assertEqual(res.message, "INPUT?")

    # --- Fase 18.2: instrucciones del HEX original ---------------------

    def test_view(self):
        """Op.VIEW '10' muestra el registro (no-op en VM, message)."""
        p = Program()
        p.append(Instruction(Op.VIEW, "10"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: 42.0})
        res = p.step(ctx)
        self.assertEqual(res.status, "ok")
        self.assertIn("VIEW 10 = 42.0", res.message)

    def test_rcl_ind_x(self):
        """Op.RCL_IND_X lee registers[registers['X']]."""
        p = Program()
        p.append(Instruction(Op.RCL_IND_X))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={"X": 10, 10: 42.0})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 42.0)

    def test_sto_ind_x(self):
        """Op.STO_IND_X escribe stack.X en registers[registers['X']]."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.STO_IND_X))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={"X": 10})
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], 5.0)

    def test_arcl(self):
        """Op.ARCL '10' agrega str(registers[10]) a alpha_buffer."""
        p = Program()
        p.append(Instruction(Op.ARCL, "10"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: 42.0})
        res = p.run(ctx)
        self.assertEqual(ctx.alpha_buffer, "42.0")

    def test_asto_ind_x(self):
        """Op.ASTO_IND_X guarda alpha_buffer en registers[registers['X']]."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO_IND_X))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={"X": 10})
        res = p.run(ctx)
        self.assertEqual(ctx.registers[10], "A")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_clr(self):
        """Op.CLR limpia Alpha y stack."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.CLR))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.alpha_buffer, "")
        self.assertEqual(ctx.stack.X, 0.0)
        self.assertEqual(ctx.stack.Y, 0.0)

    def test_swap_reg(self):
        """Op.SWAP_REG '10' intercambia X con registers[10]."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.SWAP_REG, "10"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: 42.0})
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 42.0)
        self.assertEqual(ctx.registers[10], 5.0)

    def test_e2(self):
        """Op.E2 pushea 100.0 (10^2)."""
        p = Program()
        p.append(Instruction(Op.E2))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 100.0)

    def test_ashf(self):
        """Op.ASHF es no-op (no crashea)."""
        p = Program()
        p.append(Instruction(Op.ASHF))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")

    def test_eq_salta(self):
        """Op.EQ salta si X != Y (como X=Y? falso)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "2"))
        p.append(Instruction(Op.PUSH, "3"))
        p.append(Instruction(Op.EQ))          # X=3, Y=2 → X != Y → salta
        p.append(Instruction(Op.PUSH, "7"))   # se salta
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 3.0)  # PUSH 7 no se ejecutó

    # --- Fase 19: FS?C / ASTO Y / X#0? ---------------------------------

    def test_fsc_set(self):
        """FS?C 'FS?C:01' con flag 1 set → salta, borra flag."""
        p = Program()
        p.append(Instruction(Op.FLAG, "FS?C:01"))
        p.append(Instruction(Op.PUSH, "7"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.flags[1] = True   # flag SETEADO → salta
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 0.0)   # PUSH 7 NO se ejecutó
        self.assertFalse(ctx.flags.get(1, False))   # flag borrado

    def test_fsc_clear(self):
        """FS?C 'FS?C:01' con flag 1 clear → NO salta, ejecuta siguiente."""
        p = Program()
        p.append(Instruction(Op.FLAG, "FS?C:01"))
        p.append(Instruction(Op.PUSH, "7"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        ctx.flags[1] = False   # flag LIMPIO → NO salta
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 7.0)   # PUSH 7 se ejecutó



    def test_asto_y(self):
        """Op.ASTO 'Y' guarda alpha_buffer en registers['Y']."""
        p = Program()
        p.append(Instruction(Op.ALPHA, "A"))
        p.append(Instruction(Op.ASTO, "Y"))
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.registers["Y"], "A")
        self.assertEqual(ctx.alpha_buffer, "")

    def test_xneq0_true(self):
        """X#0? con X=5 → True (no salta)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "5"))
        p.append(Instruction(Op.TEST, "X!=0"))
        p.append(Instruction(Op.PUSH, "7"))   # se ejecuta
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 7.0)

    def test_xneq0_false(self):
        """X#0? con X=0 → False (salta)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "0"))
        p.append(Instruction(Op.TEST, "X!=0"))
        p.append(Instruction(Op.PUSH, "7"))   # se salta
        p.append(Instruction(Op.END))
        ctx = self._ctx()
        res = p.run(ctx)
        self.assertEqual(ctx.stack.X, 0.0)

    def test_xneq0_con_str(self):
        """X#0? con string → ValueError."""
        p = Program()
        p.append(Instruction(Op.RCL, "10"))   # X = "A"
        p.append(Instruction(Op.TEST, "X!=0"))
        p.append(Instruction(Op.END))
        ctx = self._ctx(registers={10: "A"})
        res = p.run(ctx)
        self.assertEqual(res.status, "error")
        self.assertIn("not supported for strings", res.error)

    

    def test_asto_ind_x_via_parser(self):
        """'ASTO IND X' parsea a Op.ASTO_IND_X (si el parser lo soporta)."""
        from core.hp41_translator import _line_to_instruction
        instr = _line_to_instruction("ASTO IND X")
        # Acepta ambos: Op.ASTO_IND_X (ideal) o Op.ASTO_IND con arg "X" (fallback)
        self.assertIn(instr.op, (Op.ASTO_IND_X, Op.ASTO_IND))

    def test_arcl_ind_x(self):
        """Op.ARCL_IND_X appendea str(registers[stack.X]) a alpha_buffer."""
        ctx = self._ctx(registers={16: "HOLA"})
        ctx.stack.X = 16
        p = Program()
        p.append(Instruction(Op.ARCL_IND_X))
        p.append(Instruction(Op.END))
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.alpha_buffer, "HOLA")

    def test_ashf_shift_left(self):
        """Op.ASHF desplaza alpha_buffer 1 char a la izquierda."""
        ctx = self._ctx()
        ctx.alpha_buffer = "HOLA"
        p = Program()
        p.append(Instruction(Op.ASHF))
        p.append(Instruction(Op.END))
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.alpha_buffer, "OLA")

    def test_lastx_nativo(self):
        """Op.LASTX pushea stack.lastx a stack.X (lift + push, sin tocar lastx)."""
        from core.stack import Stack            # ← import local
        p = Program()
        p.append(Instruction(Op.LASTX))
        p.append(Instruction(Op.END))
        ctx = self._ctx(stack=Stack())          # ← Stack real, no FakeStack
        ctx.stack.lastx = 3.0
        ctx.stack.X = 8.0
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertEqual(ctx.stack.X, 3.0)
        self.assertEqual(ctx.stack.Y, 8.0)
        self.assertEqual(ctx.stack.lastx, 3.0)

    # =========================================================
    # v1.5.0: funciones HP-41C nativas (Alta prioridad)
    # =========================================================

    def test_op_aview(self):
        """Op.AVIEW emite alpha_buffer al display."""
        p = Program()
        p.append(Instruction(Op.AVIEW))
        p.append(Instruction(Op.END))
        captured = []
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer="HELLO",
            dispatch=lambda label, ctx: None,
            on_display=lambda msg: captured.append(msg),
        )
        result = p.run(ctx)
        self.assertEqual(result.status, "completed")
        self.assertEqual(len(captured), 1)
        self.assertIn("HELLO", captured[0])

    def test_op_clrg(self):
        """Op.CLRG limpia todos los registros."""
        p = Program()
        p.append(Instruction(Op.CLRG))
        p.append(Instruction(Op.END))
        ctx = VMContext(
            stack=Stack(),
            registers={1: 5.0, 2: 3.0, "X": 7.0},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertEqual(ctx.registers, {})

    def test_op_clst(self):
        """Op.CLST limpia el stack (X=Y=Z=T=0)."""
        p = Program()
        p.append(Instruction(Op.CLST))
        p.append(Instruction(Op.END))
        stack = Stack()
        stack.push(5.0)
        stack.push(3.0)
        stack.push(7.0)
        stack.push(9.0)
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertEqual((stack.X, stack.Y, stack.Z, stack.T), (0.0, 0.0, 0.0, 0.0))

    def test_op_deg(self):
        """Op.DEG cambia angle_mode a DEG."""
        p = Program()
        p.append(Instruction(Op.DEG))
        p.append(Instruction(Op.END))
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertEqual(ctx.angle_mode, "DEG")

    def test_op_rad(self):
        """Op.RAD cambia angle_mode a RAD."""
        p = Program()
        p.append(Instruction(Op.RAD))
        p.append(Instruction(Op.END))
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertEqual(ctx.angle_mode, "RAD")

    def test_op_grad(self):
        """Op.GRAD cambia angle_mode a GRAD."""
        p = Program()
        p.append(Instruction(Op.GRAD))
        p.append(Instruction(Op.END))
        ctx = VMContext(
            stack=Stack(),
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertEqual(ctx.angle_mode, "GRAD")

    def test_op_p_r(self):
        """Op.P_R: (r=1, θ=0) → (x=0, y=1)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "1"))
        p.append(Instruction(Op.PUSH, "0"))
        p.append(Instruction(Op.P_R))
        p.append(Instruction(Op.END))
        stack = Stack()
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertAlmostEqual(stack.X, 0.0, places=6)
        self.assertAlmostEqual(stack.Y, 1.0, places=6)


    def test_op_r_p(self):
        """Op.R_P: (x=1, y=0) → (r=1, θ=0)."""
        p = Program()
        p.append(Instruction(Op.PUSH, "1"))   # Y=1 (será x)
        p.append(Instruction(Op.PUSH, "0"))   # X=0 (será y)
        p.append(Instruction(Op.R_P))
        p.append(Instruction(Op.END))
        stack = Stack()
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertAlmostEqual(stack.X, 0.0, places=6)      # θ=0
        self.assertAlmostEqual(stack.Y, 1.0, places=6)      # r=1

    def test_op_d_r(self):
        """Op.D_R: 180 grados → π radianes."""
        p = Program()
        p.append(Instruction(Op.PUSH, "180"))
        p.append(Instruction(Op.D_R))
        p.append(Instruction(Op.END))
        stack = Stack()
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertAlmostEqual(stack.X, math.pi, places=6)

    def test_op_percent(self):
        """Op.PERCENT: 200 % 15 = 30."""
        p = Program()
        p.append(Instruction(Op.PUSH, "200"))
        p.append(Instruction(Op.PUSH, "15"))
        p.append(Instruction(Op.PERCENT))
        p.append(Instruction(Op.END))
        stack = Stack()
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertAlmostEqual(stack.X, 30.0)

    def test_op_percent_ch(self):
        """Op.PERCENT_CH: 100 → 120 = 20%."""
        p = Program()
        p.append(Instruction(Op.PUSH, "100"))
        p.append(Instruction(Op.PUSH, "120"))
        p.append(Instruction(Op.PERCENT_CH))
        p.append(Instruction(Op.END))
        stack = Stack()
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertAlmostEqual(stack.X, 20.0)

    def test_op_r_p_angulo_90(self):
        """Op.R_P: (x=0, y=1) → (r=1, θ=π/2) según convención HP-41C."""
        p = Program()
        p.append(Instruction(Op.PUSH, "0"))   # Y=0 (será x)
        p.append(Instruction(Op.PUSH, "1"))   # X=1 (será y)
        p.append(Instruction(Op.R_P))
        p.append(Instruction(Op.END))
        stack = Stack()
        ctx = VMContext(
            stack=stack,
            registers={},
            flags={},
            alpha_buffer="",
            dispatch=lambda label, ctx: None,
        )
        p.run(ctx)
        self.assertAlmostEqual(stack.X, math.pi / 2, places=6)   # θ = π/2
        self.assertAlmostEqual(stack.Y, 1.0, places=6)           # r = 1

    
if __name__ == "__main__":
    unittest.main()
