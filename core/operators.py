import math

def _make_trig(fn, inverse=False, domain=None, singularity=None):
    """Devuelve un operador trigonométrico que respeta angle_mode.

    - angle_mode="RAD" (default): sin conversión (comportamiento actual).
    - angle_mode="DEG": convierte X de grados a radianes antes de fn.
    - angle_mode="GRAD": convierte X de gradianes a radianes antes de fn.
    - inverse=True: convierte el resultado de radianes a la unidad activa.
    - domain: (min, max) para validar entrada (asin/acos → (-1, 1)).
    - singularity: fn(x) que, si ~0, devuelve inf (tan → cos).
    """
    def op(x, angle_mode="RAD"):
        if angle_mode == "DEG":
            x = math.radians(x)
        elif angle_mode == "GRAD":
            x = x * math.pi / 200
        if domain is not None and not (domain[0] <= x <= domain[1]):
            return float("nan")
        if singularity is not None and abs(singularity(x)) < 1e-15:
            return float("inf")
        result = fn(x)
        if inverse:
            if angle_mode == "DEG":
                result = math.degrees(result)
            elif angle_mode == "GRAD":
                result = result * 200 / math.pi
        return result
    return op


OPERATORS = {

    # =============================================
    # BINARIOS
    # =============================================

    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "*": lambda a, b: a * b,
    "/": lambda a, b: a / b if b != 0 else float("inf"),
    "pow": lambda a, b: a ** b if not (a == 0 and b < 0) else float("inf"),

    # =============================================
    # UNARIOS CON COMPROBACIÓN DE DOMINIO
    # =============================================

    "sqrt": lambda x: math.sqrt(x) if x >= 0 else float("nan"),
    "inv": lambda x: 1 / x if x != 0 else float("inf"),
    "log": lambda x: math.log10(x) if x > 0 else float("nan"),
    "ln": lambda x: math.log(x) if x > 0 else float("nan"),
    "sin":  _make_trig(math.sin),
    "cos":  _make_trig(math.cos),
    "tan":  _make_trig(math.tan, singularity=math.cos),

    "asin": _make_trig(math.asin, inverse=True, domain=(-1, 1)),
    "acos": _make_trig(math.acos, inverse=True, domain=(-1, 1)),
    "atan": _make_trig(math.atan, inverse=True),

    # =============================================
    # OTRAS
    # =============================================

    "square": lambda x: x * x,
    "exp10": lambda x: 10 ** x,
    "exp": lambda x: math.exp(x) if x < 709 else float("inf"),

    # =============================================
    # FASE 7 (nuevas)
    # =============================================

    "abs": lambda x: abs(x),
    "int": lambda x: float(int(x)),
    "frc": lambda x: x - float(int(x)),
    "sign": lambda x: (x > 0) - (x < 0),
    "round": lambda x: round(x),
    "fact": lambda x: math.factorial(int(x)) if x >= 0 and x == int(x) else float("nan"),
    "mod": lambda a, b: a % b if b != 0 else float("nan"),
    "pct": lambda a, b: a * b / 100,
    "pctch": lambda a, b: (b - a) / a * 100 if a != 0 else float("nan"),
}
