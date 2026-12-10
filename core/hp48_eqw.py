"""Motor puro de vista 2D, validacion y evaluacion para EquationWriter HP-48GX (capa core)."""

import ast
import math
from typing import Dict, Optional, Tuple

from core.hp48_objects import HP48Algebraic


def _prepare_ast_expr(expr: str) -> str:
    s = expr.strip()
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        s = s[1:-1].strip()
    s = s.replace("^", "**")
    if "=" in s and "==" not in s and "!=" not in s and "<=" not in s and ">=" not in s:
        s = s.replace("=", "==", 1)
    return s


def validate_eqw_expr(expr: str) -> Tuple[bool, str]:
    s = expr.strip()
    if not s:
        return False, "Expresion vacia"
    try:
        ast.parse(_prepare_ast_expr(s), mode="eval")
        return True, "OK"
    except SyntaxError as exc:
        return False, f"Sintaxis: {exc.msg}"


def normalize_eqw_expr(expr: str) -> HP48Algebraic:
    s = expr.strip()
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        s = s[1:-1].strip()
    return HP48Algebraic(s)


def _node_to_2d(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Expression):
        return _node_to_2d(node.body)
    if isinstance(node, ast.Constant):
        return [repr(node.value)]
    if isinstance(node, ast.Name):
        up = node.id.upper()
        if up == "PI":
            return ["\u03C0"]
        return [node.id]
    if isinstance(node, ast.UnaryOp):
        inner = _node_to_2d(node.operand)
        op = "-" if isinstance(node.op, ast.USub) else "+"
        if len(inner) == 1:
            return [f"{op}{inner[0]}"]
        mid = len(inner) // 2
        return [f"{op} " + l if i == mid else "  " + l for i, l in enumerate(inner)]
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
        left = _node_to_2d(node.left)
        right = _node_to_2d(node.comparators[0])
        return _join_horiz(left, " = ", right)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id.upper()
        args_lines = [_node_to_2d(a) for a in node.args]
        if fn == "SQRT" and len(args_lines) == 1 and len(args_lines[0]) == 1:
            return [f"\u221A({args_lines[0][0]})"]
        if fn == "ABS" and len(args_lines) == 1 and len(args_lines[0]) == 1:
            return [f"|{args_lines[0][0]}|"]
        if fn == "INTG" and len(args_lines) >= 4:
            expr_l, var_l, a_l, b_l = args_lines[0], args_lines[1], args_lines[2], args_lines[3]
            var_s = var_l[0] if len(var_l) == 1 else "x"
            b_s = b_l[0] if len(b_l) == 1 else "b"
            a_s = a_l[0] if len(a_l) == 1 else "a"
            body = _join_horiz(expr_l, " ", [f"d{var_s}"])
            return [f"  {b_s}", "\u2320 " + body[0]] + ["  " + l for l in body[1:]] + ["\u2321", f"  {a_s}"]
        if fn == "DERIV" and len(args_lines) >= 2:
            expr_l, var_l = args_lines[0], args_lines[1]
            var_s = var_l[0] if len(var_l) == 1 else "x"
            den = f"\u2202{var_s}"
            w = max(len(den), 1)
            frac = ["\u2202".center(w), "\u2500" * w, den.center(w)]
            if len(expr_l) == 1:
                paren = [f"({expr_l[0]})"]
            else:
                paren = expr_l
            out = _join_horiz(frac, " ", paren)
            if len(args_lines) >= 3 and len(args_lines[2]) == 1:
                out = _join_horiz(out, " | ", [f"{var_s}={args_lines[2][0]}"])
            return out
        if fn in ("SUM", "PROD") and len(args_lines) >= 4:
            sym = "\u03A3" if fn == "SUM" else "\u03A0"
            expr_l, var_l, a_l, b_l = args_lines[0], args_lines[1], args_lines[2], args_lines[3]
            var_s = var_l[0] if len(var_l) == 1 else "k"
            a_s = a_l[0] if len(a_l) == 1 else "1"
            b_s = b_l[0] if len(b_l) == 1 else "n"
            expr_s = expr_l[0] if len(expr_l) == 1 else "..."
            return [f"  {b_s}", f"  {sym} ({expr_s})", f"{var_s}={a_s}"]
        if all(len(a) == 1 for a in args_lines):
            joined = ", ".join(a[0] for a in args_lines)
            return [f"{fn}({joined})"]
        inner = args_lines[0] if args_lines else [""]
        return [f"{fn}("] + ["  " + l for l in inner] + [")"]
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.Div):
            num = _node_to_2d(node.left)
            den = _node_to_2d(node.right)
            w = max(max(len(l) for l in num), max(len(l) for l in den), 1)
            num_c = [l.center(w) for l in num]
            den_c = [l.center(w) for l in den]
            bar = "\u2500" * w
            return num_c + [bar] + den_c
        left = _node_to_2d(node.left)
        right = _node_to_2d(node.right)
        if isinstance(node.op, ast.Pow) and len(left) == 1 and len(right) == 1:
            if right[0] == "2":
                return [f"{left[0]}\u00B2"]
            if right[0] == "3":
                return [f"{left[0]}\u00B3"]
            return [f"{left[0]}^{right[0]}"]
        op_map = {
            ast.Add: " + ",
            ast.Sub: " - ",
            ast.Mult: " \u00B7 ",
            ast.Pow: " ^ ",
        }
        sym = op_map.get(type(node.op), " ? ")
        if isinstance(node.op, ast.Mult):
            if isinstance(node.left, ast.BinOp) and isinstance(node.left.op, (ast.Add, ast.Sub)) and len(left) == 1:
                left = [f"({left[0]})"]
            if isinstance(node.right, ast.BinOp) and isinstance(node.right.op, (ast.Add, ast.Sub)) and len(right) == 1:
                right = [f"({right[0]})"]
        return _join_horiz(left, sym, right)
    return [ast.dump(node)]


