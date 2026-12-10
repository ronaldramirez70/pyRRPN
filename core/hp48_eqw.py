"""Motor puro de vista 2D y validacion para EquationWriter HP-48GX (capa core)."""

import ast
from typing import Tuple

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
