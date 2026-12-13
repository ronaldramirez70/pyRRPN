"""Estadistica pura sobre HP48List, HP48Array y HP48Complex (capa core)."""

import math
from typing import List, Tuple, Union

from core.hp48_objects import HP48Array, HP48Complex, HP48List


def extract_numeric_series(obj) -> List[float]:
    if not isinstance(obj, HP48List):
        raise ValueError("Se requiere una lista HP48List de numeros")
    vals: List[float] = []
    for item in obj.items:
        if not isinstance(item, (int, float)):
            raise ValueError("Todos los elementos de la lista deben ser reales")
        vals.append(float(item))
    if not vals:
        raise ValueError("La lista esta vacia")
    return vals


def extract_xy_pairs(obj) -> List[Tuple[float, float]]:
    pairs: List[Tuple[float, float]] = []
    if isinstance(obj, HP48Array):
        for row in obj.rows:
            if not isinstance(row, list) or len(row) != 2:
                raise ValueError("La matriz estadistica debe tener 2 columnas [x y]")
            pairs.append((float(row[0]), float(row[1])))
    elif isinstance(obj, HP48List):
        if len(obj.items) == 2 and all(isinstance(v, (int, float)) for v in obj.items):
            pairs.append((float(obj.items[0]), float(obj.items[1])))
        else:
            for item in obj.items:
                if isinstance(item, HP48Complex):
                    pairs.append((float(item.re), float(item.im)))
                elif isinstance(item, HP48List) and len(item.items) == 2 and all(
                    isinstance(v, (int, float)) for v in item.items
                ):
                    pairs.append((float(item.items[0]), float(item.items[1])))
                else:
                    raise ValueError("Cada elemento debe ser { x y } o (x, y)")
    elif isinstance(obj, HP48Complex):
        pairs.append((float(obj.re), float(obj.im)))
    else:
        raise ValueError("Se requiere HP48Array Nx2, HP48List de pares o HP48Complex")
    if not pairs:
        raise ValueError("No hay datos estadisticos")
    return pairs


def _mean_1d(vals: List[float]) -> float:
    return sum(vals) / len(vals)


def _sdev_1d(vals: List[float]) -> float:
    n = len(vals)
    if n < 2:
        raise ValueError("SDEV requiere al menos 2 datos")
    m = _mean_1d(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / (n - 1))


def stat_mean(obj) -> Union[float, HP48Array]:
    if isinstance(obj, HP48Array):
        if not obj.rows or not isinstance(obj.rows[0], list):
            vals = [float(v) for v in obj.rows]
            return _mean_1d(vals)
        ncols = len(obj.rows[0])
        means = [_mean_1d([float(r[c]) for r in obj.rows]) for c in range(ncols)]
        return HP48Array(means)
    return _mean_1d(extract_numeric_series(obj))


def stat_sdev(obj) -> Union[float, HP48Array]:
    if isinstance(obj, HP48Array):
        if not obj.rows or not isinstance(obj.rows[0], list):
            vals = [float(v) for v in obj.rows]
            return _sdev_1d(vals)
        ncols = len(obj.rows[0])
        sdevs = [_sdev_1d([float(r[c]) for r in obj.rows]) for c in range(ncols)]
        return HP48Array(sdevs)
    return _sdev_1d(extract_numeric_series(obj))


def stat_mean_x(obj) -> float:
    pairs = extract_xy_pairs(obj)
    return _mean_1d([x for x, _ in pairs])


def stat_mean_y(obj) -> float:
    pairs = extract_xy_pairs(obj)
    return _mean_1d([y for _, y in pairs])


def stat_sdev_x(obj) -> float:
    pairs = extract_xy_pairs(obj)
    return _sdev_1d([x for x, _ in pairs])


def stat_sdev_y(obj) -> float:
    pairs = extract_xy_pairs(obj)
    return _sdev_1d([y for _, y in pairs])


