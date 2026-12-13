"""Sistema puro de unidades fisicas y conversiones para HP-48GX (capa core)."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass
class HP48UnitValue:
    value: float
    unit: str

    def format(self, fmt) -> str:
        return f"{fmt(float(self.value)).strip()}_{self.unit}"


# (categoria, factor_a_base_SI)
_LINEAR_UNITS: Dict[str, Tuple[str, float]] = {
    # Longitud (base: m)
    "m": ("LENG", 1.0),
    "cm": ("LENG", 0.01),
    "mm": ("LENG", 0.001),
    "um": ("LENG", 1e-6),
    "km": ("LENG", 1000.0),
    "in": ("LENG", 0.0254),
    "ft": ("LENG", 0.3048),
    "yd": ("LENG", 0.9144),
    "mi": ("LENG", 1609.344),
    "nmi": ("LENG", 1852.0),
    "au": ("LENG", 1.495978707e11),
    "ly": ("LENG", 9.4607304725808e15),
    # Area (base: m^2)
    "m^2": ("AREA", 1.0),
    "cm^2": ("AREA", 1e-4),
    "mm^2": ("AREA", 1e-6),
    "km^2": ("AREA", 1e6),
    "ha": ("AREA", 1e4),
    "acre": ("AREA", 4046.8564224),
    "ft^2": ("AREA", 0.09290304),
    "in^2": ("AREA", 0.00064516),
    "yd^2": ("AREA", 0.83612736),
    "mi^2": ("AREA", 2589988.110336),
    # Volumen (base: m^3)
    "m^3": ("VOL", 1.0),
    "cm^3": ("VOL", 1e-6),
    "L": ("VOL", 0.001),
    "mL": ("VOL", 1e-6),
    "gal": ("VOL", 0.003785411784),
    "qt": ("VOL", 0.000946352946),
    "pt": ("VOL", 0.000473176473),
    "floz": ("VOL", 2.95735295625e-5),
    "ft^3": ("VOL", 0.028316846592),
    "in^3": ("VOL", 1.6387064e-5),
    # Masa (base: kg)
    "kg": ("MASS", 1.0),
    "g": ("MASS", 0.001),
    "mg": ("MASS", 1e-6),
    "t": ("MASS", 1000.0),
    "lb": ("MASS", 0.45359237),
    "oz": ("MASS", 0.028349523125),
    "slug": ("MASS", 14.5939029372),
    "ton": ("MASS", 907.18474),
    # Tiempo (base: s)
    "s": ("TIME", 1.0),
    "ms": ("TIME", 0.001),
    "us": ("TIME", 1e-6),
    "min": ("TIME", 60.0),
    "h": ("TIME", 3600.0),
    "d": ("TIME", 86400.0),
    "yr": ("TIME", 31557600.0),
    # Velocidad (base: m/s)
    "m/s": ("SPEED", 1.0),
    "km/h": ("SPEED", 1.0 / 3.6),
    "mph": ("SPEED", 0.44704),
    "ft/s": ("SPEED", 0.3048),
    "knot": ("SPEED", 1852.0 / 3600.0),
    # Fuerza (base: N)
    "N": ("FORCE", 1.0),
    "kN": ("FORCE", 1000.0),
    "lbf": ("FORCE", 4.4482216152605),
    "dyn": ("FORCE", 1e-5),
    "kgf": ("FORCE", 9.80665),
    # Presion (base: Pa)
    "Pa": ("PRESS", 1.0),
    "kPa": ("PRESS", 1000.0),
    "MPa": ("PRESS", 1e6),
    "bar": ("PRESS", 1e5),
    "atm": ("PRESS", 101325.0),
    "psi": ("PRESS", 6894.757293168361),
    "mmHg": ("PRESS", 133.322387415),
    "torr": ("PRESS", 101325.0 / 760.0),
    # Energia (base: J)
    "J": ("ENRG", 1.0),
    "kJ": ("ENRG", 1000.0),
    "cal": ("ENRG", 4.184),
    "kcal": ("ENRG", 4184.0),
    "Wh": ("ENRG", 3600.0),
    "kWh": ("ENRG", 3.6e6),
    "BTU": ("ENRG", 1055.05585262),
    "eV": ("ENRG", 1.602176634e-19),
    "ft*lbf": ("ENRG", 1.3558179483314004),
    # Potencia (base: W)
    "W": ("POWR", 1.0),
    "kW": ("POWR", 1000.0),
    "MW": ("POWR", 1e6),
    "hp": ("POWR", 745.6998715822702),
    "BTU/h": ("POWR", 1055.05585262 / 3600.0),
    # Angulo (base: rad)
    "rad": ("ANGL", 1.0),
    "deg": ("ANGL", 3.141592653589793 / 180.0),
    "grad": ("ANGL", 3.141592653589793 / 200.0),
    "rev": ("ANGL", 2.0 * 3.141592653589793),
}

_BASE_UNIT_BY_CAT: Dict[str, str] = {
    "LENG": "m",
    "AREA": "m^2",
    "VOL": "m^3",
    "MASS": "kg",
    "TIME": "s",
    "SPEED": "m/s",
    "FORCE": "N",
    "PRESS": "Pa",
    "ENRG": "J",
    "POWR": "W",
    "ANGL": "rad",
    "TEMP": "K",
}

_TEMP_UNITS = {"C", "F", "K", "R"}

UNIT_CATEGORIES: Dict[str, List[str]] = {
    "LENG": ["m", "cm", "mm", "km", "in", "ft", "yd", "mi", "nmi", "um", "au", "ly"],
    "AREA": ["m^2", "cm^2", "km^2", "ha", "acre", "ft^2", "in^2", "yd^2", "mi^2"],
    "VOL": ["m^3", "cm^3", "L", "mL", "gal", "qt", "pt", "floz", "ft^3", "in^3"],
    "MASS": ["kg", "g", "mg", "t", "lb", "oz", "slug", "ton"],
    "TIME": ["s", "ms", "us", "min", "h", "d", "yr"],
    "SPEED": ["m/s", "km/h", "mph", "ft/s", "knot"],
    "FORCE": ["N", "kN", "lbf", "dyn", "kgf"],
    "PRESS": ["Pa", "kPa", "MPa", "bar", "atm", "psi", "mmHg", "torr"],
    "ENRG": ["J", "kJ", "cal", "kcal", "Wh", "kWh", "BTU", "eV", "ft*lbf"],
    "POWR": ["W", "kW", "MW", "hp", "BTU/h"],
    "TEMP": ["C", "F", "K", "R"],
    "ANGL": ["deg", "rad", "grad", "rev"],
}


def normalize_unit_name(unit: str) -> str:
    s = (unit or "").strip()
    for deg in ("\u00b0C", "\u00b0F", "\u00b0K", "\u00b0R"):
        if s == deg:
            return s[1:]
    return s


def is_known_unit(unit: str) -> bool:
    nu = normalize_unit_name(unit)
    if nu in _LINEAR_UNITS or nu in _TEMP_UNITS:
        return True
    try:
        _parse_compound_unit(nu)
        return True
    except ValueError:
        return False


def unit_category(unit: str) -> Optional[str]:
    unit = normalize_unit_name(unit)
    if unit in _TEMP_UNITS:
        return "TEMP"
    info = _LINEAR_UNITS.get(unit)
    return info[0] if info else None


def _to_kelvin(val: float, unit: str) -> float:
    if unit == "K":
        return val
    if unit == "C":
        return val + 273.15
    if unit == "F":
        return (val - 32.0) * 5.0 / 9.0 + 273.15
    if unit == "R":
        return val * 5.0 / 9.0
    raise ValueError(f"Unidad de temperatura desconocida: {unit}")


def _from_kelvin(k: float, unit: str) -> float:
    if unit == "K":
        return k
    if unit == "C":
        return k - 273.15
    if unit == "F":
        return (k - 273.15) * 9.0 / 5.0 + 32.0
    if unit == "R":
        return k * 9.0 / 5.0
    raise ValueError(f"Unidad de temperatura desconocida: {unit}")


def convert_unit(value: float, from_unit: str, to_unit: str) -> float:
    from_unit = normalize_unit_name(from_unit)
    to_unit = normalize_unit_name(to_unit)
    if from_unit == to_unit:
        if not is_known_unit(from_unit):
            raise ValueError(f"Unidad desconocida: {from_unit}")
        return float(value)
    cat_a = unit_category(from_unit)
    cat_b = unit_category(to_unit)
    if cat_a is None or cat_b is None:
        s1, d1 = _parse_compound_unit(from_unit)
        s2, d2 = _parse_compound_unit(to_unit)
        if d1 != d2:
            raise ValueError(f"Unidades incompatibles: {from_unit} -> {to_unit}")
        return float(value) * s1 / s2
    if cat_a != cat_b:
        raise ValueError(f"Unidades incompatibles: {from_unit} ({cat_a}) -> {to_unit} ({cat_b})")
    if cat_a == "TEMP":
        return _from_kelvin(_to_kelvin(float(value), from_unit), to_unit)
    fac_a = _LINEAR_UNITS[from_unit][1]
    fac_b = _LINEAR_UNITS[to_unit][1]
    return float(value) * fac_a / fac_b


def ubase(uval_obj: HP48UnitValue) -> HP48UnitValue:
    cat = unit_category(uval_obj.unit)
    if cat is None:
        s1, d1 = _parse_compound_unit(uval_obj.unit)
        target = _dim_to_unit_str(d1)
        if not target:
            return HP48UnitValue(float(uval_obj.value) * s1, "")
        return HP48UnitValue(convert_unit(uval_obj.value, uval_obj.unit, target), target)
    target = _BASE_UNIT_BY_CAT[cat]
    return HP48UnitValue(convert_unit(uval_obj.value, uval_obj.unit, target), target)


def uval(uval_obj: HP48UnitValue) -> float:
    return float(uval_obj.value)


_CAT_DIMS = {
    "LENG": (1, 0, 0, 0, 0),
    "AREA": (2, 0, 0, 0, 0),
    "VOL": (3, 0, 0, 0, 0),
    "MASS": (0, 1, 0, 0, 0),
    "TIME": (0, 0, 1, 0, 0),
    "SPEED": (1, 0, -1, 0, 0),
    "FORCE": (1, 1, -2, 0, 0),
    "PRESS": (-1, 1, -2, 0, 0),
    "ENRG": (2, 1, -2, 0, 0),
    "POWR": (2, 1, -3, 0, 0),
    "TEMP": (0, 0, 0, 1, 0),
    "ANGL": (0, 0, 0, 0, 1),
}

_SI_BASE_BY_DIM = {
    (1, 0, 0, 0, 0): "m",
    (2, 0, 0, 0, 0): "m^2",
    (3, 0, 0, 0, 0): "m^3",
    (0, 1, 0, 0, 0): "kg",
    (0, 0, 1, 0, 0): "s",
    (1, 0, -1, 0, 0): "m/s",
    (1, 1, -2, 0, 0): "N",
    (-1, 1, -2, 0, 0): "Pa",
    (2, 1, -2, 0, 0): "J",
    (2, 1, -3, 0, 0): "W",
    (0, 0, 0, 1, 0): "K",
    (0, 0, 0, 0, 1): "rad",
}


def _unit_info(base: str) -> tuple[str, float]:
    b = normalize_unit_name(base)
    if b in _LINEAR_UNITS:
        return _LINEAR_UNITS[b]
    if b in _TEMP_UNITS:
        fac = 5.0 / 9.0 if b in ("F", "R") else 1.0
        return ("TEMP", fac)
    raise ValueError(f"Unidad desconocida: {base}")


def _split_unit_factors(unit_str: str) -> dict[str, int]:
    s = normalize_unit_name(unit_str)
    if not s:
        return {}
    if s in _LINEAR_UNITS or s in _TEMP_UNITS:
        return {s: 1}
    factors: dict[str, int] = {}
    if "/" in s:
        num_s, den_s = s.split("/", 1)
    else:
        num_s, den_s = s, ""

    def _add_part(part: str, sign: int):
        for tok in part.split("*"):
            tok = tok.strip()
            if not tok or tok == "1":
                continue
            if "^" in tok:
                base, exp_s = tok.split("^", 1)
                base = normalize_unit_name(base)
                exp = int(exp_s)
            else:
                base = normalize_unit_name(tok)
                exp = 1
            if base not in _LINEAR_UNITS and base not in _TEMP_UNITS:
                raise ValueError(f"Unidad desconocida: {base}")
            factors[base] = factors.get(base, 0) + sign * exp

    _add_part(num_s, 1)
    if den_s:
        _add_part(den_s, -1)
    return {k: v for k, v in factors.items() if v != 0}


def _format_unit_factors(factors: dict[str, int]) -> str:
    num = [(k, v) for k, v in factors.items() if v > 0]
    den = [(k, -v) for k, v in factors.items() if v < 0]
    if not num and not den:
        return ""

    def _fmt_side(items):
        return "*".join(k if e == 1 else f"{k}^{e}" for k, e in items)

    num_str = _fmt_side(num) if num else "1"
    if not den:
        return num_str
    return f"{num_str}/{_fmt_side(den)}"


def _parse_compound_unit(unit_str: str) -> tuple[float, tuple[int, int, int, int, int]]:
    s = normalize_unit_name(unit_str)
    if s in _LINEAR_UNITS or s in _TEMP_UNITS:
        cat, factor = _unit_info(s)
        return float(factor), _CAT_DIMS[cat]
    factors = _split_unit_factors(s)
    if not factors:
        raise ValueError(f"Unidad desconocida: {unit_str}")
    scale = 1.0
    dim = [0, 0, 0, 0, 0]
    for base, exp in factors.items():
        cat, factor = _unit_info(base)
        scale *= float(factor) ** exp
        cd = _CAT_DIMS[cat]
        for i in range(5):
            dim[i] += cd[i] * exp
    return scale, tuple(dim)


def _dim_to_unit_str(dim: tuple[int, int, int, int, int]) -> str:
    if dim in _SI_BASE_BY_DIM:
        return _SI_BASE_BY_DIM[dim]
    si_names = ("m", "kg", "s", "K", "rad")
    factors = {name: exp for name, exp in zip(si_names, dim) if exp != 0}
    return _format_unit_factors(factors)


def unit_add(u1: HP48UnitValue, u2: HP48UnitValue) -> HP48UnitValue:
    v2 = convert_unit(u2.value, u2.unit, u1.unit)
    return HP48UnitValue(float(u1.value) + v2, normalize_unit_name(u1.unit))


def unit_sub(u1: HP48UnitValue, u2: HP48UnitValue) -> HP48UnitValue:
    v2 = convert_unit(u2.value, u2.unit, u1.unit)
    return HP48UnitValue(float(u1.value) - v2, normalize_unit_name(u1.unit))


def unit_neg(u: HP48UnitValue) -> HP48UnitValue:
    return HP48UnitValue(-float(u.value), u.unit)


def unit_mul(a, b):
    if isinstance(a, HP48UnitValue) and isinstance(b, (int, float)):
        return HP48UnitValue(float(a.value) * float(b), a.unit)
    if isinstance(a, (int, float)) and isinstance(b, HP48UnitValue):
        return HP48UnitValue(float(a) * float(b.value), b.unit)
    if isinstance(a, HP48UnitValue) and isinstance(b, HP48UnitValue):
        fa = _split_unit_factors(a.unit)
        fb = _split_unit_factors(b.unit)
        comb = dict(fa)
        for k, v in fb.items():
            comb[k] = comb.get(k, 0) + v
        comb = {k: v for k, v in comb.items() if v != 0}
        val = float(a.value) * float(b.value)
        if not comb:
            return val
        return HP48UnitValue(val, _format_unit_factors(comb))
    raise ValueError("Operandos incompatibles")


def unit_div(a, b):
    if isinstance(a, HP48UnitValue) and isinstance(b, (int, float)):
        fb = float(b)
        if fb == 0.0:
            raise ZeroDivisionError("division by zero")
        return HP48UnitValue(float(a.value) / fb, a.unit)
    if isinstance(a, (int, float)) and isinstance(b, HP48UnitValue):
        if float(b.value) == 0.0:
            raise ZeroDivisionError("division by zero")
        fb = _split_unit_factors(b.unit)
        inv = {k: -v for k, v in fb.items()}
        return HP48UnitValue(float(a) / float(b.value), _format_unit_factors(inv))
    if isinstance(a, HP48UnitValue) and isinstance(b, HP48UnitValue):
        if float(b.value) == 0.0:
            raise ZeroDivisionError("division by zero")
        s1, d1 = _parse_compound_unit(a.unit)
        s2, d2 = _parse_compound_unit(b.unit)
        if d1 == d2:
            return float(a.value * s1) / float(b.value * s2)
        fa = _split_unit_factors(a.unit)
        fb = _split_unit_factors(b.unit)
        comb = dict(fa)
        for k, v in fb.items():
            comb[k] = comb.get(k, 0) - v
        comb = {k: v for k, v in comb.items() if v != 0}
        val = float(a.value) / float(b.value)
        if not comb:
            return val
        return HP48UnitValue(val, _format_unit_factors(comb))
    raise ValueError("Operandos incompatibles")


def unit_inv(u: HP48UnitValue):
    return unit_div(1.0, u)


def unit_factor(u: HP48UnitValue, target) -> HP48UnitValue:
    t_unit = target.unit if isinstance(target, HP48UnitValue) else str(target).strip()
    t_unit = normalize_unit_name(t_unit)
    s1, d1 = _parse_compound_unit(u.unit)
    s2, d2 = _parse_compound_unit(t_unit)
    if d1 == d2:
        return HP48UnitValue(convert_unit(u.value, u.unit, t_unit), t_unit)
    rem_dim = tuple(a - b for a, b in zip(d1, d2))
    rem_unit = _dim_to_unit_str(rem_dim)
    val = float(u.value) * s1 / s2
    new_u = f"{t_unit}*{rem_unit}" if rem_unit else t_unit
    return HP48UnitValue(val, new_u)
