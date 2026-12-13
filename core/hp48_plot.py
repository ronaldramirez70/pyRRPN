"""Calculo puro de muestreo 2D, raices y extremos para PLOT HP-48GX (capa core)."""

import math
import re
from typing import Any, Dict, List, Optional, Tuple

from core.hp48_eqw import eval_eqw_expr
from core.hp48_objects import HP48Algebraic


def parse_plot_expr(obj) -> str:
    if isinstance(obj, HP48Algebraic):
        return obj.expr.strip()
    if isinstance(obj, str):
        s = obj.strip()
        if s.startswith("'") and s.endswith("'") and len(s) >= 2:
            return s[1:-1].strip()
        return s
    return ""


def _eval_point(expr: str, x_val: float, angle_mode: str, var_name: str) -> float:
    try:
        y = eval_eqw_expr(
            expr,
            angle_mode=angle_mode,
            variables={var_name: x_val, var_name.lower(): x_val, var_name.upper(): x_val},
        )
        if not math.isfinite(y):
            return float("nan")
        return float(y)
    except Exception:
        return float("nan")


def sample_function(
    expr: str,
    x_min: float = -10.0,
    x_max: float = 10.0,
    num_points: int = 400,
    angle_mode: str = "RAD",
    var_name: str = "X",
) -> Tuple[List[float], List[float]]:
    if x_max <= x_min:
        raise ValueError("x_max debe ser mayor que x_min")
    if num_points < 2:
        raise ValueError("num_points debe ser >= 2")
    clean = parse_plot_expr(expr)
    if not clean:
        raise ValueError("Expresion vacia")

    step = (x_max - x_min) / (num_points - 1)
    xs: List[float] = []
    ys: List[float] = []
    for i in range(num_points):
        x = x_min + i * step
        xs.append(x)
        ys.append(_eval_point(clean, x, angle_mode, var_name))
    return xs, ys


def find_roots(
    expr: str,
    x_min: float = -10.0,
    x_max: float = 10.0,
    num_samples: int = 400,
    angle_mode: str = "RAD",
    var_name: str = "X",
    tol: float = 1e-7,
) -> List[float]:
    xs, ys = sample_function(
        expr, x_min=x_min, x_max=x_max, num_points=num_samples, angle_mode=angle_mode, var_name=var_name
    )
    clean = parse_plot_expr(expr)
    roots: List[float] = []

    def _add_root(r: float):
        if not roots or abs(roots[-1] - r) > 1e-4:
            roots.append(r)

    for i in range(len(xs) - 1):
        y0, y1 = ys[i], ys[i + 1]
        if math.isnan(y0) or math.isnan(y1):
            continue
        if abs(y0) <= tol:
            _add_root(xs[i])
            continue
        if y0 * y1 < 0.0:
            # Evitar falsas raices en asintotas (salto muy grande con cambio de signo)
            if abs(y1 - y0) > 1e4:
                continue
            a, b = xs[i], xs[i + 1]
            fa = y0
            for _ in range(50):
                mid = 0.5 * (a + b)
                fm = _eval_point(clean, mid, angle_mode, var_name)
                if math.isnan(fm):
                    break
                if abs(fm) <= tol or (b - a) <= tol:
                    _add_root(mid)
                    break
                if fa * fm <= 0.0:
                    b = mid
                else:
                    a = mid
                    fa = fm
            else:
                _add_root(0.5 * (a + b))
    return roots


def find_extrema(xs: List[float], ys: List[float]) -> Optional[Dict[str, float]]:
    valid = [(x, y) for x, y in zip(xs, ys) if not math.isnan(y) and math.isfinite(y)]
    if not valid:
        return None
    min_pt = min(valid, key=lambda p: p[1])
    max_pt = max(valid, key=lambda p: p[1])
    return {
        "x_min": min_pt[0],
        "y_min": min_pt[1],
        "x_max": max_pt[0],
        "y_max": max_pt[1],
    }

_TRIG_RE = re.compile(r"\b(SIN|COS|TAN|CSC|SEC|COT)\b", re.IGNORECASE)


def default_plot_range(expr: str, angle_mode: str = "RAD") -> Tuple[float, float]:
    """Rango inicial adecuado para que funciones periodicas muestren ~2-3 ciclos."""
    if _TRIG_RE.search(expr or ""):
        mode = (angle_mode or "RAD").upper()
        if mode == "DEG":
            return (-360.0, 360.0)
        if mode == "GRAD":
            return (-400.0, 400.0)
    return (-10.0, 10.0)

