"""Utilidades puras para el editor multilinea HP-48GX (capa core)."""

from typing import Tuple

from core.hp48_objects import parse_hp48_object


def detect_object_kind(text: str) -> str:
    s = text.strip()
    if not s:
        return "Vacio"
    obj = parse_hp48_object(s)
    name = type(obj).__name__
    mapping = {
        "float": "Real",
        "HP48Complex": "Complejo ( , )",
        "HP48String": "Cadena \" \"",
        "HP48Algebraic": "Algebraico ' '",
        "HP48List": "Lista { }",
        "HP48Program": "Programa \u00AB \u00BB",
        "HP48Array": "Matriz [ ]",
    }
    return mapping.get(name, "Texto / Comando")


def check_delimiters_balanced(text: str) -> Tuple[bool, str]:
    pairs = {"(": ")", "[": "]", "{": "}", "\u00AB": "\u00BB"}
    closers = {v: k for k, v in pairs.items()}
    stack = []
    in_dq = False
    in_sq = False
    for ch in text:
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            continue
        if in_dq or in_sq:
            continue
        if ch in pairs:
            stack.append(ch)
        elif ch in closers:
            if not stack or stack[-1] != closers[ch]:
                return False, f"Delimitador desbalanceado: {ch}"
            stack.pop()
    if in_dq:
        return False, "Falta cerrar comillas \""
    if in_sq:
        return False, "Falta cerrar comilla '"
    if stack:
        return False, f"Falta cerrar: {pairs[stack[-1]]}"
    return True, "Delimitadores OK"
