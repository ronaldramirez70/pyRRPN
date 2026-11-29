# =========================================================
# pyRRPN - Keymap HP-41C
# Archivo: gui/keymap.py
#
# Mapeo tecla → {normal, shift, alpha, alpha_shift}.
# Las callbacks se resuelven contra la instancia de MainWindow
# pasada como `win`.
#
# Teclas:
#   - small keys: teclaon, teclauser, teclaprgm, teclaalpha
#   - matriz superior: tecla11..tecla44
#   - matriz inferior: tecla51..tecla84
# =========================================================

from core.keytables import ALPHA_KEYMAP, PRGM_KEYMAP

##ALPHA_KEYMAP = {
##    "tecla11": {"alpha": "A"},
##    "tecla12": {"alpha": "B"},
##    "tecla13": {"alpha": "C"},
##    "tecla14": {"alpha": "D"},
##    "tecla15": {"alpha": "E"},
##    "tecla21": {"alpha": "F", "alpha_shift": "Σ"},
##    "tecla22": {"alpha": "G", "alpha_shift": "%"},
##    "tecla23": {"alpha": "H", "alpha_shift": "≠"},
##    "tecla24": {"alpha": "I", "alpha_shift": "<"},
##    "tecla25": {"alpha": "J", "alpha_shift": ">"},
##    "tecla32": {"alpha": "K"},
##    "tecla33": {"alpha": "L"},
##    "tecla34": {"alpha": "M"},
##    "tecla41": {"alpha": "N", "alpha_shift": "^"},
##    "tecla42": {"alpha": "O", "alpha_shift": "$"},
##    "tecla43": {"alpha": "P"},
##    "tecla51": {"alpha": "Q", "alpha_shift": "-"},
##    "tecla52": {"alpha": "R", "alpha_shift": "7"},
##    "tecla53": {"alpha": "S", "alpha_shift": "8"},
##    "tecla54": {"alpha": "T", "alpha_shift": "9"},
##    "tecla61": {"alpha": "U", "alpha_shift": "+"},
##    "tecla62": {"alpha": "V", "alpha_shift": "4"},
##    "tecla63": {"alpha": "W", "alpha_shift": "5"},
##    "tecla64": {"alpha": "X", "alpha_shift": "6"},
##    "tecla71": {"alpha": "Y", "alpha_shift": "*"},
##    "tecla72": {"alpha": "Z", "alpha_shift": "1"},
##    "tecla73": {"alpha": "=", "alpha_shift": "2"},
##    "tecla74": {"alpha": "?", "alpha_shift": "3"},
##    "tecla81": {"alpha": ":", "alpha_shift": "/"},
##    "tecla82": {"alpha": "SPACE", "alpha_shift": "0"},
##    "tecla83": {"alpha": ","},
##}
##
##PRGM_KEYMAP = {
##    "teclaprgm": {"prgm": ("prgm_toggle",)},
##    "tecla12": {
##        "prgm": ("unary_prgm", "inv"),
##        "prgm_shift": ("binary_prgm", "pow"),
##    },
##    "tecla13": {
##        "prgm": ("unary_prgm", "sqrt"),
##        "prgm_shift": ("unary_prgm", "square"),
##    },
##    "tecla14": {
##        "prgm": ("unary_prgm", "log"),
##        "prgm_shift": ("unary_prgm", "exp10"),
##    },
##    "tecla15": {
##        "prgm": ("unary_prgm", "ln"),
##        "prgm_shift": ("unary_prgm", "exp"),
##    },
##    "tecla21": {"prgm": ("roll_prgm", "X<>Y")},
##    "tecla22": {"prgm": ("roll_prgm", "RDN")},
##    "tecla23": {"prgm": ("unary_prgm", "sin")},
##    "tecla32": {"prgm": ("xeq_prgm",)},
##    "tecla33": {"prgm": ("sto_lbl_prgm",)},
##    "tecla34": {"prgm": ("rcl_gto_prgm",)},
##    "tecla35": {"prgm": ("sst",), "prgm_shift": ("bst",)},
##    "tecla41": {"prgm": ("enter_prgm",)},
##    "tecla42": {"prgm": ("isg_prgm",)},
##    "tecla43": {"prgm": ("rtn_prgm",)},
##    "tecla51": {"prgm": ("rpn_prgm", "-")},
##    "tecla61": {"prgm": ("rpn_prgm", "+")},
##    "tecla71": {"prgm": ("rpn_prgm", "*")},
##    "tecla81": {"prgm": ("rpn_prgm", "/")},
##}

