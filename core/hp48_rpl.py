from __future__ import annotations

import ast
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.hp48_eqw import eval_eqw_expr
from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Directory,
    HP48Library,
    HP48List,
    HP48Program,
    HP48String,
    _split_top_level,
    format_hp48_object,
    parse_hp48_object,
)


class RPLKillError(Exception):
    pass


class RPLUserError(Exception):
    def __init__(self, message: str = "User Error", errn: float = 1.0):
        super().__init__(message)
        self.errn = float(errn)


def hp48_object_type(obj: Any) -> float:
    if isinstance(obj, (int, float)):
        return 0.0
    if isinstance(obj, (complex, HP48Complex)):
        return 1.0
    if isinstance(obj, (str, HP48String)):
        return 2.0
    if isinstance(obj, HP48Array):
        has_cmplx = any(
            isinstance(x, (complex, HP48Complex))
            for row in (obj.rows if obj.rows and isinstance(obj.rows[0], list) else [obj.rows])
            for x in row
        )
        return 4.0 if has_cmplx else 3.0
    if isinstance(obj, HP48List):
        return 5.0
    if isinstance(obj, HP48Program):
        return 8.0
    if isinstance(obj, HP48Algebraic):
        return 9.0
    if isinstance(obj, HP48Binary):
        return 10.0
    if isinstance(obj, HP48Directory):
        return 15.0
    if isinstance(obj, HP48Library):
        return 16.0
    if obj.__class__.__name__ == "HP48UnitValue":
        return 13.0
    return 0.0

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
        if up in ("IF", "IFERR", "CASE", "DO", "WHILE", "FOR", "START"):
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
        if up in ("IF", "IFERR", "CASE", "DO", "WHILE", "FOR", "START"):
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
        if up in ("IF", "IFERR", "CASE", "DO", "WHILE", "FOR", "START"):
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
        if up in ("IF", "IFERR", "CASE", "DO", "WHILE", "FOR", "START"):
            depth += 1
        elif up in ("END", "NEXT", "STEP"):
            if depth == 0 and up in end_kws:
                return tokens[start_body_idx:i], up, i + 1
            depth -= 1
        i += 1
    raise SyntaxError(f"Bucle sin cierre {end_kws}")


def _split_case_block(tokens: List[str], idx: int) -> Tuple[List[Tuple[List[str], List[str]]], Optional[List[str]], int]:
    """Retorna ([(cond, body), ...], default_body, next_idx) para CASE ... THEN ... END ... [default] END."""
    branches: List[Tuple[List[str], List[str]]] = []
    default_body: Optional[List[str]] = None
    pos = idx + 1
    while pos < len(tokens):
        if tokens[pos].upper() == "END":
            return branches, default_body, pos + 1
        d = 0
        then_pos = -1
        end_pos = -1
        j = pos
        while j < len(tokens):
            up = tokens[j].upper()
            if up in ("IF", "IFERR", "CASE", "DO", "WHILE", "FOR", "START"):
                d += 1
            elif up in ("END", "NEXT", "STEP"):
                if d == 0 and up == "END":
                    end_pos = j
                    break
                d -= 1
            elif d == 0 and up == "THEN":
                then_pos = j
                break
            j += 1
        if then_pos != -1:
            cond_toks = tokens[pos:then_pos]
            d2 = 0
            branch_end = -1
            k = then_pos + 1
            while k < len(tokens):
                up = tokens[k].upper()
                if up in ("IF", "IFERR", "CASE", "DO", "WHILE", "FOR", "START"):
                    d2 += 1
                elif up in ("END", "NEXT", "STEP"):
                    if d2 == 0 and up == "END":
                        branch_end = k
                        break
                    d2 -= 1
                k += 1
            if branch_end == -1:
                raise SyntaxError("Rama THEN en CASE sin cierre END")
            branches.append((cond_toks, tokens[then_pos + 1 : branch_end]))
            pos = branch_end + 1
        elif end_pos != -1:
            default_body = tokens[pos:end_pos]
            return branches, default_body, end_pos + 1
        else:
            break
    raise SyntaxError("CASE sin cierre END")


