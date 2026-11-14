# tests/helpers.py
"""Helpers compartidos para los tests de la VM.

Antes estaban duplicados en test_vm_full.py y test_vm_contract.py.
Centralizados en Fase 22 para evitar divergencia.
"""

from core.program import Program, Instruction, VMContext
from core.stack import Stack


def make_ctx(stack=None, registers=None, flags=None, alpha_buffer="",
             dispatch=None, unary_dispatch=None, binary_dispatch=None):
    """Construye un VMContext con valores por defecto sensatos.

    - stack: Stack() si None
    - registers: {} si None
    - flags: {} si None (dict[int, bool], NO lista)
    - alpha_buffer: "" si None
    - dispatch: lambda no-op si None
    - unary_dispatch/binary_dispatch: None (el test los inyecta si los necesita)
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
    """Construye un Program con `instructions` y lo corre.

    Devuelve (program, ctx, result).
    """
    p = Program()
    for i in instructions:
        p.append(i)
    ctx = ctx or make_ctx()
    result = p.run(ctx, max_steps=max_steps)
    return p, ctx, result


def instr(op, arg=None):
    """Atajo para Instruction(op, arg)."""
    return Instruction(op, arg)