def parse_plot_bound(text: str) -> float:
    """Parsea un limite numerico o expresion con PI / pi (ej. -2*PI, PI/2, 2pi)."""
    s = (text or "").strip()
    if not s:
        raise ValueError("Limite vacio")
    s = s.replace("\u03c0", "PI").replace("\u03a0", "PI")
    s = re.sub(r"(\d)\s*(PI\b)", r"\1*\2", s, flags=re.IGNORECASE)
    val = float(eval_eqw_expr(s, angle_mode="RAD", variables={}))
    if not math.isfinite(val):
        raise ValueError(f"Limite no finito: {text!r}")
    return val


def default_ppar() -> Dict[str, Any]:
    return {
        "ptype": "FUNCTION",
        "xmin": -10.0,
        "xmax": 10.0,
        "ymin": None,
        "ymax": None,
        "indep": "X",
    }


def _angle_to_rad(val: float, angle_mode: str) -> float:
    m = (angle_mode or "RAD").upper()
    if m == "DEG":
        return math.radians(val)
    if m == "GRAD":
        return val * math.pi / 200.0
    return float(val)


def sample_polar(
    expr: str,
    t_min: float = 0.0,
    t_max: float = 2.0 * math.pi,
    n: int = 360,
    angle_mode: str = "RAD",
) -> Tuple[List[float], List[float]]:
    var = "T" if "T" in expr.upper() else "X"
    ts, rs = sample_function(expr, float(t_min), float(t_max), num_points=n, angle_mode=angle_mode, var_name=var)
    xs: List[float] = []
    ys: List[float] = []
    for t, r in zip(ts, rs):
        if math.isnan(r) or math.isinf(r):
            xs.append(float("nan"))
            ys.append(float("nan"))
        else:
            rad = _angle_to_rad(t, angle_mode)
            xs.append(r * math.cos(rad))
            ys.append(r * math.sin(rad))
    return xs, ys


def sample_parametric(
    expr_x: str,
    expr_y: str,
    t_min: float = 0.0,
    t_max: float = 2.0 * math.pi,
    n: int = 360,
    angle_mode: str = "RAD",
) -> Tuple[List[float], List[float]]:
    vx = "T" if "T" in expr_x.upper() else "X"
    vy = "T" if "T" in expr_y.upper() else "X"
    _, xs = sample_function(expr_x, float(t_min), float(t_max), num_points=n, angle_mode=angle_mode, var_name=vx)
    _, ys = sample_function(expr_y, float(t_min), float(t_max), num_points=n, angle_mode=angle_mode, var_name=vy)
    return xs, ys


def sample_scatter(data: Any, xcol: int = 1, ycol: int = 2) -> Tuple[List[float], List[float]]:
    from core.hp48_stat import extract_columns

    cols = extract_columns(data)
    xi, yi = int(xcol) - 1, int(ycol) - 1
    if xi < 0 or xi >= len(cols) or yi < 0 or yi >= len(cols):
        raise IndexError("Columna fuera de rango")
    return list(cols[xi]), list(cols[yi])


def sample_histogram(
    data: Any,
    xmin: float,
    width: float,
    nbins: int,
    col: int = 1,
) -> Tuple[List[float], List[float]]:
    from core.hp48_stat import stat_bins

    counts, _ = stat_bins(data, xmin, width, nbins, col=col)
    centers = [float(xmin) + (i + 0.5) * float(width) for i in range(int(nbins))]
    return centers, counts


def numeric_area(
    expr: str,
    x_min: float,
    x_max: float,
    angle_mode: str = "RAD",
    n: int = 200,
) -> float:
    a, b = float(x_min), float(x_max)
    if a == b:
        return 0.0
    sign = 1.0
    if a > b:
        a, b = b, a
        sign = -1.0
    steps = max(2, int(n) + (int(n) % 2))
    h = (b - a) / steps
    total = _eval_point(expr, a, angle_mode, "X") + _eval_point(expr, b, angle_mode, "X")
    for i in range(1, steps):
        x = a + i * h
        fx = _eval_point(expr, x, angle_mode, "X")
        if math.isnan(fx) or math.isinf(fx):
            raise ValueError("Discontinuidad en el intervalo de integracion")
        total += (4.0 if i % 2 == 1 else 2.0) * fx
    return float(sign * total * h / 3.0)


