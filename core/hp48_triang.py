"""Motor puro de resolucion de triangulos para HP-48GX (capa core)."""

from dataclasses import dataclass
import math
from typing import Optional


@dataclass
class TriangleSolution:
    a: float
    b: float
    c: float
    A: float
    B: float
    C: float
    area: float
    perimeter: float
    case: str
    alt: Optional["TriangleSolution"] = None


def _to_rad(ang: float, mode: str) -> float:
    m = (mode or "DEG").upper()
    if m == "RAD":
        return ang
    if m == "GRAD":
        return ang * math.pi / 200.0
    return math.radians(ang)


def _from_rad(rad: float, mode: str) -> float:
    m = (mode or "DEG").upper()
    if m == "RAD":
        return rad
    if m == "GRAD":
        return rad * 200.0 / math.pi
    return math.degrees(rad)


def _build_sol(a: float, b: float, c: float, A_r: float, B_r: float, C_r: float, mode: str, case: str, alt=None) -> TriangleSolution:
    area = 0.5 * a * b * math.sin(C_r)
    return TriangleSolution(
        a=a,
        b=b,
        c=c,
        A=_from_rad(A_r, mode),
        B=_from_rad(B_r, mode),
        C=_from_rad(C_r, mode),
        area=area,
        perimeter=a + b + c,
        case=case,
        alt=alt,
    )


