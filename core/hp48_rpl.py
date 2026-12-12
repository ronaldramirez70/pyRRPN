from __future__ import annotations

import ast
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.hp48_objects import HP48Program, _split_top_level, parse_hp48_object

_CMP_OPS = {"<", "<=", ">", ">=", "==", "!=", "<>"}
_LOGIC_BIN = {"AND", "OR", "XOR"}


def _to_bool(val: Any) -> bool:
    if isinstance(val, (int, float)):
        return val != 0
    if isinstance(val, str):
        return val != "" and val != "0"
    return bool(val)


def _to_float(val: Any) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    return float(str(val))


def _find_matching_end(tokens: List[str], start_idx: int) -> int:
    depth = 0
    i = start_idx
    while i < len(tokens):
        up = tokens[i].upper()
        if up in ("IF", "IFERR", "DO", "WHILE", "FOR", "START"):
            depth += 1
        elif up in ("END", "NEXT", "STEP"):
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise SyntaxError("Bloque RPL sin cierre END/NEXT/STEP")


def _split_if_block(tokens: List[str], idx: int) -> Tuple[List[str], List[str], Optional[List[str]], int]:
    """Retorna (cond, then_body, else_body, next_idx) para IF/IFERR ... THEN ... [ELSE ...] END."""
    depth = 0
    then_idx = -1
    else_idx = -1
    end_idx = -1
    i = idx + 1
    while i < len(tokens):
        up = tokens[i].upper()
        if up in ("IF", "IFERR", "DO", "WHILE", "FOR", "START"):
            depth += 1
        elif up in ("END", "NEXT", "STEP"):
            if depth == 0 and up == "END":
                end_idx = i
                break
            depth -= 1
        elif depth == 0:
            if up == "THEN" and then_idx == -1:
                then_idx = i
            elif up == "ELSE" and then_idx != -1 and else_idx == -1:
                else_idx = i
        i += 1
    if then_idx == -1 or end_idx == -1:
        raise SyntaxError("IF/IFERR requiere THEN y END")
    cond = tokens[idx + 1 : then_idx]
    if else_idx != -1:
        then_body = tokens[then_idx + 1 : else_idx]
        else_body = tokens[else_idx + 1 : end_idx]
    else:
        then_body = tokens[then_idx + 1 : end_idx]
        else_body = None
    return cond, then_body, else_body, end_idx + 1


def _split_two_part(tokens: List[str], idx: int, mid_kw: str, end_kws: Tuple[str, ...]) -> Tuple[List[str], List[str], str, int]:
    depth = 0
    mid_idx = -1
    end_idx = -1
    end_kw = ""
    i = idx + 1
    while i < len(tokens):
        up = tokens[i].upper()
        if up in ("IF", "IFERR", "DO", "WHILE", "FOR", "START"):
            depth += 1
        elif up in ("END", "NEXT", "STEP"):
            if depth == 0 and up in end_kws:
                end_idx = i
                end_kw = up
                break
            depth -= 1
        elif depth == 0 and up == mid_kw and mid_idx == -1:
            mid_idx = i
        i += 1
    if mid_idx == -1 or end_idx == -1:
        raise SyntaxError(f"Se esperaba {mid_kw} y {end_kws}")
    return tokens[idx + 1 : mid_idx], tokens[mid_idx + 1 : end_idx], end_kw, end_idx + 1


def _split_loop_end(tokens: List[str], start_body_idx: int, end_kws: Tuple[str, ...]) -> Tuple[List[str], str, int]:
    depth = 0
    i = start_body_idx
    while i < len(tokens):
        up = tokens[i].upper()
        if up in ("IF", "IFERR", "DO", "WHILE", "FOR", "START"):
            depth += 1
        elif up in ("END", "NEXT", "STEP"):
            if depth == 0 and up in end_kws:
                return tokens[start_body_idx:i], up, i + 1
            depth -= 1
        i += 1
    raise SyntaxError(f"Bucle sin cierre {end_kws}")