def numeric_slope(
    expr: str,
    x_val: float,
    angle_mode: str = "RAD",
    h: float = 1e-6,
) -> float:
    x0 = float(x_val)
    fp = _eval_point(expr, x0 + h, angle_mode, "X")
    fm = _eval_point(expr, x0 - h, angle_mode, "X")
    if math.isnan(fp) or math.isnan(fm):
        raise ValueError("No evaluable en el punto")
    return float((fp - fm) / (2.0 * h))


def find_intersections(
    expr1: str,
    expr2: str,
    x_min: float,
    x_max: float,
    angle_mode: str = "RAD",
) -> List[float]:
    diff_expr = f"({expr1}) - ({expr2})"
    return find_roots(diff_expr, float(x_min), float(x_max), angle_mode=angle_mode)


PLOT_TEMPLATES: Dict[str, Dict[str, Any]] = {
    "FUNCTION": {
        "label": "f(X) =",
        "expr": "X^2 - 4",
        "expr2": "",
        "xmin": 0.0 - 10.0,
        "xmax_rad": 10.0,
        "xmax_deg": 10.0,
        "xmax_grad": 10.0,
    },
    "POLAR": {
        "label": "r(T) =",
        "expr": "1 + COS(T)",
        "expr2": "",
        "xmin": 0.0,
        "xmax_rad": 2.0 * math.pi,
        "xmax_deg": 360.0,
        "xmax_grad": 400.0,
    },
    "PARAMETRIC": {
        "label": "X(T) =",
        "expr": "COS(T)",
        "expr2": "SIN(T)",
        "xmin": 0.0,
        "xmax_rad": 2.0 * math.pi,
        "xmax_deg": 360.0,
        "xmax_grad": 400.0,
    },
    "DIFFEQ": {
        "label": "Y' =",
        "expr": "-Y",
        "expr2": "0, 1",
        "xmin": -4.0,
        "xmax_rad": 4.0,
        "xmax_deg": 4.0,
        "xmax_grad": 4.0,
    },
    "SLOPEFIELD": {
        "label": "Y' =",
        "expr": "X - Y",
        "expr2": "",
        "xmin": -4.0,
        "xmax_rad": 4.0,
        "xmax_deg": 4.0,
        "xmax_grad": 4.0,
    },
    "CONIC": {
        "label": "F(X,Y)=0:",
        "expr": "X^2/9 + Y^2/4 = 1",
        "expr2": "",
        "xmin": -5.0,
        "xmax_rad": 5.0,
        "xmax_deg": 5.0,
        "xmax_grad": 5.0,
    },
    "TRUTH": {
        "label": "Cond(X,Y):",
        "expr": "Y > X^2 - 2",
        "expr2": "",
        "xmin": -4.0,
        "xmax_rad": 4.0,
        "xmax_deg": 4.0,
        "xmax_grad": 4.0,
    },
    "BAR": {
        "label": "Valores:",
        "expr": "2, 5, 3, 7, 4",
        "expr2": "",
        "xmin": 0.0,
        "xmax_rad": 6.0,
        "xmax_deg": 6.0,
        "xmax_grad": 6.0,
    },
    "WIREFRAME": {
        "label": "Z(X,Y) =",
        "expr": "SIN(SQRT(X^2 + Y^2))",
        "expr2": "",
        "xmin": -5.0,
        "xmax_rad": 5.0,
        "xmax_deg": 5.0,
        "xmax_grad": 5.0,
    },
    "PS-CONTOUR": {
        "label": "Z(X,Y) =",
        "expr": "X^2 - Y^2",
        "expr2": "",
        "xmin": -4.0,
        "xmax_rad": 4.0,
        "xmax_deg": 4.0,
        "xmax_grad": 4.0,
    },
    "Y-SLICE": {
        "label": "Z(X,Y) =",
        "expr": "SIN(X) * COS(Y)",
        "expr2": "",
        "xmin": -4.0,
        "xmax_rad": 4.0,
        "xmax_deg": 4.0,
        "xmax_grad": 4.0,
    },
    "GRIDMAP": {
        "label": "U(X,Y) =",
        "expr": "X^2 - Y^2",
        "expr2": "2 * X * Y",
        "xmin": -2.0,
        "xmax_rad": 2.0,
        "xmax_deg": 2.0,
        "xmax_grad": 2.0,
    },
    "PARAMETRIC-SURFACE": {
        "label": "X(U,V) =",
        "expr": "COS(U) * SIN(V)",
        "expr2": "SIN(U) * SIN(V) ; COS(V)",
        "xmin": 0.0,
        "xmax_rad": 6.283185,
        "xmax_deg": 360.0,
        "xmax_grad": 400.0,
    },
}


