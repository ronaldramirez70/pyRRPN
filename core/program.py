"""
core/program.py — Máquina virtual de programas HP-41C
=====================================================

Fase 13.1 — VM núcleo (MVP)
Fase 13.2 (parcial) — _apply_rpn delega en Stack.binary_op (D9)

Responsabilidad
---------------
Ejecutar una lista secuencial de `Instruction` sobre un stack inyectado,
con soporte de etiquetas (LBL), saltos (GTO), llamadas (XEQ), retornos
(RTN), fin de programa (END), pausa (STOP) y literales numéricos (PUSH).

Semántica de estados (decisión Fase 13.1)
-----------------------------------------
- END                  → "completed"
- STOP                 → "halted"
- RTN sin call stack   → "halted"
- pc >= size           → "halted"
- error                → "error"

Reglas de oro aplicables
------------------------
- #13: este módulo NO importa gui/ ni PySide6.
- #14: la VM no modifica el stack fuera de PUSH/RPN/XEQ.
- #15: SST/BST se implementan en gui/, no acá.
- #16: xeq_dispatch se inyecta; la VM no conoce xeq_registry.

Autores: pyRRPN
Última revisión: v1.4.2 (ARCL IND X, ASTO Y, ASHF, LASTX nativo)
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Callable, Literal, Optional

import json
import math
from pathlib import Path

# ---------------------------------------------------------------------------
# Funciones de módulos externos (no core HP-41C)
# ---------------------------------------------------------------------------
#
# Política v1.4.3: las funciones de módulos (XROM) NO se implementan en el core.
# Se importan como XEQ para no romper la importación, pero fallan en ejecución
# con un mensaje claro.
#
# Para implementar un módulo:
#   1. Agregar el Op al enum (ej. Op.DSZ).
#   2. Agregar rama en step().
#   3. Cambiar el parser para mapear a ese Op.
#   4. Quitar la entrada de MODULE_FUNCTIONS.

MODULE_FUNCTIONS: dict[str, str] = {
    "7DSZ": "HP 82104A Card Reader (XROM 30)",
    "DSZ":  "HP 82104A Card Reader (XROM 30)",
    # Agregar acá a medida que se encuentren más funciones de módulos.
}


# ---------------------------------------------------------------------------
# Tipos públicos
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Tipos públicos
# ---------------------------------------------------------------------------

@dataclass
class VMContext:
    """Contexto inyectado a la VM para ejecutar instrucciones.

    Contiene todos los recursos externos que la VM necesita:
    - stack: pila (con push, pop, binary_op, X, Y, Z, T)
    - registers: dict de registros (clave: int, valor: float)
    - flags: dict de flags (clave: int, valor: bool)
    - alpha_buffer: string de ALPHA (o None)
    - dispatch: dispatcher XEQ (label -> función)
    - unary_dispatch: dispatcher para UNARY (op -> función) — 16.4
    - binary_dispatch: dispatcher para BINARY (op -> función) — 16.4
    - on_display: callback opcional para que VIEW/ARCL escriban en el display
    """

    stack: object
    registers: dict[int | str, float | str]
    flags: dict[int, bool]
    alpha_buffer: str
    dispatch: "XeqDispatch"
    unary_dispatch: Optional[Callable] = None
    binary_dispatch: Optional[Callable] = None
    on_display: Optional[Callable[[str], None]] = None
    # v1.5.0: estado de la VM (angle_mode, display_mode)
    angle_mode: str = "RAD"   # "DEG" | "RAD" | "GRAD"
    # v1.11.0: indicador de ejecución de programa (para XROM)
    executing: bool = False
    display_mode: str = "FIX"
    fix_digits: int = 4

class Op(Enum):
    """Operaciones que una instrucción puede representar."""
    LBL    = auto()
    GTO    = auto()
    XEQ    = auto()
    RTN    = auto()
    END    = auto()
    PUSH   = auto()
    ENTER  = auto()   # duplica X en Y (stack lift)
    RPN    = auto()
    STOP   = auto()
    PSE    = auto()
    PROMPT = auto()
    TEST   = auto()

    # Registros directos
    STO      = auto()   # arg = "00", "01", ... (registro directo)
    RCL      = auto()
    STO_ADD  = auto()   # arg = "00"
    STO_SUB  = auto()
    STO_MUL  = auto()
    STO_DIV  = auto()

    # Flags
    FLAG     = auto()   # arg = "SF:01", "CF:01", "FS?:01", "FC?:01"

    # ALPHA
    ALPHA        = auto()   # arg = "A" (reemplaza alpha_buffer)
    ALPHA_APPEND = auto()   # arg = "A" (agrega a alpha_buffer, para ^A)
    CLA          = auto()   # sin arg (limpia alpha_buffer)
    ASTO         = auto()   # arg = "10" o "X"/"Y" (guarda alpha_buffer)
    ARCL         = auto()   # arg = "10" (Alpha Recall)

    # Unarias / binarias
    UNARY  = auto()   # arg = "sin", "abs", "int", etc.
    BINARY = auto()   # arg = "pow", "mod", etc.
    ROLL   = auto()   # arg = "RDN", "RUP", "R^", "X<>Y"

    # Control de flujo indirecto
    ISG  = auto()   # arg = "02" (registro)
    DSE  = auto()   # arg = "02" (registro)

    # Registros indirectos
    RCL_IND     = auto()   # arg = "02" (registro indirecto)
    STO_IND     = auto()   # arg = "02"
    ASTO_IND    = auto()   # arg = "02"
    RCL_IND_X   = auto()   # sin arg (usa registers["X"] como índice)
    STO_IND_X   = auto()
    ASTO_IND_X  = auto()
    STO_SUB_IND = auto()   # v1.4.3: ST- IND nn (resta indirecta)
    STO_ADD_IND = auto()
    STO_MUL_IND = auto()
    STO_DIV_IND = auto()
    GTO_IND     = auto()
    XEQ_IND     = auto()
    FLAG_IND    = auto()
    VIEW_IND    = auto()
    ARCL_IND    = auto()
    ISG_IND     = auto()
    DSE_IND     = auto()
    FIX_IND     = auto()
    SCI_IND     = auto()
    ENG_IND     = auto()
    TONE_IND    = auto()
    SREG_IND    = auto()
    X_SWAP_IND  = auto()

    # Registros de pila (ASTO X/Y)
    ASTO_X = auto()   # ASTO a registros["X"]
    ASTO_Y = auto()   # ASTO a registros["Y"]

    # ARCL indirecto por X (v1.4.2)
    ARCL_IND_X = auto()   # sin arg (usa registers[stack.X] como índice)

    # VIEW
    VIEW = auto()   # arg = "10" (registro a mostrar)

    # Misceláneas
    CLR      = auto()   # sin arg (CLA + CLST)
    SWAP_REG = auto()   # arg = "10" (X<> nn)
    E2       = auto()   # sin arg (10^2 = 100)
    ASHF     = auto()   # sin arg (Alpha SHift: desplaza alpha_buffer 1 char a la izquierda)
    EQ       = auto()   # sin arg (comparación, equivalente a X=Y?)

    # v1.4.2: LASTX nativo (pushea stack.lastx a stack.X)
    LASTX    = auto()

    # v1.5.0: funciones HP-41C nativas (Alta prioridad)
    AVIEW        = auto()   # sin arg (muestra alpha_buffer en display)
    CLRG         = auto()   # sin arg (limpia registros)
    CLST         = auto()   # sin arg (limpia stack)
    DEG          = auto()   # sin arg (angle_mode = "DEG")
    RAD          = auto()   # sin arg (angle_mode = "RAD")
    GRAD         = auto()   # sin arg (angle_mode = "GRAD")
    P_R          = auto()   # sin arg (polar → rectangular)
    R_P          = auto()   # sin arg (rectangular → polar)
    D_R          = auto()   # sin arg (grados → radianes)
    PERCENT      = auto()   # sin arg (Y * X / 100)
    PERCENT_CH   = auto()   # sin arg ((X - Y) / Y * 100)

    

@dataclass(frozen=True)
class Instruction:
    """Instrucción inmutable de un programa."""
    op: Op
    arg: Optional[str] = None


@dataclass
class StepResult:
    """Resultado de ejecutar UNA instrucción."""
    status: Literal["ok", "halted", "prompt", "completed", "pse", "error"]
    message: str = ""
    error: Optional[str] = None


@dataclass
class RunResult:
    """Resultado de ejecutar hasta halt, END, error o max_steps."""
    status: Literal["completed", "halted", "prompt", "pse", "error", "max_steps"]
    steps: int
    message: str = ""
    error: Optional[str] = None


XeqDispatch = Callable[[str, object], None]


def step_isg_dse(val: float, is_isg: bool) -> tuple[float, bool]:
    """Aplica un paso ISG/DSE en formato fff.iiicc.

    Devuelve `(nuevo_valor, debe_saltar)`.
    """
    int_part = int(val)
    dec_full = round((abs(val) - abs(int_part)) * 100000)
    step = (dec_full // 1000) or 1
    limit = dec_full % 1000
    new_int = int_part + step if is_isg else int_part - step
    new_val = new_int - dec_full / 100000.0 if new_int < 0 else new_int + dec_full / 100000.0
    should_skip = (new_int > limit) if is_isg else (new_int < limit)
    return new_val, should_skip

def _resolve_ind_index(ctx: VMContext, target: str) -> int:
    t = (target or "0").strip().upper()
    if t in ("X", "Y", "Z", "T"):
        return abs(int(getattr(ctx.stack, t, 0)))
    if t == "L":
        return abs(int(getattr(ctx.stack, "lastx", 0)))
    return abs(int(ctx.registers.get(int(t), 0)))

def _append_vm_alpha(ctx: VMContext, text: str, max_len: int = 24) -> None:
    if not text:
        return
    space = max_len - len(ctx.alpha_buffer)
    if space > 0:
        ctx.alpha_buffer += text[:space]

def _format_vm_arcl(ctx: VMContext, val: object) -> str:
    if isinstance(val, str):
        return val
    from core.display_formatter import format_hp41_number
    return format_hp41_number(
        val,
        display_mode=ctx.display_mode,
        fix_digits=ctx.fix_digits,
        comma_radix=ctx.flags.get(28, False),
        digit_grouping=ctx.flags.get(29, False),
    ).lstrip()




# ---------------------------------------------------------------------------
# Program
# ---------------------------------------------------------------------------

class Program:
    """Contenedor y ejecutor de instrucciones."""

    MAX_STEPS = 10_000

    # FIX 13.2 (D9): tabla de operadores RPN → función (y, x) -> resultado.
    _RPN_OPS = {
        "+": lambda y, x: y + x,
        "-": lambda y, x: y - x,
        "*": lambda y, x: y * x,
        "/": lambda y, x: (y / x) if x != 0 else float("nan"),
    }

    def __init__(self) -> None:
        self._instructions: list[Instruction] = []
        self._pc: int = 0
        self._halted: bool = False
        self._call_stack: list[int] = []

    # --- Construcción (modo PRGM) --------------------------------------
    def append(self, instr: Instruction) -> None:
        self._instructions.append(instr)

    def clear(self) -> None:
        self._instructions.clear()
        self._pc = 0
        self._halted = False
        self._call_stack.clear()

    def insert_after_pc(self, instr: Instruction) -> int:
        """Inserta `instr` después del `pc` actual (semántica HP-41C) y avanza `pc`."""
        if not self._instructions:
            self._instructions.append(instr)
            self._pc = 0
            return 0
        if self._pc >= self.size:
            self._instructions.append(instr)
            self._pc = self.size - 1
            return self._pc
        pos = self._pc + 1
        self._instructions.insert(pos, instr)
        self._pc = pos
        return pos

    def delete_at_pc(self) -> Optional[Instruction]:
        """Elimina la instrucción en `pc` (← en PRGM) y ajusta `pc`."""
        if not self._instructions or self._pc >= self.size:
            return None
        removed = self._instructions.pop(self._pc)
        if not self._instructions:
            self._pc = 0
        elif self._pc > 0:
            self._pc -= 1
        return removed
    
    def _resolve_ind_index(ctx: VMContext, target: str) -> int:
        return _resolve_ind_index(ctx, target)

    # --- Inspección -----------------------------------------------------
    @property
    def pc(self) -> int:
        return self._pc

    @pc.setter
    def pc(self, value: int) -> None:
        self._pc = max(0, min(value, self.size))

    @property
    def size(self) -> int:
        return len(self._instructions)

    def instruction_at(self, idx: int) -> Optional[Instruction]:
        if 0 <= idx < self.size:
            return self._instructions[idx]
        return None

    def find_label(self, label: str) -> Optional[int]:
        for i, instr in enumerate(self._instructions):
            if instr.op is Op.LBL and instr.arg == label:
                return i
        return None

    # --- Ejecución ------------------------------------------------------
    def reset(self) -> None:
        self._pc = 0
        self._halted = False
        self._call_stack.clear()

    def step(self, ctx: VMContext) -> StepResult:
        """Ejecuta UNA instrucción sobre `ctx`."""
        if self._halted:
            return StepResult("halted", message="(halted)")

        if self._pc >= self.size:
            self._halted = True
            return StepResult("halted", message="(end of program)")

        instr = self._instructions[self._pc]
        next_pc = self._pc + 1

        # Extraer recursos del contexto
        stack = ctx.stack
        xeq_dispatch = ctx.dispatch
        registers = ctx.registers
        flags = ctx.flags

        try:
            if instr.op is Op.LBL:
                pass

            elif instr.op is Op.GTO:
                idx = self.find_label(instr.arg or "")
                if idx is None:
                    raise ValueError(f"label not found: {instr.arg}")
                next_pc = idx
            

            elif instr.op is Op.XEQ:
                label = instr.arg or ""
                idx = self.find_label(label)
                if idx is not None:
                    self._call_stack.append(next_pc)
                    next_pc = idx
                else:
                    xeq_dispatch(label, ctx)

            elif instr.op is Op.RTN:
                if self._call_stack:
                    next_pc = self._call_stack.pop()
                else:
                    self._halted = True
                    next_pc = self.size
                    return StepResult("halted", message=self._describe(instr))

            elif instr.op is Op.END:
                self._halted = True
                next_pc = self.size
                return StepResult("completed", message=self._describe(instr))

            elif instr.op is Op.PUSH:
                arg = instr.arg or "0"
                try:
                    stack.push(float(arg))
                except (ValueError, TypeError):
                    # Fase 17.5: si no es numérico, pushear como string
                    stack.push(arg)

            elif instr.op is Op.ENTER:
                ctx.stack.enter()

            elif instr.op is Op.RPN:
                self._apply_rpn(stack, instr.arg or "")

            elif instr.op is Op.STOP:
                self._halted = True
                next_pc = self._pc
                return StepResult("halted", message=self._describe(instr))

            elif instr.op is Op.TEST:
                cond = instr.arg or ""
                if not self._test_condition(stack, cond):
                    next_pc = self._pc + 2

            elif instr.op is Op.PSE:
                next_pc = self._pc + 1
                self._pc = next_pc
                return StepResult("pse", message=self._describe(instr))

            elif instr.op is Op.PROMPT:
                next_pc = self._pc + 1
                self._pc = next_pc
                self._halted = True
                msg = ctx.alpha_buffer if ctx.alpha_buffer else self._describe(instr)
                return StepResult("prompt", message=msg)

            # --- Registros directos ----------------------------------
            elif instr.op is Op.STO:
                arg = (instr.arg or "0").strip().upper()
                if arg in ("X", "Y", "Z", "T"):
                    setattr(ctx.stack, arg, ctx.stack.X)
                elif arg == "L":
                    ctx.stack.lastx = ctx.stack.X
                else:
                    ctx.registers[int(arg)] = ctx.stack.X

            elif instr.op is Op.RCL:
                arg = instr.arg or "0"
                if arg in ("X", "Y", "Z", "T", "L"):
                    ctx.stack.push(ctx.registers.get(arg, 0.0))
                else:
                    n = int(arg)
                    ctx.stack.push(ctx.registers.get(n, 0.0))

            elif instr.op in (Op.STO_ADD, Op.STO_SUB, Op.STO_MUL, Op.STO_DIV):
                arg = (instr.arg or "0").strip().upper()
                if arg in ("X", "Y", "Z", "T"):
                    cur = getattr(ctx.stack, arg, 0.0)
                elif arg == "L":
                    cur = getattr(ctx.stack, "lastx", 0.0)
                else:
                    cur = ctx.registers.get(int(arg), 0.0)
                if instr.op is Op.STO_ADD:
                    res = cur + ctx.stack.X
                elif instr.op is Op.STO_SUB:
                    res = cur - ctx.stack.X
                elif instr.op is Op.STO_MUL:
                    res = cur * ctx.stack.X
                else:
                    res = float("nan") if ctx.stack.X == 0 else cur / ctx.stack.X
                if arg in ("X", "Y", "Z", "T"):
                    setattr(ctx.stack, arg, res)
                elif arg == "L":
                    ctx.stack.lastx = res
                else:
                    ctx.registers[int(arg)] = res

            # v1.4.3: ST- IND nn (resta indirecta)
            elif instr.op is Op.STO_SUB_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                ctx.registers[idx] = ctx.registers.get(idx, 0.0) - ctx.stack.X

            elif instr.op is Op.STO_ADD_IND:
                 idx = _resolve_ind_index(ctx, instr.arg or "0")
                 ctx.registers[idx] = ctx.registers.get(idx, 0.0) + ctx.stack.X

            elif instr.op is Op.STO_MUL_IND:
                 idx = _resolve_ind_index(ctx, instr.arg or "0")
                 ctx.registers[idx] = ctx.registers.get(idx, 0.0) * ctx.stack.X

            elif instr.op is Op.STO_DIV_IND:
                 idx = _resolve_ind_index(ctx, instr.arg or "0")
                 if ctx.stack.X == 0:
                     ctx.registers[idx] = float("nan")
                 else:
                     ctx.registers[idx] = ctx.registers.get(idx, 0.0) / ctx.stack.X

            elif instr.op is Op.GTO_IND:
                 idx = _resolve_ind_index(ctx, instr.arg or "0")
                 pos = self.find_label(f"{idx:02d}")
                 if pos is None:
                     pos = self.find_label(str(idx))
                 if pos is None:
                     raise ValueError(f"label not found: IND -> {idx:02d}")
                 next_pc = pos

            elif instr.op is Op.XEQ_IND:
                 idx = _resolve_ind_index(ctx, instr.arg or "0")
                 lbl = f"{idx:02d}"
                 pos = self.find_label(lbl)
                 if pos is None:
                     lbl = str(idx)
                     pos = self.find_label(lbl)
                 if pos is not None:
                     self._call_stack.append(next_pc)
                     next_pc = pos
                 else:
                     xeq_dispatch(lbl, ctx)

##            elif instr.op is Op.ARCL_IND:
##                 idx = _resolve_ind_index(ctx, instr.arg or "0")
##                 val = ctx.registers.get(idx, 0.0)
##                 _append_vm_alpha(ctx, str(val))
##                     
            # --- Registros directos ----------------------------------
            elif instr.op is Op.FLAG_IND:
                 flag_arg = instr.arg or ""
                 if ":" not in flag_arg:
                     raise ValueError(f"invalid FLAG_IND arg: {flag_arg}")
                 kind, target = flag_arg.split(":", 1)
                 n = _resolve_ind_index(ctx, target)
                 if kind == "SF":
                     ctx.flags[n] = True
                 elif kind == "CF":
                     ctx.flags[n] = False
                 elif kind == "FS?":
                     if not ctx.flags.get(n, False):
                         next_pc = self._pc + 2
                 elif kind == "FS?C":
                     if ctx.flags.get(n, False):
                         next_pc = self._pc + 2
                     ctx.flags[n] = False
                 elif kind == "FC?":
                     if ctx.flags.get(n, False):
                         next_pc = self._pc + 2
                 elif kind == "FC?C":
                     if ctx.flags.get(n, False):
                         next_pc = self._pc + 2
                     ctx.flags[n] = False
                 else:
                     raise ValueError(f"unknown FLAG_IND kind: {kind}")

            elif instr.op is Op.VIEW_IND:
                 idx = _resolve_ind_index(ctx, instr.arg or "0")
                 val = ctx.registers.get(idx, 0.0)
                 msg = f"VIEW {idx:02d} = {val}"
                 if ctx.on_display:
                     ctx.on_display(msg)
                 self._pc = next_pc
                 return StepResult("ok", message=msg)

            # --- Flags ----------------------------------------------

            elif instr.op is Op.FLAG:
                flag_arg = instr.arg or ""
                if ":" not in flag_arg:
                    raise ValueError(f"invalid FLAG arg: {flag_arg}")
                kind, num_str = flag_arg.split(":", 1)
                n = int(num_str)
                if kind == "SF":
                    ctx.flags[n] = True
                elif kind == "CF":
                    ctx.flags[n] = False
                elif kind == "FS?":
                    if not ctx.flags.get(n, False):
                        next_pc = self._pc + 2
                elif kind == "FS?C":
                    if ctx.flags.get(n, False):
                        next_pc = self._pc + 2
                    ctx.flags[n] = False
                elif kind == "FC?":
                    if ctx.flags.get(n, False):
                        next_pc = self._pc + 2
                elif kind == "FC?C":
                    if ctx.flags.get(n, False):
                        next_pc = self._pc + 2
                    ctx.flags[n] = False
                else:
                    raise ValueError(f"unknown FLAG kind: {kind}")

            # --- ALPHA ----------------------------------------------
            
            elif instr.op is Op.ALPHA:
             ctx.alpha_buffer = (instr.arg or "")[:24]

            elif instr.op is Op.ALPHA_APPEND:
                 _append_vm_alpha(ctx, instr.arg or "")

            elif instr.op is Op.CLA:
                ctx.alpha_buffer = ""

            elif instr.op is Op.ASTO:
                arg = instr.arg or ""
                if arg in ("X", "Y"):
                    ctx.registers[arg] = ctx.alpha_buffer
                else:
                    n = int(arg)
                    ctx.registers[n] = ctx.alpha_buffer
                ctx.alpha_buffer = ""

            # v1.4.2: ASTO Y (ASTO X ya lo maneja Op.ASTO con arg "X")
            elif instr.op is Op.ASTO_Y:
                ctx.registers["Y"] = ctx.alpha_buffer
                ctx.alpha_buffer = ""

            # --- UNARY / BINARY -------------------------------------
            elif instr.op is Op.UNARY:
                if ctx.unary_dispatch is None:
                    raise ValueError("unary_dispatch not injected")
                if isinstance(ctx.stack.X, str):
                    try:
                        ctx.stack.X = float(ctx.stack.X)
                    except ValueError:
                        raise ValueError(
                            f"UNARY {instr.arg}: cannot convert '{ctx.stack.X}' to float"
                        )
                ctx.unary_dispatch(instr.arg or "", ctx)

            elif instr.op is Op.BINARY:
                if ctx.binary_dispatch is None:
                    raise ValueError("binary_dispatch not injected")
                for reg in ("X", "Y"):
                    val = getattr(ctx.stack, reg)
                    if isinstance(val, str):
                        try:
                            setattr(ctx.stack, reg, float(val))
                        except ValueError:
                            raise ValueError(
                                f"BINARY {instr.arg}: cannot convert '{val}' to float"
                            )
                ctx.binary_dispatch(instr.arg or "", ctx)

            # --- ROLL / ISG / DSE -----------------------------------
            elif instr.op is Op.ROLL:
                roll_arg = instr.arg or ""
                if roll_arg == "RDN":
                    ctx.stack.roll_down()
                elif roll_arg == "RUP":
                    ctx.stack.roll_up()
                elif roll_arg == "R^":
                    ctx.stack.roll_up()
                elif roll_arg == "X<>Y":
                    ctx.stack.swap()
                else:
                    raise ValueError(f"unknown ROLL arg: {roll_arg}")

            elif instr.op in (Op.ISG_IND, Op.DSE_IND):
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                new_val, skip = step_isg_dse(
                    ctx.registers.get(idx, 0.0),
                    is_isg=(instr.op is Op.ISG_IND),
                )
                ctx.registers[idx] = new_val
                if skip:
                    next_pc += 1

            elif instr.op in (Op.FIX_IND, Op.SCI_IND, Op.ENG_IND):
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                mode = {Op.FIX_IND: "FIX", Op.SCI_IND: "SCI", Op.ENG_IND: "ENG"}[instr.op]
                ctx.display_mode = mode
                ctx.fix_digits = max(0, min(9, idx))

            elif instr.op is Op.TONE_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                if xeq_dispatch is not None:
                    xeq_dispatch(f"TONE {idx:02d}", ctx)

            elif instr.op is Op.SREG_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                if xeq_dispatch is not None:
                    xeq_dispatch(f"SREG {idx:02d}", ctx)

            elif instr.op is Op.X_SWAP_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                old_x = ctx.stack.X
                ctx.stack.X = ctx.registers.get(idx, 0.0)
                ctx.registers[idx] = old_x

            elif instr.op is Op.ISG:
                   n = int(instr.arg or 0)
                   new_val, skip = step_isg_dse(ctx.registers.get(n, 0.0), is_isg=True)
                   ctx.registers[n] = new_val
                   if skip:
                       next_pc = self._pc + 2

            elif instr.op is Op.DSE:
                  n = int(instr.arg or 0)
                  new_val, skip = step_isg_dse(ctx.registers.get(n, 0.0), is_isg=False)
                  ctx.registers[n] = new_val
                  if skip:
                       next_pc = self._pc + 2
               
            elif instr.op is Op.ISG:
                 n = int(instr.arg or 0)
                 val = ctx.registers.get(n, 0.0)
                 int_part = int(val)
                 dec_full = round((abs(val) - abs(int_part)) * 100000)
                 step = (dec_full // 1000) or 1
                 limit = dec_full % 1000
                 new_int = int_part + step
                 new_val = new_int - dec_full / 100000.0 if new_int < 0 else new_int + dec_full / 100000.0
                 ctx.registers[n] = new_val
                 if new_int > limit:
                     next_pc = self._pc + 2

            elif instr.op is Op.DSE:
                 n = int(instr.arg or 0)
                 val = ctx.registers.get(n, 0.0)
                 int_part = int(val)
                 dec_full = round((abs(val) - abs(int_part)) * 100000)
                 step = (dec_full // 1000) or 1
                 limit = dec_full % 1000
                 new_int = int_part - step
                 new_val = new_int - dec_full / 100000.0 if new_int < 0 else new_int + dec_full / 100000.0
                 ctx.registers[n] = new_val
                 if new_int < limit:
                     next_pc = self._pc + 2

            # --- Registros indirectos -------------------------------
            elif instr.op is Op.RCL_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                ctx.stack.push(ctx.registers.get(idx, 0.0))

            elif instr.op is Op.STO_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                ctx.registers[idx] = ctx.stack.X

            elif instr.op is Op.ASTO_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                ctx.registers[idx] = ctx.alpha_buffer
                ctx.alpha_buffer = ""

            elif instr.op is Op.RCL_IND_X:
                idx = int(ctx.registers.get("X", 0))
                ctx.stack.push(ctx.registers.get(idx, 0.0))

            elif instr.op is Op.STO_IND_X:
                idx = int(ctx.registers.get("X", 0))
                ctx.registers[idx] = ctx.stack.X

            elif instr.op is Op.ASTO_IND_X:
                idx = int(ctx.registers.get("X", 0))
                ctx.registers[idx] = ctx.alpha_buffer
                ctx.alpha_buffer = ""


            # v1.4.2: ARCL IND X (usa stack.X como índice)
##            elif instr.op is Op.ARCL_IND_X:
##                 x_val = ctx.stack.X
##                 try:
##                     idx = int(x_val) if not isinstance(x_val, str) else int(x_val)
##                 except (TypeError, ValueError):
##                     idx = 0
##                 value = ctx.registers.get(idx, "")
##                 _append_vm_alpha(ctx, str(value))

            # --- ARCL / VIEW ----------------------------------------
##            elif instr.op is Op.ARCL:
##                 arg = instr.arg or "0"
##                 if arg in ("X", "Y", "Z", "T", "L"):
##                     val = ctx.registers.get(arg, 0.0)
##                 else:
##                     n = int(arg)
##                     val = ctx.registers.get(n, 0.0)
##                 _append_vm_alpha(ctx, str(val))

            elif instr.op is Op.VIEW:
                arg = instr.arg or "0"
                if arg in ("X", "Y", "Z", "T", "L"):
                    val = ctx.registers.get(arg, 0.0)
                else:
                    n = int(arg)
                    val = ctx.registers.get(n, 0.0)
                msg = f"VIEW {arg} = {val}"
                if ctx.on_display:
                    ctx.on_display(msg)          # ← escribe en el display
                self._pc = next_pc
                return StepResult("ok", message=msg)

            elif instr.op is Op.ARCL_IND_X:
                x_val = ctx.stack.X
                try:
                    idx = int(x_val) if not isinstance(x_val, str) else int(x_val)
                except (TypeError, ValueError):
                    idx = 0
                value = ctx.registers.get(idx, "")
                _append_vm_alpha(ctx, _format_vm_arcl(ctx, value))

            elif instr.op is Op.ARCL_IND:
                idx = _resolve_ind_index(ctx, instr.arg or "0")
                val = ctx.registers.get(idx, 0.0)
                _append_vm_alpha(ctx, _format_vm_arcl(ctx, val))

            elif instr.op is Op.ARCL:
                arg = instr.arg or "0"
                if arg in ("X", "Y", "Z", "T", "L"):
                    val = ctx.registers.get(arg, 0.0)
                else:
                    n = int(arg)
                    val = ctx.registers.get(n, 0.0)
                _append_vm_alpha(ctx, _format_vm_arcl(ctx, val))
        

            

            # --- Misceláneas ----------------------------------------
            elif instr.op is Op.CLR:
                ctx.alpha_buffer = ""
                ctx.stack.X = 0.0
                ctx.stack.Y = 0.0
                ctx.stack.Z = 0.0
                ctx.stack.T = 0.0

            elif instr.op is Op.SWAP_REG:
                n = int(instr.arg or 0)
                val = ctx.registers.get(n, 0.0)
                ctx.registers[n] = ctx.stack.X
                ctx.stack.X = val

            elif instr.op is Op.E2:
                ctx.stack.push(100.0)

            # v1.4.2: ASHF desplaza alpha_buffer 1 char a la izquierda
            elif instr.op is Op.ASHF:
                if ctx.alpha_buffer:
                    ctx.alpha_buffer = ctx.alpha_buffer[1:]

            elif instr.op is Op.EQ:
                x = ctx.stack.X
                y = ctx.stack.Y
                if x != y:
                    next_pc = self._pc + 2

            # v1.4.2: LASTX nativo → pushea stack.lastx a stack.X
            elif instr.op is Op.LASTX:
                ctx.stack.last_x()

            # ============================================================
            # v1.5.0: funciones HP-41C nativas (Alta prioridad)
            # ============================================================

            elif instr.op is Op.AVIEW:
                msg = ctx.alpha_buffer or "(alpha)"
                if ctx.on_display:
                    ctx.on_display(f"AVIEW: {msg}")
                self._pc = next_pc
                if ctx.flags.get(21, False):
                    self._halted = True
                    return StepResult("halted", message=msg)
                return StepResult("ok", message=msg)

            elif instr.op is Op.CLRG:
                ctx.registers.clear()

            elif instr.op is Op.CLST:
                ctx.stack.X = 0.0
                ctx.stack.Y = 0.0
                ctx.stack.Z = 0.0
                ctx.stack.T = 0.0

            elif instr.op is Op.DEG:
                ctx.angle_mode = "DEG"

            elif instr.op is Op.RAD:
                ctx.angle_mode = "RAD"

            elif instr.op is Op.GRAD:
                ctx.angle_mode = "GRAD"

            elif instr.op is Op.P_R:
                 from core.math_engine import to_radians
                 r = ctx.stack.Y
                 theta = to_radians(ctx.stack.X, ctx.angle_mode)
                 ctx.stack.Y = r * math.cos(theta)
                 ctx.stack.X = r * math.sin(theta)

            elif instr.op is Op.R_P:
                 x = ctx.stack.Y
                 y = ctx.stack.X
                 ctx.stack.Y = math.sqrt(x * x + y * y)
                 ang = math.atan2(y, x)
                 if ctx.angle_mode == "DEG":
                     ang = math.degrees(ang)
                 elif ctx.angle_mode == "GRAD":
                     ang = ang * 200.0 / math.pi
                 ctx.stack.X = ang

            elif instr.op is Op.D_R:
                ctx.stack.X = ctx.stack.X * math.pi / 180.0

            elif instr.op is Op.PERCENT:
                ctx.stack.X = ctx.stack.Y * ctx.stack.X / 100.0

            elif instr.op is Op.PERCENT_CH:
                if ctx.stack.Y == 0:
                    ctx.stack.X = float("nan")
                else:
                    ctx.stack.X = (ctx.stack.X - ctx.stack.Y) / ctx.stack.Y * 100.0

        except Exception as exc:  # noqa: BLE001
               if ctx.flags.get(25, False):
                   ctx.flags[25] = False
                   self._pc = next_pc
                   return StepResult("ok", message=f"[ERR IGNORED: {exc}]")
               return self._error(str(exc))

        self._pc = next_pc
        return StepResult("ok", message=self._describe(instr))

    def run(self, ctx: VMContext, max_steps: Optional[int] = None) -> RunResult:
        limit = max_steps if max_steps is not None else self.MAX_STEPS
        steps = 0
        last_msg = ""
        display_msg = ""                          # v1.4.2: último mensaje de VIEW
        
        # v1.11.0: marcar ejecución de programa para XROM
        ctx.executing = True
        try:
            while steps < limit:
                res = self.step(ctx)
                steps += 1
                last_msg = res.message
                # v1.4.2: retener el último VIEW para que llegue al display
                if res.message and res.message.startswith("VIEW"):
                    display_msg = res.message
                if res.status == "error":
                    return RunResult("error", steps, last_msg, res.error)
                if res.status in ("halted", "completed", "prompt", "pse"):
                    return RunResult(res.status, steps, display_msg or last_msg)
            return RunResult("max_steps", steps, display_msg or last_msg)
        finally:
            ctx.executing = False

    # --- Internos -------------------------------------------------------
    def _apply_rpn(self, stack, op: str) -> None:
        """Aplica un operador RPN delegando en Stack.binary_op."""
        if op not in self._RPN_OPS:
            raise ValueError(f"unknown RPN op: {op}")
        if not hasattr(stack, "binary_op"):
            raise ValueError("stack has no binary_op(); cannot apply RPN")
        stack.binary_op(self._RPN_OPS[op])

    def _describe(self, instr: Instruction) -> str:
        if instr.arg:
            return f"[{instr.op.name} {instr.arg}]"
        return f"[{instr.op.name}]"

    def _error(self, msg: str) -> StepResult:
        self._halted = True
        return StepResult("error", message=msg, error=msg)

    def _test_condition(self, stack, cond: str) -> bool:
        """Evalúa una condición de test HP-41C sobre X e Y."""
        x = getattr(stack, "X", 0.0)
        y = getattr(stack, "Y", 0.0)
        if cond in ("X=Y", "X!=Y"):
            return x == y if cond == "X=Y" else x != y
        if cond in ("X<=Y", "X<Y", "X>=Y", "X>Y",
            "X=0", "X!=0", "X<0", "X>0", "X<=0", "X>=0"):
            if isinstance(x, str) or isinstance(y, str):
                raise ValueError(f"{cond}? not supported for strings")
            x = float(x)
            y = float(y)
            if cond == "X<=Y":
                return x <= y
            if cond == "X<Y":
                return x < y
            if cond == "X>=Y":
                return x >= y
            if cond == "X>Y":
                return x > y
            if cond == "X=0":
                return x == 0.0
            if cond == "X!=0":
                return x != 0.0
            if cond == "X<0":
                return x < 0.0
            if cond == "X>0":
                return x > 0.0
            if cond == "X<=0":
                return x <= 0.0
            if cond == "X>=0":
                return x >= 0.0
        raise ValueError(f"unknown TEST condition: {cond}")
    
    # --- Serialización (Fase 14) ---------------------------------------
    def to_dict(self) -> dict:
        """Serializa el programa a un dict JSON-compatible."""
        return {
            "version": 1,
            "instructions": [
                {"op": instr.op.name, "arg": instr.arg}
                for instr in self._instructions
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Program":
        """Deserializa un programa desde un dict."""
        if not isinstance(data, dict):
            raise ValueError("program data must be a dict")
        if "instructions" not in data:
            raise ValueError("missing 'instructions' in program data")
        instrs = data["instructions"]
        if not isinstance(instrs, list):
            raise ValueError("'instructions' must be a list")

        p = cls()
        for i, item in enumerate(instrs):
            if not isinstance(item, dict) or "op" not in item:
                raise ValueError(f"missing 'op' in instruction {i}")
            op_name = item["op"]
            if op_name not in Op.__members__:
                raise ValueError(f"unknown op: {op_name}")
            arg = item.get("arg")
            if arg is not None and not isinstance(arg, str):
                raise ValueError(f"arg must be str or None in instruction {i}")
            p.append(Instruction(Op[op_name], arg))
        return p


# ---------------------------------------------------------------------------
# Persistencia (Fase 14)
# ---------------------------------------------------------------------------

def save_program(program: Program, path: "str | Path") -> None:
    """Escribe `program` a `path` en formato JSON."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(program.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def load_program(path: "str | Path") -> Program:
    """Lee un programa desde `path` (JSON)."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    data = json.loads(text)
    return Program.from_dict(data)