def execute_rpl(
    program_body: str,
    stack: List[Any],
    exec_cmd: Callable[[str], None],
    env: Optional[Dict[str, Any]] = None,
    max_steps: int = 10000,
) -> None:
    """Ejecuta un bloque RPL sobre `stack` (stack[0] es el tope X(1))."""
    tokens = _split_top_level(program_body)
    scope: Dict[str, Any] = dict(env or {})
    steps = [0]

    def tick() -> None:
        steps[0] += 1
        if steps[0] > max_steps:
            raise RuntimeError("RPL max steps exceeded")

    def run_tokens(toks: List[str], local_env: Dict[str, Any]) -> None:
        i = 0
        while i < len(toks):
            tick()
            tok = toks[i]
            up = tok.upper()

            # Variables locales: -> a b << ... >>
            if tok in ("\u2192", "->"):
                names: List[str] = []
                j = i + 1
                prog_obj = None
                while j < len(toks):
                    parsed = parse_hp48_object(toks[j])
                    if isinstance(parsed, HP48Program):
                        prog_obj = parsed
                        break
                    names.append(toks[j])
                    j += 1
                if prog_obj is None or not names:
                    raise SyntaxError("Se esperaba lista de variables locales y bloque << ... >>")
                if len(stack) < len(names):
                    raise IndexError("Pila insuficiente para variables locales")
                # En HP-48, el ultimo nombre recibe el tope X(1)
                vals = [stack.pop(0) for _ in range(len(names))]
                vals.reverse()
                child_env = dict(local_env)
                for name, val in zip(names, vals):
                    child_env[name] = val
                run_tokens(_split_top_level(prog_obj.body), child_env)
                i = j + 1
                continue

            if up == "IF":
                cond, then_b, else_b, next_i = _split_if_block(toks, i)
                run_tokens(cond, local_env)
                if not stack:
                    raise IndexError("IF sin valor de condicion en pila")
                flag = _to_bool(stack.pop(0))
                if flag:
                    run_tokens(then_b, local_env)
                elif else_b is not None:
                    run_tokens(else_b, local_env)
                i = next_i
                continue

            if up == "IFERR":
                try_b, catch_b, else_b, next_i = _split_if_block(toks, i)
                failed = False
                try:
                    run_tokens(try_b, local_env)
                except Exception:
                    failed = True
                if failed:
                    run_tokens(catch_b, local_env)
                elif else_b is not None:
                    run_tokens(else_b, local_env)
                i = next_i
                continue

            if up == "FOR":
                if i + 1 >= len(toks):
                    raise SyntaxError("FOR requiere nombre de variable")
                var_name = toks[i + 1]
                body, end_kw, next_i = _split_loop_end(toks, i + 2, ("NEXT", "STEP"))
                if len(stack) < 2:
                    raise IndexError("FOR requiere inicio y fin en pila")
                end_val = _to_float(stack.pop(0))
                cur_val = _to_float(stack.pop(0))
                child_env = dict(local_env)
                while True:
                    tick()
                    if end_kw == "NEXT" and cur_val > end_val:
                        break
                    child_env[var_name] = cur_val
                    run_tokens(body, child_env)
                    if end_kw == "NEXT":
                        cur_val += 1.0
                    else:
                        if not stack:
                            raise IndexError("STEP requiere incremento en pila")
                        step_val = _to_float(stack.pop(0))
                        cur_val += step_val
                        if (step_val >= 0 and cur_val > end_val) or (step_val < 0 and cur_val < end_val):
                            break
                i = next_i
                continue

            if up == "START":
                body, end_kw, next_i = _split_loop_end(toks, i + 1, ("NEXT", "STEP"))
                if len(stack) < 2:
                    raise IndexError("START requiere inicio y fin en pila")
                end_val = _to_float(stack.pop(0))
                cur_val = _to_float(stack.pop(0))
                while True:
                    tick()
                    if end_kw == "NEXT" and cur_val > end_val:
                        break
                    run_tokens(body, local_env)
                    if end_kw == "NEXT":
                        cur_val += 1.0
                    else:
                        if not stack:
                            raise IndexError("STEP requiere incremento en pila")
                        step_val = _to_float(stack.pop(0))
                        cur_val += step_val
                        if (step_val >= 0 and cur_val > end_val) or (step_val < 0 and cur_val < end_val):
                            break
                i = next_i
                continue

            if up == "DO":
                body, cond, _, next_i = _split_two_part(toks, i, "UNTIL", ("END",))
                while True:
                    tick()
                    run_tokens(body, local_env)
                    run_tokens(cond, local_env)
                    if not stack:
                        raise IndexError("UNTIL sin condicion en pila")
                    if _to_bool(stack.pop(0)):
                        break
                i = next_i
                continue

            if up == "WHILE":
                cond, body, _, next_i = _split_two_part(toks, i, "REPEAT", ("END",))
                while True:
                    tick()
                    run_tokens(cond, local_env)
                    if not stack:
                        raise IndexError("WHILE sin condicion en pila")
                    if not _to_bool(stack.pop(0)):
                        break
                    run_tokens(body, local_env)
                i = next_i
                continue

            # Comparaciones y logica
            if tok in _CMP_OPS:
                if len(stack) < 2:
                    raise IndexError(f"Operador {tok} requiere 2 argumentos")
                b = stack.pop(0)
                a = stack.pop(0)
                if tok == "<":
                    res = a < b
                elif tok == "<=":
                    res = a <= b
                elif tok == ">":
                    res = a > b
                elif tok == ">=":
                    res = a >= b
                elif tok == "==":
                    res = a == b
                else:
                    res = a != b
                stack.insert(0, 1.0 if res else 0.0)
                i += 1
                continue

            if up in _LOGIC_BIN:
                if len(stack) < 2:
                    raise IndexError(f"{up} requiere 2 argumentos")
                b = _to_bool(stack.pop(0))
                a = _to_bool(stack.pop(0))
                if up == "AND":
                    res = a and b
                elif up == "OR":
                    res = a or b
                else:
                    res = a != b
                stack.insert(0, 1.0 if res else 0.0)
                i += 1
                continue

            if up == "NOT":
                if not stack:
                    raise IndexError("NOT requiere 1 argumento")
                a = _to_bool(stack.pop(0))
                stack.insert(0, 0.0 if a else 1.0)
                i += 1
                continue

            # Variable local o global por nombre
            if tok in local_env:
                stack.insert(0, local_env[tok])
                i += 1
                continue

            # Literal u objeto HP48
            obj = parse_hp48_object(tok)
            if not isinstance(obj, str):
                stack.insert(0, obj)
                i += 1
                continue

            # Comando de pila / operador / funcion
            exec_cmd(tok)
            i += 1

    run_tokens(tokens, scope)