def get_plot_template(ptype: str, angle_mode: str = "RAD") -> Dict[str, Any]:
    key = (ptype or "FUNCTION").upper()
    tpl = dict(PLOT_TEMPLATES.get(key, PLOT_TEMPLATES["FUNCTION"]))
    mode = (angle_mode or "RAD").upper()
    if mode == "DEG":
        xmax = tpl["xmax_deg"]
    elif mode == "GRAD":
        xmax = tpl["xmax_grad"]
    else:
        xmax = tpl["xmax_rad"]
    return {
        "label": tpl["label"],
        "expr": tpl["expr"],
        "expr2": tpl["expr2"],
        "xmin": tpl["xmin"],
        "xmax": xmax,
    }


def _eval_point_2d(
    expr: str,
    x_val: float,
    y_val: float,
    angle_mode: str = "RAD",
) -> float:
    clean = parse_plot_expr(expr)
    if not clean:
        return float("nan")
    try:
        val = eval_eqw_expr(
            clean,
            angle_mode=angle_mode,
            variables={
                "X": float(x_val), "x": float(x_val),
                "T": float(x_val), "t": float(x_val),
                "Y": float(y_val), "y": float(y_val),
            },
        )
        if not math.isfinite(val):
            return float("nan")
        return float(val)
    except Exception:
        return float("nan")


def _rk4_march(
    expr: str,
    x0: float,
    y0: float,
    x_target: float,
    steps: int,
    angle_mode: str,
) -> Tuple[List[float], List[float]]:
    if steps <= 0 or abs(x_target - x0) < 1e-15:
        return [float(x0)], [float(y0)]
    h = (float(x_target) - float(x0)) / float(steps)
    xs = [float(x0)]
    ys = [float(y0)]
    x = float(x0)
    y = float(y0)
    for _ in range(steps):
        k1 = _eval_point_2d(expr, x, y, angle_mode)
        k2 = _eval_point_2d(expr, x + 0.5 * h, y + 0.5 * h * k1, angle_mode)
        k3 = _eval_point_2d(expr, x + 0.5 * h, y + 0.5 * h * k2, angle_mode)
        k4 = _eval_point_2d(expr, x + h, y + h * k3, angle_mode)
        if any(math.isnan(k) or math.isinf(k) for k in (k1, k2, k3, k4)):
            break
        y = y + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        x = x + h
        if math.isnan(y) or math.isinf(y) or abs(y) > 1e12:
            break
        xs.append(x)
        ys.append(y)
    return xs, ys


