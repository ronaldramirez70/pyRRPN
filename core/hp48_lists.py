"""Operaciones sobre listas y secuencias estilo HP-48GX."""

from __future__ import annotations

from typing import Any, Callable

from core.hp48_objects import HP48Algebraic, HP48Complex, HP48List, HP48String


def _add_vals(a: Any, b: Any) -> Any:
    if isinstance(a, HP48Complex) or isinstance(b, HP48Complex):
        ca = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
        cb = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
        r = ca + cb
        return HP48Complex(r.real, r.imag)
    if isinstance(a, HP48String) and isinstance(b, HP48String):
        return HP48String(a.text + b.text)
    if isinstance(a, HP48List) and isinstance(b, HP48List):
        return HP48List(a.items + b.items)
    return float(a) + float(b)


def _sub_vals(a: Any, b: Any) -> Any:
    if isinstance(a, HP48Complex) or isinstance(b, HP48Complex):
        ca = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
        cb = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
        r = ca - cb
        return HP48Complex(r.real, r.imag)
    return float(a) - float(b)


def _mul_vals(a: Any, b: Any) -> Any:
    if isinstance(a, HP48Complex) or isinstance(b, HP48Complex):
        ca = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
        cb = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
        r = ca * cb
        return HP48Complex(r.real, r.imag)
    return float(a) * float(b)


def _div_vals(a: Any, b: Any) -> Any:
    if isinstance(a, HP48Complex) or isinstance(b, HP48Complex):
        ca = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
        cb = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
        r = ca / cb
        return HP48Complex(r.real, r.imag)
    return float(a) / float(b)


def list_sort(items: list[Any]) -> list[Any]:
    def _key(v: Any):
        if isinstance(v, (int, float)):
            return (0, float(v), "")
        if isinstance(v, HP48String):
            return (1, 0.0, v.text)
        return (2, 0.0, str(v))

    return sorted(items, key=_key)


def list_rev(items: list[Any]) -> list[Any]:
    return list(reversed(items))


def list_sum(items: list[Any]) -> Any:
    if not items:
        return 0.0
    acc = items[0]
    for item in items[1:]:
        acc = _add_vals(acc, item)
    if isinstance(acc, (int, float)):
        return float(acc)
    return acc


def list_prod(items: list[Any]) -> Any:
    if not items:
        return 1.0
    acc = items[0]
    for item in items[1:]:
        acc = _mul_vals(acc, item)
    if isinstance(acc, (int, float)):
        return float(acc)
    return acc


def list_delta(items: list[Any]) -> list[Any]:
    if len(items) < 2:
        return []
    return [_sub_vals(b, a) for a, b in zip(items, items[1:])]


def list_add(left: Any, right: Any) -> list[Any]:
    if isinstance(left, HP48List) and isinstance(right, HP48List):
        if len(left.items) != len(right.items):
            raise ValueError("Dimensiones incompatibles")
        return [_add_vals(a, b) for a, b in zip(left.items, right.items)]
    if isinstance(left, HP48List):
        return [_add_vals(a, right) for a in left.items]
    if isinstance(right, HP48List):
        return [_add_vals(left, b) for b in right.items]
    raise ValueError("Se requiere una lista")


def list_scale_op(left: Any, right: Any, op: str) -> list[Any]:
    fn = {"-": _sub_vals, "*": _mul_vals, "/": _div_vals}[op]
    if isinstance(left, HP48List) and isinstance(right, HP48List):
        if len(left.items) != len(right.items):
            raise ValueError("Dimensiones incompatibles")
        return [fn(a, b) for a, b in zip(left.items, right.items)]
    if isinstance(left, HP48List):
        return [fn(a, right) for a in left.items]
    if isinstance(right, HP48List):
        return [fn(left, b) for b in right.items]
    raise ValueError("Se requiere una lista")


def list_pos(items: list[Any], target: Any) -> float:
    for i, item in enumerate(items):
        if isinstance(item, (int, float)) and isinstance(target, (int, float)):
            if float(item) == float(target):
                return float(i + 1)
        elif item == target:
            return float(i + 1)
    return 0.0


def list_sub(seq: list[Any] | str, start: int, end: int) -> list[Any] | str:
    s_idx = max(1, int(start)) - 1
    e_idx = max(0, int(end))
    if e_idx <= s_idx:
        return [] if isinstance(seq, list) else ""
    return seq[s_idx:e_idx]


def list_geti(items: list[Any], idx: int) -> tuple[Any, float]:
    n = len(items)
    if n == 0:
        raise ValueError("Lista vacia")
    i = int(idx)
    if i < 1 or i > n:
        raise IndexError("Indice fuera de rango")
    val = items[i - 1]
    next_i = 1 if i >= n else i + 1
    return val, float(next_i)


def list_puti(items: list[Any], idx: int, val: Any) -> tuple[list[Any], float]:
    n = len(items)
    if n == 0:
        raise ValueError("Lista vacia")
    i = int(idx)
    if i < 1 or i > n:
        raise IndexError("Indice fuera de rango")
    new_items = list(items)
    new_items[i - 1] = val
    next_i = 1 if i >= n else i + 1
    return new_items, float(next_i)


def default_seq_eval(expr_obj: Any, var_name: str, val: float) -> Any:
    if isinstance(expr_obj, HP48Algebraic):
        import sympy as sp
        from core.hp48_symbolic import sym_parse

        expr = sym_parse(expr_obj.expr)
        sym_v = sp.Symbol(var_name)
        res = expr.subs(sym_v, sp.Float(val) if not float(val).is_integer() else sp.Integer(int(val)))
        ev = res.evalf()
        if ev.is_real is True:
            return float(ev)
        c = complex(ev)
        if abs(c.imag) < 1e-12:
            return float(c.real)
        return HP48Complex(c.real, c.imag)
    if isinstance(expr_obj, (int, float)):
        return float(expr_obj)
    raise ValueError("Expresion no soportada en SEQ")


def list_seq(
    expr_obj: Any,
    var_name: str,
    start: float,
    end: float,
    step: float,
    eval_fn: Callable[[Any, str, float], Any] | None = None,
    max_items: int = 10000,
) -> list[Any]:
    st = float(step)
    if st == 0.0:
        raise ValueError("Paso cero en SEQ")
    fn = eval_fn or default_seq_eval
    cur = float(start)
    stop = float(end)
    out: list[Any] = []
    k = 0
    while k < max_items:
        cur = float(start) + k * st
        if st > 0 and cur > stop + 1e-12:
            break
        if st < 0 and cur < stop - 1e-12:
            break
        out.append(fn(expr_obj, var_name, cur))
        k += 1
    return out
