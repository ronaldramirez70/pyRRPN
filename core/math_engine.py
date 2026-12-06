# =========================================================
# pyRRPN - Motor matemático puro (sin Qt)
# Archivo: core/math_engine.py
# =========================================================

import math

COMPLEX_KEY_OPS = {
    "+": "C+",
    "-": "C-",
    "*": "C*",
    "/": "C/",
}

COMPLEX_UNARY_OPS = {
    "inv": "CINV",
    "sin": "SINZ",
    "cos": "COSZ",
    "tan": "TANZ",
    "exp": "EZ",
    "ln": "LNZ",
    "log": "LOGZ",
}


def to_radians(x: float, angle_mode: str) -> float:
    """Convierte `x` a radianes según `angle_mode` ('DEG', 'GRAD', 'RAD')."""
    if angle_mode == "DEG":
        return math.radians(x)
    if angle_mode == "GRAD":
        return x * math.pi / 200
    return x


def from_hms(x: float) -> float:
    """HR: convierte HH.MMSSss / GG.MMSSss a decimal."""
    sign = -1.0 if x < 0 else 1.0
    ax = abs(float(x))
    h = int(ax)
    rem = (ax - h) * 100.0
    m = int(rem + 1e-12)
    s = (rem - m) * 100.0
    return sign * (h + m / 60.0 + s / 3600.0)


def to_hms(x: float) -> float:
    """HMS: convierte decimal a HH.MMSSss / GG.MMSSss."""
    sign = -1.0 if x < 0 else 1.0
    ax = abs(float(x))
    h = int(ax)
    total_sec = round((ax - h) * 3600.0, 6)
    m = int(total_sec // 60)
    s = total_sec - m * 60
    if s >= 60.0:
        s -= 60.0
        m += 1
    if m >= 60:
        m -= 60
        h += 1
    return sign * (h + m / 100.0 + s / 10000.0)


def hms_add(y: float, x: float) -> float:
    """HMS+: suma Y + X en formato HH.MMSSss."""
    return to_hms(from_hms(y) + from_hms(x))


def hms_sub(y: float, x: float) -> float:
    """HMS-: resta Y - X en formato HH.MMSSss."""
    return to_hms(from_hms(y) - from_hms(x))


def eval_unary(op_name: str, x: float, angle_mode: str = "RAD") -> float:
    """Evalúa una operación unaria pura sobre `x`.

    Lanza KeyError si `op_name` no está soportada.
    """
    if op_name == "hr":
        return from_hms(x)
    if op_name == "hms":
        return to_hms(x)
    if op_name == "sin":
        return math.sin(to_radians(x, angle_mode))
    if op_name == "cos":
        return math.cos(to_radians(x, angle_mode))
    if op_name == "tan":
        return math.tan(to_radians(x, angle_mode))
    if op_name == "inv":
        if x == 0:
            return float("inf")
        if not isinstance(x, (int, float)):
            return float("nan")
        return 1 / x
    if op_name == "log":
        return float("nan") if x <= 0 else math.log10(x)
    if op_name == "ln":
        return float("nan") if x <= 0 else math.log(x)
    if op_name == "sqrt":
        return float("nan") if x < 0 else math.sqrt(x)
    if op_name == "square":
        return x * x
    if op_name == "exp10":
        return 10 ** x
    if op_name == "exp":
        return math.exp(x)
    if op_name == "abs":
        return abs(x)
    if op_name == "int":
        return float(int(x))
    if op_name == "frc":
        return x - float(int(x))
    if op_name == "sign":
        return (x > 0) - (x < 0)
    if op_name == "round":
        return round(x)
    if op_name == "fact":
        if x >= 0 and x == int(x):
            return float(math.factorial(int(x)))
        return float("nan")
    if op_name == "asin":
        return math.asin(x) if -1 <= x <= 1 else float("nan")
    if op_name == "acos":
        return math.acos(x) if -1 <= x <= 1 else float("nan")
    if op_name == "atan":
        return math.atan(x)
    raise KeyError(op_name)
