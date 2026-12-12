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


def is_known_unit(unit: str) -> bool:
    return unit in _LINEAR_UNITS or unit in _TEMP_UNITS


def unit_category(unit: str) -> Optional[str]:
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
    if from_unit == to_unit:
        if not is_known_unit(from_unit):
            raise ValueError(f"Unidad desconocida: {from_unit}")
        return float(value)
    cat_a = unit_category(from_unit)
    cat_b = unit_category(to_unit)
    if cat_a is None:
        raise ValueError(f"Unidad desconocida: {from_unit}")
    if cat_b is None:
        raise ValueError(f"Unidad desconocida: {to_unit}")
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
        raise ValueError(f"Unidad desconocida: {uval_obj.unit}")
    target = _BASE_UNIT_BY_CAT[cat]
    return HP48UnitValue(convert_unit(uval_obj.value, uval_obj.unit, target), target)


def uval(uval_obj: HP48UnitValue) -> float:
    return float(uval_obj.value)
