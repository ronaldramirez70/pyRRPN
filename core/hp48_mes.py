"""Multiple Equation Solver (MES / EQ LIB) para HP-48GX (capa core)."""

from __future__ import annotations

import ast
import math
from typing import Any, Dict, List, Optional, Tuple

import sympy as sp

from sympy.parsing.sympy_parser import parse_expr

_MES_FUNCS: Dict[str, Any] = {
    "sin": sp.sin, "SIN": sp.sin,
    "cos": sp.cos, "COS": sp.cos,
    "tan": sp.tan, "TAN": sp.tan,
    "asin": sp.asin, "ASIN": sp.asin,
    "acos": sp.acos, "ACOS": sp.acos,
    "atan": sp.atan, "ATAN": sp.atan,
    "sinh": sp.sinh, "SINH": sp.sinh,
    "cosh": sp.cosh, "COSH": sp.cosh,
    "tanh": sp.tanh, "TANH": sp.tanh,
    "sqrt": sp.sqrt, "SQRT": sp.sqrt,
    "exp": sp.exp, "EXP": sp.exp,
    "ln": sp.log, "LN": sp.log,
    "log": lambda x: sp.log(x, 10), "LOG": lambda x: sp.log(x, 10),
    "abs": sp.Abs, "ABS": sp.Abs,
    "pi": sp.pi, "PI": sp.pi,
}


def _parse_mes_side(side: str) -> sp.Expr:
    py_s = side.strip().replace("^", "**")
    tree = ast.parse(py_s, mode="eval")
    local_dict: Dict[str, Any] = dict(_MES_FUNCS)
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in local_dict:
            local_dict[node.id] = sp.Symbol(node.id)
    return parse_expr(py_s, local_dict=local_dict, evaluate=True)


EQLIB_CATEGORIES: Dict[str, List[str]] = {
    "Cinematica (Movimiento)": [
        "v = v0 + a * t",
        "x = x0 + v0 * t + 0.5 * a * t^2",
        "v^2 = v0^2 + 2 * a * (x - x0)",
    ],
    "Dinamica y Energia": [
        "F = m * a",
        "K = 0.5 * m * v^2",
        "U = m * g * h",
        "W = F * d",
    ],
    "Electricidad y Circuitos": [
        "V = I * R",
        "P = V * I",
        "Q = C * V",
    ],
    "Gases Ideales y Termo": [
        "P * V = n * R * T",
        "Q = m * c * dT",
    ],
    "Optica y Ondas": [
        "c = lam * f",
        "1 / f = 1 / do + 1 / di",
    ],
    "Finanzas (Interes)": [
        "FV = PV * (1 + i)^n",
        "INT = P * r * t",
    ],
}

_RESERVED_SYMS = {"pi", "PI", "e", "E", "I", "i", "sin", "cos", "tan", "sqrt", "exp", "ln", "log", "abs"}


def list_eqlib_categories() -> List[str]:
    return list(EQLIB_CATEGORIES.keys())


def get_eqlib_system(category: str) -> List[str]:
    return list(EQLIB_CATEGORIES.get(category, []))


def _eq_to_expr(eq: str) -> sp.Expr:
    s = eq.strip()
    if not s:
        raise ValueError("Ecuacion vacia")
    if "=" in s:
        lhs_s, rhs_s = s.split("=", 1)
        return _parse_mes_side(lhs_s) - _parse_mes_side(rhs_s)
    return _parse_mes_side(s)


def mes_extract_vars(equations: List[str]) -> List[str]:
    ordered: List[str] = []
    seen = set()
    for eq in equations:
        s = eq.strip()
        if not s:
            continue
        expr = _eq_to_expr(s)
        names = sorted(str(sym) for sym in expr.free_symbols)
        for name in names:
            if name not in seen:
                seen.add(name)
                ordered.append(name)
    return ordered


def _pick_real_solution(sols: List[Any]) -> Optional[float]:
    reals: List[float] = []
    for sol in sols:
        try:
            c = complex(sp.N(sol))
            if abs(c.imag) < 1e-9 and math.isfinite(c.real):
                reals.append(float(c.real))
        except Exception:
            continue
    if not reals:
        return None
    for r in reals:
        if r >= 0:
            return r
    return reals[0]


def mes_solve_system(
    equations: List[str],
    known: Dict[str, float],
    target: Optional[str] = None,
) -> Dict[str, Any]:
    clean_eqs = [e.strip() for e in equations if e and e.strip()]
    if not clean_eqs:
        raise ValueError("Debe ingresar al menos una ecuacion")

    parsed_eqs: List[Tuple[str, sp.Expr, List[str]]] = []
    for eq in clean_eqs:
        expr = _eq_to_expr(eq)
        vnames = sorted(str(sym) for sym in expr.free_symbols)
        parsed_eqs.append((eq, expr, vnames))

    values: Dict[str, float] = {k: float(v) for k, v in known.items()}
    solved: Dict[str, float] = {}
    steps: List[Tuple[str, str, float]] = []

    progressed = True
    while progressed:
        progressed = False
        if target and target in values:
            break
        for eq_str, expr, vnames in parsed_eqs:
            unknowns = [v for v in vnames if v not in values]
            if len(unknowns) != 1:
                continue
            unk = unknowns[0]
            subs_map = {sp.Symbol(k): sp.Float(val) for k, val in values.items() if k in vnames}
            reduced = expr.subs(subs_map)
            unk_sym = sp.Symbol(unk)
            val_out: Optional[float] = None
            try:
                sols = sp.solve(reduced, unk_sym)
                val_out = _pick_real_solution(sols)
            except Exception:
                val_out = None
            if val_out is None:
                for guess in (1.0, 0.0, -1.0, 10.0):
                    try:
                        ns = complex(sp.nsolve(reduced, unk_sym, guess))
                        if abs(ns.imag) < 1e-7 and math.isfinite(ns.real):
                            val_out = float(ns.real)
                            break
                    except Exception:
                        continue
            if val_out is not None:
                values[unk] = val_out
                solved[unk] = val_out
                steps.append((unk, eq_str, val_out))
                progressed = True

    all_vars = mes_extract_vars(clean_eqs)
    remaining = [v for v in all_vars if v not in values]
    return {
        "known": values,
        "solved": solved,
        "steps": steps,
        "remaining": remaining,
    }