def stat_lr(obj) -> Tuple[float, float, float]:
    """Devuelve (intercepto, pendiente, correlacion_r) para y = b + m*x."""
    pairs = extract_xy_pairs(obj)
    n = len(pairs)
    if n < 2:
        raise ValueError("LR requiere al menos 2 pares (x, y)")
    xs = [x for x, _ in pairs]
    ys = [y for _, y in pairs]
    mx = _mean_1d(xs)
    my = _mean_1d(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    sxy = sum((x - mx) * (y - my) for x, y in pairs)
    if sxx == 0.0:
        raise ValueError("LR indefinido: varianza de X es cero")
    slope = sxy / sxx
    intercept = my - slope * mx
    r = sxy / math.sqrt(sxx * syy) if syy > 0.0 else 0.0
    return intercept, slope, r


def extract_columns(data) -> list[list[float]]:
    if isinstance(data, HP48Array):
        rows = data.rows
        if not rows:
            raise ValueError("Datos estadisticos vacios")
        if isinstance(rows[0], list):
            ncols = len(rows[0])
            if ncols == 0:
                raise ValueError("Datos estadisticos vacios")
            cols = [[] for _ in range(ncols)]
            for r in rows:
                if len(r) != ncols:
                    raise ValueError("Filas con distinta cantidad de columnas")
                for j, val in enumerate(r):
                    cols[j].append(float(val))
            return cols
        return [[float(v) for v in rows]]
    if isinstance(data, HP48List):
        items = data.items
        if not items:
            raise ValueError("Lista estadistica vacia")
        if isinstance(items[0], (HP48List, list)):
            rows = [x.items if isinstance(x, HP48List) else x for x in items]
            ncols = len(rows[0])
            cols = [[] for _ in range(ncols)]
            for r in rows:
                for j, val in enumerate(r):
                    cols[j].append(float(val))
            return cols
        return [[float(v) for v in items]]
    raise ValueError("Se requiere lista o matriz de datos")


def _wrap_col_result(vals: list[float]):
    if len(vals) == 1:
        return float(vals[0])
    return HP48Array([float(v) for v in vals])


def stat_tot(data):
    cols = extract_columns(data)
    return _wrap_col_result([sum(c) for c in cols])


def col_stat_mean(data):
    cols = extract_columns(data)
    return _wrap_col_result([sum(c) / len(c) for c in cols])


def stat_var(data, population: bool = False):
    cols = extract_columns(data)
    out: list[float] = []
    for c in cols:
        n = len(c)
        if not population and n < 2:
            raise ValueError("Se requieren al menos 2 filas para varianza muestral")
        m = sum(c) / n
        ss = sum((x - m) ** 2 for x in c)
        denom = n if population else (n - 1)
        out.append(ss / denom)
    return _wrap_col_result(out)


def col_stat_sdev(data, population: bool = False):
    v = stat_var(data, population=population)
    if isinstance(v, HP48Array):
        return HP48Array([math.sqrt(x) for x in v.rows])
    return math.sqrt(v)


def stat_max(data):
    cols = extract_columns(data)
    return _wrap_col_result([max(c) for c in cols])


def stat_min(data):
    cols = extract_columns(data)
    return _wrap_col_result([min(c) for c in cols])


def _xy_pair(data, xcol: int = 1, ycol: int = 2) -> tuple[list[float], list[float]]:
    cols = extract_columns(data)
    xi, yi = int(xcol) - 1, int(ycol) - 1
    if xi < 0 or xi >= len(cols) or yi < 0 or yi >= len(cols):
        raise IndexError("Columna fuera de rango")
    if len(cols[xi]) < 2:
        raise ValueError("Se requieren al menos 2 puntos")
    return cols[xi], cols[yi]


def stat_cov(data, xcol: int = 1, ycol: int = 2, population: bool = False) -> float:
    xs, ys = _xy_pair(data, xcol, ycol)
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return float(sxy / (n if population else (n - 1)))


def stat_corr(data, xcol: int = 1, ycol: int = 2) -> float:
    xs, ys = _xy_pair(data, xcol, ycol)
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0.0 or syy <= 0.0:
        raise ValueError("Desviacion nula en CORR")
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    return float(sxy / math.sqrt(sxx * syy))


def col_stat_lr(data, xcol: int = 1, ycol: int = 2) -> tuple[float, float]:
    xs, ys = _xy_pair(data, xcol, ycol)
    n = len(xs)
    mx = sum(xs) / n
    my = sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 0.0:
        raise ValueError("Varianza X nula en LR")
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    intercept = my - slope * mx
    return float(intercept), float(slope)


def stat_predy(data, x_val: float, xcol: int = 1, ycol: int = 2) -> float:
    a, b = col_stat_lr(data, xcol, ycol)
    return float(a + b * float(x_val))


def stat_predx(data, y_val: float, xcol: int = 1, ycol: int = 2) -> float:
    a, b = col_stat_lr(data, xcol, ycol)
    if abs(b) < 1e-15:
        raise ZeroDivisionError("Pendiente nula en PREDX")
    return float((float(y_val) - a) / b)


def stat_bins(
    data,
    xmin: float,
    width: float,
    nbins: int,
    col: int = 1,
) -> tuple[list[float], list[float]]:
    cols = extract_columns(data)
    ci = int(col) - 1
    if ci < 0 or ci >= len(cols):
        raise IndexError("Columna fuera de rango")
    w = float(width)
    nb = int(nbins)
    if w <= 0.0 or nb <= 0:
        raise ValueError("Ancho y numero de intervalos deben ser > 0")
    x0 = float(xmin)
    xmax = x0 + nb * w
    counts = [0.0] * nb
    under = 0.0
    over = 0.0
    for v in cols[ci]:
        if v < x0:
            under += 1.0
        elif v >= xmax:
            over += 1.0
        else:
            idx = min(nb - 1, int((v - x0) / w))
            counts[idx] += 1.0
    return counts, [under, over]
