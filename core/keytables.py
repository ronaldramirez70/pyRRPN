# =========================================================
# pyRRPN - Tablas puras de mapeo HP-41C (sin Qt ni MainWindow)
# Archivo: core/keytables.py
# =========================================================

ALPHA_KEYMAP = {
    "tecla11": {"alpha": "A"},
    "tecla12": {"alpha": "B"},
    "tecla13": {"alpha": "C"},
    "tecla14": {"alpha": "D"},
    "tecla15": {"alpha": "E"},
    "tecla21": {"alpha": "F", "alpha_shift": "Σ"},
    "tecla22": {"alpha": "G", "alpha_shift": "%"},
    "tecla23": {"alpha": "H", "alpha_shift": "≠"},
    "tecla24": {"alpha": "I", "alpha_shift": "<"},
    "tecla25": {"alpha": "J", "alpha_shift": ">"},
    "tecla32": {"alpha": "K"},
    "tecla33": {"alpha": "L"},
    "tecla34": {"alpha": "M"},
    "tecla41": {"alpha": "N", "alpha_shift": "^"},
    "tecla42": {"alpha": "O", "alpha_shift": "$"},
    "tecla43": {"alpha": "P"},
    "tecla51": {"alpha": "Q", "alpha_shift": "-"},
    "tecla52": {"alpha": "R", "alpha_shift": "7"},
    "tecla53": {"alpha": "S", "alpha_shift": "8"},
    "tecla54": {"alpha": "T", "alpha_shift": "9"},
    "tecla61": {"alpha": "U", "alpha_shift": "+"},
    "tecla62": {"alpha": "V", "alpha_shift": "4"},
    "tecla63": {"alpha": "W", "alpha_shift": "5"},
    "tecla64": {"alpha": "X", "alpha_shift": "6"},
    "tecla71": {"alpha": "Y", "alpha_shift": "*"},
    "tecla72": {"alpha": "Z", "alpha_shift": "1"},
    "tecla73": {"alpha": "=", "alpha_shift": "2"},
    "tecla74": {"alpha": "?", "alpha_shift": "3"},
    "tecla81": {"alpha": ":", "alpha_shift": "/"},
    "tecla82": {"alpha": "SPACE", "alpha_shift": "0"},
    "tecla83": {"alpha": ","},
}

PRGM_KEYMAP = {
    "teclaprgm": {"prgm": ("prgm_toggle",)},
    "tecla11": {
        "prgm": ("xeq_const_prgm", "Σ+"),
        "prgm_shift": ("xeq_const_prgm", "Σ-"),
    },
    "tecla12": {
        "prgm": ("unary_prgm", "inv"),
        "prgm_shift": ("binary_prgm", "pow"),
    },
    "tecla13": {
        "prgm": ("unary_prgm", "sqrt"),
        "prgm_shift": ("unary_prgm", "square"),
    },
    "tecla14": {
        "prgm": ("unary_prgm", "log"),
        "prgm_shift": ("unary_prgm", "exp10"),
    },
    "tecla15": {
        "prgm": ("unary_prgm", "ln"),
        "prgm_shift": ("unary_prgm", "exp"),
    },
    "tecla21": {"prgm": ("roll_prgm", "X<>Y")},
    "tecla22": {"prgm": ("roll_prgm", "RDN")},
    "tecla23": {
        "prgm": ("unary_prgm", "sin"),
        "prgm_shift": ("unary_prgm", "asin"),
    },
    "tecla24": {
        "prgm": ("unary_prgm", "cos"),
        "prgm_shift": ("unary_prgm", "acos"),
    },
    "tecla25": {
        "prgm": ("unary_prgm", "tan"),
        "prgm_shift": ("unary_prgm", "atan"),
    },
    "tecla32": {"prgm": ("xeq_prgm",)},
    "tecla33": {"prgm": ("sto_lbl_prgm",)},
    "tecla34": {"prgm": ("rcl_gto_prgm",), "prgm_shift": ("rcl_gto_prgm",)},
    "tecla35": {"prgm": ("sst",), "prgm_shift": ("bst",)},
    "tecla41": {"prgm": ("enter_prgm",)},
    "tecla42": {"prgm": ("isg_prgm",), "prgm_shift": ("isg_prgm",)},
    "tecla43": {"prgm": ("rtn_prgm",), "prgm_shift": ("rtn_prgm",)},
    "tecla44": {"prgm": ("delete_prgm",), "prgm_shift": ("xeq_const_prgm", "CLX")},
    "tecla52": {"prgm_shift": ("pending_prgm", "SF")},
    "tecla53": {"prgm_shift": ("pending_prgm", "CF")},
    "tecla54": {"prgm_shift": ("pending_prgm", "FS?")},
    "tecla51": {"prgm": ("rpn_prgm", "-"), "prgm_shift": ("test_prgm", "X=Y")},
    "tecla61": {"prgm": ("rpn_prgm", "+"), "prgm_shift": ("test_prgm", "X<=Y")},
    "tecla62": {"prgm_shift": ("xeq_const_prgm", "BEEP")},
    "tecla63": {"prgm_shift": ("op_prgm", "P_R")},
    "tecla64": {"prgm_shift": ("op_prgm", "R_P")},
    "tecla71": {"prgm": ("rpn_prgm", "*"), "prgm_shift": ("test_prgm", "X>Y")},
    "tecla81": {"prgm": ("rpn_prgm", "/"), "prgm_shift": ("test_prgm", "X=0")},
    "tecla82": {"prgm_shift": ("xeq_const_prgm", "PI")},
    "tecla83": {"prgm_shift": ("op_prgm", "LASTX")},
    "tecla84": {"prgm": ("op_prgm", "STOP"), "prgm_shift": ("op_prgm", "END")},
    
}
