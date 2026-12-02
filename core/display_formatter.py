# =========================================================
# pyRRPN - Formateador de números estilo HP-41C (sin Qt)
# Archivo: core/display_formatter.py
# =========================================================

import math
from typing import Any

DISPLAY_WIDTH = 12
_RADIX_SWAP = str.maketrans({".": ",", ",": "."})


def format_exp(exp: int) -> str:
    """Exponente HP-41C: 2 dígitos, con '-' si negativo."""
    if exp >= 0:
        return f" {exp:02d}"
    return f"{exp:03d}"


def format_fix_with_exp(x: float, fix_digits: int = 4) -> str:
    """FIX n con exponente: mantisa respeta `fix_digits`."""
    sign = "-" if x < 0 else " "
    av = abs(x)
    exp = int(math.floor(math.log10(av)))
    mant = av / (10 ** exp)
    mant_str = f"{mant:.{fix_digits}f}"
    if mant_str.startswith("10."):
        exp += 1
        mant /= 10
        mant_str = f"{mant:.{fix_digits}f}"
    if exp > 99:
        return f"{sign}9.99999 99"
    if exp < -99:
        return f"{sign}0.0000-99"
    return f"{sign}{mant_str}{format_exp(exp)}"


def format_sci_explicit(x: float, fix_digits: int = 4) -> str:
    """SCI n: n dígitos significativos + exponente."""
    if x == 0:
        return f" 0.{'0' * (fix_digits - 1)} 00"
    sign = "-" if x < 0 else " "
    av = abs(x)
    exp = int(math.floor(math.log10(av)))
    mant = av / (10 ** exp)
    ndec = max(0, fix_digits - 1)
    mant_str = f"{mant:.{ndec}f}"
    if mant_str.startswith("10."):
        exp += 1
        mant /= 10
        mant_str = f"{mant:.{ndec}f}"
    if exp > 99:
        return f"{sign}{'9' * fix_digits} 99"
    if exp < -99:
        return f"{sign}0.{'0' * ndec}-99"
    return f"{sign}{mant_str}{format_exp(exp)}"


def format_eng_explicit(x: float, fix_digits: int = 4) -> str:
    """ENG n: exponente múltiplo de 3, mantisa con n decimales."""
    if x == 0:
        return f" 0.{'0' * fix_digits} 00"
    sign = "-" if x < 0 else " "
    av = abs(x)
    exp = int(math.floor(math.log10(av) / 3) * 3)
    mant = av / (10 ** exp)
    mant_str = f"{mant:.{fix_digits}f}"
    if exp > 99:
        return f"{sign}999999 99"
    if exp < -99:
        return f"{sign}0.{'0' * fix_digits}-99"
    return f"{sign}{mant_str}{format_exp(exp)}"


def apply_radix_mark(text: str, comma_radix: bool = False) -> str:
    """Convierte '.' en ',' en el display cuando Flag 28 está activo."""
    if comma_radix:
        return text.translate(_RADIX_SWAP)
    return text


def format_hp41_number(
    x: Any,
    display_mode: str = "FIX",
    fix_digits: int = 4,
    comma_radix: bool = False,
    digit_grouping: bool = False,
    width: int = DISPLAY_WIDTH,
) -> str:
    """Formatea un número (o string) según el modo de display HP-41C."""
    if isinstance(x, str):
        return x
    try:
        if math.isnan(x):
            return "ERROR"
        if math.isinf(x):
            return "INF"

        if display_mode == "SCI":
            result = format_sci_explicit(x, fix_digits)
        elif display_mode == "ENG":
            result = format_eng_explicit(x, fix_digits)
        elif abs(x) < 1e9 and (x == 0 or abs(x) >= 1e-9):
            sign = "-" if x < 0 else " "
            fmt = f",.{fix_digits}f" if digit_grouping else f".{fix_digits}f"
            result = f"{sign}{abs(x):{fmt}}"
        else:
            result = format_fix_with_exp(x, fix_digits)

        result = apply_radix_mark(result, comma_radix)
        return result[:width]
    except Exception:
        return "ERR"
