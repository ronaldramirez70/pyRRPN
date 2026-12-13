"""Operaciones vectoriales y transformadas FFT/IFFT puras para HP-48GX."""

from __future__ import annotations

import cmath
import math
from typing import Any, List, Union

from core.hp48_matrix_writer import _from_complex, _to_complex, array_to_2d
from core.hp48_objects import HP48Array, HP48List


def _flatten_vector(arr: HP48Array) -> List[complex]:
    mat = array_to_2d(arr)
    if len(mat) == 1:
        return [_to_complex(v) for v in mat[0]]
    if len(mat[0]) == 1:
        return [_to_complex(r[0]) for r in mat]
    return [_to_complex(v) for r in mat for v in r]


def vector_dot(a: HP48Array, b: HP48Array) -> Any:
    va, vb = _flatten_vector(a), _flatten_vector(b)
    if len(va) != len(vb):
        raise ValueError("Vectores de distinta longitud")
    acc = sum(x * y.conjugate() for x, y in zip(va, vb))
    return _from_complex(acc)


def vector_cross(a: HP48Array, b: HP48Array) -> HP48Array:
    va, vb = _flatten_vector(a), _flatten_vector(b)
    if len(va) == 2 and len(vb) == 2:
        va = [va[0], va[1], 0j]
        vb = [vb[0], vb[1], 0j]
    if len(va) != 3 or len(vb) != 3:
        raise ValueError("CROSS requiere vectores 2D o 3D")
    cx = va[1] * vb[2] - va[2] * vb[1]
    cy = va[2] * vb[0] - va[0] * vb[2]
    cz = va[0] * vb[1] - va[1] * vb[0]
    return HP48Array([_from_complex(cx), _from_complex(cy), _from_complex(cz)])


def vector_norm(a: HP48Array) -> float:
    vals = _flatten_vector(a)
    return float(math.sqrt(sum(abs(v) ** 2 for v in vals)))


def _fft_radix2(x: List[complex], inverse: bool = False) -> List[complex]:
    n = len(x)
    if n <= 1:
        return list(x)
    if n & (n - 1) != 0:
        sign = 1.0 if inverse else -1.0
        out: List[complex] = []
        for k in range(n):
            acc = 0j
            for j, val in enumerate(x):
                ang = sign * 2.0 * math.pi * k * j / n
                acc += val * complex(math.cos(ang), math.sin(ang))
            out.append(acc / n if inverse else acc)
        return out

    even = _fft_radix2(x[0::2], inverse=inverse)
    odd = _fft_radix2(x[1::2], inverse=inverse)
    sign = 1.0 if inverse else -1.0
    combined = [0j] * n
    half = n // 2
    for k in range(half):
        ang = sign * 2.0 * math.pi * k / n
        w = complex(math.cos(ang), math.sin(ang)) * odd[k]
        combined[k] = even[k] + w
        combined[k + half] = even[k] - w
    if inverse and n == len(x):
        return [v / 2.0 for v in combined]
    return combined


def fft(obj: Union[HP48Array, HP48List]) -> HP48Array:
    if isinstance(obj, HP48List):
        seq = [_to_complex(v) for v in obj.items]
    else:
        seq = _flatten_vector(obj)
    if not seq:
        raise ValueError("Entrada vacia")
    n = len(seq)
    if n & (n - 1) == 0:
        res = _fft_core(seq, inverse=False)
    else:
        res = _fft_radix2(seq, inverse=False)
    return HP48Array([_from_complex(v) for v in res])


def ifft(obj: Union[HP48Array, HP48List]) -> HP48Array:
    if isinstance(obj, HP48List):
        seq = [_to_complex(v) for v in obj.items]
    else:
        seq = _flatten_vector(obj)
    if not seq:
        raise ValueError("Entrada vacia")
    n = len(seq)
    if n & (n - 1) == 0:
        res = [v / n for v in _fft_core(seq, inverse=True)]
    else:
        res = _fft_radix2(seq, inverse=True)
    return HP48Array([_from_complex(v) for v in res])


def _fft_core(x: List[complex], inverse: bool = False) -> List[complex]:
    n = len(x)
    if n <= 1:
        return list(x)
    even = _fft_core(x[0::2], inverse=inverse)
    odd = _fft_core(x[1::2], inverse=inverse)
    sign = 1.0 if inverse else -1.0
    out = [0j] * n
    half = n // 2
    for k in range(half):
        ang = sign * 2.0 * math.pi * k / n
        w = cmath.exp(1j * ang) * odd[k]
        out[k] = even[k] + w
        out[k + half] = even[k] - w
    return out
