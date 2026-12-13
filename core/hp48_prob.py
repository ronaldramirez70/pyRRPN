"""Funciones puras de probabilidad y distribuciones para HP-48GX."""

from __future__ import annotations

import math
import random


def comb(n: float, r: float) -> float:
    ni, ri = int(round(n)), int(round(r))
    if abs(n - ni) > 1e-12 or abs(r - ri) > 1e-12 or ni < 0 or ri < 0:
        raise ValueError("Argumentos enteros no negativos requeridos")
    return float(math.comb(ni, ri))


def perm(n: float, r: float) -> float:
    ni, ri = int(round(n)), int(round(r))
    if abs(n - ni) > 1e-12 or abs(r - ri) > 1e-12 or ni < 0 or ri < 0:
        raise ValueError("Argumentos enteros no negativos requeridos")
    return float(math.perm(ni, ri))


def _gamma_p_series(a: float, x: float) -> float:
    gln = math.lgamma(a)
    ap = a
    term = 1.0 / a
    total = term
    for _ in range(200):
        ap += 1.0
        term *= x / ap
        total += term
        if abs(term) < abs(total) * 1e-14:
            break
    return total * math.exp(-x + a * math.log(x) - gln)


def _gamma_q_cf(a: float, x: float) -> float:
    gln = math.lgamma(a)
    fpmin = 1e-300
    b = x + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b if abs(b) > fpmin else 1.0 / fpmin
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return math.exp(-x + a * math.log(x) - gln) * h


def _gamma_q(a: float, x: float) -> float:
    if x <= 0.0:
        return 1.0
    if x < a + 1.0:
        return max(0.0, min(1.0, 1.0 - _gamma_p_series(a, x)))
    return max(0.0, min(1.0, _gamma_q_cf(a, x)))


def _betacf(a: float, b: float, x: float) -> float:
    fpmin = 1e-300
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, 200):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-14:
            break
    return h


def _betai(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return max(0.0, min(1.0, bt * _betacf(a, b, x) / a))
    return max(0.0, min(1.0, 1.0 - bt * _betacf(b, a, 1.0 - x) / b))


def utpn(mean: float, variance: float, x: float) -> float:
    """Cola superior Normal: P(N(mean, variance) > x)."""
    if variance <= 0.0:
        raise ValueError("Varianza debe ser > 0")
    z = (x - mean) / math.sqrt(variance)
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def utpc(df: float, x: float) -> float:
    """Cola superior Chi-cuadrado: P(chi2(df) > x)."""
    if df <= 0.0:
        raise ValueError("Grados de libertad deben ser > 0")
    if x <= 0.0:
        return 1.0
    return _gamma_q(df / 2.0, x / 2.0)


def utpt(df: float, x: float) -> float:
    """Cola superior t-Student: P(t(df) > x)."""
    if df <= 0.0:
        raise ValueError("Grados de libertad deben ser > 0")
    if x == 0.0:
        return 0.5
    u = df / (df + x * x)
    p = 0.5 * _betai(df / 2.0, 0.5, u)
    return p if x > 0.0 else 1.0 - p


def utpf(df1: float, df2: float, x: float) -> float:
    """Cola superior F-Snedecor: P(F(df1, df2) > x)."""
    if df1 <= 0.0 or df2 <= 0.0:
        raise ValueError("Grados de libertad deben ser > 0")
    if x <= 0.0:
        return 1.0
    u = df2 / (df2 + df1 * x)
    return _betai(df2 / 2.0, df1 / 2.0, u)


class HP48RNG:
    def __init__(self):
        self._rng = random.Random()

    def rand(self) -> float:
        return self._rng.random()

    def rdz(self, seed: float) -> None:
        if seed == 0.0:
            self._rng = random.Random()
        else:
            self._rng.seed(seed)