def _join_horiz(left: list[str], sep: str, right: list[str]) -> list[str]:
    h = max(len(left), len(right))
    lw = max(len(l) for l in left)
    rw = max(len(r) for r in right)
    l_pad = [""] * ((h - len(left)) // 2) + left
    l_pad += [""] * (h - len(l_pad))
    r_pad = [""] * ((h - len(right)) // 2) + right
    r_pad += [""] * (h - len(r_pad))
    mid = h // 2
    out = []
    for i in range(h):
        s_mid = sep if i == mid else " " * len(sep)
        out.append(l_pad[i].ljust(lw) + s_mid + r_pad[i].ljust(rw))
    return [line.rstrip() for line in out]


def build_eqw_ascii_2d(expr: str) -> str:
    s = expr.strip()
    if not s:
        return "(vacio)"
    try:
        tree = ast.parse(_prepare_ast_expr(s), mode="eval")
        lines = _node_to_2d(tree)
        return "\n".join(lines)
    except Exception:
        return s


def _angle_to_rad(x: float, mode: str) -> float:
    if mode == "DEG":
        return math.radians(x)
    if mode == "GRAD":
        return x * math.pi / 200.0
    return x


def _rad_to_angle(r: float, mode: str) -> float:
    if mode == "DEG":
        return math.degrees(r)
    if mode == "GRAD":
        return r * 200.0 / math.pi
    return r


def _eval_ast(node: ast.AST, env: Dict[str, float], angle_mode: str) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body, env, angle_mode)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Name):
        up = node.id.upper()
        if up in env:
            return float(env[up])
        if up == "PI":
            return math.pi
        if up == "E":
            return math.e
        raise ValueError(f"Variable desconocida: {node.id}")
    if isinstance(node, ast.UnaryOp):
        v = _eval_ast(node.operand, env, angle_mode)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        l = _eval_ast(node.left, env, angle_mode)
        r = _eval_ast(node.right, env, angle_mode)
        if isinstance(node.op, ast.Add):
            return l + r
        if isinstance(node.op, ast.Sub):
            return l - r
        if isinstance(node.op, ast.Mult):
            return l * r
        if isinstance(node.op, ast.Div):
            return l / r
        if isinstance(node.op, ast.Pow):
            return l ** r
        raise ValueError("Operador no soportado")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn_name = node.func.id.upper()
        if fn_name == "INTG" and len(node.args) == 4 and isinstance(node.args[1], ast.Name):
            body, var_name = node.args[0], node.args[1].id.upper()
            a = _eval_ast(node.args[2], env, angle_mode)
            b = _eval_ast(node.args[3], env, angle_mode)
            n = 200
            h = (b - a) / n
            def _f(t: float) -> float:
                local = dict(env)
                local[var_name] = t
                return _eval_ast(body, local, angle_mode)
            total = _f(a) + _f(b)
            for k in range(1, n):
                total += (4.0 if k % 2 == 1 else 2.0) * _f(a + k * h)
            return total * h / 3.0
        if fn_name == "DERIV" and len(node.args) == 3 and isinstance(node.args[1], ast.Name):
            body, var_name = node.args[0], node.args[1].id.upper()
            x0 = _eval_ast(node.args[2], env, angle_mode)
            h = 1e-6 * max(1.0, abs(x0))
            def _fd(t: float) -> float:
                local = dict(env)
                local[var_name] = t
                return _eval_ast(body, local, angle_mode)
            return (_fd(x0 + h) - _fd(x0 - h)) / (2.0 * h)
        if fn_name in ("SUM", "PROD") and len(node.args) == 4 and isinstance(node.args[1], ast.Name):
            body, var_name = node.args[0], node.args[1].id.upper()
            a = int(round(_eval_ast(node.args[2], env, angle_mode)))
            b = int(round(_eval_ast(node.args[3], env, angle_mode)))
            acc = 0.0 if fn_name == "SUM" else 1.0
            for k in range(a, b + 1):
                local = dict(env)
                local[var_name] = float(k)
                val = _eval_ast(body, local, angle_mode)
                if fn_name == "SUM":
                    acc += val
                else:
                    acc *= val
            return acc

        funcs = {
            "SIN": lambda x: math.sin(_angle_to_rad(x, angle_mode)),
            "COS": lambda x: math.cos(_angle_to_rad(x, angle_mode)),
            "TAN": lambda x: math.tan(_angle_to_rad(x, angle_mode)),
            "ASIN": lambda x: _rad_to_angle(math.asin(x), angle_mode),
            "ACOS": lambda x: _rad_to_angle(math.acos(x), angle_mode),
            "ATAN": lambda x: _rad_to_angle(math.atan(x), angle_mode),
            "SQRT": math.sqrt,
            "LN": math.log,
            "LOG": math.log10,
            "EXP": math.exp,
            "ABS": abs,
            "INT": lambda x: float(int(x)),
            "FRC": lambda x: x - int(x),
            "INV": lambda x: 1.0 / x,
            "FACT": lambda x: float(math.factorial(int(x))),
        }
        fn = funcs.get(fn_name)
        if fn is None or len(node.args) != 1:
            raise ValueError(f"Funcion no soportada: {node.func.id}")
        return float(fn(_eval_ast(node.args[0], env, angle_mode)))
    raise ValueError("Expresion no soportada")


