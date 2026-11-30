# =========================================================
# pyRRPN - Operaciones puras sobre registro ALPHA (sin Qt)
# Archivo: core/alpha_ops.py
# =========================================================

from typing import Any, Tuple

ALPHA_MAX = 24

HP41_XTOA_MAP = {
    0: "",
    1: "\u25b6",
    2: "\u25c0",
    127: "\u25a0",
}


def xtoa_append(
    x_val: Any,
    current_alpha: str,
    max_len: int = ALPHA_MAX,
) -> Tuple[str, bool]:
    """Aplica XTOA sobre `current_alpha`.

    Devuelve `(nuevo_alpha, emit_tone7)`. No modifica la pila.
    """
    if isinstance(x_val, str):
        text = x_val
    else:
        try:
            code = int(x_val)
        except (TypeError, ValueError):
            return current_alpha, False
        if code == 0:
            return current_alpha, True
        if not (1 <= code <= 255):
            return current_alpha, False
        text = HP41_XTOA_MAP.get(code, chr(code))

    if not text:
        return current_alpha, False
    if len(current_alpha) + len(text) <= max_len:
        return current_alpha + text, False

    espacio = max_len - len(current_alpha)
    nuevo = current_alpha + text[:espacio] if espacio > 0 else current_alpha
    return nuevo, True
