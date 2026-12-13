from __future__ import annotations

import re
from typing import List

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

_TRANSFORMS = standard_transformations + (
    implicit_multiplication_application,
    convert_xor,
)

_FUNC_LOCALS = {
    "SIN": sp.sin,
    "sin": sp.sin,
    "COS": sp.cos,
    "cos": sp.cos,
    "TAN": sp.tan,
    "tan": sp.tan,
    "ASIN": sp.asin,
    "asin": sp.asin,
    "ACOS": sp.acos,
    "acos": sp.acos,
    "ATAN": sp.atan,
    "atan": sp.atan,
    "LN": sp.log,
    "ln": sp.log,
    "LOG": lambda x: sp.log(x, 10),
    "log": lambda x: sp.log(x, 10),
    "EXP": sp.exp,
    "exp": sp.exp,
    "SQRT": sp.sqrt,
    "sqrt": sp.sqrt,
    "ABS": sp.Abs,
    "abs": sp.Abs,
    "SINH": sp.sinh,
    "sinh": sp.sinh,
    "COSH": sp.cosh,
    "cosh": sp.cosh,
    "TANH": sp.tanh,
    "tanh": sp.tanh,
    "ASINH": sp.asinh,
    "asinh": sp.asinh,
    "ACOSH": sp.acosh,
    "acosh": sp.acosh,
    "ATANH": sp.atanh,
    "atanh": sp.atanh,
    "SEC": sp.sec,
    "sec": sp.sec,
    "CSC": sp.csc,
    "csc": sp.csc,
    "COT": sp.cot,
    "cot": sp.cot,
    "PI": sp.pi,
    "pi": sp.pi,
    "E": sp.E,
}


def _clean_expr(expr: str) -> str:
    s = (expr or "").strip()
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        s = s[1:-1].strip()
    s = s.replace("\u03c0", "PI").replace("\u03a0", "PI")
    return s


def sym_parse(expr: str, var: str | None = None) -> sp.Expr:
    s = _clean_expr(expr)
    if not s:
        raise ValueError("Expresion vacia")
    ld = dict(_FUNC_LOCALS)
    if var and var.isidentifier():
        ld[var] = sp.Symbol(var)
    if "=" in s and "==" not in s:
        parts = s.split("=", 1)
        lhs = parse_expr(parts[0], local_dict=ld, transformations=_TRANSFORMS)
        rhs = parse_expr(parts[1], local_dict=ld, transformations=_TRANSFORMS)
        return sp.Eq(lhs, rhs)
    return parse_expr(s, local_dict=ld, transformations=_TRANSFORMS)


def sym_format(sp_obj: sp.Basic) -> str:
    s = str(sp_obj)
    s = s.replace("**", "^")
    s = re.sub(r"\bpi\b", "PI", s)
    s = re.sub(r"\blog\b", "LN", s)
    for low, up in (
        ("asinh", "ASINH"), ("acosh", "ACOSH"), ("atanh", "ATANH"),
        ("sinh", "SINH"), ("cosh", "COSH"), ("tanh", "TANH"),
        ("asin", "ASIN"), ("acos", "ACOS"), ("atan", "ATAN"),
        ("sin", "SIN"), ("cos", "COS"), ("tan", "TAN"),
        ("sqrt", "SQRT"), ("exp", "EXP"), ("Abs", "ABS"),
    ):
        s = re.sub(rf"\b{low}\b", up, s)
    return s


def sym_simplify(expr: str) -> str:
    return sym_format(sp.simplify(sym_parse(expr)))


def sym_expand(expr: str) -> str:
    return sym_format(sp.expand(sym_parse(expr)))


def sym_factor(expr: str) -> str:
    return sym_format(sp.factor(sym_parse(expr)))


def sym_deriv(expr: str, var: str = "X") -> str:
    sym_v = sp.Symbol(_clean_expr(var) or "X")
    parsed = sym_parse(expr)
    return sym_format(sp.diff(parsed, sym_v))


def sym_intg(expr: str, var: str = "X") -> str:
    sym_v = sp.Symbol(_clean_expr(var) or "X")
    parsed = sym_parse(expr)
    return sym_format(sp.integrate(parsed, sym_v))


def sym_solve(expr: str, var: str = "X") -> List[str]:
    sym_v = sp.Symbol(_clean_expr(var) or "X")
    parsed = sym_parse(expr)
    sols = sp.solve(parsed, sym_v)
    return [sym_format(sol) for sol in sols]


def sym_taylor(expr: str, var: str = "X", point: str = "0", order: int = 5) -> str:
    sym_v = sp.Symbol(_clean_expr(var) or "X")
    pt = sym_parse(point)
    parsed = sym_parse(expr)
    ser = sp.series(parsed, sym_v, pt, n=int(order) + 1).removeO()
    return sym_format(ser)


def sym_limit(expr: str, var: str = "X", point: str = "0") -> str:
    sym_v = sp.Symbol(_clean_expr(var) or "X")
    pt = sym_parse(point)
    parsed = sym_parse(expr)
    return sym_format(sp.limit(parsed, sym_v, pt))


def sym_subst(expr: str, var: str, value_expr: str) -> str:
    sym_v = sp.Symbol(_clean_expr(var) or "X")
    parsed = sym_parse(expr)
    val = sym_parse(value_expr)
    return sym_format(sp.simplify(parsed.subs(sym_v, val)))


def sym_laplace(expr: str, var: str = "T", s_var: str = "S") -> str:
    t = sp.Symbol(var)
    s = sp.Symbol(s_var)
    f = sym_parse(expr, var=var)
    res = sp.laplace_transform(f, t, s, noconds=True)
    return sym_format(sp.simplify(res))


def sym_ilaplace(expr: str, s_var: str = "S", var: str = "T") -> str:
    s = sp.Symbol(s_var)
    t = sp.Symbol(var, positive=True)
    ld = dict(_FUNC_LOCALS)
    ld[s_var] = s
    f = parse_expr(_clean_expr(expr), local_dict=ld, transformations=_TRANSFORMS)
    res = sp.inverse_laplace_transform(f, s, t)
    res = res.subs(sp.Heaviside(t), 1)
    return sym_format(sp.simplify(res))


def sym_def_intg(expr: str, var: str, a_expr: str, b_expr: str) -> str:
    f = sym_parse(expr, var=var)
    x = sp.Symbol(var)
    a = sym_parse(a_expr)
    b = sym_parse(b_expr)
    return sym_format(sp.integrate(f, (x, a, b)))


def sym_sum(expr: str, var: str, a_expr: str, b_expr: str) -> str:
    f = sym_parse(expr, var=var)
    k = sp.Symbol(var)
    a = sym_parse(a_expr)
    b = sym_parse(b_expr)
    return sym_format(sp.summation(f, (k, a, b)))


def sym_partfrac(expr: str, var: str = "X") -> str:
    f = sym_parse(expr, var=var)
    x = sp.Symbol(var)
    return sym_format(sp.apart(f, x))


def sym_to_num(expr: str) -> float | complex:
    f = sym_parse(expr)
    val = f.evalf()
    c = complex(val)
    if abs(c.imag) < 1e-12:
        return float(c.real)
    return c