def eval_eqw_expr(expr: str, angle_mode: str = "DEG", variables: Optional[Dict[str, float]] = None) -> float:
    s = expr.strip()
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        s = s[1:-1].strip()
    tree = ast.parse(s.replace("^", "**"), mode="eval")
    env = {k.upper(): float(v) for k, v in (variables or {}).items()}
    return float(_eval_ast(tree, env, angle_mode))


def _node_to_latex(node: ast.AST) -> str:
    if isinstance(node, ast.Expression):
        return _node_to_latex(node.body)
    if isinstance(node, ast.Constant):
        return repr(node.value)
    if isinstance(node, ast.Name):
        up = node.id.upper()
        if up == "PI":
            return r"\pi"
        if up == "E":
            return "e"
        return node.id
    if isinstance(node, ast.UnaryOp):
        inner = _node_to_latex(node.operand)
        return f"-{inner}" if isinstance(node.op, ast.USub) else inner
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and len(node.comparators) == 1:
        return f"{_node_to_latex(node.left)} = {_node_to_latex(node.comparators[0])}"
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = node.func.id.upper()
        args = [_node_to_latex(a) for a in node.args]
        if fn == "SQRT" and len(args) == 1:
            return rf"\sqrt{{{args[0]}}}"
        if fn == "ABS" and len(args) == 1:
            return rf"\left|{args[0]}\right|"
        if fn == "INTG" and len(args) >= 4:
            return rf"\int_{{{args[2]}}}^{{{args[3]}}} {args[0]}\,d{args[1]}"
        if fn == "DERIV" and len(args) >= 2:
            base = rf"\frac{{\partial}}{{\partial {args[1]}}}\left({args[0]}\right)"
            if len(args) >= 3:
                return rf"\left.{base}\right|_{{{args[1]}={args[2]}}}"
            return base
        if fn == "SUM" and len(args) >= 4:
            return rf"\sum_{{{args[1]}={args[2]}}}^{{{args[3]}}} {args[0]}"
        if fn == "PROD" and len(args) >= 4:
            return rf"\prod_{{{args[1]}={args[2]}}}^{{{args[3]}}} {args[0]}"
        trig_map = {
            "SIN": r"\sin", "COS": r"\cos", "TAN": r"\tan",
            "ASIN": r"\arcsin", "ACOS": r"\arccos", "ATAN": r"\arctan",
            "LN": r"\ln", "LOG": r"\log", "EXP": r"\exp",
        }
        if fn in trig_map and len(args) == 1:
            return rf"{trig_map[fn]}\left({args[0]}\right)"
        return rf"\mathrm{{{fn}}}\left({', '.join(args)}\right)"
    if isinstance(node, ast.BinOp):
        l = _node_to_latex(node.left)
        r = _node_to_latex(node.right)
        if isinstance(node.op, ast.Div):
            return rf"\frac{{{l}}}{{{r}}}"
        if isinstance(node.op, ast.Pow):
            if isinstance(node.left, ast.BinOp):
                l = rf"\left({l}\right)"
            return rf"{l}^{{{r}}}"
        if isinstance(node.op, ast.Mult):
            if isinstance(node.left, ast.BinOp) and isinstance(node.left.op, (ast.Add, ast.Sub)):
                l = rf"\left({l}\right)"
            if isinstance(node.right, ast.BinOp) and isinstance(node.right.op, (ast.Add, ast.Sub)):
                r = rf"\left({r}\right)"
            return rf"{l} \cdot {r}"
        if isinstance(node.op, ast.Add):
            return f"{l} + {r}"
        if isinstance(node.op, ast.Sub):
            return f"{l} - {r}"
    return ast.dump(node)


def expr_to_latex(expr: str) -> str:
    s = expr.strip()
    if not s:
        return ""
    tree = ast.parse(_prepare_ast_expr(s), mode="eval")
    return _node_to_latex(tree)
