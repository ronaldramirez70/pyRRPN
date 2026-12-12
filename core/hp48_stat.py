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
