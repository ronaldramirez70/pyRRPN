# =========================================================
# pyRRPN - Registro XEQ (label → callable)
# Archivo: gui/xeq_registry.py
#
# Mapeo de etiquetas XEQ a funciones de MainWindow.
# Los comandos de PyModules se agregan después en MainWindow.__init__.
# =========================================================


def build_xeq_registry(win):
    """Construye el registry XEQ base (sin PyModules).

    Args:
        win: instancia de MainWindow.

    Returns:
        dict: {label: callable}
    """
    return {
        # Modos angulares
        "DEG":  win.set_deg,
        "RAD":  win.set_rad,
        "GRAD": win.set_grad,

        # Modos de display (pending)
        "FIX": lambda: win.set_pending("FIX"),
        "SCI": lambda: win.set_pending("SCI"),
        "ENG": lambda: win.set_pending("ENG"),

        # Trigonometría
        "SIN":  lambda: win.unary("sin"),
        "COS":  lambda: win.unary("cos"),
        "TAN":  lambda: win.unary("tan"),
        "ASIN": lambda: win.unary("asin"),
        "ACOS": lambda: win.unary("acos"),
        "ATAN": lambda: win.unary("atan"),

        # Matemáticas
        "SQRT":   lambda: win.unary("sqrt"),
        "LOG":    lambda: win.unary("log"),
        "LN":     lambda: win.unary("ln"),
        "EXP":    lambda: win.unary("exp"),
        "ABS":    lambda: win.unary("abs"),
        "INT":    lambda: win.unary("int"),
        "FRC":    lambda: win.unary("frc"),
        "SIGN":   lambda: win.unary("sign"),
        "RND":    lambda: win.unary("round"),
        "FACT":   lambda: win.unary("fact"),
        "INV":    lambda: win.unary("inv"),
        "SQUARE": lambda: win.unary("square"),
        "EXP10":  lambda: win.unary("exp10"),

        # Fase 21 — Estadísticas Σ (HP-41C nativas)
        "Σ+":     win._stats_add,
        "Σ-":     win._stats_sub,
        "Σ +":    win._stats_add,
        "Σ -":    win._stats_sub,
        "CLΣ":    win._stats_clear,
        "CLΣ ":   win._stats_clear,
        "MEAN":   win._stats_mean_x,
        "MEAN X": win._stats_mean_x,
        "MEAN Y": win._stats_mean_y,
        "SDEV":   win._stats_sdev_x,
        "SDEV X": win._stats_sdev_x,
        "SDEV Y": win._stats_sdev_y,
        "LR":     win._stats_lr,
        "r":      win._stats_corr,
        "R":      win._stats_corr,   # ← Fase 21: alias mayúscula
        "SREG":   win._stats_sreg,
        "ΣREG":   win._stats_sreg,
        
        # Pila
        "CLST": win.clear_stack,
        "R^":   win.roll_up,
        "RDN":  win.roll_down,
        "X<>Y": win.do_swap,

        # Conversiones
        "P-R": win.p2r,
        "R-P": win.r2p,

        # Flags (pending)
        "SF":  lambda: win.set_pending("SF"),
        "CF":  lambda: win.set_pending("CF"),
        "FS?": lambda: win.set_pending("FS?"),

        # Memoria (pending)
        "STO": lambda: win.set_pending("STO"),
        "RCL": lambda: win.set_pending("RCL"),

        # Varios
        "BEEP":  win.beep,
        "CLX":   win.clear_x,
        "LASTX": win.lastx,
        "PI":    win.pi_key,
        "RTN":   win.rtn,        # Fase 21.5: RTN fuera de PRGM (no-op)
    }
