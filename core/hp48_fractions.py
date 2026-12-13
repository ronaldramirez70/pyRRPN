"""Fracciones aritmeticas (->Q y ->Qpi) estilo HP-48GX."""

from __future__ import annotations

from fractions import Fraction
import math


def real_to_fraction_str(
    x: float,
    max_denominator: int = 100000,
    tol: float = 1e-10,
) -> str:
    fx = float(x)
    if math.isnan(fx) or math.isinf(fx):
        raise ValueError("No se puede convertir NaN/Inf a fraccion")
    if fx == 0.0:
        return "0"
    # Primero probar representacion decimal corta para evitar ruido de float64
    f_short = Fraction(f"{fx:.12g}").limit_denominator(max_denominator)
    if abs(float(f_short) - fx) <= tol:
        f = f_short
    else:
        f = Fraction(fx).limit_denominator(max_denominator)
    if f.denominator == 1:
        return str(f.numerator)
    return f"{f.numerator}/{f.denominator}"


def real_to_pi_fraction_str(
    x: float,
    max_denominator: int = 10000,
    tol: float = 1e-7,
) -> str:
    fx = float(x)
    if math.isnan(fx) or math.isinf(fx):
        raise ValueError("No se puede convertir NaN/Inf a fraccion")
    if fx == 0.0:
        return "0"
    ratio = fx / math.pi
    f = Fraction(f"{ratio:.12g}").limit_denominator(max_denominator)
    if f.numerator != 0 and abs(float(f) - ratio) <= tol:
        num, den = f.numerator, f.denominator
        if den == 1:
            if num == 1:
                return "pi"
            if num == -1:
                return "-pi"
            return f"{num}*pi"
        if num == 1:
            return f"pi/{den}"
        if num == -1:
            return f"-pi/{den}"
        return f"{num}*pi/{den}"
    return real_to_fraction_str(fx)
