"""Solucionadores numericos, polinomiales y simbolicos estilo HP-48GX."""

from __future__ import annotations

import math
from typing import Any

import sympy as sp

from core.hp48_objects import HP48Complex
from core.hp48_symbolic import sym_parse, sym_solve


def _to_complex(v: Any) -> complex:
    if isinstance(v, HP48Complex):
        return complex(v.re, v.im)
    return complex(float(v), 0.0)


def poly_roots(coeffs: list[Any]) -> list[float | HP48Complex]:
    """Calcula las raices de a_n*x^n + ... + a_0 = 0."""
    c = [_to_complex(v) for v in coeffs]
    while len(c) > 1 and abs(c[0]) == 0.0:
        c.pop(0)
    if len(c) <= 1:
        return []
    x = sp.Symbol("_x")
    poly_expr = sum(
        (sp.Float(ci.real) + sp.I * sp.Float(ci.imag)) * (x ** (len(c) - 1 - idx))
        for idx, ci in enumerate(c)
    )
    roots = sp.Poly(poly_expr, x).nroots()
    out: list[float | HP48Complex] = []
    for r in roots:
        cr = complex(r.evalf())
        if abs(cr.imag) < 1e-10:
            out.append(float(cr.real))
        else:
            out.append(HP48Complex(float(cr.real), float(cr.imag)))
    return out


def poly_from_roots(roots: list[Any]) -> list[float | HP48Complex]:
    """Construye coeficientes [1, c_{n-1}, ..., c_0] a partir de raices."""
    coeffs: list[complex] = [1.0 + 0.0j]
    for r in roots:
        cr = _to_complex(r)
        new_c = [0.0 + 0.0j] * (len(coeffs) + 1)
        for i, c in enumerate(coeffs):
            new_c[i] += c
            new_c[i + 1] -= c * cr
        coeffs = new_c
    out: list[float | HP48Complex] = []
    for c in coeffs:
        if abs(c.imag) < 1e-10:
            out.append(float(c.real))
        else:
            out.append(HP48Complex(float(c.real), float(c.imag)))
    return out


def poly_eval(coeffs: list[Any], x_val: Any) -> float | HP48Complex:
    """Evalua un polinomio [a_n, ..., a_0] en x_val usando Horner."""
    if not coeffs:
        return 0.0
    cx = _to_complex(x_val)
    acc = 0.0 + 0.0j
    for c in coeffs:
        acc = acc * cx + _to_complex(c)
    if abs(acc.imag) < 1e-12 and not isinstance(x_val, HP48Complex) and not any(
        isinstance(c, HP48Complex) for c in coeffs
    ):
        return float(acc.real)
    return HP48Complex(float(acc.real), float(acc.imag))


def numeric_root(
    expr_str: str,
    var_name: str,
    guess: float | list[float] | tuple[float, float],
    max_iter: int = 100,
    tol: float = 1e-11,
) -> float:
    """Busca una raiz numerica de expr_str=0 respecto a var_name."""
    raw = expr_str.strip()
    if "=" in raw:
        lhs, rhs = raw.split("=", 1)
        raw = f"({lhs}) - ({rhs})"
    expr = sym_parse(raw)
    sym_v = sp.Symbol(var_name)
    d_expr = sp.diff(expr, sym_v)

    def _f(val: float) -> float:
        res = expr.subs(sym_v, sp.Float(val)).evalf()
        c = complex(res)
        if abs(c.imag) > 1e-8:
            raise ValueError("Valor complejo fuera del dominio real")
        return float(c.real)

    def _df(val: float) -> float:
        res = d_expr.subs(sym_v, sp.Float(val)).evalf()
        c = complex(res)
        return float(c.real)

    if isinstance(guess, (list, tuple)) and len(guess) == 2:
        a, b = float(guess[0]), float(guess[1])
        fa, fb = _f(a), _f(b)
        if abs(fa) <= tol:
            return a
        if abs(fb) <= tol:
            return b
        if fa * fb > 0:
            raise ValueError("El intervalo no cambia de signo")
        for _ in range(max_iter):
            m = 0.5 * (a + b)
            fm = _f(m)
            if abs(fm) <= tol or abs(b - a) <= tol:
                return float(m)
            if fa * fm <= 0:
                b, fb = m, fm
            else:
                a, fa = m, fm
        return float(0.5 * (a + b))

    x0 = float(guess)
    for _ in range(max_iter):
        fx = _f(x0)
        if abs(fx) <= tol:
            return float(x0)
        dfx = _df(x0)
        if abs(dfx) < 1e-14:
            # Paso secante pequeno si derivada es ~0
            h = 1e-6 * max(1.0, abs(x0))
            dfx = (_f(x0 + h) - fx) / h
            if abs(dfx) < 1e-14:
                break
        step = fx / dfx
        x1 = x0 - step
        if abs(x1 - x0) <= tol * max(1.0, abs(x1)):
            return float(x1)
        x0 = x1
    if abs(_f(x0)) <= 1e-6:
        return float(x0)
    raise ValueError("No convergio a una raiz")


def sym_isol(expr_str: str, var_name: str) -> list[str]:
    """Aisla var_name en expr_str devolviendo ecuaciones 'var=...'."""
    sols = sym_solve(expr_str, var_name)
    return [f"{var_name}={s}" for s in sols]


def sym_quad(expr_str: str, var_name: str) -> list[str]:
    """Resuelve una ecuacion cuadratica simbolica respecto a var_name."""
    return sym_solve(expr_str, var_name)
