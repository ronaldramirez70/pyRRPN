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

        # Trigonometría y conversiones angulares
        "SIN":  lambda: win.unary("sin"),
        "COS":  lambda: win.unary("cos"),
        "TAN":  lambda: win.unary("tan"),
        "ASIN": lambda: win.unary("asin"),
        "ACOS": lambda: win.unary("acos"),
        "ATAN": lambda: win.unary("atan"),
        "D-R":  win.xeq_deg_to_rad,
        "R-D":  win.xeq_rad_to_deg,

        # Matemáticas y aritmética XEQ
        "SQRT":   lambda: win.unary("sqrt"),
        "LOG":    lambda: win.unary("log"),
        "LN":     lambda: win.unary("ln"),
        "EXP":    lambda: win.unary("exp"),
        "ABS":    lambda: win.unary("abs"),
        "INT":    lambda: win.unary("int"),
        "FRC":    lambda: win.unary("frc"),
        "SIGN":   lambda: win.unary("sign"),
        "RND":    win.xeq_round,
        "FACT":   lambda: win.unary("fact"),
        "INV":    lambda: win.unary("inv"),
        "SQUARE": lambda: win.unary("square"),
        "EXP10":  lambda: win.unary("exp10"),
        "%":      win.xeq_percent,
        "%CH":    win.xeq_percent_change,
        "MOD":    win.xeq_mod,
        "1/X":    lambda: win.unary("inv"),
        "10^X":   lambda: win.unary("exp10"),
        "E^X":    lambda: win.unary("exp"),
        "X^2":    lambda: win.unary("square"),
        "Y^X":    win.power,

        # Fase 21 — Estadísticas Σ (HP-41C nativas)
        "Σ+":     win._stats_add,
        "Σ-":     win._stats_sub,
        "Σ +":    win._stats_add,
        "Σ -":    win._stats_sub,
        "CLΣ":    win._stats_clear,
        "MEAN":   win._stats_mean_x,
        "MEAN X": win._stats_mean_x,
        "MEAN Y": win._stats_mean_y,
        "SDEV":   win._stats_sdev_x,
        "SDEV X": win._stats_sdev_x,
        "SDEV Y": win._stats_sdev_y,
        "LR":     win._stats_lr,
        "r":      win._stats_corr,
        "R":      win._stats_corr,
        "SREG":   win._stats_sreg,
        "ΣREG":   win._stats_sreg,

        # Pila
        "CLST": win.clear_stack,
        "R^":   win.xeq_roll_up,
        "RUP":  win.xeq_roll_up,
        "RDN":  win.xeq_roll_down,
        "X<>Y": win.xeq_swap,
        "CHS":  win.xeq_chs,

        # Conversiones polares
        "P-R": win.p2r,
        "R-P": win.r2p,

        # Catálogos y ejecución de programas
        "CATALOG":   win.xeq_catalog_prompt,
        "CATALOG 1": win.catalog_programs,
        "CATALOG 2": win.catalog_registers,
        "CATALOG 3": win.catalog_flags,
        "PSE":       win.xeq_pse,
        "PROMPT":    win.xeq_prompt,
        "SAVE":      win.xeq_save,
        "LOAD":      win.xeq_load,
        "EXPORT":    win.xeq_export_hp41,
        "IMPORT":    win.xeq_import_hp41,
        "CLP":       win.xeq_clp,
        "CLD":       win.xeq_cld,

        # Flags (XEQ)
        "SF":    win.xeq_sf,
        "CF":    win.xeq_cf,
        "FS?":   win.xeq_fs_question,
        "FS?C":  win.xeq_fs_question_c,
        "FC?":   win.xeq_fc_question,
        "FC?C":  win.xeq_fc_question_c,

        # Memoria y registros
        "STO":      lambda: win.set_pending("STO"),
        "RCL":      lambda: win.set_pending("RCL"),
        "ST+":      win.xeq_sto_add,
        "ST-":      win.xeq_sto_sub,
        "ST*":      win.xeq_sto_mul,
        "ST/":      win.xeq_sto_div,
        "ARCL":     win.xeq_arcl,
        "CLRG":     win.xeq_clrg,
        "VIEW":     win.xeq_view,
        "ISG":      win._handle_isg_prgm,
        "DSE":      win._handle_dse_prgm,
        "RCL IND":  win._handle_rcl_ind_prgm,
        "STO IND":  win._handle_sto_ind_prgm,
        "ASTO IND": win._handle_asto_ind_prgm,
        "RCL X":    lambda: win._rcl_register("X"),
        "RCL Y":    lambda: win._rcl_register("Y"),
        "RCL Z":    lambda: win._rcl_register("Z"),
        "RCL T":    lambda: win._rcl_register("T"),
        "RCL L":    lambda: win._rcl_register("L"),
        "VIEW X":   lambda: win._view_register("X"),
        "VIEW Y":   lambda: win._view_register("Y"),
        "VIEW Z":   lambda: win._view_register("Z"),
        "VIEW T":   lambda: win._view_register("T"),
        "VIEW L":   lambda: win._view_register("L"),
        "AVIEW": win.xeq_aview,
        

        # ALPHA
        "CLA":  win.xeq_cla,
        "ASTO": win.xeq_asto,
        "XTOA": win.xeq_xtoa,
        "AVIEW": win.xeq_aview,

        # Varios
        "BEEP":  win.beep,
        "TONE":  win.xeq_tone,
        "HR":    lambda: win.unary("hr"),
        "HMS":   lambda: win.unary("hms"),
        "HMS+":  lambda: win._xeq_hms_bin(True),
        "HMS-":  lambda: win._xeq_hms_bin(False),
        "X<>":   lambda: win.set_pending("X<>"),
        "CLX":   win.clear_x,
        "LASTX": win.lastx,
        "PI":    win.pi_key,
        "RTN":   win.rtn,
    }
