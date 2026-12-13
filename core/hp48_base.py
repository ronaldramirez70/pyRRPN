"""Operaciones de bases numericas (BIN/OCT/DEC/HEX) y bits estilo HP-48GX."""

from __future__ import annotations

BASE_SUFFIX = {
    "HEX": "h",
    "DEC": "d",
    "OCT": "o",
    "BIN": "b",
}

SUFFIX_BASE = {
    "h": "HEX",
    "H": "HEX",
    "d": "DEC",
    "D": "DEC",
    "o": "OCT",
    "O": "OCT",
    "b": "BIN",
    "B": "BIN",
}

BASE_RADIX = {
    "HEX": 16,
    "DEC": 10,
    "OCT": 8,
    "BIN": 2,
}


def clamp_word_size(word_size: int) -> int:
    return max(1, min(64, int(word_size)))


def mask_value(value: int, word_size: int = 64) -> int:
    ws = clamp_word_size(word_size)
    return int(value) & ((1 << ws) - 1)


def format_binary_int(value: int, base: str = "HEX", word_size: int = 64) -> str:
    b = base.upper()
    if b not in BASE_SUFFIX:
        b = "HEX"
    masked = mask_value(value, word_size)
    if b == "HEX":
        digits = format(masked, "X")
    elif b == "OCT":
        digits = format(masked, "o")
    elif b == "BIN":
        digits = format(masked, "b")
    else:
        digits = str(masked)
    return f"# {digits}{BASE_SUFFIX[b]}"


def parse_binary_literal(
    raw: str,
    default_base: str = "HEX",
    word_size: int = 64,
) -> int | None:
    s = raw.strip()
    if not s.startswith("#"):
        return None
    body = s[1:].strip()
    if not body:
        return None
    if body[-1] in SUFFIX_BASE:
        base = SUFFIX_BASE[body[-1]]
        digits = body[:-1].strip()
    else:
        base = default_base.upper() if default_base.upper() in BASE_RADIX else "HEX"
        digits = body
    if not digits or digits[0] in ("+", "-"):
        return None
    try:
        val = int(digits, BASE_RADIX[base])
    except ValueError:
        return None
    return mask_value(val, word_size)


def real_to_binary(x: float, word_size: int = 64) -> int:
    return mask_value(int(x), word_size)


def binary_to_real(val: int, word_size: int = 64) -> float:
    return float(mask_value(val, word_size))


def base_add(a: int, b: int, word_size: int = 64) -> int:
    return mask_value(int(a) + int(b), word_size)


def base_sub(a: int, b: int, word_size: int = 64) -> int:
    return mask_value(int(a) - int(b), word_size)


def base_mul(a: int, b: int, word_size: int = 64) -> int:
    return mask_value(int(a) * int(b), word_size)


def base_div(a: int, b: int, word_size: int = 64) -> int:
    ma = mask_value(a, word_size)
    mb = mask_value(b, word_size)
    if mb == 0:
        raise ZeroDivisionError("division by zero")
    return mask_value(ma // mb, word_size)


def base_and(a: int, b: int, word_size: int = 64) -> int:
    return mask_value(a, word_size) & mask_value(b, word_size)


def base_or(a: int, b: int, word_size: int = 64) -> int:
    return mask_value(a, word_size) | mask_value(b, word_size)


def base_xor(a: int, b: int, word_size: int = 64) -> int:
    return mask_value(a, word_size) ^ mask_value(b, word_size)


def base_not(a: int, word_size: int = 64) -> int:
    return mask_value(~mask_value(a, word_size), word_size)


def base_sl(a: int, word_size: int = 64) -> int:
    return mask_value(mask_value(a, word_size) << 1, word_size)


def base_sr(a: int, word_size: int = 64) -> int:
    return mask_value(a, word_size) >> 1


def base_slb(a: int, word_size: int = 64) -> int:
    return mask_value(mask_value(a, word_size) << 8, word_size)


def base_srb(a: int, word_size: int = 64) -> int:
    return mask_value(a, word_size) >> 8


def base_rl(a: int, word_size: int = 64) -> int:
    ws = clamp_word_size(word_size)
    ma = mask_value(a, ws)
    msb = (ma >> (ws - 1)) & 1
    return mask_value((ma << 1) | msb, ws)


def base_rr(a: int, word_size: int = 64) -> int:
    ws = clamp_word_size(word_size)
    ma = mask_value(a, ws)
    lsb = ma & 1
    return (ma >> 1) | (lsb << (ws - 1))


def base_asr(a: int, word_size: int = 64) -> int:
    ws = clamp_word_size(word_size)
    ma = mask_value(a, ws)
    msb = (ma >> (ws - 1)) & 1
    return (ma >> 1) | (msb << (ws - 1))
