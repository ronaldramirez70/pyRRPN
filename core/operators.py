import math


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

    "sin": lambda x: math.sin(x),
    "cos": lambda x: math.cos(x),
    "tan": lambda x: math.tan(x) if abs(math.cos(x)) > 1e-15 else float("inf"),

    "asin": lambda x: math.asin(x) if -1 <= x <= 1 else float("nan"),
    "acos": lambda x: math.acos(x) if -1 <= x <= 1 else float("nan"),
    "atan": lambda x: math.atan(x),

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