def execute_rpl(
    program_body: str,
    stack: List[Any],
    exec_cmd: Callable[[str], None],
    env: Optional[Dict[str, Any]] = None,
    max_steps: int = 10000,
    err_state: Optional[Dict[str, Any]] = None,
) -> None:
    """Ejecuta un bloque RPL sobre `stack` (stack[0] es el tope X(1))."""
    tokens = _split_top_level(program_body)
    scope: Dict[str, Any] = dict(env or {})
    steps = [0]
    if err_state is None:
        err_state = {"errn": 0.0, "errm": ""}
    else:
        err_state.setdefault("errn", 0.0)
        err_state.setdefault("errm", "")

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

            # Variables locales: -> a b << ... >> o -> a b 'expr'
            if tok in ("\u2192", "->"):
                names: List[str] = []
                j = i + 1
                body_obj = None
                while j < len(toks):
                    parsed = parse_hp48_object(toks[j])
                    if isinstance(parsed, (HP48Program, HP48Algebraic)):
                        body_obj = parsed
                        break
                    names.append(toks[j])
                    j += 1
                if body_obj is None or not names:
                    raise SyntaxError("Se esperaba lista de variables locales y bloque << ... >> o 'expr'")
                if len(stack) < len(names):
                    raise IndexError("Pila insuficiente para variables locales")
                # En HP-48, el ultimo nombre recibe el tope X(1)
                vals = [stack.pop(0) for _ in range(len(names))]
                vals.reverse()
                child_env = dict(local_env)
                for name, val in zip(names, vals):
                    child_env[name] = val
                if isinstance(body_obj, HP48Program):
                    run_tokens(_split_top_level(body_obj.body), child_env)
                else:
                    num_vars = {k: float(v) for k, v in child_env.items() if isinstance(v, (int, float))}
                    val_expr = eval_eqw_expr(body_obj.expr, variables=num_vars)
                    stack.insert(0, float(val_expr))
                i = j + 1
                continue

            if up == "CASE":
                branches, default_b, next_i = _split_case_block(toks, i)
                matched = False
                for cond_b, body_b in branches:
                    run_tokens(cond_b, local_env)
                    if not stack:
                        raise IndexError("CASE sin valor de condicion en pila")
                    if _to_bool(stack.pop(0)):
                        run_tokens(body_b, local_env)
                        matched = True
                        break
                if not matched and default_b is not None:
                    run_tokens(default_b, local_env)
                i = next_i
                continue

            if up == "IFT":
                if len(stack) < 2:
                    raise IndexError("IFT requiere condicion y objeto en pila")
                obj_t = stack.pop(0)
                cond_v = stack.pop(0)
                if _to_bool(cond_v):
                    if isinstance(obj_t, HP48Program):
                        run_tokens(_split_top_level(obj_t.body), local_env)
                    else:
                        stack.insert(0, obj_t)
                i += 1
                continue

            if up == "IFTE":
                if len(stack) < 3:
                    raise IndexError("IFTE requiere condicion y dos objetos en pila")
                obj_f = stack.pop(0)
                obj_t = stack.pop(0)
                cond_v = stack.pop(0)
                chosen = obj_t if _to_bool(cond_v) else obj_f
                if isinstance(chosen, HP48Program):
                    run_tokens(_split_top_level(chosen.body), local_env)
                else:
                    stack.insert(0, chosen)
                i += 1
                continue

            if up == "EVAL" and stack and isinstance(stack[0], HP48Program):
                sub = stack.pop(0)
                run_tokens(_split_top_level(sub.body), local_env)
                i += 1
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
                except RPLKillError:
                    raise
                except Exception as exc:
                    failed = True
                    err_state["errn"] = float(getattr(exc, "errn", 1.0))
                    err_state["errm"] = str(exc) or "Error"
                if failed:
                    run_tokens(catch_b, local_env)
                elif else_b is not None:
                    run_tokens(else_b, local_env)
                i = next_i
                continue

            if up == "KILL":
                raise RPLKillError("KILL")

            if up == "DOERR":
                if not stack:
                    raise IndexError("DOERR requiere mensaje o codigo en pila")
                arg = stack.pop(0)
                if isinstance(arg, HP48String):
                    raise RPLUserError(arg.text, errn=1.0)
                if isinstance(arg, (int, float)):
                    raise RPLUserError(f"User Error #{int(arg)}", errn=float(arg))
                raise RPLUserError(str(arg), errn=1.0)

            if up == "ERRN":
                stack.insert(0, float(err_state["errn"]))
                i += 1
                continue

            if up == "ERRM":
                stack.insert(0, HP48String(err_state["errm"]))
                i += 1
                continue

            if up == "ERR0":
                err_state["errn"] = 0.0
                err_state["errm"] = ""
                i += 1
                continue

            if up == "SAME":
                if len(stack) < 2:
                    raise IndexError("SAME requiere 2 argumentos")
                b = stack.pop(0)
                a = stack.pop(0)
                stack.insert(0, 1.0 if (type(a) is type(b) and a == b) else 0.0)
                i += 1
                continue

            if up == "TYPE":
                if not stack:
                    raise IndexError("TYPE requiere 1 argumento")
                a = stack.pop(0)
                stack.insert(0, hp48_object_type(a))
                i += 1
                continue

            if tok in ("\u2192STR", "->STR"):
                if not stack:
                    raise IndexError("->STR requiere 1 argumento")
                a = stack.pop(0)
                stack.insert(0, HP48String(format_hp48_object(a, lambda v: f"{v:g}")))
                i += 1
                continue

            if tok in ("STR\u2192", "STR->"):
                if not stack:
                    raise IndexError("STR-> requiere 1 argumento")
                a = stack.pop(0)
                raw = a.text if isinstance(a, HP48String) else str(a)
                stack.insert(0, parse_hp48_object(raw))
                i += 1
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
                val = local_env[tok]
                if isinstance(val, HP48Program):
                    run_tokens(_split_top_level(val.body), local_env)
                else:
                    stack.insert(0, val)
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