def solve_triangle(
    a: Optional[float] = None,
    b: Optional[float] = None,
    c: Optional[float] = None,
    A: Optional[float] = None,
    B: Optional[float] = None,
    C: Optional[float] = None,
    angle_mode: str = "DEG",
) -> TriangleSolution:
    sides_in = [a, b, c]
    angs_in = [A, B, C]
    n_sides = sum(v is not None for v in sides_in)
    n_angs = sum(v is not None for v in angs_in)

    if n_sides + n_angs != 3:
        raise ValueError("Ingresa exactamente 3 valores conocidos.")
    if n_sides == 0:
        raise ValueError("Se requiere al menos 1 lado.")

    for v in sides_in:
        if v is not None and v <= 0:
            raise ValueError("Los lados deben ser positivos.")
    for v in angs_in:
        if v is not None and (v <= 0 or _to_rad(v, angle_mode) >= math.pi):
            raise ValueError("Los angulos deben estar entre 0 y 180 grados.")

    # Caso 1: SSS
    if n_sides == 3:
        assert a is not None and b is not None and c is not None
        if a + b <= c or a + c <= b or b + c <= a:
            raise ValueError("Los lados no cumplen la desigualdad triangular.")
        A_r = math.acos(max(-1.0, min(1.0, (b * b + c * c - a * a) / (2.0 * b * c))))
        B_r = math.acos(max(-1.0, min(1.0, (a * a + c * c - b * b) / (2.0 * a * c))))
        C_r = math.pi - A_r - B_r
        return _build_sol(a, b, c, A_r, B_r, C_r, angle_mode, "SSS")

    # Caso 2: 2 angulos + 1 lado (ASA o SAA)
    if n_angs == 2:
        Ar = _to_rad(A, angle_mode) if A is not None else None
        Br = _to_rad(B, angle_mode) if B is not None else None
        Cr = _to_rad(C, angle_mode) if C is not None else None
        known_sum = sum(x for x in (Ar, Br, Cr) if x is not None)
        if known_sum >= math.pi - 1e-12:
            raise ValueError("La suma de dos angulos debe ser menor a 180 grados.")
        if Ar is None:
            Ar = math.pi - Br - Cr
        elif Br is None:
            Br = math.pi - Ar - Cr
        else:
            Cr = math.pi - Ar - Br

        if a is not None:
            k = a / math.sin(Ar)
            b_val = k * math.sin(Br)
            c_val = k * math.sin(Cr)
            case = "ASA" if A is None else "SAA"
            return _build_sol(a, b_val, c_val, Ar, Br, Cr, angle_mode, case)
        if b is not None:
            k = b / math.sin(Br)
            a_val = k * math.sin(Ar)
            c_val = k * math.sin(Cr)
            case = "ASA" if B is None else "SAA"
            return _build_sol(a_val, b, c_val, Ar, Br, Cr, angle_mode, case)
        assert c is not None
        k = c / math.sin(Cr)
        a_val = k * math.sin(Ar)
        b_val = k * math.sin(Br)
        case = "ASA" if C is None else "SAA"
        return _build_sol(a_val, b_val, c, Ar, Br, Cr, angle_mode, case)

    # Caso 3: 2 lados + 1 angulo (SAS o SSA)
    # SAS: el angulo conocido es el opuesto al lado faltante
    if a is None and A is not None:
        assert b is not None and c is not None
        Ar = _to_rad(A, angle_mode)
        a_val = math.sqrt(max(0.0, b * b + c * c - 2.0 * b * c * math.cos(Ar)))
        Br = math.acos(max(-1.0, min(1.0, (a_val * a_val + c * c - b * b) / (2.0 * a_val * c))))
        Cr = math.pi - Ar - Br
        return _build_sol(a_val, b, c, Ar, Br, Cr, angle_mode, "SAS")
    if b is None and B is not None:
        assert a is not None and c is not None
        Br = _to_rad(B, angle_mode)
        b_val = math.sqrt(max(0.0, a * a + c * c - 2.0 * a * c * math.cos(Br)))
        Ar = math.acos(max(-1.0, min(1.0, (b_val * b_val + c * c - a * a) / (2.0 * b_val * c))))
        Cr = math.pi - Ar - Br
        return _build_sol(a, b_val, c, Ar, Br, Cr, angle_mode, "SAS")
    if c is None and C is not None:
        assert a is not None and b is not None
        Cr = _to_rad(C, angle_mode)
        c_val = math.sqrt(max(0.0, a * a + b * b - 2.0 * a * b * math.cos(Cr)))
        Ar = math.acos(max(-1.0, min(1.0, (b * b + c_val * c_val - a * a) / (2.0 * b * c_val))))
        Br = math.pi - Ar - Cr
        return _build_sol(a, b, c_val, Ar, Br, Cr, angle_mode, "SAS")

    # SSA: permutar a (s1, s2, A1) donde s1 es opuesto a A1 y s2 es el otro lado conocido
    def _solve_ssa(s1: float, s2: float, A1_r: float):
        sin_a2 = (s2 * math.sin(A1_r)) / s1
        if sin_a2 > 1.0 + 1e-12:
            raise ValueError("SSA sin solucion (sin > 1).")
        sin_a2 = min(1.0, max(-1.0, sin_a2))
        A2_1 = math.asin(sin_a2)
        A3_1 = math.pi - A1_r - A2_1
        if A3_1 <= 1e-12:
            raise ValueError("SSA sin solucion valida.")
        s3_1 = s1 * math.sin(A3_1) / math.sin(A1_r)

        alt_tuple = None
        A2_2 = math.pi - A2_1
        if abs(A2_2 - A2_1) > 1e-9:
            A3_2 = math.pi - A1_r - A2_2
            if A3_2 > 1e-12:
                s3_2 = s1 * math.sin(A3_2) / math.sin(A1_r)
                alt_tuple = (s3_2, A2_2, A3_2)
        return (s3_1, A2_1, A3_1), alt_tuple

    # Identificar cual lado+angulo conocido coinciden
    if a is not None and A is not None:
        Ar = _to_rad(A, angle_mode)
        if b is not None:
            (c1, B1, C1), alt = _solve_ssa(a, b, Ar)
            alt_sol = _build_sol(a, b, alt[0], Ar, alt[1], alt[2], angle_mode, "SSA") if alt else None
            return _build_sol(a, b, c1, Ar, B1, C1, angle_mode, "SSA", alt=alt_sol)
        assert c is not None
        (b1, C1, B1), alt = _solve_ssa(a, c, Ar)
        alt_sol = _build_sol(a, alt[0], c, Ar, alt[2], alt[1], angle_mode, "SSA") if alt else None
        return _build_sol(a, b1, c, Ar, B1, C1, angle_mode, "SSA", alt=alt_sol)

    if b is not None and B is not None:
        Br = _to_rad(B, angle_mode)
        if a is not None:
            (c1, A1, C1), alt = _solve_ssa(b, a, Br)
            alt_sol = _build_sol(a, b, alt[0], alt[1], Br, alt[2], angle_mode, "SSA") if alt else None
            return _build_sol(a, b, c1, A1, Br, C1, angle_mode, "SSA", alt=alt_sol)
        assert c is not None
        (a1, C1, A1), alt = _solve_ssa(b, c, Br)
        alt_sol = _build_sol(alt[0], b, c, alt[2], Br, alt[1], angle_mode, "SSA") if alt else None
        return _build_sol(a1, b, c, A1, Br, C1, angle_mode, "SSA", alt=alt_sol)

    assert c is not None and C is not None
    Cr = _to_rad(C, angle_mode)
    if a is not None:
        (b1, A1, B1), alt = _solve_ssa(c, a, Cr)
        alt_sol = _build_sol(a, alt[0], c, alt[1], alt[2], Cr, angle_mode, "SSA") if alt else None
        return _build_sol(a, b1, c, A1, B1, Cr, angle_mode, "SSA", alt=alt_sol)
    assert b is not None
    (a1, B1, A1), alt = _solve_ssa(c, b, Cr)
    alt_sol = _build_sol(alt[0], b, c, alt[2], alt[1], Cr, angle_mode, "SSA") if alt else None
    return _build_sol(a1, b, c, A1, B1, Cr, angle_mode, "SSA", alt=alt_sol)
