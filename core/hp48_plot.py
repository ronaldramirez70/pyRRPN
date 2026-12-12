"""Calculo puro de muestreo 2D, raices y extremos para PLOT HP-48GX (capa core)."""

import math
import re
from typing import Dict, List, Optional, Tuple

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