def sample_diffeq(
    expr: str,
    x_min: float,
    x_max: float,
    x0: float = 0.0,
    y0: float = 1.0,
    steps: int = 200,
    angle_mode: str = "RAD",
) -> Tuple[List[float], List[float]]:
    a, b = float(x_min), float(x_max)
    if a > b:
        a, b = b, a
    span = max(1e-9, b - a)
    x_start = max(a, min(b, float(x0)))
    # Si x0 esta fuera del intervalo, avanzar primero hasta el borde mas cercano
    y_start = float(y0)
    if float(x0) < a:
        _, ys_pre = _rk4_march(expr, float(x0), y_start, a, max(20, steps // 2), angle_mode)
        y_start = ys_pre[-1]
        x_start = a
    elif float(x0) > b:
        _, ys_pre = _rk4_march(expr, float(x0), y_start, b, max(20, steps // 2), angle_mode)
        y_start = ys_pre[-1]
        x_start = b

    n_left = max(1, int(round(steps * (x_start - a) / span))) if x_start > a else 0
    n_right = max(1, int(round(steps * (b - x_start) / span))) if b > x_start else 0

    xs_l, ys_l = _rk4_march(expr, x_start, y_start, a, n_left, angle_mode) if n_left else ([x_start], [y_start])
    xs_r, ys_r = _rk4_march(expr, x_start, y_start, b, n_right, angle_mode) if n_right else ([x_start], [y_start])

    xs_out = list(reversed(xs_l[1:])) + xs_r
    ys_out = list(reversed(ys_l[1:])) + ys_r
    return xs_out, ys_out


def sample_slope_field(
    expr: str,
    x_min: float,
    x_max: float,
    y_min: float,
    y_max: float,
    nx: int = 14,
    ny: int = 10,
    angle_mode: str = "RAD",
) -> List[Tuple[float, float, float, float]]:
    dx = (float(x_max) - float(x_min)) / max(1, nx)
    dy = (float(y_max) - float(y_min)) / max(1, ny)
    seg_x = 0.35 * dx
    segs: List[Tuple[float, float, float, float]] = []
    for ix in range(nx + 1):
        xv = float(x_min) + ix * dx
        for iy in range(ny + 1):
            yv = float(y_min) + iy * dy
            m = _eval_point_2d(expr, xv, yv, angle_mode)
            if math.isnan(m) or math.isinf(m):
                continue
            scale = math.hypot(1.0, m * (dx / max(1e-9, dy)))
            hx = seg_x / max(1e-9, scale)
            hy = m * hx
            segs.append((xv - hx, xv + hx, yv - hy, yv + hy))
    return segs


def _conic_to_implicit(expr: str) -> str:
    clean = parse_plot_expr(expr)
    if not clean:
        raise ValueError("Expresion vacia")
    if "=" in clean and not any(op in clean for op in ("<=", ">=", "==", "!=")):
        lhs, rhs = clean.split("=", 1)
        return f"({lhs.strip()}) - ({rhs.strip()})"
    return clean


def sample_conic_grid(
    expr: str,
    x_min: float = -5.0,
    x_max: float = 5.0,
    y_min: float = -5.0,
    y_max: float = 5.0,
    nx: int = 81,
    ny: int = 81,
    angle_mode: str = "RAD",
) -> Tuple[List[float], List[float], List[List[float]]]:
    if x_max <= x_min or y_max <= y_min:
        raise ValueError("Rango invalido para CONIC")
    if nx < 2 or ny < 2:
        raise ValueError("nx y ny deben ser >= 2")
    implicit = _conic_to_implicit(expr)
    dx = (x_max - x_min) / (nx - 1)
    dy = (y_max - y_min) / (ny - 1)
    xs = [x_min + i * dx for i in range(nx)]
    ys = [y_min + j * dy for j in range(ny)]
    grid: List[List[float]] = []
    for y in ys:
        row: List[float] = []
        for x in xs:
            row.append(_eval_point_2d(implicit, x, y, angle_mode))
        grid.append(row)
    return xs, ys, grid


def _eval_truth_atom(atom: str, x_val: float, y_val: float, angle_mode: str) -> bool:
    s = atom.strip()
    if not s:
        return False
    for op in ("<=", ">=", "!=", "==", "<", ">", "="):
        if op in s:
            lhs, rhs = s.split(op, 1)
            lv = _eval_point_2d(lhs.strip(), x_val, y_val, angle_mode)
            rv = _eval_point_2d(rhs.strip(), x_val, y_val, angle_mode)
            if math.isnan(lv) or math.isnan(rv):
                return False
            if op == "<=":
                return lv <= rv
            if op == ">=":
                return lv >= rv
            if op == "!=":
                return abs(lv - rv) > 1e-12
            if op in ("==", "="):
                return abs(lv - rv) <= 1e-9
            if op == "<":
                return lv < rv
            if op == ">":
                return lv > rv
    val = _eval_point_2d(s, x_val, y_val, angle_mode)
    if math.isnan(val):
        return False
    return abs(val) > 1e-12


def _eval_truth_point(expr: str, x_val: float, y_val: float, angle_mode: str) -> bool:
    or_parts = re.split(r"\s+OR\s+", expr, flags=re.IGNORECASE)
    for or_part in or_parts:
        and_parts = re.split(r"\s+AND\s+", or_part, flags=re.IGNORECASE)
        if all(_eval_truth_atom(p, x_val, y_val, angle_mode) for p in and_parts):
            return True
    return False


def sample_truth_grid(
    expr: str,
    x_min: float = -4.0,
    x_max: float = 4.0,
    y_min: float = -4.0,
    y_max: float = 4.0,
    nx: int = 61,
    ny: int = 61,
    angle_mode: str = "RAD",
) -> Tuple[List[float], List[float], List[List[int]]]:
    if x_max <= x_min or y_max <= y_min:
        raise ValueError("Rango invalido para TRUTH")
    if nx < 2 or ny < 2:
        raise ValueError("nx y ny deben ser >= 2")
    clean = parse_plot_expr(expr)
    if not clean:
        raise ValueError("Expresion vacia")
    dx = (x_max - x_min) / (nx - 1)
    dy = (y_max - y_min) / (ny - 1)
    xs = [x_min + i * dx for i in range(nx)]
    ys = [y_min + j * dy for j in range(ny)]
    mask: List[List[int]] = []
    for y in ys:
        row: List[int] = []
        for x in xs:
            row.append(1 if _eval_truth_point(clean, x, y, angle_mode) else 0)
        mask.append(row)
    return xs, ys, mask


def sample_bar(data: Any, y_col: int = 0) -> Tuple[List[float], List[float]]:
    if data is None:
        return [], []
    vals: List[float] = []
    rows = getattr(data, "rows", None)
    if rows is not None:
        if rows and isinstance(rows[0], list):
            for r in rows:
                idx = y_col if 0 <= y_col < len(r) else 0
                vals.append(float(r[idx]))
        else:
            vals = [float(v) for v in rows]
    elif hasattr(data, "items"):
        vals = [float(v) for v in data.items]
    elif isinstance(data, str):
        for tok in data.split(","):
            t = tok.strip()
            if t:
                vals.append(float(t))
    elif isinstance(data, (list, tuple)):
        if data and isinstance(data[0], (list, tuple)):
            for r in data:
                idx = y_col if 0 <= y_col < len(r) else 0
                vals.append(float(r[idx]))
        else:
            vals = [float(v) for v in data]
    xs = [float(i + 1) for i in range(len(vals))]
    return xs, vals


def _eval_point_uv(expr: str, u_val: float, v_val: float, angle_mode: str = "RAD") -> float:
    clean = parse_plot_expr(expr)
    if not clean:
        return float("nan")
    try:
        val = eval_eqw_expr(
            clean,
            angle_mode=angle_mode,
            variables={
                "U": float(u_val), "u": float(u_val),
                "V": float(v_val), "v": float(v_val),
                "X": float(u_val), "x": float(u_val),
                "Y": float(v_val), "y": float(v_val),
            },
        )
        if not math.isfinite(val):
            return float("nan")
        return float(val)
    except Exception:
        return float("nan")


def sample_surface_grid(
    expr: str,
    x_min: float = -5.0,
    x_max: float = 5.0,
    y_min: float = -5.0,
    y_max: float = 5.0,
    nx: int = 31,
    ny: int = 31,
    angle_mode: str = "RAD",
) -> Tuple[List[float], List[float], List[List[float]]]:
    if x_max <= x_min or y_max <= y_min:
        raise ValueError("Rango invalido para superficie 3D")
    if nx < 2 or ny < 2:
        raise ValueError("nx y ny deben ser >= 2")
    clean = parse_plot_expr(expr)
    if not clean:
        raise ValueError("Expresion vacia")
    dx = (x_max - x_min) / (nx - 1)
    dy = (y_max - y_min) / (ny - 1)
    xs = [x_min + i * dx for i in range(nx)]
    ys = [y_min + j * dy for j in range(ny)]
    z_grid: List[List[float]] = []
    for y in ys:
        z_grid.append([_eval_point_2d(clean, x, y, angle_mode) for x in xs])
    return xs, ys, z_grid


def sample_y_slice(
    expr: str,
    x_min: float = -4.0,
    x_max: float = 4.0,
    y_min: float = -4.0,
    y_max: float = 4.0,
    num_slices: int = 7,
    num_points: int = 81,
    angle_mode: str = "RAD",
) -> List[Tuple[float, List[float], List[float]]]:
    if x_max <= x_min or y_max <= y_min:
        raise ValueError("Rango invalido para Y-SLICE")
    clean = parse_plot_expr(expr)
    if not clean:
        raise ValueError("Expresion vacia")
    dy = (y_max - y_min) / max(1, num_slices - 1)
    dx = (x_max - x_min) / max(1, num_points - 1)
    xs = [x_min + i * dx for i in range(num_points)]
    slices: List[Tuple[float, List[float], List[float]]] = []
    for k in range(num_slices):
        yv = y_min + k * dy
        zs = [_eval_point_2d(clean, x, yv, angle_mode) for x in xs]
        slices.append((yv, xs, zs))
    return slices


def sample_gridmap(
    expr_u: str,
    expr_v: str = "2 * X * Y",
    x_min: float = -2.0,
    x_max: float = 2.0,
    y_min: float = -2.0,
    y_max: float = 2.0,
    nu: int = 11,
    nv: int = 11,
    samples: int = 41,
    angle_mode: str = "RAD",
) -> Tuple[List[Tuple[List[float], List[float]]], List[Tuple[List[float], List[float]]]]:
    if x_max <= x_min or y_max <= y_min:
        raise ValueError("Rango invalido para GRIDMAP")
    cu = parse_plot_expr(expr_u)
    cv = parse_plot_expr(expr_v)
    if not cu or not cv:
        raise ValueError("Expresion vacia para GRIDMAP")
    dx = (x_max - x_min) / max(1, nu - 1)
    dy = (y_max - y_min) / max(1, nv - 1)
    sx = (x_max - x_min) / max(1, samples - 1)
    sy = (y_max - y_min) / max(1, samples - 1)

    x_const_lines: List[Tuple[List[float], List[float]]] = []
    for i in range(nu):
        xv = x_min + i * dx
        us, vs = [], []
        for s in range(samples):
            yv = y_min + s * sy
            us.append(_eval_point_2d(cu, xv, yv, angle_mode))
            vs.append(_eval_point_2d(cv, xv, yv, angle_mode))
        x_const_lines.append((us, vs))

    y_const_lines: List[Tuple[List[float], List[float]]] = []
    for j in range(nv):
        yv = y_min + j * dy
        us, vs = [], []
        for s in range(samples):
            xv = x_min + s * sx
            us.append(_eval_point_2d(cu, xv, yv, angle_mode))
            vs.append(_eval_point_2d(cv, xv, yv, angle_mode))
        y_const_lines.append((us, vs))

    return x_const_lines, y_const_lines


def sample_parametric_surface(
    expr_x: str,
    expr_y: str,
    expr_z: str,
    u_min: float = 0.0,
    u_max: float = 2.0 * math.pi,
    v_min: float = 0.0,
    v_max: float = math.pi,
    nu: int = 25,
    nv: int = 25,
    angle_mode: str = "RAD",
) -> Tuple[List[List[float]], List[List[float]], List[List[float]]]:
    if u_max <= u_min or v_max <= v_min:
        raise ValueError("Rango invalido para PARAMETRIC-SURFACE")
    cx = parse_plot_expr(expr_x)
    cy = parse_plot_expr(expr_y)
    cz = parse_plot_expr(expr_z)
    if not cx or not cy or not cz:
        raise ValueError("Expresiones X, Y, Z requeridas para PARAMETRIC-SURFACE")
    du = (u_max - u_min) / max(1, nu - 1)
    dv = (v_max - v_min) / max(1, nv - 1)
    x_grid: List[List[float]] = []
    y_grid: List[List[float]] = []
    z_grid: List[List[float]] = []
    for j in range(nv):
        v = v_min + j * dv
        rx, ry, rz = [], [], []
        for i in range(nu):
            u = u_min + i * du
            rx.append(_eval_point_uv(cx, u, v, angle_mode))
            ry.append(_eval_point_uv(cy, u, v, angle_mode))
            rz.append(_eval_point_uv(cz, u, v, angle_mode))
        x_grid.append(rx)
        y_grid.append(ry)
        z_grid.append(rz)
    return x_grid, y_grid, z_grid


def zoom_range(
    v_min: float,
    v_max: float,
    factor: float = 0.5,
    center: Optional[float] = None,
) -> Tuple[float, float]:
    if factor <= 0.0:
        raise ValueError("factor debe ser > 0")
    if v_max <= v_min:
        raise ValueError("v_max debe ser mayor que v_min")
    c = 0.5 * (v_min + v_max) if center is None else float(center)
    half = 0.5 * (v_max - v_min) * float(factor)
    return c - half, c + half