def build_keymap(win):
    """Construye el keymap HP-41C.

    Args:
        win: instancia de MainWindow (para resolver callbacks).

    Returns:
        dict: {tecla_id: {"normal": callable|None,
                          "shift": callable|None,
                          "alpha": str|None,
                          "alpha_shift": str|None}}
    """
    return {

        # =========================================
        # SMALL KEYS
        # =========================================
        "teclaon": {
            "normal": win.on_key,
            "shift": None,
            "alpha": None,
        },
        "teclauser": {
            "normal": win.toggle_user,
            "shift": None,
            "alpha": None,
        },
        "teclaprgm": {
            "normal": win._handle_prgm_toggle,   # crea Program y togglea flag_prgm
            "shift": None,
            "alpha": None,
            "prgm": win._handle_prgm_toggle,     # idempotente: si ya está en PRGM, togglea off
        },
        "teclaalpha": {
            "normal": win.toggle_alpha,
            "shift": None,
            "alpha": None,
        },

        # =========================================
        # ROW 1
        # =========================================
        
        "tecla11": {
            "normal": win._stats_add,        # Σ+
            "shift":  win._stats_sub,        # Σ−
            "alpha": "A",
        },
        "tecla12": {
            "normal": lambda: win.unary("inv"),
            "shift":  win.power,             # Y^X
            "alpha": "B",
##            "prgm": lambda: win._handle_unary_prgm("inv"),
##            "prgm_shift": lambda: win._handle_binary_prgm("pow"),
        },
        "tecla13": {
            "normal": lambda: win.unary("sqrt"),
            "shift":  lambda: win.unary("square"),  # X²
            "alpha": "C",
##            "prgm": lambda: win._handle_unary_prgm("sqrt"),
##            "prgm_shift": lambda: win._handle_unary_prgm("square"),
        },
        "tecla14": {
            "normal": lambda: win.unary("log"),
            "shift":  lambda: win.unary("exp10"),   # 10^X
            "alpha": "D",
##            "prgm": lambda: win._handle_unary_prgm("log"),
##            "prgm_shift": lambda: win._handle_unary_prgm("exp10"),
        },
        "tecla15": {
            "normal": lambda: win.unary("ln"),
            "shift":  lambda: win.unary("exp"),     # E^X
            "alpha": "E",
##            "prgm": lambda: win._handle_unary_prgm("ln"),
##            "prgm_shift": lambda: win._handle_unary_prgm("exp"),
        },

        # =========================================
        # ROW 2
        # =========================================

        "tecla21": {
            "normal": win.do_swap,             # X<>Y
            "shift":  win._stats_clear,        # CLΣ
            "alpha": "F",
            "alpha_shift": "Σ",
##            "prgm": lambda: win._handle_roll_prgm("X<>Y"),
        },

        "tecla22": {
            "normal": win.roll_down,           # RDN
            "shift":  lambda: win.xeq_dispatch("%"),   # % (fix deuda)
            "alpha": "G",
            "alpha_shift": "%",
##            "prgm": lambda: win._handle_roll_prgm("RDN"),
        },
        "tecla23": {
            "normal": lambda: win.unary("sin"),
            "shift":  lambda: win.unary("asin"),    # ASIN
            "alpha": "H",
            "alpha_shift": "≠",
##            "prgm": lambda: win._handle_unary_prgm("sin"),
        },

        "tecla24": {
            "normal": lambda: win.unary("cos"),
            "shift":  lambda: win.unary("acos"),    # ACOS
            "alpha": "I",
            "alpha_shift": "<",
        },
        "tecla25": {
            "normal": lambda: win.unary("tan"),
            "shift":  lambda: win.unary("atan"),    # ATAN
            "alpha": "J",
            "alpha_shift": ">",
        },

        # =========================================
        # ROW 3
        # =========================================
        "tecla31": {
            "normal": win.toggle_shift,        # SHIFT
            "shift":  win.not_implemented,
            "alpha": None,
        },

        "tecla32": {
            "normal": lambda: win.set_pending("XEQ"),
            "shift":  win.not_implemented,          # ASN (pendiente)
            "alpha": "K",
##            "prgm": win._handle_xeq_prgm,
        },

        "tecla33": {
            "normal": lambda: win.set_pending("STO"),
            "shift":  win.not_implemented,
            "alpha": "L",
##            "prgm": win._handle_sto_lbl_prgm,
        },
        "tecla34": {
            "normal": lambda: win.set_pending("RCL"),
            "shift":  win.not_implemented,
            "alpha": "M",
##            "prgm": win._handle_rcl_gto_prgm,
        },

        "tecla35": {
            "normal": win._handle_sst,
            "shift":  win._handle_bst,
            "alpha": None,
##            "prgm": win._handle_sst,
        },

        

        # =========================================
        # ROW 4
        # =========================================
        

        "tecla41": {
            "normal": win.enter,
            "shift": win.xeq_catalog_prompt,  # ← SHIFT + ENTER = CATALOG
            "alpha": "N",
            "alpha_shift": "^",                 # Fase 15.2: era ∠, ahora ^ (Y^X, X^2)
##            "prgm": win._handle_enter_prgm,
        },

        "tecla42": {
            "normal": win.chs,                 # CHS
            "shift":  lambda: win._handle_isg_prgm(),     # ISG
            "alpha": "O",
            "alpha_shift": "$",
##            "prgm": lambda: win._handle_isg_prgm(),
        },
        
        "tecla43": {
            "normal": win.eex,                  # EEX
            "shift":  win.rtn,                  # RTN (pendiente)
            "alpha": "P",
##            "prgm": win._handle_rtn_prgm,
        },

        "tecla44": {
            "normal": win.backspace,           # ahora es contextual (A/B/C automático)
            "shift":  win.clear_x,             # en HP-41C real SHIFT+← = CLΣ (no CLX)
            "alpha": win.backspace,            # ← en ALFA: borra 1 char
        },
       

        # =========================================
        # ROW 5
        # =========================================
        
        "tecla51": {
            "normal": lambda: win.op("-"),
            "shift":  win.test_xy,              # X=Y? (parcial)
            "alpha": "Q",
            "alpha_shift": "-",
##            "prgm": lambda: win._handle_rpn_prgm("-"),
        },

        "tecla52": {  # 7
            "normal": lambda: win.input_digit("7"),
            "shift":  lambda: win.set_pending("SF"),
            "alpha": "R",
            "alpha_shift": "7",
        },
        "tecla53": {  # 8
            "normal": lambda: win.input_digit("8"),
            "shift":  lambda: win.set_pending("CF"),
            "alpha": "S",
            "alpha_shift": "8",
        },
        "tecla54": {  # 9
            "normal": lambda: win.input_digit("9"),
            "shift":  lambda: win.set_pending("FS?"),
            "alpha": "T",
            "alpha_shift": "9",
        },
        

        # =========================================
        # ROW 6
        # =========================================
        
        "tecla61": {
            "normal": lambda: win.op("+"),
            "shift":  win.test_xley,            # X<=Y? (parcial)
            "alpha": "U",
            "alpha_shift": "+",
##            "prgm": lambda: win._handle_rpn_prgm("+"),
        },
        

        "tecla62": {  # 4
            "normal": lambda: win.input_digit("4"),
            "shift":  win.beep,
            "alpha": "V",
            "alpha_shift": "4",
        },
        "tecla63": {  # 5
            "normal": lambda: win.input_digit("5"),
            "shift":  win.p2r,
            "alpha": "W",
            "alpha_shift": "5",
        },
        "tecla64": {  # 6
            "normal": lambda: win.input_digit("6"),
            "shift":  win.r2p,
            "alpha": "X",
            "alpha_shift": "6",
        },

        # =========================================
        # ROW 7
        # =========================================
        
         "tecla71": {
            "normal": lambda: win.op("*"),
            "shift":  win.test_xgy,         # X>Y? (parcial)
            "alpha": "Y",
            "alpha_shift": "*",
##            "prgm": lambda: win._handle_rpn_prgm("*"),
        },


        "tecla72": {  # 1
            "normal": lambda: win.input_digit("1"),
            "shift":  lambda: win.set_pending("FIX"),
            "alpha": "Z",
            "alpha_shift": "1",
        },
        "tecla73": {  # 2
            "normal": lambda: win.input_digit("2"),
            "shift":  lambda: win.set_pending("SCI"),
            "alpha": "=",
            "alpha_shift": "2",
        },
        "tecla74": {  # 3
            "normal": lambda: win.input_digit("3"),
            "shift":  lambda: win.set_pending("ENG"),
            "alpha": "?",
            "alpha_shift": "3",
        },
        
        # =========================================
        # ROW 8
        # =========================================
        
        "tecla81": {
            "normal": lambda: win.op("/"),
            "shift":  win.test_x0,          # X=0? (parcial)
            "alpha": ":",
            "alpha_shift": "/",
##            "prgm": lambda: win._handle_rpn_prgm("/"),
        },
        
        "tecla82": {  # 0
            "normal": lambda: win.input_digit("0"),
            "shift":  win.pi_key,
            "alpha": "SPACE",
            "alpha_shift": "0",
        },
        "tecla83": {
            "normal": win.input_decimal,       # .
            "shift":  win.lastx,               # LASTX
            "alpha": ",",
        },
        "tecla84": {
            "normal": win._handle_rs_key,      # R/S: programa si hay, enter si no
            "shift":  win._handle_end_prgm,    # END en PRGM
            "alpha": None,
        },

                
    }
