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


def eval_unary(op_name: str, x: float, angle_mode: str = "RAD") -> float:
    """Evalúa una operación unaria pura sobre `x`.

    Lanza KeyError si `op_name` no está soportada.
    """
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
