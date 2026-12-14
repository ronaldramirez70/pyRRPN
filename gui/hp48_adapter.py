"""Adaptador entre HP48GXWindow y MainWindow/PyMATH."""

import ast
import cmath
import datetime as _dt
import math
import time as _time
import re

from core.hp48_plot import (
    default_ppar,
    find_intersections as plot_find_intersections,
    find_roots as plot_find_roots,
    numeric_area as plot_numeric_area,
    numeric_slope as plot_numeric_slope,
    parse_plot_expr,
)
from core.hp48_stat import (
    extract_xy_pairs,
    stat_lr,
    stat_mean,
    stat_mean_x,
    stat_mean_y,
    stat_sdev,
    stat_sdev_x,
    stat_sdev_y,
)
from core.hp48_const import get_constant
from core.hp48_units import (
    HP48UnitValue,
    UNIT_CATEGORIES,
    convert_unit,
    is_known_unit,
    ubase as unit_to_base,
    unit_add,
    unit_div,
    unit_factor,
    unit_inv,
    unit_mul,
    unit_neg,
    unit_sub,
    uval as unit_to_float,
)
from core.hp48_base import (
    base_add,
    base_and,
    base_asr,
    base_div,
    base_mul,
    base_not,
    base_or,
    base_rl,
    base_rr,
    base_sl,
    base_slb,
    base_sr,
    base_srb,
    base_sub,
    base_xor,
    binary_to_real,
    clamp_word_size,
    real_to_binary,
)
from core.hp48_fractions import real_to_fraction_str, real_to_pi_fraction_str
from core.hp48_time import (
    current_hp48_date,
    current_hp48_time,
    date_add,
    ddays,
    format_tstr,
    hms_add,
    hms_sub,
    hms_to_hours,
    hours_to_hms,
    hp48_ticks,
    clkadj_offset,
    compute_date_offset,
    compute_time_offset,
    make_alarm_record,
    find_next_alarm,
)
from core.hp48_lists import (
    list_add,
    list_delta,
    list_geti,
    list_pos,
    list_prod,
    list_puti,
    list_rev,
    list_scale_op,
    list_seq,
    list_sort,
    list_sub,
    list_sum,
)
from core.hp48_solve import (
    numeric_root,
    poly_eval,
    poly_from_roots,
    poly_roots,
    sym_isol,
    sym_quad,
)
from core.hp48_stat import (
    col_stat_lr,
    col_stat_mean,
    col_stat_sdev,
    stat_bins,
    stat_corr,
    stat_cov,
    stat_max,
    stat_min,
    stat_predx,
    stat_predy,
    stat_tot,
    stat_var,
)
from core.hp48_io_api import HP48IOService
from core.hp48_io import (
    default_iopar,
    iopar_to_list,
    pack_transfer,
    unpack_transfer,
)
from core.hp48_library import (
    HP48PortStore,
    archive_home,
    attach_library,
    attached_library_titles,
    detach_library,
    get_attached_by_title,
    libs_list,
    parse_port_ref,
    purge_from_port,
    pvars,
    recall_from_port,
    restore_home,
    store_to_port,
)
from core.hp48_mem import (
    build_visible_env,
    crdir,
    enter_dir,
    eval_path_list,
    get_current_dir,
    home_path,
    mem_free_bytes,
    object_bytes,
    object_checksum,
    order_vars,
    pgdir,
    resolve_var,
    tvars_list,
    updir,
    vars_list,
)
from pathlib import Path
from core.hp48_state import load_hp48_state, save_hp48_state
from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Directory,
    HP48Library,
    HP48List,
    HP48Program,
    HP48String,
    _split_top_level,
    format_hp48_object,
    parse_hp48_object,
)

from core.hp48_transforms import (
    fft as vec_fft,
    ifft as vec_ifft,
    vector_cross,
    vector_dot,
    vector_norm,
)
from core.hp48_prob import (
    HP48RNG,
    comb as prob_comb,
    perm as prob_perm,
    utpc as prob_utpc,
    utpf as prob_utpf,
    utpn as prob_utpn,
    utpt as prob_utpt,
)
from core.hp48_matrix_writer import (
    HP48MatrixWriterForm,
    matrix_add,
    matrix_det,
    matrix_cnorm,
    matrix_conj,
    matrix_div,
    matrix_eigenvalues,
    matrix_eigenvectors,
    matrix_hermitian,
    matrix_identity,
    matrix_rank,
    matrix_rnorm,
    matrix_rref,
    matrix_trace,
    matrix_inv,
    matrix_mul,
    matrix_neg,
    matrix_solve,
    matrix_sub,
    matrix_transpose,
)
from core.hp48_lcd_forms import (
    HP48ModesForm,
    HP48MultilineEditForm,
    HP48SolveForm,
    HP48TriangForm,
)
from core.hp48_rpl import execute_rpl, hp48_object_type
from core.hp48_symbolic import (
    sym_def_intg,
    sym_partfrac,
    sym_sum,
    sym_to_num,
    sym_deriv,
    sym_expand,
    sym_factor,
    sym_ilaplace,
    sym_intg,
    sym_laplace,
    sym_limit,
    sym_simplify,
    sym_solve,
    sym_subst,
    sym_taylor,
)
from core.matrix_menu import get_matrix_menu_commands
from gui.xeq_registry import build_xeq_registry

_NUM_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")


class HP48Adapter:
    """Puente entre HP48GXWindow/HP48GXPreview y el motor MainWindow + PyMATH."""

    KEY_ID_MAP = {
        "r1c1": "MTH",
        "r1c2": "PRG",
        "r1c3": "CST",
        "r1c4": "VAR",
        "r1c5": "UP",
        "r1c6": "NXT",
        "r2c1": "TICK",
        "r2c2": "STO",
        "r2c3": "EVAL",
        "r2c4": "LEFT",
        "r2c5": "DOWN",
        "r2c6": "RIGHT",
        "r3c1": "SIN",
        "r3c2": "COS",
        "r3c3": "TAN",
        "r3c4": "SQRT",
        "r3c5": "Y^X",
        "r3c6": "1/X",
        "r4c1_enter": "ENTER",
        "r4c3": "+/-",
        "r4c4": "EEX",
        "r4c5": "DEL",
        "r4c6": "<-",
        "r5c1_alpha": "ALPHA",
        "r5c2": "7",
        "r5c3": "8",
        "r5c4": "9",
        "r5c5": "/",
        "r6c1_lshift": "LSHIFT",
        "r6c2": "4",
        "r6c3": "5",
        "r6c4": "6",
        "r6c5": "*",
        "r7c1_rshift": "RSHIFT",
        "r7c2": "1",
        "r7c3": "2",
        "r7c4": "3",
        "r7c5": "-",
        "r8c1_on": "ON",
        "r8c2": "0",
        "r8c3": ".",
        "r8c4": "SPC",
        "r8c5": "+",
    }

    ALPHA_CHAR_MAP = {
        "soft_A": "A", "soft_B": "B", "soft_C": "C", "soft_D": "D", "soft_E": "E", "soft_F": "F",
        "r1c1": "G", "r1c2": "H", "r1c3": "I", "r1c4": "J", "r1c5": "K", "r1c6": "L",
        "r2c1": "M", "r2c2": "N", "r2c3": "O", "r2c4": "P", "r2c5": "Q", "r2c6": "R",
        "r3c1": "S", "r3c2": "T", "r3c3": "U", "r3c4": "V", "r3c5": "W", "r3c6": "X",
        "r4c3": "Y", "r4c4": "Z",
    }

    _DIGIT_TECLAS = {
        "0": "tecla82",
        "1": "tecla72",
        "2": "tecla73",
        "3": "tecla74",
        "4": "tecla62",
        "5": "tecla63",
        "6": "tecla64",
        "7": "tecla52",
        "8": "tecla53",
        "9": "tecla54",
        ".": "tecla83",
    }

    _OP_TECLAS = {
        "-": "tecla51",
        "+": "tecla61",
        "*": "tecla71",
        "/": "tecla81",
    }

    def __init__(self, main_window, state_path=None, auto_load: bool = False):
        self.mw = main_window
        self._xeq = build_xeq_registry(main_window)
        self.active_menu = "MTH"
        self.menu_page = 0
        self.base_mode = "HEX"
        self.word_size = 64
        self.stat_xcol = 1
        self.stat_ycol = 2
        self.ppar = default_ppar()
        self.clock_offset_seconds = 0.0
        self.coord_mode = "RECT"
        self.alarms = []
        self._rpl_err_state = {"errn": 0.0, "errm": ""}
        self.lshift = False
        self.rshift = False
        self.alpha = False
        self.stack_depth = 1
        self.has_x = False
        self.extra_stack = []
        self.obj_stack = []
        self.root_dir: HP48Directory = HP48Directory()
        self.dir_path: list[str] = ["HOME"]
        self.port_store: HP48PortStore = HP48PortStore()
        self.active_lib_id: Optional[int] = None
        self.iopar: dict = default_iopar()
        self.io_buffer: bytes = b""
        self.io_service: HP48IOService = HP48IOService(self.iopar)
        self.lcd_form = None
        self.triang_mode = "dialog"
        self.cmd_line = ""
        self.cmd_cursor = 0
        self.cmd_active = False
        self.entry_mode = "IMM"
        self.cmd_history = []
        self.history_idx = -1
        self._undo_stack = []
        self._on_cmd_picker = None
        self._on_eqw = None
        self._on_pyedit = None
        self._on_chars = None
        self._on_triang = None
        self._on_mtrw = None
        self.mtrw_mode = "dialog"
        self._rng = HP48RNG()
        self._on_plot = None
        self._on_export = None
        self._on_import = None
        self._pending_output_vals = None
        self.edit_clipboard = ""
        self.insert_mode = True
        self._pre_edit_menu = "MTH"
        self._pre_edit_page = 0
        self._edit_from_stack = False
        default_state = Path(__file__).resolve().parent.parent / "config" / "hp48_state.json"
        self.state_path = str(state_path) if state_path is not None else str(default_state)
        self._auto_persist = False
        if auto_load:
            self._auto_persist = True
            self.load_state()
        self._menus = {
            "MTH": [
                "VECTR", "MATR", "CMPLX", "HYPR", "REAL", "TRIG",
                "PROB", "FFT", "IFFT", "BASE", "LIST", "",
            ],
            "LIST": [
                "\u03a3LIST", "\u03a0LIST", "\u0394LIST", "SORT", "REVLIST", "ADD",
                "LIST\u2192", "\u2192LIST", "HEAD", "TAIL", "GET", "PUT",
                "GETI", "PUTI", "POS", "SUB", "SEQ", "SIZE",
            ],
            "BASE": [
                "HEX", "DEC", "OCT", "BIN", "R\u2192B", "B\u2192R",
                "AND", "OR", "XOR", "NOT", "SL", "SR",
                "RL", "RR", "ASR", "STWS", "RCWS", "",
            ],
            "PROB": [
                "COMB", "PERM", "FACT", "RAND", "RDZ", "UTPC",
                "UTPF", "UTPN", "UTPT", "", "", "",
            ],
            "VECTR": [
                "P-R", "R-P", "DOT", "CROSS", "ABS", "V\u2192",
                "\u2192V2", "\u2192V3", "TRIANG", "ASA", "SAS", "SSS",
                "SAA", "SSA", "", "", "", "",
            ],
            "CMPLX": [
                "R\u2192C", "C\u2192R", "RE", "IM", "CONJ", "ARG",
                "ABS", "SIGN", "MAGZ", "SINZ", "COSZ", "CINV",
            ],
            "HYPR": [
                "SINH", "COSH", "TANH", "ASINH", "ACOSH", "ATANH",
            ],
            "REAL": [
                "ABS", "INT", "FRC", "RND", "MOD", "SIGN",
                "%", "%CH", "FACT", "PI", "SQRT", "1/X",
                "IP", "FP", "FLOOR", "CEIL", "MIN", "MAX",
                "%T", "\u2192Q", "\u2192Q\u03c0", "", "", "",
            ],
            "TRIG": [
                "SIN", "COS", "TAN", "ASIN", "ACOS", "ATAN",
            ],
            "MODES": [
                "DEG", "RAD", "GRAD", "FIX", "SCI", "ENG",
                "CMPLX", "DEC,", "SF", "CF", "FS?", "FC?",
                "FORM", "STD", "RECT", "CYLIN", "SPHERE", "FS?C",
                "FC?C", "RCLF", "STOF", "", "", "",
            ],
            "MEM": [
                "STO", "RCL", "VIEW", "MSTO", "MRCL", "CLEAR",
                "MLIST", "MVIEW", "MDEL", "CMLIST", "CMVIEW", "CMDEL",
                "HOME", "UPDIR", "CRDIR", "PGDIR", "PATH", "VARS",
                "ORDER", "BYTES", "MEM", "TVARS", "PURGE", "",
            ],
            "CST": [
                "CMPLX", "MTRW", "EQW", "MAGZ", "PI", "SWAP",
            ],
            "PRG": [
                "BRCH", "STACK", "EDIT", "EVAL", "DUP", "SWAP",
                "DROP", "OVER", "ROT", "PURGE", "SIZE", "HEAD",
                "TAIL", "GET", "PUT", "CLEAR", "BEEP", "TONE",
                "TYPE", "SAME", "\u2192STR", "STR\u2192", "ERRN", "ERRM",
                "ERR0", "DOERR", "KILL", "", "", "",
            ],
            "BRCH": [
                "IF", "THEN", "ELSE", "END", "FOR", "NEXT",
                "STEP", "START", "DO", "UNTIL", "WHILE", "REPEAT",
                "CASE", "IFT", "IFTE", "IFERR", "\u2192", "==",
                "!=", "AND", "OR", "NOT", "XOR", "<",
                "<=", ">", ">=",
            ],
            "I/O": [
                "EXPORT", "IMPORT", "SAVE", "LOAD", "VIEW", "BEEP",
                "SEND", "RECV", "KGET", "XMIT", "SRECV", "IOPAR",
                "ASCII", "BIN", "KERM", "XMDM", "IODLG", "OPENIO",
                "CLOSEIO", "BUFLEN", "SERVER", "FINISH", "", "",
            ],
            "EQ LIB": [
                "EQW", "TRIANG", "ASA", "SAS", "SSA", "SSS",
                "SAA", "POLY", "ROOTS", "SIMEQ", "MSOLVE", "MVIEW",
                "CONLIB", "CONST", "MES", "EQLIB", "", "",
            ],
            "STAT": [
                "Σ+", "Σ-", "CLΣ", "MEAN", "SDEV", "MEAN Y",
                "MEAN X", "SDEV X", "SDEV Y", "LR", "ΣREG", "STAT",
                "PSDEV", "VAR", "PVAR", "TOT", "MAXΣ", "MINΣ",
                "CORR", "COV", "PCOV", "PREDY", "PREDX", "BINS",
                "XCOL", "YCOL", "PREDV", "", "", "",
            ],
            "TIME": [
                "DATE", "TIME", "DATE+", "DDAYS", "HMS", "TSTR",
                "HMS+", "HMS-", "HR", "\u2192HMS", "HMS\u2192", "D-R",
                "R-D", "TICKS", "CLKADJ", "\u2192DATE", "\u2192TIME", "TEVAL",
                "STOALM", "RCLALM", "DELALM", "FINDALM", "ACK", "ACKALL",
            ],
            "SOLVE": [
                "SIMEQ", "MSOLVE", "POLY", "ROOTS", "SOLVE", "PVT",
                "MDET", "MINV", "MTRW", "MVIEW", "INTEGRAL", "DERIVADA",
                "ROOT", "PROOT", "PCOEF", "PEVAL", "ISOL", "QUAD",
            ],
            "PLOT": [
                "DRAW", "PLOT", "ROOTS", "EQW", "VIEW", "MVIEW",
                "XRNG", "YRNG", "FUNCTION", "POLAR", "PARAMETRIC", "SCATTER",
                "HISTOGRAM", "AREA", "SLOPE", "ISECT", "TRACE", "PPAR",
                "ERASE", "DIFFEQ", "SLOPEFIELD", "CONIC", "TRUTH", "BAR",
                "WIREFRAME", "PS-CONTOUR", "Y-SLICE", "GRIDMAP", "PARAMETRIC-SURFACE", "",
            ],
            "SYMBOLIC": [
                "EQW", "DERIV", "INTG", "SIMPLIFY", "EXPAND", "FACTOR",
                "SOLVE", "TAYLOR", "LIMIT", "SUBST", "SUM", "EVAL",
                "LAPLACE", "ILAPLACE", "\u2192Q", "\u2192Q\u03c0", "PARTFRAC", "\u2192NUM",
                "ISOL", "QUAD", "", "", "", "",
            ],
            "LIBRARY": [
                "MTRW", "MMENU", "CMPLX", "EQW", "STAT", "SOLVE",
                "LIBS", "ATTACH", "DETACH", "PVARS", "ARCHIVE", "RESTORE",
                "PORT0", "PORT1", "PORT2", "ATTLIBS", "", "",
            ],
            "STACK": [
                "DUP", "SWAP", "DROP", "OVER", "ROT", "PICK",
                "ROLL", "ROLLD", "DEPTH", "DUP2", "DUPN", "DROP2",
                "DROPN", "CLEAR", "", "", "", "",
            ],
            "UNITS": [
                "LENG", "AREA", "VOL", "MASS", "UTIME", "TEMP",
                "SPEED", "FORCE", "PRESS", "ENRG", "POWR", "ANGL",
                "CONVERT", "UBASE", "UVAL", "UFACT", "D-R", "R-D",
                "HR", "", "", "", "", "",
            ],
            "LENG": list(UNIT_CATEGORIES["LENG"]),
            "AREA": list(UNIT_CATEGORIES["AREA"]),
            "VOL": list(UNIT_CATEGORIES["VOL"]),
            "MASS": list(UNIT_CATEGORIES["MASS"]),
            "UTIME": list(UNIT_CATEGORIES["TIME"]),
            "TEMP": list(UNIT_CATEGORIES["TEMP"]),
            "SPEED": list(UNIT_CATEGORIES["SPEED"]),
            "FORCE": list(UNIT_CATEGORIES["FORCE"]),
            "PRESS": list(UNIT_CATEGORIES["PRESS"]),
            "ENRG": list(UNIT_CATEGORIES["ENRG"]),
            "POWR": list(UNIT_CATEGORIES["POWR"]),
            "ANGL": list(UNIT_CATEGORIES["ANGL"]),
            "EDIT": [
                "BEG", "END", "CUT←", "CUT→", "CLR", "EXIT",
                "COPY", "PASTE", "SKIP←", "SKIP→", "INS", "CANCL",
            ],
        }

    def _is_decimal_comma(self) -> bool:
        flags = getattr(self.mw, "flags", None)
        if isinstance(flags, dict):
            return bool(flags.get(51, False))
        if isinstance(flags, (list, tuple)) and len(flags) > 51:
            return bool(flags[51])
        return bool(getattr(self.mw, "decimal_comma", False))

    def _is_complex_mode(self) -> bool:
        flags = getattr(self.mw, "flags_numeric", None)
        return bool(flags and flags.get(9, False))

    @property
    def vars(self) -> dict:
        return get_current_dir(self.root_dir, self.dir_path).entries

    @vars.setter
    def vars(self, value: dict) -> None:
        get_current_dir(self.root_dir, self.dir_path).entries = dict(value)

    def _var_menu_commands(self) -> list[str]:
        items = list(getattr(self, "vars", {}).keys())
        regs = getattr(self.mw, "registers", {}) or {}
        for k in sorted(regs.keys(), key=lambda x: (0, int(x)) if isinstance(x, int) or str(x).isdigit() else (1, str(x))):
            if isinstance(k, int) or str(k).isdigit():
                items.append(f"R{int(k):02d}")
            else:
                items.append(str(k))
        pymath = self.mw.pymodules.get("PyMATH")
        mats = getattr(pymath, "matrices", None) if pymath else None
        if isinstance(mats, dict):
            for name in sorted(mats.keys()):
                items.append(str(name))
        if not items:
            return ["STO", "RCL", "MTRW", "MLIST", "VIEW", "CLEAR"]
        return items

    def _current_menu_commands(self) -> list[str]:
        if self.active_menu == "MATR":
            return get_matrix_menu_commands(self._is_complex_mode())
        if self.active_menu == "VAR":
            return self._var_menu_commands()
        if self.active_menu == "ATTLIBS":
            titles = attached_library_titles(self.port_store)
            return titles if titles else ["LIBS", "ATTACH", "PORT0", "", "", ""]
        if self.active_menu == "LIB_CMDS" and self.active_lib_id in self.port_store.attached:
            lib = self.port_store.attached[self.active_lib_id]
            return list(lib.commands.keys()) or [""]
        return self._menus.get(self.active_menu, self._menus["MTH"])

    def _page_slice(self) -> list[str]:
        cmds = self._current_menu_commands()
        if not cmds:
            return [""] * 6
        total_pages = max(1, (len(cmds) + 5) // 6)
        self.menu_page %= total_pages
        start = self.menu_page * 6
        page = cmds[start:start + 6]
        return page + [""] * (6 - len(page))

    def _insert_prg_token(self, token: str):
        prefix = " " if (self.cmd_line and not self.cmd_line.endswith(" ")) else ""
        self._insert_cmd_text(f"{prefix}{token} ")

    def _insert_cmd_text(self, text: str):
        self.cmd_active = True
        if self.insert_mode or self.cmd_cursor >= len(self.cmd_line):
            self.cmd_line = (
                self.cmd_line[:self.cmd_cursor] + text + self.cmd_line[self.cmd_cursor:]
            )
        else:
            end_ow = min(len(self.cmd_line), self.cmd_cursor + len(text))
            self.cmd_line = (
                self.cmd_line[:self.cmd_cursor] + text + self.cmd_line[end_ow:]
            )
        self.cmd_cursor += len(text)
        self.mw.refresh()

    def _toggle_cmd_sign(self):
        self.cmd_active = True
        before = self.cmd_line[:self.cmd_cursor]
        # Si estamos justo despues de E/e o en el exponente, alternar signo del exponente
        e_idx = max(before.rfind("E"), before.rfind("e"))
        last_sep = max(before.rfind(" "), before.rfind("'"))
        if e_idx > last_sep:
            pos = e_idx + 1
            if pos < len(self.cmd_line) and self.cmd_line[pos] == "-":
                self.cmd_line = self.cmd_line[:pos] + self.cmd_line[pos + 1:]
                if self.cmd_cursor > pos:
                    self.cmd_cursor -= 1
            else:
                self.cmd_line = self.cmd_line[:pos] + "-" + self.cmd_line[pos:]
                if self.cmd_cursor >= pos:
                    self.cmd_cursor += 1
        else:
            start = last_sep + 1
            if start < len(self.cmd_line) and self.cmd_line[start] == "-":
                self.cmd_line = self.cmd_line[:start] + self.cmd_line[start + 1:]
                if self.cmd_cursor > start:
                    self.cmd_cursor -= 1
            else:
                self.cmd_line = self.cmd_line[:start] + "-" + self.cmd_line[start:]
                if self.cmd_cursor >= start:
                    self.cmd_cursor += 1
        self.mw.refresh()

    def _clear_command_line(self):
        self.cmd_line = ""
        self.cmd_cursor = 0
        self.cmd_active = False
        self.history_idx = -1
        self.alpha = False
        self.entry_mode = "IMM"
        self._edit_from_stack = False
        if self.active_menu == "EDIT":
            self.active_menu = self._pre_edit_menu
            self.menu_page = self._pre_edit_page
        self.mw.refresh()

    def _sync_mw_from_obj_stack(self):
        st = self.mw.stack
        def _num(o):
            return float(o) if isinstance(o, (int, float)) else 0.0
        st.X = _num(self.obj_stack[0]) if len(self.obj_stack) > 0 else 0.0
        st.Y = _num(self.obj_stack[1]) if len(self.obj_stack) > 1 else 0.0
        st.Z = _num(self.obj_stack[2]) if len(self.obj_stack) > 2 else 0.0
        st.T = _num(self.obj_stack[3]) if len(self.obj_stack) > 3 else 0.0
        self.extra_stack = [_num(o) for o in reversed(self.obj_stack[4:])]
        self.stack_depth = max(1, min(4, len(self.obj_stack)))
        self.has_x = len(self.obj_stack) > 0

    def _push_object(self, obj, lift: bool = True):
        if lift or not self.obj_stack:
            self.obj_stack.insert(0, obj)
        else:
            self.obj_stack[0] = obj
        self._sync_mw_from_obj_stack()
        self.mw.typing = False
        self.mw.entry = ""
        self.mw.lift_enabled = True
        self.mw.refresh()

    def _push_number_to_mw(self, num_str: str, lift: bool = True):
        s = num_str.strip()
        if not s:
            return
        self._push_object(float(s), lift=lift)

    def _sync_obj_after_unary_mw(self):
        val = float(self.mw.stack.X)
        if self.obj_stack:
            self.obj_stack[0] = val
        else:
            self.obj_stack = [val]
        self._sync_mw_from_obj_stack()

    def _sync_obj_after_binary_mw(self):
        val = float(self.mw.stack.X)
        if len(self.obj_stack) >= 2:
            self.obj_stack = [val] + self.obj_stack[2:]
        else:
            self.obj_stack = [val]
        self._sync_mw_from_obj_stack()

    def _apply_binary_op(self, op: str):
        if len(self.obj_stack) >= 2 and (
            isinstance(self.obj_stack[0], HP48UnitValue) or isinstance(self.obj_stack[1], HP48UnitValue)
        ):
            x = self.obj_stack[0]
            y = self.obj_stack[1]
            if isinstance(x, (HP48UnitValue, int, float)) and isinstance(y, (HP48UnitValue, int, float)):
                try:
                    if op == "+" and isinstance(x, HP48UnitValue) and isinstance(y, HP48UnitValue):
                        res = unit_add(y, x)
                    elif op == "-" and isinstance(x, HP48UnitValue) and isinstance(y, HP48UnitValue):
                        res = unit_sub(y, x)
                    elif op == "*":
                        res = unit_mul(y, x)
                    elif op == "/":
                        res = unit_div(y, x)
                    else:
                        raise ValueError("Operacion incompatible con unidades")
                except (ValueError, ZeroDivisionError) as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if len(self.obj_stack) >= 2:
            x = self.obj_stack[0]
            y = self.obj_stack[1]
            if isinstance(x, HP48Binary) and isinstance(y, HP48Binary):
                try:
                    if op == "+":
                        res = base_add(y.value, x.value, self.word_size)
                    elif op == "-":
                        res = base_sub(y.value, x.value, self.word_size)
                    elif op == "*":
                        res = base_mul(y.value, x.value, self.word_size)
                    elif op == "/":
                        res = base_div(y.value, x.value, self.word_size)
                    else:
                        return
                except ZeroDivisionError:
                    self.mw.display.setText("Error: Divide by Zero")
                    return
                self.obj_stack = [HP48Binary(res)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if (isinstance(x, HP48Algebraic) or isinstance(y, HP48Algebraic)) and isinstance(
                x, (HP48Algebraic, int, float)
            ) and isinstance(y, (HP48Algebraic, int, float)) and op in ("+", "-", "*", "/"):
                def _alg_str(v):
                    if isinstance(v, HP48Algebraic):
                        return f"({v.expr})"
                    fv = float(v)
                    return str(int(fv)) if fv.is_integer() else str(fv)

                combined = f"{_alg_str(y)}{op}{_alg_str(x)}"
                try:
                    from core.hp48_symbolic import sym_simplify

                    res_expr = sym_simplify(combined)
                except Exception:
                    res_expr = combined
                self.obj_stack = [HP48Algebraic(res_expr)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if isinstance(x, HP48Complex) or isinstance(y, HP48Complex):
                if isinstance(x, (HP48Complex, int, float)) and isinstance(y, (HP48Complex, int, float)):
                    cx = complex(x.re, x.im) if isinstance(x, HP48Complex) else complex(float(x), 0.0)
                    cy = complex(y.re, y.im) if isinstance(y, HP48Complex) else complex(float(y), 0.0)
                    if op == "+":
                        res = cy + cx
                    elif op == "-":
                        res = cy - cx
                    elif op == "*":
                        res = cy * cx
                    elif op == "/":
                        res = cy / cx
                    else:
                        res = cy
                    self.obj_stack = [HP48Complex(res.real, res.imag)] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
            if op == "+" and isinstance(x, HP48String) and isinstance(y, HP48String):
                self.obj_stack = [HP48String(y.text + x.text)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if op == "+" and isinstance(y, HP48List):
                new_items = (y.items + x.items) if isinstance(x, HP48List) else (y.items + [x])
                self.obj_stack = [HP48List(new_items)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if op in ("-", "*", "/") and (isinstance(x, HP48List) or isinstance(y, HP48List)):
                try:
                    lres = list_scale_op(y, x, op)
                except (ValueError, ZeroDivisionError, TypeError) as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self.obj_stack = [HP48List(lres)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if isinstance(x, HP48Array) or isinstance(y, HP48Array):
                try:
                    if op == "+" and isinstance(x, HP48Array) and isinstance(y, HP48Array):
                        mres = matrix_add(y, x)
                    elif op == "-" and isinstance(x, HP48Array) and isinstance(y, HP48Array):
                        mres = matrix_sub(y, x)
                    elif op == "*":
                        mres = matrix_mul(y, x)
                    elif op == "/":
                        mres = matrix_div(y, x)
                    else:
                        raise ValueError("Operacion incompatible")
                    self.obj_stack = [mres] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                except ValueError as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                return
        self.mw.press_key(self._OP_TECLAS[op])
        self._sync_obj_after_binary_mw()

    def _exec_tokens(self, tokens: list[str], first_lift: bool):
        lift_next = first_lift
        for tok in tokens:
            obj = parse_hp48_object(tok, default_base=self.base_mode, word_size=self.word_size)
            if not isinstance(obj, str):
                self._push_object(obj, lift=lift_next)
                lift_next = True
            elif tok in self._OP_TECLAS:
                self._apply_binary_op(tok)
                lift_next = True
            else:
                self._run_cmd(tok.upper())
                lift_next = True

    def _eval_top(self):
        if not self.obj_stack:
            self.mw.refresh()
            return
        top = self.obj_stack[0]
        if isinstance(top, HP48Algebraic):
            inner_alg = top.expr.strip()
            if inner_alg.startswith("\u00ab") and inner_alg.endswith("\u00bb"):
                self.obj_stack[0] = HP48Program(inner_alg[1:-1].strip())
                self._eval_top()
                return
            self._save_undo()
            try:
                val = self._eval_expression(top.expr)
                self.obj_stack[0] = float(val)
                self._sync_mw_from_obj_stack()
            except Exception:
                self.mw.display.setText("ERROR")
                return
            self.mw.refresh()
            return
        if isinstance(top, HP48Program):
            self._save_undo()
            self.obj_stack.pop(0)
            self._sync_mw_from_obj_stack()

            rpl_stack = list(self.obj_stack)

            def _rpl_exec_cmd(tok: str) -> None:
                self.obj_stack = list(rpl_stack)
                self._sync_mw_from_obj_stack()
                if tok in self._OP_TECLAS:
                    self._apply_binary_op(tok)
                else:
                    self._run_cmd(tok.upper())
                rpl_stack[:] = self.obj_stack

            try:
                if getattr(self.mw, "pending", None) is not None:
                    self.mw.pending = None
                execute_rpl(
                    top.body,
                    rpl_stack,
                    _rpl_exec_cmd,
                    env=build_visible_env(self.root_dir, self.dir_path),
                    err_state=self._rpl_err_state,
                )
                self.obj_stack = list(rpl_stack)
                self._sync_mw_from_obj_stack()
            except Exception as exc:
                self._rpl_err_state["errn"] = float(getattr(exc, "errn", 1.0))
                self._rpl_err_state["errm"] = str(exc) or "Error"
                self.mw.pending = None
                self.mw.display.setText("ERROR")
                return
            self.mw.refresh()
            return
        self.mw.refresh()

    def _commit_command_line(self, enter_after: bool = False, eval_after: bool = False) -> bool:
        if not self.cmd_active:
            return False
        raw = self.cmd_line.strip()
        if raw:
            check_src = raw + "'" if (raw.startswith("'") and len(raw) >= 2 and not raw.endswith("'")) else raw
            if check_src.startswith(("'", "(", "[", "{", "«")):
                from core.hp48_edit import check_delimiters_balanced
                ok_bal, bal_msg = check_delimiters_balanced(check_src)
                if not ok_bal:
                    self.mw.display.setText(f"SYNTAX ERR: {bal_msg}")
                    return False
                if check_src.startswith("'") and check_src.endswith("'") and len(check_src) >= 2:
                    from core.hp48_eqw import validate_eqw_expr
                    ok_eqw, eqw_msg = validate_eqw_expr(check_src[1:-1])
                    if not ok_eqw:
                        self.mw.display.setText(f"SYNTAX ERR: {eqw_msg}")
                        return False
        self.cmd_line = ""
        self.cmd_cursor = 0
        self.cmd_active = False
        self.alpha = False
        self.entry_mode = "IMM"

        if not raw:
            self.history_idx = -1
            self.mw.refresh()
            return False

        if not self.cmd_history or self.cmd_history[-1] != raw:
            self.cmd_history.append(raw)
            if len(self.cmd_history) > 4:
                self.cmd_history.pop(0)
        self.history_idx = -1

        tokens = _split_top_level(raw)
        if not tokens:
            self.mw.refresh()
            return False

        self._save_undo()
        was_has_x = False if self._edit_from_stack else self.has_x
        self._edit_from_stack = False
        if self.active_menu == "EDIT":
            self.active_menu = self._pre_edit_menu
            self.menu_page = self._pre_edit_page

        if raw.startswith("'") and len(raw) >= 2 and not raw.endswith("'"):
            raw = raw + "'"
            tokens = [raw]
        if len(tokens) == 1:
            obj = parse_hp48_object(raw, default_base=self.base_mode, word_size=self.word_size)
            if not isinstance(obj, str):
                self._push_object(obj, lift=was_has_x)
                if eval_after:
                    self._eval_top()
                return True
            if any(ch in raw for ch in "+-*/^()"):
                try:
                    val = self._eval_expression(raw)
                    self._push_object(float(val), lift=was_has_x)
                    return True
                except Exception:
                    pass

        self._exec_tokens(tokens, first_lift=was_has_x)
        if eval_after:
            self._eval_top()
        self.mw.refresh()
        return True

    def _run_complex_unary(self, cmd: str) -> bool:
        if not (self.obj_stack and isinstance(self.obj_stack[0], HP48Complex)):
            return False
        z = complex(self.obj_stack[0].re, self.obj_stack[0].im)
        ops = {
            "SIN": cmath.sin,
            "COS": cmath.cos,
            "TAN": cmath.tan,
            "ASIN": cmath.asin,
            "ACOS": cmath.acos,
            "ATAN": cmath.atan,
            "SQRT": cmath.sqrt,
            "X^2": lambda v: v * v,
            "1/X": lambda v: 1.0 / v,
            "LN": cmath.log,
            "EXP": cmath.exp,
            "E^X": cmath.exp,
            "LOG": cmath.log10,
            "10^X": lambda v: 10.0 ** v,
            "SINH": cmath.sinh,
            "COSH": cmath.cosh,
            "TANH": cmath.tanh,
            "ASINH": cmath.asinh,
            "ACOSH": cmath.acosh,
            "ATANH": cmath.atanh,
            "CONJ": lambda v: v.conjugate(),
            "CINV": lambda v: 1.0 / v,
            "SINZ": cmath.sin,
            "COSZ": cmath.cos,
            "TANZ": cmath.tan,
            "LNZ": cmath.log,
            "EZ": cmath.exp,
        }
        scalar_ops = {
            "ABS": lambda v: float(abs(v)),
            "MAGZ": lambda v: float(abs(v)),
            "RE": lambda v: float(v.real),
            "IM": lambda v: float(v.imag),
            "ARG": lambda v: float(self._rad_to_angle(cmath.phase(v))),
        }
        if cmd == "SIGN":
            self._save_undo()
            m = abs(z)
            self.obj_stack[0] = HP48Complex(float(z.real / m), float(z.imag / m)) if m > 0 else HP48Complex(0.0, 0.0)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return True
        if cmd in scalar_ops:
            self._save_undo()
            self.obj_stack[0] = scalar_ops[cmd](z)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return True
        fn = ops.get(cmd)
        if fn is None:
            return False
        self._save_undo()
        try:
            res = fn(z)
        except Exception:
            self.mw.display.setText("ERROR")
            return True
        self.obj_stack[0] = HP48Complex(float(res.real), float(res.imag))
        self._sync_mw_from_obj_stack()
        self.mw.refresh()
        return True

    def _run_cmd(self, cmd: str):
        if cmd in ("FUNCTION", "POLAR", "PARAMETRIC", "DIFFEQ", "SLOPEFIELD", "CONIC", "TRUTH", "BAR", "SCATTER", "HISTOGRAM", "WIREFRAME", "PS-CONTOUR", "Y-SLICE", "GRIDMAP", "PARAMETRIC-SURFACE"):
            self.ppar["ptype"] = cmd
            self.vars["PPAR"] = dict(self.ppar)
            self.mw.display.setText(f"PTYPE: {cmd}")
            return
        if cmd == "XRNG" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
            self._save_undo()
            self.ppar["xmin"] = float(self.obj_stack[1])
            self.ppar["xmax"] = float(self.obj_stack[0])
            self.vars["PPAR"] = dict(self.ppar)
            self.obj_stack = self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "YRNG" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
            self._save_undo()
            self.ppar["ymin"] = float(self.obj_stack[1])
            self.ppar["ymax"] = float(self.obj_stack[0])
            self.vars["PPAR"] = dict(self.ppar)
            self.obj_stack = self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "ERASE":
            self.ppar = default_ppar()
            self.vars["PPAR"] = dict(self.ppar)
            self.mw.display.setText("PLOT ERASED")
            return
        if cmd == "PPAR":
            self._save_undo()
            p = self.ppar
            lst = HP48List([
                HP48String(p["ptype"]),
                float(p["xmin"]),
                float(p["xmax"]),
                float(p["ymin"]) if p["ymin"] is not None else 0.0,
                float(p["ymax"]) if p["ymax"] is not None else 0.0,
            ])
            self._push_object(lst, lift=bool(self.obj_stack))
            return
        if cmd == "AREA" and self.obj_stack:
            mode = getattr(self.mw, "angle_mode", "RAD")
            if len(self.obj_stack) >= 3 and isinstance(self.obj_stack[2], HP48Algebraic) and isinstance(self.obj_stack[1], (int, float)) and isinstance(self.obj_stack[0], (int, float)):
                expr = parse_plot_expr(self.obj_stack[2])
                a, b = float(self.obj_stack[1]), float(self.obj_stack[0])
                rest = self.obj_stack[3:]
            elif isinstance(self.obj_stack[0], HP48Algebraic):
                expr = parse_plot_expr(self.obj_stack[0])
                a, b = float(self.ppar["xmin"]), float(self.ppar["xmax"])
                rest = self.obj_stack[1:]
            else:
                expr = None
                rest = []
            if expr is not None:
                try:
                    val = plot_numeric_area(expr, a, b, angle_mode=mode)
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [val] + rest
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd == "SLOPE" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48Algebraic) and isinstance(self.obj_stack[0], (int, float)):
            mode = getattr(self.mw, "angle_mode", "RAD")
            expr = parse_plot_expr(self.obj_stack[1])
            try:
                val = plot_numeric_slope(expr, float(self.obj_stack[0]), angle_mode=mode)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = [val] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "ISECT" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], HP48Algebraic) and isinstance(self.obj_stack[1], HP48Algebraic):
            mode = getattr(self.mw, "angle_mode", "RAD")
            e1 = parse_plot_expr(self.obj_stack[1])
            e2 = parse_plot_expr(self.obj_stack[0])
            try:
                pts = plot_find_intersections(e1, e2, float(self.ppar["xmin"]), float(self.ppar["xmax"]), angle_mode=mode)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = [HP48List([float(v) for v in pts])] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "UFACT" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48UnitValue):
            try:
                res = unit_factor(self.obj_stack[1], self.obj_stack[0])
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = [res] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "1/X" and self.obj_stack and isinstance(self.obj_stack[0], HP48UnitValue):
            try:
                res = unit_inv(self.obj_stack[0])
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = res
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("+/-", "CHS") and self.obj_stack and isinstance(self.obj_stack[0], HP48UnitValue):
            self._save_undo()
            self.obj_stack[0] = unit_neg(self.obj_stack[0])
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "XCOL" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self.stat_xcol = max(1, int(float(self.obj_stack[0])))
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "YCOL" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self.stat_ycol = max(1, int(float(self.obj_stack[0])))
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("PSDEV", "VAR", "PVAR", "TOT", "MAXΣ", "MINΣ"):
            data_obj = None
            consume = False
            if self.obj_stack and isinstance(self.obj_stack[0], (HP48Array, HP48List)):
                data_obj = self.obj_stack[0]
                consume = True
            else:
                data_obj = self.vars.get("ΣDAT") or self.vars.get("SIGMADAT")
            if data_obj is not None:
                try:
                    fn_map = {
                        "PSDEV": lambda d: col_stat_sdev(d, population=True),
                        "VAR": lambda d: stat_var(d, population=False),
                        "PVAR": lambda d: stat_var(d, population=True),
                        "TOT": stat_tot,
                        "MAXΣ": stat_max,
                        "MINΣ": stat_min,
                    }
                    res = fn_map[cmd](data_obj)
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                if consume:
                    self.obj_stack = [res] + self.obj_stack[1:]
                else:
                    self.obj_stack = [res] + self.obj_stack
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd in ("CORR", "COV", "PCOV"):
            data_obj = None
            consume = False
            if self.obj_stack and isinstance(self.obj_stack[0], (HP48Array, HP48List)):
                data_obj = self.obj_stack[0]
                consume = True
            else:
                data_obj = self.vars.get("ΣDAT") or self.vars.get("SIGMADAT")
            if data_obj is not None:
                try:
                    if cmd == "CORR":
                        res = stat_corr(data_obj, self.stat_xcol, self.stat_ycol)
                    elif cmd == "COV":
                        res = stat_cov(data_obj, self.stat_xcol, self.stat_ycol, population=False)
                    else:
                        res = stat_cov(data_obj, self.stat_xcol, self.stat_ycol, population=True)
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                if consume:
                    self.obj_stack = [res] + self.obj_stack[1:]
                else:
                    self.obj_stack = [res] + self.obj_stack
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd in ("PREDY", "PREDV", "PREDX") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            data_obj = self.vars.get("ΣDAT") or self.vars.get("SIGMADAT")
            if data_obj is not None:
                try:
                    x_val = float(self.obj_stack[0])
                    res = (
                        stat_predx(data_obj, x_val, self.stat_xcol, self.stat_ycol)
                        if cmd == "PREDX"
                        else stat_predy(data_obj, x_val, self.stat_xcol, self.stat_ycol)
                    )
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack[0] = res
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd == "BINS" and len(self.obj_stack) >= 3:
            if all(isinstance(self.obj_stack[i], (int, float)) for i in range(3)):
                nbins = int(float(self.obj_stack[0]))
                width = float(self.obj_stack[1])
                xmin = float(self.obj_stack[2])
                if len(self.obj_stack) >= 4 and isinstance(self.obj_stack[3], (HP48Array, HP48List)):
                    data_obj = self.obj_stack[3]
                    rest = self.obj_stack[4:]
                else:
                    data_obj = self.vars.get("ΣDAT") or self.vars.get("SIGMADAT")
                    rest = self.obj_stack[3:]
                if data_obj is not None:
                    try:
                        counts, outl = stat_bins(data_obj, xmin, width, nbins, col=self.stat_xcol)
                    except Exception as exc:
                        self.mw.display.setText(f"ERR: {exc}")
                        return
                    self._save_undo()
                    self.obj_stack = [HP48List(outl), HP48List(counts)] + rest
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
        if cmd in ("MEAN", "SDEV", "LR") and (
            not self.obj_stack or not isinstance(self.obj_stack[0], (HP48Array, HP48List))
        ):
            data_obj = self.vars.get("ΣDAT") or self.vars.get("SIGMADAT")
            if data_obj is not None:
                try:
                    self._save_undo()
                    if cmd == "MEAN":
                        res = col_stat_mean(data_obj)
                        self.obj_stack = [res] + self.obj_stack
                    elif cmd == "SDEV":
                        res = col_stat_sdev(data_obj, population=False)
                        self.obj_stack = [res] + self.obj_stack
                    else:
                        a, b = col_stat_lr(data_obj, self.stat_xcol, self.stat_ycol)
                        self.obj_stack = [b, a] + self.obj_stack
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
        if cmd == "PROOT" and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            arr = self.obj_stack[0]
            coeffs = arr.rows[0] if (arr.rows and isinstance(arr.rows[0], list)) else arr.rows
            try:
                roots = poly_roots(coeffs)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = HP48Array(roots)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "PCOEF" and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            arr = self.obj_stack[0]
            roots = arr.rows[0] if (arr.rows and isinstance(arr.rows[0], list)) else arr.rows
            try:
                coeffs = poly_from_roots(roots)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = HP48Array(coeffs)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "PEVAL" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48Array):
            arr = self.obj_stack[1]
            coeffs = arr.rows[0] if (arr.rows and isinstance(arr.rows[0], list)) else arr.rows
            try:
                res = poly_eval(coeffs, self.obj_stack[0])
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = [res] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "ROOT" and len(self.obj_stack) >= 3 and isinstance(self.obj_stack[2], HP48Algebraic):
            guess_o, var_o, expr_o = self.obj_stack[0], self.obj_stack[1], self.obj_stack[2]
            if isinstance(guess_o, (int, float)) or isinstance(guess_o, (HP48Array, HP48List)):
                var_name = var_o.expr.strip() if isinstance(var_o, HP48Algebraic) else str(var_o).strip()
                g = (
                    list(guess_o.rows if isinstance(guess_o, HP48Array) else guess_o.items)
                    if isinstance(guess_o, (HP48Array, HP48List))
                    else float(guess_o)
                )
                try:
                    root_val = numeric_root(expr_o.expr, var_name, g)
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [root_val] + self.obj_stack[3:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd in ("ISOL", "QUAD") and self.obj_stack:
            if len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48Algebraic):
                var_o = self.obj_stack[0]
                var_name = var_o.expr.strip() if isinstance(var_o, HP48Algebraic) else str(var_o).strip()
                expr_str = self.obj_stack[1].expr
                rest = self.obj_stack[2:]
            elif isinstance(self.obj_stack[0], HP48Algebraic):
                var_name = "X"
                expr_str = self.obj_stack[0].expr
                rest = self.obj_stack[1:]
            else:
                expr_str = None
                rest = []
            if expr_str is not None:
                try:
                    sols = sym_isol(expr_str, var_name) if cmd == "ISOL" else sym_quad(expr_str, var_name)
                    out_obj = HP48Algebraic(sols[0]) if len(sols) == 1 else HP48List([HP48Algebraic(s) for s in sols])
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [out_obj] + rest
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd in ("LIST\u2192", "LIST->") and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            self._save_undo()
            items = list(self.obj_stack[0].items)
            rest = self.obj_stack[1:]
            self.obj_stack = [float(len(items))] + list(reversed(items)) + rest
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192LIST", "->LIST") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            n = int(float(self.obj_stack[0]))
            if n >= 0 and len(self.obj_stack) >= n + 1:
                self._save_undo()
                elems = list(reversed(self.obj_stack[1:n + 1]))
                self.obj_stack = [HP48List(elems)] + self.obj_stack[n + 1:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "SORT" and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            self._save_undo()
            self.obj_stack[0] = HP48List(list_sort(self.obj_stack[0].items))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "REVLIST" and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            self._save_undo()
            self.obj_stack[0] = HP48List(list_rev(self.obj_stack[0].items))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u03a3LIST", "SLIST") and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            try:
                res = list_sum(self.obj_stack[0].items)
            except (ValueError, TypeError) as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = res
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u03a0LIST", "PLIST") and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            try:
                res = list_prod(self.obj_stack[0].items)
            except (ValueError, TypeError) as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = res
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u0394LIST", "DLIST") and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            try:
                res = list_delta(self.obj_stack[0].items)
            except (ValueError, TypeError) as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = HP48List(res)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "ADD" and len(self.obj_stack) >= 2:
            x, y = self.obj_stack[0], self.obj_stack[1]
            if isinstance(x, HP48List) or isinstance(y, HP48List):
                try:
                    res = list_add(y, x)
                except (ValueError, TypeError) as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [HP48List(res)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "POS" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48List):
            self._save_undo()
            idx_pos = list_pos(self.obj_stack[1].items, self.obj_stack[0])
            self.obj_stack = [idx_pos] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "SUB" and len(self.obj_stack) >= 3:
            end_o, start_o, seq_o = self.obj_stack[0], self.obj_stack[1], self.obj_stack[2]
            if isinstance(end_o, (int, float)) and isinstance(start_o, (int, float)):
                if isinstance(seq_o, HP48List):
                    self._save_undo()
                    sub = list_sub(seq_o.items, int(start_o), int(end_o))
                    self.obj_stack = [HP48List(sub)] + self.obj_stack[3:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                if isinstance(seq_o, HP48String):
                    self._save_undo()
                    sub = list_sub(seq_o.text, int(start_o), int(end_o))
                    self.obj_stack = [HP48String(sub)] + self.obj_stack[3:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
        if cmd == "GETI" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48List) and isinstance(self.obj_stack[0], (int, float)):
            try:
                val, next_i = list_geti(self.obj_stack[1].items, int(self.obj_stack[0]))
            except (ValueError, IndexError) as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = [val, next_i, self.obj_stack[1]] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "PUTI" and len(self.obj_stack) >= 3 and isinstance(self.obj_stack[2], HP48List) and isinstance(self.obj_stack[1], (int, float)):
            try:
                new_items, next_i = list_puti(self.obj_stack[2].items, int(self.obj_stack[1]), self.obj_stack[0])
            except (ValueError, IndexError) as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = [next_i, HP48List(new_items)] + self.obj_stack[3:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "SEQ" and len(self.obj_stack) >= 5:
            step_o, end_o, start_o, var_o, expr_o = (
                self.obj_stack[0],
                self.obj_stack[1],
                self.obj_stack[2],
                self.obj_stack[3],
                self.obj_stack[4],
            )
            if isinstance(step_o, (int, float)) and isinstance(end_o, (int, float)) and isinstance(start_o, (int, float)):
                var_name = var_o.expr.strip() if isinstance(var_o, HP48Algebraic) else str(var_o).strip()
                try:
                    seq_items = list_seq(expr_o, var_name, float(start_o), float(end_o), float(step_o))
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [HP48List(seq_items)] + self.obj_stack[5:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "DATE":
            self._save_undo()
            dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
            sim_now = _dt.datetime.now() + _dt.timedelta(seconds=self.clock_offset_seconds)
            self._push_object(current_hp48_date(dmy=dmy, now=sim_now), lift=bool(self.obj_stack))
            return
        if cmd == "TIME":
            self._save_undo()
            sim_now = _dt.datetime.now() + _dt.timedelta(seconds=self.clock_offset_seconds)
            self._push_object(current_hp48_time(now=sim_now), lift=bool(self.obj_stack))
            return
        if cmd == "TICKS":
            self._save_undo()
            self._push_object(float(hp48_ticks(self.clock_offset_seconds)), lift=bool(self.obj_stack))
            return
        if cmd == "CLKADJ" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self._save_undo()
            self.clock_offset_seconds += clkadj_offset(float(self.obj_stack[0]))
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192DATE", "->DATE") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
            try:
                self.clock_offset_seconds = compute_date_offset(float(self.obj_stack[0]), dmy=dmy, current_offset=self.clock_offset_seconds)
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192TIME", "->TIME") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            try:
                self.clock_offset_seconds = compute_time_offset(float(self.obj_stack[0]), current_offset=self.clock_offset_seconds)
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "TEVAL" and self.obj_stack:
            t0 = _time.perf_counter()
            self._eval_top()
            dt_s = _time.perf_counter() - t0
            self._push_object(float(dt_s), lift=bool(self.obj_stack))
            self.mw.display.setText(f"TEVAL: {dt_s:.6g} s")
            return
        if cmd == "STOALM" and self.obj_stack:
            dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
            top = self.obj_stack[0]
            try:
                if isinstance(top, HP48List) and len(top.items) >= 2:
                    d_v = float(top.items[0])
                    t_v = float(top.items[1])
                    act = top.items[2] if len(top.items) >= 3 else ""
                    rep = float(top.items[3]) if len(top.items) >= 4 else 0.0
                    alm = make_alarm_record(d_v, t_v, act, rep, dmy=dmy)
                    self._save_undo()
                    self.alarms.append(alm)
                    self.obj_stack[0] = float(len(self.alarms))
                elif len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
                    alm = make_alarm_record(float(self.obj_stack[1]), float(self.obj_stack[0]), "", 0.0, dmy=dmy)
                    self._save_undo()
                    self.alarms.append(alm)
                    self.obj_stack = [float(len(self.alarms))] + self.obj_stack[2:]
                else:
                    return
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "RCLALM" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            idx = int(round(float(self.obj_stack[0])))
            if not (1 <= idx <= len(self.alarms)):
                self.mw.display.setText("ERR: Bad Alarm Index")
                return
            a = self.alarms[idx - 1]
            self._save_undo()
            self.obj_stack[0] = HP48List([a["date"], a["time"], a["action"], a["repeat"]])
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "DELALM" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            idx = int(round(float(self.obj_stack[0])))
            self._save_undo()
            if idx == 0:
                self.alarms.clear()
            elif 1 <= idx <= len(self.alarms):
                self.alarms.pop(idx - 1)
            else:
                self.mw.display.setText("ERR: Bad Alarm Index")
                return
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "FINDALM":
            dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
            found = find_next_alarm(self.alarms, dmy=dmy)
            self._save_undo()
            if found is None:
                self._push_object(0.0, lift=bool(self.obj_stack))
            else:
                idx, a = found
                self._push_object(HP48List([a["date"], a["time"], a["action"], a["repeat"]]), lift=bool(self.obj_stack))
                self._push_object(float(idx), lift=True)
            return
        if cmd == "ACK":
            for a in self.alarms:
                if not a.get("ack"):
                    a["ack"] = True
                    break
            self.mw.display.setText("ALARM ACK")
            return
        if cmd == "ACKALL":
            for a in self.alarms:
                a["ack"] = True
            self.mw.display.setText("ALL ALARMS ACK")
            return
        if cmd == "DATE+" and len(self.obj_stack) >= 2:
            x, y = self.obj_stack[0], self.obj_stack[1]
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
                try:
                    res = date_add(float(y), float(x), dmy=dmy)
                except ValueError as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "DDAYS" and len(self.obj_stack) >= 2:
            x, y = self.obj_stack[0], self.obj_stack[1]
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
                try:
                    res = ddays(float(y), float(x), dmy=dmy)
                except ValueError as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "TSTR" and len(self.obj_stack) >= 2:
            x, y = self.obj_stack[0], self.obj_stack[1]
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                dmy = bool(getattr(self.mw, "flags", {}).get(42, False))
                am_pm = bool(getattr(self.mw, "flags", {}).get(41, False))
                try:
                    s = format_tstr(float(y), float(x), dmy=dmy, am_pm=am_pm)
                except ValueError as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
                self._save_undo()
                self.obj_stack = [HP48String(s)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd in ("\u2192HMS", "->HMS", "HMS") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self._save_undo()
            self.obj_stack[0] = hours_to_hms(float(self.obj_stack[0]))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("HMS\u2192", "HMS->", "HR") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self._save_undo()
            self.obj_stack[0] = hms_to_hours(float(self.obj_stack[0]))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("HMS+", "HMS-") and len(self.obj_stack) >= 2:
            x, y = self.obj_stack[0], self.obj_stack[1]
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                self._save_undo()
                res = hms_add(float(y), float(x)) if cmd == "HMS+" else hms_sub(float(y), float(x))
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd in ("\u2192Q", "->Q") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            try:
                q_str = real_to_fraction_str(float(self.obj_stack[0]))
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = HP48Algebraic(q_str)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192Q\u03c0", "->QPI") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            try:
                qp_str = real_to_pi_fraction_str(float(self.obj_stack[0]))
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return
            self._save_undo()
            self.obj_stack[0] = HP48Algebraic(qp_str)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("HEX", "DEC", "OCT", "BIN"):
            self.base_mode = cmd
            self.mw.refresh()
            return
        if cmd == "RCWS":
            self._save_undo()
            self._push_object(float(self.word_size), lift=bool(self.obj_stack))
            return
        if cmd == "STWS" and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, (int, float, HP48Binary)):
                self._save_undo()
                ws_val = top0.value if isinstance(top0, HP48Binary) else int(float(top0))
                self.word_size = clamp_word_size(ws_val)
                self.obj_stack = self.obj_stack[1:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd in ("R\u2192B", "R->B") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self._save_undo()
            self.obj_stack[0] = HP48Binary(real_to_binary(float(self.obj_stack[0]), self.word_size))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("B\u2192R", "B->R") and self.obj_stack and isinstance(self.obj_stack[0], HP48Binary):
            self._save_undo()
            self.obj_stack[0] = binary_to_real(self.obj_stack[0].value, self.word_size)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("AND", "OR", "XOR"):
            if len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], HP48Binary) and isinstance(self.obj_stack[1], HP48Binary):
                self._save_undo()
                fn = {"AND": base_and, "OR": base_or, "XOR": base_xor}[cmd]
                res = fn(self.obj_stack[1].value, self.obj_stack[0].value, self.word_size)
                self.obj_stack = [HP48Binary(res)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd in ("NOT", "SL", "SR", "SLB", "SRB", "RL", "RR", "ASR") and self.obj_stack and isinstance(self.obj_stack[0], HP48Binary):
            self._save_undo()
            fn = {
                "NOT": base_not,
                "SL": base_sl,
                "SR": base_sr,
                "SLB": base_slb,
                "SRB": base_srb,
                "RL": base_rl,
                "RR": base_rr,
                "ASR": base_asr,
            }[cmd]
            self.obj_stack[0] = HP48Binary(fn(self.obj_stack[0].value, self.word_size))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("R\u2192C", "R->C"):
            if len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
                self._save_undo()
                im = float(self.obj_stack[0])
                re = float(self.obj_stack[1])
                self.obj_stack = [HP48Complex(re, im)] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd in ("C\u2192R", "C->R") and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, HP48Complex):
                self._save_undo()
                self.obj_stack = [float(top0.im), float(top0.re)] + self.obj_stack[1:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if isinstance(top0, (int, float)):
                self._save_undo()
                self.obj_stack = [0.0, float(top0)] + self.obj_stack[1:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
        if cmd in ("RE", "IM", "CONJ", "ARG") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            x = float(self.obj_stack[0])
            self._save_undo()
            if cmd in ("RE", "CONJ"):
                self.obj_stack[0] = x
            elif cmd == "IM":
                self.obj_stack[0] = 0.0
            else:
                self.obj_stack[0] = 0.0 if x >= 0 else float(self._rad_to_angle(math.pi))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "Y^X" and len(self.obj_stack) >= 2 and (
            isinstance(self.obj_stack[0], HP48Complex) or isinstance(self.obj_stack[1], HP48Complex)
        ):
            self._save_undo()
            a, b = self.obj_stack[0], self.obj_stack[1]
            cx = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
            cy = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
            try:
                res = cy ** cx
            except Exception:
                self.mw.display.setText("ERROR")
                return
            self.obj_stack = [HP48Complex(float(res.real), float(res.imag))] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "RAND":
            self._save_undo()
            self._push_object(self._rng.rand(), lift=bool(self.obj_stack or self.has_x))
            return
        if cmd == "RDZ" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            self._rng.rdz(float(self.obj_stack[0]))
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("COMB", "PERM") and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
            try:
                fn = prob_comb if cmd == "COMB" else prob_perm
                res = fn(float(self.obj_stack[1]), float(self.obj_stack[0]))
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd in ("UTPC", "UTPT") and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
            try:
                fn = prob_utpc if cmd == "UTPC" else prob_utpt
                res = fn(float(self.obj_stack[1]), float(self.obj_stack[0]))
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd in ("UTPN", "UTPF") and len(self.obj_stack) >= 3 and all(isinstance(self.obj_stack[k], (int, float)) for k in range(3)):
            try:
                fn = prob_utpn if cmd == "UTPN" else prob_utpf
                res = fn(float(self.obj_stack[2]), float(self.obj_stack[1]), float(self.obj_stack[0]))
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[3:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd == "STAT":
            st = getattr(self.mw, "stats", None)
            if st is not None and getattr(st, "n", 0) > 0:
                mx = st.sum_x / st.n
                my = st.sum_y / st.n
                self.mw.display.setText(f"N={st.n} Xm={mx:.4g} Ym={my:.4g}")
            else:
                self.mw.display.setText("STAT: N=0")
            return
        if cmd == "RND" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            digs = int(getattr(self.mw, "display_digits", 4))
            self._save_undo()
            self.mw.stack.lastx = float(self.obj_stack[0])
            self.obj_stack[0] = float(round(float(self.obj_stack[0]), digs))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "SQRT" and self.obj_stack and isinstance(self.obj_stack[0], (int, float)) and float(self.obj_stack[0]) < 0 and self._is_complex_mode():
            self._save_undo()
            x = float(self.obj_stack[0])
            self.mw.stack.lastx = x
            self.obj_stack[0] = HP48Complex(0.0, math.sqrt(-x))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("IP", "FP", "FLOOR", "CEIL") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            x = float(self.obj_stack[0])
            self._save_undo()
            self.mw.stack.lastx = x
            if cmd == "IP":
                res = float(math.trunc(x))
            elif cmd == "FP":
                res = float(x - math.trunc(x))
            elif cmd == "FLOOR":
                res = float(math.floor(x))
            else:
                res = float(math.ceil(x))
            self.obj_stack[0] = res
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("MOD", "%", "%CH", "%T", "MIN", "MAX", "Y^X") and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (int, float)) and isinstance(self.obj_stack[1], (int, float)):
            x = float(self.obj_stack[0])
            y = float(self.obj_stack[1])
            try:
                if cmd == "MOD":
                    if x == 0.0:
                        raise ZeroDivisionError
                    res = float(y % x)
                elif cmd == "%":
                    res = float(y * x / 100.0)
                elif cmd == "%CH":
                    if y == 0.0:
                        raise ZeroDivisionError
                    res = float((x - y) / y * 100.0)
                elif cmd == "%T":
                    if y == 0.0:
                        raise ZeroDivisionError
                    res = float(100.0 * x / y)
                elif cmd == "MIN":
                    res = float(min(y, x))
                elif cmd == "MAX":
                    res = float(max(y, x))
                else:
                    res = float(y ** x)
            except Exception:
                self.mw.display.setText("ERROR")
                return
            self._save_undo()
            self.mw.stack.lastx = x
            self.obj_stack = [res] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "ABS" and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            self._save_undo()
            self._push_object(vector_norm(self.obj_stack[0]), lift=False)
            return
        if cmd in ("DOT", "CROSS") and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], HP48Array) and isinstance(self.obj_stack[1], HP48Array):
            try:
                res = vector_dot(self.obj_stack[1], self.obj_stack[0]) if cmd == "DOT" else vector_cross(self.obj_stack[1], self.obj_stack[0])
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd in ("V\u2192", "V->") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            arr = self.obj_stack[0]
            elems = list(arr.rows[0]) if (arr.rows and isinstance(arr.rows[0], list) and len(arr.rows) == 1) else [v for r in arr.rows for v in (r if isinstance(r, list) else [r])]
            self._save_undo()
            self.obj_stack = list(reversed(elems)) + self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192V2", "->V2") and len(self.obj_stack) >= 2:
            self._save_undo()
            self.obj_stack = [HP48Array([self.obj_stack[1], self.obj_stack[0]])] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192V3", "->V3") and len(self.obj_stack) >= 3:
            self._save_undo()
            self.obj_stack = [HP48Array([self.obj_stack[2], self.obj_stack[1], self.obj_stack[0]])] + self.obj_stack[3:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("FFT", "IFFT") and self.obj_stack and isinstance(self.obj_stack[0], (HP48Array, HP48List)):
            try:
                res = vec_fft(self.obj_stack[0]) if cmd == "FFT" else vec_ifft(self.obj_stack[0])
                self._save_undo()
                self._push_object(res, lift=False)
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd in ("LAPLACE", "ILAPLACE") and self.obj_stack and isinstance(self.obj_stack[0], HP48Algebraic):
            try:
                res_expr = sym_laplace(self.obj_stack[0].expr) if cmd == "LAPLACE" else sym_ilaplace(self.obj_stack[0].expr)
                self._save_undo()
                self._push_object(HP48Algebraic(res_expr), lift=False)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd == "BEG":
            self.cmd_cursor = 0
            self.mw.refresh()
            return
        if cmd == "END":
            self.cmd_cursor = len(self.cmd_line)
            self.mw.refresh()
            return
        if cmd == "CUT\u2190":
            self.edit_clipboard = self.cmd_line[:self.cmd_cursor]
            self.cmd_line = self.cmd_line[self.cmd_cursor:]
            self.cmd_cursor = 0
            self.mw.refresh()
            return
        if cmd == "CUT\u2192":
            self.edit_clipboard = self.cmd_line[self.cmd_cursor:]
            self.cmd_line = self.cmd_line[:self.cmd_cursor]
            self.mw.refresh()
            return
        if cmd == "CLR":
            self.edit_clipboard = self.cmd_line
            self.cmd_line = ""
            self.cmd_cursor = 0
            self.mw.refresh()
            return
        if cmd == "EXIT":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            else:
                self._edit_from_stack = False
                if self.active_menu == "EDIT":
                    self.active_menu = self._pre_edit_menu
                    self.menu_page = self._pre_edit_page
                self.mw.refresh()
            return
        if cmd == "COPY":
            self.edit_clipboard = self.cmd_line
            self.mw.refresh()
            return
        if cmd == "PASTE":
            if self.edit_clipboard:
                self._insert_cmd_text(self.edit_clipboard)
            return
        if cmd == "SKIP\u2190":
            pos = self.cmd_cursor
            while pos > 0 and self.cmd_line[pos - 1].isspace():
                pos -= 1
            while pos > 0 and not self.cmd_line[pos - 1].isspace():
                pos -= 1
            self.cmd_cursor = pos
            self.mw.refresh()
            return
        if cmd == "SKIP\u2192":
            pos = self.cmd_cursor
            n = len(self.cmd_line)
            while pos < n and self.cmd_line[pos].isspace():
                pos += 1
            while pos < n and not self.cmd_line[pos].isspace():
                pos += 1
            self.cmd_cursor = pos
            self.mw.refresh()
            return
        if cmd == "INS":
            self.insert_mode = not self.insert_mode
            self.mw.refresh()
            return
        if cmd == "CANCL":
            self._clear_command_line()
            return
        if cmd == "EQW":
            self._open_eqw()
            return
        if cmd == "PYEDIT":
            self._open_pyedit()
            return
        if cmd in ("PLOT", "DRAW"):
            initial = parse_plot_expr(self.obj_stack[0]) if self.obj_stack else ""
            if callable(self._on_plot):
                res = self._on_plot(initial)
                if isinstance(res, list) and res:
                    self._save_undo()
                    self._push_object(HP48List([float(v) for v in res]), lift=True)
                    self.mw.refresh()
            return
        if cmd == "EXPORT":
            if not self.obj_stack:
                self.mw.display.setText("EMPTY STACK")
                return
            if callable(self._on_export):
                self._on_export(self.obj_stack[0])
            self.mw.refresh()
            return

        if cmd == "IMPORT":
            if callable(self._on_import):
                obj = self._on_import()
                if obj is not None:
                    self._save_undo()
                    self._push_object(obj, lift=True)
            self.mw.refresh()
            return

        if cmd == "IOPAR":
            self._save_undo()
            self._push_object(HP48List(iopar_to_list(self.iopar)), lift=True)
            return

        if cmd in ("ASCII", "BIN"):
            self.iopar["transfer_mode"] = cmd
            self.mw.display.setText(f"IO MODE: {cmd}")
            return

        if cmd == "KERM":
            self.iopar["protocol"] = "KERMIT"
            self.mw.display.setText("IO PROTO: KERMIT")
            return

        if cmd == "XMDM":
            self.iopar["protocol"] = "XMODEM"
            self.mw.display.setText("IO PROTO: XMODEM")
            return

        if cmd == "SEND" and self.obj_stack:
            try:
                angle = getattr(self.mw, "angle_mode", "DEG")
                res = self.io_service.send_object("STACK", self.obj_stack[0], angle_mode=angle)
                if not res.ok:
                    raise IOError(res.error)
                self.io_buffer = self.io_service.last_frame
                self._save_undo()
                self.obj_stack.pop(0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd in ("RECV", "KGET"):
            try:
                if self.io_service.buflen() == 0 and not self.io_service.last_frame and not self.io_buffer:
                    self.mw.display.setText("ERR: Empty I/O Buffer")
                    return
                if self.io_service.buflen() == 0 and self.io_buffer and not self.io_service.last_frame:
                    self.io_service.last_frame = self.io_buffer
                _, obj, _, _ = self.io_service.receive_object()
                self._save_undo()
                self._push_object(obj, lift=True)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "XMIT" and self.obj_stack:
            raw = self.obj_stack[0].text if isinstance(self.obj_stack[0], HP48String) else str(self.obj_stack[0])
            self.io_service.xmit(raw)
            self.io_buffer = raw.encode("utf-8")
            self._save_undo()
            self.obj_stack[0] = 1.0
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return

        if cmd == "SRECV" and self.obj_stack:
            n = max(0, int(float(self.obj_stack[0])))
            txt = self.io_service.srecv(n)
            self.io_buffer = self.io_buffer[n:]
            self._save_undo()
            self.obj_stack[0] = HP48String(txt)
            self._push_object(1.0, lift=True)
            return

        if cmd == "OPENIO":
            try:
                self.io_service.open_io()
                self.mw.display.setText("IO OPEN")
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "CLOSEIO":
            self.io_service.close_io()
            self.mw.display.setText("IO CLOSED")
            return

        if cmd == "BUFLEN":
            n = self.io_service.buflen()
            self._save_undo()
            self._push_object(float(n), lift=True)
            self._push_object(1.0 if n > 0 else 0.0, lift=True)
            return

        if cmd == "SERVER":
            try:
                angle = getattr(self.mw, "angle_mode", "DEG")
                status = self.io_service.server_handle_once(self.vars, angle_mode=angle)
                self.mw.display.setText(f"SERVER: {status}")
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "FINISH":
            self.io_service.send_finish()
            self.mw.display.setText("FINISH")
            return

        if cmd == "IODLG":
            from gui.hp48_io_dialog import HP48IODialog

            dlg = HP48IODialog(self.iopar, parent=self.mw)
            if dlg.exec():
                self.iopar.update(dlg.get_iopar())
                self.mw.refresh()
            return

        if cmd == "TYPE" and self.obj_stack:
            self._save_undo()
            self.obj_stack[0] = hp48_object_type(self.obj_stack[0])
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "SAME" and len(self.obj_stack) >= 2:
            self._save_undo()
            b, a = self.obj_stack[0], self.obj_stack[1]
            self.obj_stack = [1.0 if (type(a) is type(b) and a == b) else 0.0] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("\u2192STR", "->STR") and self.obj_stack:
            self._save_undo()
            self.obj_stack[0] = HP48String(format_hp48_object(self.obj_stack[0], lambda v: f"{v:g}"))
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("STR\u2192", "STR->") and self.obj_stack:
            self._save_undo()
            raw = self.obj_stack[0].text if isinstance(self.obj_stack[0], HP48String) else str(self.obj_stack[0])
            self.obj_stack[0] = parse_hp48_object(raw)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "ERRN":
            self._save_undo()
            self._push_object(float(self._rpl_err_state.get("errn", 0.0)), lift=True)
            self.mw.refresh()
            return
        if cmd == "ERRM":
            self._save_undo()
            self._push_object(HP48String(str(self._rpl_err_state.get("errm", ""))), lift=True)
            self.mw.refresh()
            return
        if cmd == "ERR0":
            self._rpl_err_state["errn"] = 0.0
            self._rpl_err_state["errm"] = ""
            self.mw.refresh()
            return
        if cmd == "DOERR" and self.obj_stack:
            self._save_undo()
            arg = self.obj_stack.pop(0)
            if isinstance(arg, HP48String):
                self._rpl_err_state["errn"] = 1.0
                self._rpl_err_state["errm"] = arg.text
            elif isinstance(arg, (int, float)):
                self._rpl_err_state["errn"] = float(arg)
                self._rpl_err_state["errm"] = f"User Error #{int(arg)}"
            else:
                self._rpl_err_state["errn"] = 1.0
                self._rpl_err_state["errm"] = str(arg)
            self._sync_mw_from_obj_stack()
            self.mw.display.setText("ERROR")
            return
        if cmd == "KILL":
            self.cmd_active = False
            self.cmd_line = ""
            self.mw.refresh()
            return
        if cmd == "BRCH":
            self.active_menu = "BRCH"
            self.menu_page = 0
            self.mw.refresh()
            return

        if cmd in (
            "IF", "THEN", "ELSE", "END", "FOR", "NEXT",
            "STEP", "START", "DO", "UNTIL", "WHILE", "REPEAT",
            "CASE", "IFT", "IFTE", "IFERR", "\u2192", "==",
            "!=", "AND", "OR", "NOT", "XOR", "<",
            "<=", ">", ">=",
        ):
            self._insert_cmd_text(f"{cmd} ")
            self.mw.refresh()
            return

        # Operaciones simbolicas (SymPy)
        if cmd in ("SIMPLIFY", "EXPAND", "FACTOR") and self.obj_stack and isinstance(self.obj_stack[0], HP48Algebraic):
            fn = {"SIMPLIFY": sym_simplify, "EXPAND": sym_expand, "FACTOR": sym_factor}[cmd]
            try:
                self._save_undo()
                res = fn(self.obj_stack[0].expr)
                self._push_object(HP48Algebraic(res), lift=False)
                self.mw.refresh()
            except Exception:
                self.mw.display.setText("ERROR")
            return

        if cmd == "INTG" and len(self.obj_stack) >= 3:
            def _to_expr_str(o):
                if isinstance(o, HP48Algebraic):
                    return o.expr
                fv = float(o)
                return str(int(fv)) if fv.is_integer() else str(fv)

            if (
                len(self.obj_stack) >= 4
                and isinstance(self.obj_stack[3], HP48Algebraic)
                and isinstance(self.obj_stack[2], HP48Algebraic)
                and self.obj_stack[2].expr.strip().isidentifier()
            ):
                try:
                    res = sym_def_intg(
                        self.obj_stack[3].expr,
                        self.obj_stack[2].expr.strip(),
                        _to_expr_str(self.obj_stack[1]),
                        _to_expr_str(self.obj_stack[0]),
                    )
                    parsed = parse_hp48_object(res)
                    out = parsed if not isinstance(parsed, str) else HP48Algebraic(res)
                    self._save_undo()
                    self.obj_stack = [out] + self.obj_stack[4:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                except Exception:
                    self.mw.display.setText("ERROR")
                    return
            if isinstance(self.obj_stack[2], HP48Algebraic) and isinstance(
                self.obj_stack[0], (int, float, HP48Algebraic)
            ) and isinstance(self.obj_stack[1], (int, float, HP48Algebraic)):
                try:
                    res = sym_def_intg(
                        self.obj_stack[2].expr,
                        "X",
                        _to_expr_str(self.obj_stack[1]),
                        _to_expr_str(self.obj_stack[0]),
                    )
                    parsed = parse_hp48_object(res)
                    out = parsed if not isinstance(parsed, str) else HP48Algebraic(res)
                    self._save_undo()
                    self.obj_stack = [out] + self.obj_stack[3:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                except Exception:
                    self.mw.display.setText("ERROR")
                    return

        if cmd in ("DERIV", "INTG") and self.obj_stack:
            fn = sym_deriv if cmd == "DERIV" else sym_intg
            try:
                if (
                    len(self.obj_stack) >= 2
                    and isinstance(self.obj_stack[1], HP48Algebraic)
                    and isinstance(self.obj_stack[0], (HP48Algebraic, str))
                    and str(self.obj_stack[0].expr if isinstance(self.obj_stack[0], HP48Algebraic) else self.obj_stack[0]).strip().isalpha()
                ):
                    var = str(self.obj_stack[0].expr if isinstance(self.obj_stack[0], HP48Algebraic) else self.obj_stack[0]).strip()
                    expr = self.obj_stack[1].expr
                    self._save_undo()
                    self.obj_stack = [HP48Algebraic(fn(expr, var))] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                if isinstance(self.obj_stack[0], HP48Algebraic):
                    self._save_undo()
                    res = fn(self.obj_stack[0].expr, "X")
                    self._push_object(HP48Algebraic(res), lift=False)
                    self.mw.refresh()
                    return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd == "TAYLOR" and self.obj_stack:
            try:
                if len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48Algebraic) and isinstance(self.obj_stack[0], (int, float)):
                    order = int(self.obj_stack[0])
                    expr = self.obj_stack[1].expr
                    self._save_undo()
                    self.obj_stack = [HP48Algebraic(sym_taylor(expr, "X", "0", order))] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                if isinstance(self.obj_stack[0], HP48Algebraic):
                    self._save_undo()
                    self._push_object(HP48Algebraic(sym_taylor(self.obj_stack[0].expr, "X", "0", 5)), lift=False)
                    self.mw.refresh()
                    return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd == "LIMIT" and self.obj_stack:
            try:
                if len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48Algebraic):
                    pt_obj = self.obj_stack[0]
                    pt = pt_obj.expr if isinstance(pt_obj, HP48Algebraic) else str(pt_obj)
                    expr = self.obj_stack[1].expr
                    self._save_undo()
                    self.obj_stack = [HP48Algebraic(sym_limit(expr, "X", pt))] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                if isinstance(self.obj_stack[0], HP48Algebraic):
                    self._save_undo()
                    self._push_object(HP48Algebraic(sym_limit(self.obj_stack[0].expr, "X", "0")), lift=False)
                    self.mw.refresh()
                    return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd == "SUBST" and len(self.obj_stack) >= 2:
            try:
                if (
                    len(self.obj_stack) >= 3
                    and isinstance(self.obj_stack[2], HP48Algebraic)
                    and isinstance(self.obj_stack[1], HP48Algebraic)
                    and self.obj_stack[1].expr.strip().isidentifier()
                ):
                    val_obj = self.obj_stack[0]
                    val_s = val_obj.expr if isinstance(val_obj, HP48Algebraic) else str(val_obj)
                    var_name = self.obj_stack[1].expr.strip()
                    expr = self.obj_stack[2].expr
                    self._save_undo()
                    self.obj_stack = [HP48Algebraic(sym_subst(expr, var_name, val_s))] + self.obj_stack[3:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
                if isinstance(self.obj_stack[1], HP48Algebraic):
                    val_obj = self.obj_stack[0]
                    val_s = val_obj.expr if isinstance(val_obj, HP48Algebraic) else str(val_obj)
                    expr = self.obj_stack[1].expr
                    if "=" in val_s:
                        lhs, rhs = val_s.split("=", 1)
                        var_name, val_s = lhs.strip(), rhs.strip()
                    else:
                        var_name = "X"
                    self._save_undo()
                    self.obj_stack = [HP48Algebraic(sym_subst(expr, var_name, val_s))] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd == "SUM" and len(self.obj_stack) >= 3:
            def _to_sum_s(o):
                if isinstance(o, HP48Algebraic):
                    return o.expr
                fv = float(o)
                return str(int(fv)) if fv.is_integer() else str(fv)

            try:
                if (
                    len(self.obj_stack) >= 4
                    and isinstance(self.obj_stack[3], HP48Algebraic)
                    and isinstance(self.obj_stack[2], HP48Algebraic)
                    and self.obj_stack[2].expr.strip().isidentifier()
                ):
                    res = sym_sum(
                        self.obj_stack[3].expr,
                        self.obj_stack[2].expr.strip(),
                        _to_sum_s(self.obj_stack[1]),
                        _to_sum_s(self.obj_stack[0]),
                    )
                    rest = self.obj_stack[4:]
                elif isinstance(self.obj_stack[2], HP48Algebraic):
                    res = sym_sum(
                        self.obj_stack[2].expr,
                        "X",
                        _to_sum_s(self.obj_stack[1]),
                        _to_sum_s(self.obj_stack[0]),
                    )
                    rest = self.obj_stack[3:]
                else:
                    res = None
                    rest = []
                if res is not None:
                    parsed = parse_hp48_object(res)
                    out = parsed if not isinstance(parsed, str) else HP48Algebraic(res)
                    self._save_undo()
                    self.obj_stack = [out] + rest
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd in ("PARTFRAC", "APART") and self.obj_stack:
            try:
                if (
                    len(self.obj_stack) >= 2
                    and isinstance(self.obj_stack[1], HP48Algebraic)
                    and isinstance(self.obj_stack[0], HP48Algebraic)
                    and self.obj_stack[0].expr.strip().isidentifier()
                ):
                    res = sym_partfrac(self.obj_stack[1].expr, self.obj_stack[0].expr.strip())
                    rest = self.obj_stack[2:]
                elif isinstance(self.obj_stack[0], HP48Algebraic):
                    res = sym_partfrac(self.obj_stack[0].expr, "X")
                    rest = self.obj_stack[1:]
                else:
                    res = None
                    rest = []
                if res is not None:
                    self._save_undo()
                    self.obj_stack = [HP48Algebraic(res)] + rest
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd in ("\u2192NUM", "->NUM") and self.obj_stack and isinstance(self.obj_stack[0], HP48Algebraic):
            try:
                val = sym_to_num(self.obj_stack[0].expr)
            except Exception:
                self.mw.display.setText("ERROR")
                return
            self._save_undo()
            self.obj_stack[0] = HP48Complex(val.real, val.imag) if isinstance(val, complex) else float(val)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return

        _has_two_arg_solve = (
            len(self.obj_stack) >= 2
            and isinstance(self.obj_stack[1], HP48Algebraic)
            and isinstance(self.obj_stack[0], HP48Algebraic)
            and self.obj_stack[0].expr.strip().isidentifier()
        )
        if cmd == "SOLVE" and self.obj_stack and (
            _has_two_arg_solve
            or (self.active_menu != "SOLVE" and isinstance(self.obj_stack[0], HP48Algebraic))
        ):
            try:
                if _has_two_arg_solve:
                    var_name = self.obj_stack[0].expr.strip()
                    expr_str = self.obj_stack[1].expr
                    rest = self.obj_stack[2:]
                else:
                    var_name = "X"
                    expr_str = self.obj_stack[0].expr
                    rest = self.obj_stack[1:]
                self._save_undo()
                sols = sym_solve(expr_str, var_name)
                items = []
                for s in sols:
                    parsed = parse_hp48_object(s)
                    items.append(parsed if not isinstance(parsed, str) else HP48Algebraic(s))
                self.obj_stack = [HP48List(items)] + rest
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            except Exception:
                self.mw.display.setText("ERROR")
                return

        if cmd == "ROOTS" and self.obj_stack and isinstance(self.obj_stack[0], HP48Algebraic):
            expr = parse_plot_expr(self.obj_stack[0])
            mode = getattr(self.mw, "angle_mode", "RAD")
            try:
                roots = plot_find_roots(expr, -10.0, 10.0, angle_mode=mode)
                self._save_undo()
                self._push_object(HP48List([float(v) for v in roots]), lift=False)
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd == "MLINE" and self.obj_stack:
            txt = format_hp48_object(self.obj_stack[0], self.mw.format_number)
            self.lcd_form = HP48MultilineEditForm(txt)
            self.mw.refresh()
            return

        if cmd == "STD":
            self.mw.display_mode = "STD"
            self.mw.refresh()
            return
        if cmd in ("RECT", "CYLIN", "SPHERE"):
            self.coord_mode = cmd
            if hasattr(self.mw, "flags"):
                self.mw.flags[15] = cmd == "CYLIN"
                self.mw.flags[16] = cmd == "SPHERE"
            self.mw.display.setText(f"COORD: {cmd}")
            self.mw.refresh()
            return
        if cmd in ("FS?C", "FC?C") and self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
            fl = int(round(float(self.obj_stack[0])))
            val = bool(getattr(self.mw, "flags", {}).get(fl, False))
            if hasattr(self.mw, "flags"):
                self.mw.flags[fl] = False
            self._save_undo()
            self.obj_stack[0] = 1.0 if (val if cmd == "FS?C" else not val) else 0.0
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "RCLF":
            active = sorted(int(k) for k, v in getattr(self.mw, "flags", {}).items() if v)
            self._save_undo()
            self._push_object(HP48List([float(f) for f in active]), lift=bool(self.obj_stack))
            return
        if cmd == "STOF" and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            if hasattr(self.mw, "flags"):
                self.mw.flags.clear()
                for item in self.obj_stack[0].items:
                    if isinstance(item, (int, float)):
                        self.mw.flags[int(round(float(item)))] = True
            self._save_undo()
            self.obj_stack = self.obj_stack[1:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd in ("MES", "EQLIB"):
            on_mes = getattr(self, "_on_mes", None)
            if callable(on_mes):
                res = on_mes()
                if res:
                    self._save_undo()
                    self._push_object(HP48List([float(v) for v in res]), lift=self.has_x)
                return
            from gui.hp48_mes_dialog import HP48MesDialog
            init_eqs = None
            if self.obj_stack and isinstance(self.obj_stack[0], HP48List):
                init_eqs = [
                    it.expr if isinstance(it, HP48Algebraic) else str(it)
                    for it in self.obj_stack[0].items
                ]
            dlg = HP48MesDialog(parent=self.mw, initial_equations=init_eqs)
            if dlg.exec() and dlg.result_values:
                self._save_undo()
                self._push_object(HP48List(list(dlg.result_values)), lift=self.has_x)
                self.mw.refresh()
            return
        if cmd == "FORM" and self.active_menu == "MODES":
            angle = getattr(self.mw, "angle_mode", "DEG")
            fmt_mode = getattr(self.mw, "display_mode", "FIX")
            fmt_dig = getattr(self.mw, "display_digits", 4)
            fm_comma = bool(getattr(self.mw, "flags", {}).get(51, False))
            self.lcd_form = HP48ModesForm(
                angle_mode=angle,
                disp_mode=fmt_mode,
                digits=fmt_dig,
                cmplx=self._is_complex_mode(),
                coord_mode=getattr(self, "coord_mode", "RECT"),
                fm_comma=fm_comma,
            )
            self.mw.refresh()
            return

        if cmd == "SOLVE" and self.active_menu == "SOLVE":
            eq = self.obj_stack[0].expr if (self.obj_stack and isinstance(self.obj_stack[0], HP48Algebraic)) else ""
            self.lcd_form = HP48SolveForm(eq=eq)
            self.mw.refresh()
            return

        if cmd == "CONST" and self.obj_stack and isinstance(self.obj_stack[0], (HP48String, HP48Algebraic)):
            raw_sym = self.obj_stack[0].text if isinstance(self.obj_stack[0], HP48String) else self.obj_stack[0].expr
            try:
                cval = get_constant(raw_sym.strip(), system="SI", with_units=True)
                self._save_undo()
                self.obj_stack[0] = cval
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            except KeyError:
                pass
        if cmd in ("CONLIB", "CONST"):
            on_conlib = getattr(self, "_on_conlib", None)
            if callable(on_conlib):
                res = on_conlib()
                if res is not None:
                    self._save_undo()
                    self._push_object(res, lift=self.has_x)
                    self.mw.refresh()
                return
            from gui.hp48_conlib_dialog import HP48ConlibDialog
            dlg = HP48ConlibDialog(parent=self.mw)
            if dlg.exec() and dlg.selected_value is not None:
                self._save_undo()
                self._push_object(dlg.selected_value, lift=self.has_x)
                self.mw.refresh()
            return
        if cmd == "TRIANG":
            if self.triang_mode == "lcd":
                mode = getattr(self.mw, "angle_mode", "DEG")
                self.lcd_form = HP48TriangForm(angle_mode=mode)
                self.mw.refresh()
                return
            if callable(self._on_triang):
                res = self._on_triang()
                if res:
                    self._save_undo()
                    self._push_object(HP48List(list(res)), lift=self.has_x)
                return
        if cmd == "EDIT":
            self._edit_x()
            return
        if cmd == "EVAL":
            self._eval_top()
            return
        if cmd in ("DERIV", "INTG", "SUM", "PROD"):
            self._insert_cmd_text(f"'{cmd}()")
            self.cmd_cursor -= 1
            self.mw.refresh()
            return
        if cmd in ("VECTR", "MATR", "HYPR", "REAL", "TRIG", "STACK", "LENG", "AREA", "VOL", "MASS", "UTIME", "TEMP", "SPEED", "FORCE", "PRESS", "ENRG", "POWR", "ANGL") or (cmd == "CMPLX" and self.active_menu == "MTH"):
            self.active_menu = cmd
            self.menu_page = 0
            self.mw.refresh()
            return
        if cmd in ("SWAP", "X<>Y"):
            if len(self.obj_stack) >= 2:
                self.obj_stack[0], self.obj_stack[1] = self.obj_stack[1], self.obj_stack[0]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "DROP":
            self._drop_stack()
            return
        if cmd == "CLEAR":
            self._clear_stack()
            return
        if cmd == "DUP":
            self._save_undo()
            top = self.obj_stack[0] if self.obj_stack else 0.0
            self._push_object(top, lift=True)
            return
        if cmd == "ROLL":
            if self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
                n = int(self.obj_stack[0])
                rest = self.obj_stack[1:]
                if 1 <= n <= len(rest):
                    self._save_undo()
                    if n >= 2:
                        self.obj_stack = [rest[n - 1]] + rest[:n - 1] + rest[n:]
                    else:
                        self.obj_stack = rest
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
            return
        if cmd == "ROLLD":
            if self.obj_stack and isinstance(self.obj_stack[0], (int, float)):
                n = int(self.obj_stack[0])
                rest = self.obj_stack[1:]
                if 1 <= n <= len(rest):
                    self._save_undo()
                    if n >= 2:
                        self.obj_stack = rest[1:n] + [rest[0]] + rest[n:]
                    else:
                        self.obj_stack = rest
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
            return
        if cmd == "BEEP":
            if "BEEP" in self._xeq:
                self._xeq["BEEP"]()
            self.mw.refresh()
            return
        if cmd == "OVER":
            if len(self.obj_stack) >= 2:
                self._save_undo()
                self.obj_stack = [self.obj_stack[1]] + self.obj_stack
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "ROT":
            if len(self.obj_stack) >= 3:
                self._save_undo()
                self.obj_stack = [self.obj_stack[2], self.obj_stack[0], self.obj_stack[1]] + self.obj_stack[3:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "DEPTH":
            self._save_undo()
            self.obj_stack = [float(len(self.obj_stack))] + self.obj_stack
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "DUP2":
            if len(self.obj_stack) >= 2:
                self._save_undo()
                self.obj_stack = [self.obj_stack[0], self.obj_stack[1]] + self.obj_stack
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd == "DROP2":
            if self.obj_stack:
                self._save_undo()
                self.obj_stack = self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            return
        if cmd in ("PICK", "DUPN", "DROPN"):
            if not self.obj_stack:
                self.mw.display.setText("ERROR")
                return
            try:
                n = int(float(self.obj_stack[0]))
            except Exception:
                self.mw.display.setText("ERROR")
                return
            rest = self.obj_stack[1:]
            if cmd == "PICK":
                if n < 1 or n > len(rest):
                    self.mw.display.setText("ERROR")
                    return
                self._save_undo()
                self.obj_stack = [rest[n - 1]] + rest
            elif cmd == "DUPN":
                if n < 0 or n > len(rest):
                    self.mw.display.setText("ERROR")
                    return
                self._save_undo()
                self.obj_stack = rest[:n] + rest
            else:  # DROPN
                if n < 0 or n > len(rest):
                    self.mw.display.setText("ERROR")
                    return
                self._save_undo()
                self.obj_stack = rest[n:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        if cmd == "LASTX":
            self._push_lastx()
            return
        if cmd == "PI":
            self._push_object(math.pi, lift=self.has_x)
            return
        if len(cmd) >= 2 and cmd.startswith("R") and cmd[1:].isdigit():
            regs = getattr(self.mw, "registers", {}) or {}
            reg_idx = int(cmd[1:])
            if reg_idx in regs or cmd in regs:
                val = regs.get(reg_idx, regs.get(cmd, 0.0))
                self._push_object(float(val), lift=self.has_x)
                return
        if cmd == "CMPLX":
            flags = getattr(self.mw, "flags_numeric", None)
            if flags is not None:
                flags[9] = not flags.get(9, False)
            self.mw.refresh()
            return
        if cmd == "DEC,":
            flags = getattr(self.mw, "flags_numeric", None)
            if flags is not None:
                flags[28] = not flags.get(28, False)
            self.mw.refresh()
            return
        if cmd == "CONF":
            fn = getattr(self.mw, "open_config", None)
            if callable(fn):
                fn()
            return
        if cmd == "CAT":
            fn = getattr(self.mw, "xeq_catalog_prompt", None)
            if callable(fn):
                fn()
            self.mw.refresh()
            return
        # Variables nombradas HP-48 (STO, RCL, PURGE, VAR)
        def _var_name(obj) -> str:
            if isinstance(obj, HP48Algebraic):
                return obj.expr.strip()
            if isinstance(obj, HP48String):
                return obj.text.strip()
            if isinstance(obj, str):
                return obj.strip()
            return ""

        if cmd == "STO" and len(self.obj_stack) >= 2:
            pref = parse_port_ref(self.obj_stack[0])
            if pref is not None:
                port, pname = pref
                self._save_undo()
                store_to_port(self.port_store, port, pname, self.obj_stack[1])
                self.obj_stack = self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            vname = _var_name(self.obj_stack[0])
            if vname and vname.isidentifier():
                self._save_undo()
                self.vars[vname] = self.obj_stack[1]
                self.obj_stack = self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return

        if cmd == "RCL" and self.obj_stack:
            pref = parse_port_ref(self.obj_stack[0])
            if pref is not None:
                port, pname = pref
                try:
                    val = recall_from_port(self.port_store, port, pname)
                    self._save_undo()
                    self.obj_stack[0] = val
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                return
            vname = _var_name(self.obj_stack[0])
            if vname:
                found, val = resolve_var(self.root_dir, self.dir_path, vname)
                if found:
                    self._save_undo()
                    self.obj_stack[0] = val
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                    return

        if cmd == "PURGE" and self.obj_stack:
            pref = parse_port_ref(self.obj_stack[0])
            if pref is not None:
                port, pname = pref
                self._save_undo()
                purge_from_port(self.port_store, port, pname)
                self.obj_stack.pop(0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            vname = _var_name(self.obj_stack[0])
            if vname:
                existing = self.vars.get(vname)
                if isinstance(existing, HP48Directory) and existing.entries:
                    self.mw.display.setText("ERR: Directory Not Allowed")
                    return
                self._save_undo()
                self.vars.pop(vname, None)
                self.obj_stack.pop(0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return

        if cmd == "HOME":
            self.dir_path = home_path()
            self.menu_page = 0
            self.mw.refresh()
            return

        if cmd == "UPDIR":
            self.dir_path = updir(self.dir_path)
            self.menu_page = 0
            self.mw.refresh()
            return

        if cmd == "CRDIR" and self.obj_stack:
            vname = _var_name(self.obj_stack[0])
            if vname:
                try:
                    self._save_undo()
                    crdir(self.root_dir, self.dir_path, vname)
                    self.obj_stack.pop(0)
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                return

        if cmd == "PGDIR" and self.obj_stack:
            vname = _var_name(self.obj_stack[0])
            if vname:
                try:
                    self._save_undo()
                    pgdir(self.root_dir, self.dir_path, vname)
                    self.obj_stack.pop(0)
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                except Exception as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                return

        if cmd == "PATH":
            self._save_undo()
            self._push_object(HP48List([HP48Algebraic(seg) for seg in self.dir_path]), lift=True)
            return

        if cmd == "VARS":
            self._save_undo()
            names = vars_list(self.root_dir, self.dir_path)
            self._push_object(HP48List([HP48Algebraic(n) for n in names]), lift=True)
            return

        if cmd == "TVARS" and self.obj_stack:
            top0 = self.obj_stack[0]
            try:
                if isinstance(top0, HP48List):
                    codes = [float(x) for x in top0.items]
                else:
                    codes = float(top0)
                names = tvars_list(self.root_dir, self.dir_path, codes)
                self._save_undo()
                self.obj_stack[0] = HP48List([HP48Algebraic(n) for n in names])
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "ORDER" and self.obj_stack and isinstance(self.obj_stack[0], HP48List):
            names = [_var_name(x) for x in self.obj_stack[0].items]
            names = [n for n in names if n]
            self._save_undo()
            order_vars(get_current_dir(self.root_dir, self.dir_path), names)
            self.obj_stack.pop(0)
            self.menu_page = 0
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return

        if cmd == "BYTES" and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, HP48Algebraic) and top0.expr in self.vars:
                target = self.vars[top0.expr]
            else:
                target = top0
            chk = object_checksum(target)
            sz = float(object_bytes(target))
            self._save_undo()
            self.obj_stack[0] = HP48Binary(chk)
            self._push_object(sz, lift=True)
            return

        if cmd == "MEM":
            self._save_undo()
            self._push_object(float(mem_free_bytes(self.root_dir)), lift=True)
            return

        if cmd == "LIBS":
            self._save_undo()
            items: list = []
            for title, lid, port in libs_list(self.port_store):
                items.extend([HP48String(title), float(lid), float(port)])
            self._push_object(HP48List(items), lift=True)
            return

        if cmd == "ATTACH" and self.obj_stack:
            top0 = self.obj_stack[0]
            try:
                lid = top0.lib_id if isinstance(top0, HP48Library) else int(float(top0))
                self._save_undo()
                attach_library(self.port_store, lid)
                self.obj_stack.pop(0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "DETACH" and self.obj_stack:
            top0 = self.obj_stack[0]
            try:
                lid = top0.lib_id if isinstance(top0, HP48Library) else int(float(top0))
                self._save_undo()
                detach_library(self.port_store, lid)
                if self.active_lib_id == lid:
                    self.active_lib_id = None
                    if self.active_menu == "LIB_CMDS":
                        self.active_menu = "LIBRARY"
                self.obj_stack.pop(0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd in ("PVARS", "PORT0", "PORT1", "PORT2"):
            try:
                if cmd.startswith("PORT"):
                    port = int(cmd[-1])
                    self._save_undo()
                    names, free_b = pvars(self.port_store, port)
                    self._push_object(HP48List([HP48Algebraic(n) for n in names]), lift=True)
                    self._push_object(float(free_b), lift=True)
                elif self.obj_stack:
                    port = int(float(self.obj_stack[0]))
                    self._save_undo()
                    names, free_b = pvars(self.port_store, port)
                    self.obj_stack[0] = HP48List([HP48Algebraic(n) for n in names])
                    self._push_object(float(free_b), lift=True)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "ATTLIBS":
            self.active_menu = "ATTLIBS"
            self.menu_page = 0
            self.mw.refresh()
            return

        if cmd == "ARCHIVE":
            port, pname = (0, "ARCHIVE")
            consume = False
            if self.obj_stack:
                pref = parse_port_ref(self.obj_stack[0])
                if pref is not None:
                    port, pname = pref
                    consume = True
            self._save_undo()
            store_to_port(self.port_store, port, pname, archive_home(self.root_dir))
            if consume:
                self.obj_stack.pop(0)
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return

        if cmd == "RESTORE":
            port, pname = (0, "ARCHIVE")
            consume = False
            if self.obj_stack:
                pref = parse_port_ref(self.obj_stack[0])
                if pref is not None:
                    port, pname = pref
                    consume = True
            try:
                backup = recall_from_port(self.port_store, port, pname)
                self._save_undo()
                self.root_dir = restore_home(backup)
                self.dir_path = ["HOME"]
                if consume:
                    self.obj_stack.pop(0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if self.active_menu == "ATTLIBS":
            lib = get_attached_by_title(self.port_store, cmd)
            if lib is not None:
                self.active_lib_id = lib.lib_id
                self.active_menu = "LIB_CMDS"
                self.menu_page = 0
                self.mw.refresh()
                return

        if self.active_menu == "LIB_CMDS" and self.active_lib_id in self.port_store.attached:
            lib = self.port_store.attached[self.active_lib_id]
            if cmd in lib.commands:
                val = lib.commands[cmd]
                if isinstance(val, HP48Program):
                    self._push_object(val, lift=bool(self.obj_stack))
                    self._eval_top()
                else:
                    self._push_object(val, lift=True)
                return

        if cmd in self.vars and (self.active_menu == "VAR" or cmd not in self._menus.get(self.active_menu, [])):
            val = self.vars[cmd]
            if isinstance(val, HP48Directory):
                self.dir_path = enter_dir(self.root_dir, self.dir_path, cmd)
                self.menu_page = 0
                self.mw.refresh()
            elif isinstance(val, HP48Program):
                self._push_object(val, lift=bool(self.obj_stack))
                self._eval_top()
            else:
                self._push_object(val, lift=True)
            return

        if cmd in ("+/-", "CHS", "NEG") and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, HP48Complex):
                self._save_undo()
                self.obj_stack[0] = HP48Complex(-top0.re, -top0.im)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if isinstance(top0, HP48Array):
                self._save_undo()
                self.obj_stack[0] = matrix_neg(top0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return
            if isinstance(top0, (int, float)):
                self._save_undo()
                self.obj_stack[0] = -float(top0)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return

        if cmd == "SIZE" and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, HP48List):
                self._save_undo()
                self._push_object(float(len(top0.items)), lift=False)
                return
            if isinstance(top0, HP48String):
                self._save_undo()
                self._push_object(float(len(top0.text)), lift=False)
                return
            if isinstance(top0, HP48Array):
                self._save_undo()
                if top0.rows and isinstance(top0.rows[0], list) and len(top0.rows) > 1:
                    self._push_object(HP48List([float(len(top0.rows)), float(len(top0.rows[0]))]), lift=False)
                else:
                    n_elems = len(top0.rows[0]) if top0.rows else 0
                    self._push_object(float(n_elems), lift=False)
                return

        if cmd == "HEAD" and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, HP48List) and top0.items:
                self._save_undo()
                self._push_object(top0.items[0], lift=False)
                return
            if isinstance(top0, HP48String) and top0.text:
                self._save_undo()
                self._push_object(HP48String(top0.text[:1]), lift=False)
                return

        if cmd == "TAIL" and self.obj_stack:
            top0 = self.obj_stack[0]
            if isinstance(top0, HP48List):
                self._save_undo()
                self._push_object(HP48List(list(top0.items[1:])), lift=False)
                return
            if isinstance(top0, HP48String):
                self._save_undo()
                self._push_object(HP48String(top0.text[1:]), lift=False)
                return

        if cmd == "GET" and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48List) and isinstance(self.obj_stack[0], (int, float)):
            idx = int(self.obj_stack[0]) - 1
            lst = self.obj_stack[1].items
            if 0 <= idx < len(lst):
                self._save_undo()
                self.obj_stack = [lst[idx]] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return

        if cmd == "PUT" and len(self.obj_stack) >= 3 and isinstance(self.obj_stack[2], HP48List) and isinstance(self.obj_stack[1], (int, float)):
            idx = int(self.obj_stack[1]) - 1
            items = list(self.obj_stack[2].items)
            if 0 <= idx < len(items):
                self._save_undo()
                items[idx] = self.obj_stack[0]
                self.obj_stack = [HP48List(items)] + self.obj_stack[3:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
                return

        if cmd in ("SF", "CF", "FS?", "FC?", "FIX", "SCI", "ENG", "STO", "RCL", "X<>", "VIEW", "XEQ"):
            self.mw.set_pending(cmd)
            self.mw.refresh()
            return

        if self._run_complex_unary(cmd):
            return

        pymath = self.mw.pymodules.get("PyMATH")
        # UNITS: etiquetas, conversiones, UBASE, UVAL, CONVERT
        if cmd == "CONVERT":
            if len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], (HP48UnitValue, HP48String, str)) and isinstance(self.obj_stack[1], HP48UnitValue):
                target_u = self.obj_stack[0].unit if isinstance(self.obj_stack[0], HP48UnitValue) else (
                    self.obj_stack[0].text if isinstance(self.obj_stack[0], HP48String) else str(self.obj_stack[0])
                ).strip()
                src_u = self.obj_stack[1]
                try:
                    res = HP48UnitValue(convert_unit(src_u.value, src_u.unit, target_u), target_u)
                    self._save_undo()
                    self.obj_stack = [res] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                except ValueError as exc:
                    self.mw.display.setText(f"ERR: {exc}")
            return
        if cmd == "UBASE":
            if self.obj_stack and isinstance(self.obj_stack[0], HP48UnitValue):
                self._save_undo()
                self._push_object(unit_to_base(self.obj_stack[0]), lift=False)
                self.mw.refresh()
            return
        if cmd == "UVAL":
            if self.obj_stack and isinstance(self.obj_stack[0], HP48UnitValue):
                self._save_undo()
                self._push_object(unit_to_float(self.obj_stack[0]), lift=False)
                self.mw.refresh()
            return
        if is_known_unit(cmd) and self.active_menu in (
            "UNITS", "LENG", "AREA", "VOL", "MASS", "UTIME", "TEMP", "SPEED", "FORCE", "PRESS", "ENRG", "POWR", "ANGL"
        ):
            self._save_undo()
            if not self.obj_stack:
                self._push_object(HP48UnitValue(1.0, cmd), lift=True)
            elif isinstance(self.obj_stack[0], (int, float)):
                self._push_object(HP48UnitValue(float(self.obj_stack[0]), cmd), lift=False)
            elif isinstance(self.obj_stack[0], HP48UnitValue):
                u0 = self.obj_stack[0]
                try:
                    conv = convert_unit(u0.value, u0.unit, cmd)
                    self._push_object(HP48UnitValue(conv, cmd), lift=False)
                except ValueError as exc:
                    self.mw.display.setText(f"ERR: {exc}")
                    return
            self.mw.refresh()
            return

        # STAT sobre HP48List / HP48Array / HP48Complex en obj_stack
        if cmd in ("MEAN", "SDEV", "MEAN X", "MEAN Y", "SDEV X", "SDEV Y", "LR") and self.obj_stack and isinstance(
            self.obj_stack[0], (HP48List, HP48Array, HP48Complex)
        ):
            x_obj = self.obj_stack[0]
            try:
                self._save_undo()
                if cmd == "MEAN":
                    self._push_object(stat_mean(x_obj), lift=False)
                elif cmd == "SDEV":
                    self._push_object(stat_sdev(x_obj), lift=False)
                elif cmd == "MEAN X":
                    self._push_object(stat_mean_x(x_obj), lift=False)
                elif cmd == "MEAN Y":
                    self._push_object(stat_mean_y(x_obj), lift=False)
                elif cmd == "SDEV X":
                    self._push_object(stat_sdev_x(x_obj), lift=False)
                elif cmd == "SDEV Y":
                    self._push_object(stat_sdev_y(x_obj), lift=False)
                elif cmd == "LR":
                    b, m, _r = stat_lr(x_obj)
                    self.obj_stack = [m, b] + self.obj_stack[1:]
                    self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd in ("Σ+", "Σ-") and self.obj_stack and isinstance(
            self.obj_stack[0], (HP48List, HP48Array, HP48Complex)
        ) and hasattr(self.mw, "stats"):
            try:
                pairs = extract_xy_pairs(self.obj_stack[0])
                self._save_undo()
                for px, py in pairs:
                    if cmd == "Σ+":
                        self.mw.stats.add(float(px), float(py))
                    else:
                        self.mw.stats.sub(float(px), float(py))
                self._push_object(float(self.mw.stats.n), lift=False)
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "MTRW":
            init_arr = self.obj_stack[0] if (self.obj_stack and isinstance(self.obj_stack[0], HP48Array)) else None
            if self.mtrw_mode == "lcd" or not callable(self._on_mtrw):
                form = HP48MatrixWriterForm.from_array(init_arr, decimal_comma=self._is_decimal_comma())
                form._replace_top = init_arr is not None  # type: ignore[attr-defined]
                self.lcd_form = form
                self.mw.refresh()
                return
            res = self._on_mtrw(init_arr)
            if isinstance(res, HP48Array):
                self._save_undo()
                self._push_object(res, lift=(init_arr is None and self.has_x))
            return

        if cmd in ("MVIEW", "CMVIEW") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            init_arr = self.obj_stack[0]
            if callable(self._on_mtrw) and self.mtrw_mode != "lcd":
                res = self._on_mtrw(init_arr)
                if isinstance(res, HP48Array):
                    self._save_undo()
                    self._push_object(res, lift=False)
            else:
                form = HP48MatrixWriterForm.from_array(init_arr, decimal_comma=self._is_decimal_comma())
                form._replace_top = True  # type: ignore[attr-defined]
                self.lcd_form = form
                self.mw.refresh()
            return

        if cmd in ("MDET", "CMDET", "DET") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            try:
                det_val = matrix_det(self.obj_stack[0])
                self._save_undo()
                self._push_object(det_val, lift=False)
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd in ("MINV", "CMINV") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            try:
                inv_val = matrix_inv(self.obj_stack[0])
                self._save_undo()
                self._push_object(inv_val, lift=False)
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "1/X" and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            try:
                inv_val = matrix_inv(self.obj_stack[0])
                self._save_undo()
                self._push_object(inv_val, lift=False)
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "IDN" and self.obj_stack:
            top0 = self.obj_stack[0]
            try:
                if isinstance(top0, HP48Array):
                    n = len(top0.rows)
                    idn = matrix_identity(n)
                elif isinstance(top0, (int, float)):
                    idn = matrix_identity(int(top0))
                else:
                    idn = None
                if idn is not None:
                    self._save_undo()
                    self._push_object(idn, lift=False)
                    return
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
                return

        if cmd in ("MADD", "CMADD", "MSUB", "CMSUB", "MMUL", "CMMUL") and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[0], HP48Array) and isinstance(self.obj_stack[1], HP48Array):
            try:
                if cmd in ("MADD", "CMADD"):
                    res = matrix_add(self.obj_stack[1], self.obj_stack[0])
                elif cmd in ("MSUB", "CMSUB"):
                    res = matrix_sub(self.obj_stack[1], self.obj_stack[0])
                else:
                    res = matrix_mul(self.obj_stack[1], self.obj_stack[0])
                self._save_undo()
                self.obj_stack = [res] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd in ("CMH", "CMCONJ") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            self._save_undo()
            res = matrix_hermitian(self.obj_stack[0]) if cmd == "CMH" else matrix_conj(self.obj_stack[0])
            self._push_object(res, lift=False)
            return

        if cmd in ("TRACE", "RREF", "RANK", "RNORM", "CNORM", "EGVL") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            try:
                fn_map = {
                    "TRACE": matrix_trace,
                    "RREF": matrix_rref,
                    "RANK": matrix_rank,
                    "RNORM": matrix_rnorm,
                    "CNORM": matrix_cnorm,
                    "EGVL": matrix_eigenvalues,
                }
                res = fn_map[cmd](self.obj_stack[0])
                self._save_undo()
                self._push_object(res, lift=False)
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd == "EGV" and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            try:
                vecs, vals = matrix_eigenvectors(self.obj_stack[0])
                self._save_undo()
                self.obj_stack = [vals, vecs] + self.obj_stack[1:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except Exception as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if cmd in ("MTRN", "TRAN", "TRN", "TRANS", "CMTRN") and self.obj_stack and isinstance(self.obj_stack[0], HP48Array):
            self._save_undo()
            self._push_object(matrix_transpose(self.obj_stack[0]), lift=False)
            return

        if cmd in ("MSOLVE", "CMSOLVE") and len(self.obj_stack) >= 2 and isinstance(self.obj_stack[1], HP48Array) and isinstance(self.obj_stack[0], HP48Array):
            try:
                sol = matrix_solve(self.obj_stack[1], self.obj_stack[0])
                self._save_undo()
                self.obj_stack = [sol] + self.obj_stack[2:]
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            except ValueError as exc:
                self.mw.display.setText(f"ERR: {exc}")
            return

        if pymath and cmd in pymath.functions():
            pymath.functions()[cmd]()
            if not (hasattr(pymath, "is_pending") and pymath.is_pending()):
                self._sync_obj_after_unary_mw()
                self.mw.refresh()
            return
        if cmd in self._xeq:
            self._xeq[cmd]()
            self._sync_obj_after_unary_mw()
            self.mw.refresh()
            return
        fn = getattr(self.mw, "_execute_xeq", None)
        if callable(fn):
            fn(cmd)
            self._sync_obj_after_unary_mw()

    def _on_binary_pop(self):
        self._sync_obj_after_binary_mw()

    def _save_undo(self):
        st = self.mw.stack
        snap = (
            list(self.obj_stack),
            getattr(st, "lastx", 0.0),
        )
        self._undo_stack.append(snap)
        if len(self._undo_stack) > 20:
            self._undo_stack.pop(0)

    def _undo(self):
        if not self._undo_stack:
            return
        objs, lastx = self._undo_stack.pop()
        self.obj_stack = list(objs)
        self.mw.stack.lastx = lastx
        self._sync_mw_from_obj_stack()
        self.mw.typing = False
        self.mw.entry = ""
        self.mw.refresh()

    def _angle_to_rad(self, x: float) -> float:
        mode = getattr(self.mw, "angle_mode", "DEG")
        if mode == "DEG":
            return math.radians(x)
        if mode == "GRAD":
            return x * math.pi / 200.0
        return x

    def _rad_to_angle(self, r: float) -> float:
        mode = getattr(self.mw, "angle_mode", "DEG")
        if mode == "DEG":
            return math.degrees(r)
        if mode == "GRAD":
            return r * 200.0 / math.pi
        return r

    def _eval_expression(self, expr: str) -> float:
        from core.hp48_eqw import eval_eqw_expr
        mode = getattr(self.mw, "angle_mode", "DEG")
        return eval_eqw_expr(expr, angle_mode=mode)

    def _x_root_y(self):
        self._save_undo()
        st = self.mw.stack
        if len(self.obj_stack) >= 2 and (isinstance(self.obj_stack[0], HP48Complex) or isinstance(self.obj_stack[1], HP48Complex)):
            a = self.obj_stack[0]
            b = self.obj_stack[1]
            cx = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
            cy = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
            if cx == 0:
                self.mw.display.setText("ERROR")
                return
            res = cy ** (1.0 / cx)
            self.obj_stack = [HP48Complex(float(res.real), float(res.imag))] + self.obj_stack[2:]
            self._sync_mw_from_obj_stack()
            self.mw.refresh()
            return
        x, y = st.X, st.Y
        if x == 0:
            self.mw.display.setText("ERROR")
            return
        res = y ** (1.0 / x)
        st.lastx = x
        self.obj_stack = [float(res)] + self.obj_stack[2:]
        self._sync_mw_from_obj_stack()
        self.mw.refresh()

    def _rect_to_polar(self):
        self._save_undo()
        st = self.mw.stack
        x, y = st.X, st.Y
        r = math.hypot(x, y)
        theta = self._rad_to_angle(math.atan2(y, x))
        self.obj_stack = [float(r), float(theta)] + self.obj_stack[2:]
        self._sync_mw_from_obj_stack()
        self.mw.refresh()

    def _arg_polar(self):
        self._save_undo()
        st = self.mw.stack
        x, y = st.X, st.Y
        theta = self._rad_to_angle(math.atan2(y, x))
        self.obj_stack = [float(theta)] + self.obj_stack[2:]
        self._sync_mw_from_obj_stack()
        self.mw.refresh()

    def _stack_list(self) -> list:
        return list(self.obj_stack)

    def _apply_stack_list(self, vals: list):
        self.obj_stack = list(vals)
        self._sync_mw_from_obj_stack()
        self.mw.typing = False
        self.mw.entry = ""
        self.mw.refresh()

    def _roll_down(self):
        vals = self._stack_list()
        if len(vals) <= 1:
            return
        self._apply_stack_list(vals[1:] + vals[:1])

    def _roll_up(self):
        vals = self._stack_list()
        if len(vals) <= 1:
            return
        self._apply_stack_list(vals[-1:] + vals[:-1])

    def _open_pyedit(self):
        replace_top = bool(self.obj_stack and not self.cmd_active)
        if self.cmd_active:
            initial = self.cmd_line
            replace_top = self._edit_from_stack
        elif self.obj_stack:
            x = self.obj_stack[0]
            if isinstance(x, (int, float)):
                fx = float(x)
                initial = str(int(fx)) if fx.is_integer() else f"{fx:g}"
            else:
                initial = format_hp48_object(x, self.mw.format_number).strip()
        else:
            initial = ""

        if callable(self._on_pyedit):
            res = self._on_pyedit(initial)
            if not res:
                return
            mode, txt = res
            self._clear_command_line()
            if not txt.strip():
                return
            self._edit_from_stack = replace_top
            self.cmd_line = txt.strip()
            self.cmd_cursor = len(self.cmd_line)
            self.cmd_active = True
            self._commit_command_line(enter_after=False, eval_after=(mode == "EVAL"))
            return
        self._edit_x()

    def _open_eqw(self):
        replace_top = bool(self.obj_stack and isinstance(self.obj_stack[0], HP48Algebraic))
        initial = self.obj_stack[0].expr if replace_top else ""
        if callable(self._on_eqw):
            res = self._on_eqw(initial)
            if not res:
                return
            mode, expr = res
            clean = expr.strip()
            if clean.startswith("'") and clean.endswith("'") and len(clean) >= 2:
                clean = clean[1:-1].strip()
            if not clean:
                return
            self._save_undo()
            lift = not replace_top
            if mode == "EVAL":
                try:
                    val = self._eval_expression(clean)
                    self._push_object(float(val), lift=lift)
                except Exception:
                    self._push_object(HP48Algebraic(clean), lift=lift)
            elif clean.startswith("\u00ab") and clean.endswith("\u00bb"):
                self._push_object(HP48Program(clean[1:-1].strip()), lift=lift)
            else:
                self._push_object(HP48Algebraic(clean), lift=lift)
            return
        if replace_top:
            self._edit_x()
        else:
            self.cmd_line = "'"
            self.cmd_cursor = 1
            self.cmd_active = True
            self.mw.refresh()

    def _edit_x(self):
        if self.obj_stack:
            top_obj = self.obj_stack[0]
            txt = format_hp48_object(top_obj, self.mw.format_number)
            if isinstance(top_obj, (HP48Program, HP48List, HP48Array)) and "\n" in txt:
                self.lcd_form = HP48MultilineEditForm(txt)
                self.mw.refresh()
                return
        if not self.obj_stack:
            text = ""
        else:
            x = self.obj_stack[0]
            if isinstance(x, (int, float)):
                fx = float(x)
                text = str(int(fx)) if fx.is_integer() else f"{fx:g}"
            else:
                text = format_hp48_object(x, self.mw.format_number).strip()
        self._edit_from_stack = bool(self.obj_stack)
        if self.active_menu != "EDIT":
            self._pre_edit_menu = self.active_menu
            self._pre_edit_page = self.menu_page
        self.active_menu = "EDIT"
        self.menu_page = 0
        self.cmd_line = text
        self.cmd_cursor = len(text)
        self.cmd_active = True
        self.history_idx = -1
        self.mw.refresh()

    def load_command_from_history(self, cmd: str):
        self.cmd_line = cmd
        self.cmd_cursor = len(cmd)
        self.cmd_active = True
        self.history_idx = -1
        self.mw.refresh()

    def _recall_last_cmd(self):
        if not self.cmd_history:
            return
        items = list(reversed(self.cmd_history[-4:]))
        if callable(self._on_cmd_picker):
            self._on_cmd_picker(items)
            return
        self.history_idx = len(self.cmd_history) - 1
        self.cmd_line = self.cmd_history[self.history_idx]
        self.cmd_cursor = len(self.cmd_line)
        self.cmd_active = True
        self.mw.refresh()

    def _push_lastx(self):
        lx = getattr(self.mw.stack, "lastx", 0.0)
        self._push_object(float(lx), lift=self.has_x)

    def _drop_stack(self):
        if self.obj_stack:
            self.obj_stack.pop(0)
        self._sync_mw_from_obj_stack()
        self.mw.typing = False
        self.mw.entry = ""
        self.mw.refresh()

    def _clear_stack(self):
        self.obj_stack.clear()
        self._sync_mw_from_obj_stack()
        self.mw.typing = False
        self.mw.entry = ""
        self._clear_command_line()

    def _log_stack(self):
        if getattr(self.mw, "_on_ui_change", None) is None:
            return
        fmt = self.mw.format_number
        def _s(idx):
            if idx >= len(self.obj_stack):
                return "0.0"
            obj = self.obj_stack[idx]
            return str(obj) if isinstance(obj, (int, float)) else format_hp48_object(obj, fmt)
        cmd = f" | CMD='{self.cmd_line}'" if self.cmd_active else ""
        extra_n = max(0, len(self.obj_stack) - 4)
        extra = f" (+{extra_n} arriba)" if extra_n else ""
        print(f"STACK: T(4)={_s(3)} | Z(3)={_s(2)} | Y(2)={_s(1)} | X(1)={_s(0)}{extra}{cmd}")

    def _handle_lcd_form_key(self, key: str) -> None:
        form = self.lcd_form
        if form is None:
            return
        raw_key = key
        key = self.KEY_ID_MAP.get(key, key)

        if key == "ON":
            self.lcd_form = None
            self.alpha = False
            self.mw.refresh()
            return

        if key == "ALPHA":
            self.alpha = not self.alpha
            self.mw.refresh()
            return

        if key == "LSHIFT":
            self.lshift = not self.lshift
            self.rshift = False
            self.mw.refresh()
            return

        if key == "RSHIFT":
            self.rshift = not self.rshift
            self.lshift = False
            self.mw.refresh()
            return

        # Softkeys
        if raw_key.startswith("soft_") and len(raw_key) == 6:
            idx = ord(raw_key[-1]) - 65
            sk = form.softkeys()
            lbl = sk[idx] if 0 <= idx < len(sk) else ""
            if lbl == "CANCL":
                self.lcd_form = None
                self.alpha = False
                self.mw.refresh()
                return
            if form.kind == "triang":
                if lbl == "CLR":
                    form.clear_field()
                elif lbl == "ALT":
                    form.toggle_alt()
                elif lbl == "VIEW":
                    self.lcd_form = None
                    if callable(self._on_triang):
                        res = self._on_triang()
                        if res:
                            self._save_undo()
                            self._push_object(HP48List(list(res)), lift=self.has_x)
                elif lbl == "SOLVE":
                    form.solve()
                elif lbl == "OK":
                    res = form.result_list()
                    if res:
                        self.lcd_form = None
                        self._save_undo()
                        self._push_object(HP48List(res), lift=self.has_x)
                self.mw.refresh()
                return
            if form.kind == "modes":
                if lbl == "CHOOS":
                    form.cycle_current(1)
                elif lbl == "CMPLX":
                    form.cmplx = not form.cmplx
                elif lbl == "MENU":
                    self.lcd_form = None
                    self.active_menu = "MODES"
                    self.menu_page = 0
                elif lbl == "OK":
                    self.lcd_form = None
                    self._run_cmd(form.angle_mode)
                    self.mw.display_mode = form.disp_mode
                    self.mw.display_digits = form.digits
                    self.coord_mode = getattr(form, "coord_mode", "RECT")
                    if hasattr(self.mw, "flags"):
                        self.mw.flags[8] = form.cmplx
                        self.mw.flags[51] = getattr(form, "fm_comma", False)
                        self.mw.flags[15] = self.coord_mode == "CYLIN"
                        self.mw.flags[16] = self.coord_mode == "SPHERE"
                self.mw.refresh()
                return
            if form.kind == "solve":
                if lbl == "CLR":
                    form.values[form.keys[form.cursor_idx]] = ""
                elif lbl == "SOLVE":
                    form.solve()
                elif lbl == "OK":
                    if not form.solutions:
                        form.solve()
                    if form.solutions:
                        items = []
                        for s in form.solutions:
                            p_obj = parse_hp48_object(s)
                            items.append(p_obj if not isinstance(p_obj, str) else HP48Algebraic(s))
                        self.lcd_form = None
                        self._save_undo()
                        self._push_object(HP48List(items) if len(items) > 1 else items[0], lift=bool(self.obj_stack))
                self.mw.refresh()
                return
            if form.kind == "mtrw":
                if lbl in ("\u2192ROW", "\u2192COL"):
                    form.toggle_direction()
                elif lbl == "+ROW":
                    form.add_row()
                elif lbl == "+COL":
                    form.add_col()
                elif lbl == "-ROW":
                    form.del_row()
                elif lbl == "-COL":
                    form.del_col()
                elif lbl == "( )":
                    form.toggle_parens()
                elif lbl in (",", ";"):
                    form.insert_complex_sep()
                elif lbl == "CLR":
                    form.edit_buf = ""
                    form.cells[form.cur_row][form.cur_col] = 0.0
                elif lbl == "VIEW":
                    cur_arr = form.to_array()
                    repl = bool(getattr(form, "_replace_top", False))
                    self.lcd_form = None
                    if callable(self._on_mtrw):
                        res = self._on_mtrw(cur_arr)
                        if isinstance(res, HP48Array):
                            self._save_undo()
                            self._push_object(res, lift=(not repl and self.has_x))
                elif lbl == "OK":
                    arr = form.to_array()
                    repl = bool(getattr(form, "_replace_top", False))
                    self.lcd_form = None
                    self._save_undo()
                    self._push_object(arr, lift=(not repl and self.has_x))
                self.mw.refresh()
                return
            if form.kind == "multiline":
                if lbl == "NL":
                    form.newline()
                elif lbl == "DEL":
                    form.delete_char()
                elif lbl == "PYED":
                    self.lcd_form = None
                    self.alpha = False
                    self._open_pyedit()
                    return
                elif lbl == "OK":
                    txt = form.get_text().strip()
                    obj = parse_hp48_object(txt)
                    self.lcd_form = None
                    self.alpha = False
                    if not isinstance(obj, str):
                        self._save_undo()
                        self._push_object(obj, lift=False)
                self.mw.refresh()
                return
            return

        if key in ("UP", "DOWN", "LEFT", "RIGHT"):
            form.move(key)
            self.mw.refresh()
            return

        if form.kind == "mtrw":
            used_l = self.lshift
            used_r = self.rshift
            self.lshift = False
            self.rshift = False
            if key == "NXT":
                form.next_page()
            elif key == "ENTER":
                if not form.enter_step():
                    arr = form.to_array()
                    repl = bool(getattr(form, "_replace_top", False))
                    self.lcd_form = None
                    self._save_undo()
                    self._push_object(arr, lift=(not repl and self.has_x))
            elif used_l and key in ("+/-", "CHS"):
                form.toggle_parens()
            elif used_r and key in (".", "SPC"):
                form.input_char(",")
            elif key in ("<-", "DEL", "+/-", "CHS", "SPC") or len(key) == 1:
                form.input_char(key)
            self.mw.refresh()
            return

        if form.kind == "multiline":
            if key == "<-":
                form.backspace()
            elif key == "DEL":
                form.delete_char()
            elif key == "SPC":
                form.insert_text(" ")
            elif key == "ENTER":
                txt = form.get_text().strip()
                obj = parse_hp48_object(txt)
                self.lcd_form = None
                self.alpha = False
                if not isinstance(obj, str):
                    self._save_undo()
                    self._push_object(obj, lift=False)
            elif len(key) == 1:
                form.insert_text(key)
            self.mw.refresh()
            return

        if key == "ENTER":
            if form.kind == "triang":
                res = form.result_list()
                if res:
                    self.lcd_form = None
                    self._save_undo()
                    self._push_object(HP48List(res), lift=self.has_x)
            elif form.kind == "modes":
                self.lcd_form = None
                self._run_cmd(form.angle_mode)
                self.mw.display_mode = form.disp_mode
                self.mw.display_digits = form.digits
                self.coord_mode = getattr(form, "coord_mode", "RECT")
                if hasattr(self.mw, "flags"):
                    self.mw.flags[8] = form.cmplx
                    self.mw.flags[51] = getattr(form, "fm_comma", False)
                    self.mw.flags[15] = self.coord_mode == "CYLIN"
                    self.mw.flags[16] = self.coord_mode == "SPHERE"
            elif form.kind == "solve":
                if not form.solutions:
                    form.solve()
                if form.solutions:
                    items = []
                    for s in form.solutions:
                        p_obj = parse_hp48_object(s)
                        items.append(p_obj if not isinstance(p_obj, str) else HP48Algebraic(s))
                    self.lcd_form = None
                    self._save_undo()
                    self._push_object(HP48List(items) if len(items) > 1 else items[0], lift=bool(self.obj_stack))
            self.mw.refresh()
            return

        if key in ("<-", "DEL", "+/-", "CHS", ".") or (len(key) == 1):
            form.input_char(key)
            self.mw.refresh()

    def press_key(self, key: str):
        if self.lcd_form is not None:
            self._handle_lcd_form_key(key)
            return
        self._press_key_impl(key)
        self._log_stack()

    def _press_key_impl(self, key: str):
        if key.startswith("soft_") and len(key) == 6:
            in_str = self.cmd_active and self.cmd_line.lstrip().startswith('"')
            if (self.alpha or in_str) and not self.lshift and not self.rshift:
                self._insert_cmd_text(self.ALPHA_CHAR_MAP[key])
                return
            idx = ord(key[-1]) - 65
            labels = self._page_slice()
            cmd_lbl = labels[idx] if 0 <= idx < len(labels) else ""
            if cmd_lbl == "BRCH":
                self.press_softkey(idx)
                return
            if self.cmd_active and self.active_menu == "BRCH" and cmd_lbl:
                self._insert_cmd_text(f"{cmd_lbl} ")
                self.mw.refresh()
                return
            if (
                self.entry_mode == "PRG"
                or (self.cmd_active and self.cmd_line.lstrip().startswith("\u00ab"))
            ) and self.active_menu != "EDIT":
                if cmd_lbl:
                    self._insert_prg_token(cmd_lbl)
                return
            if self.cmd_active and self.active_menu != "EDIT":
                self._commit_command_line(enter_after=False)
            self.press_softkey(idx)
            return

        raw_key = key
        key = self.KEY_ID_MAP.get(key, key)

        if key == "LSHIFT":
            self.lshift = not self.lshift
            self.rshift = False
            self.mw.refresh()
            return
        if key == "RSHIFT":
            self.rshift = not self.rshift
            self.lshift = False
            self.mw.refresh()
            return
        if key == "ALPHA":
            if self.lshift:
                self.lshift = False
                self.mw.flag_user = not getattr(self.mw, "flag_user", False)
            elif self.rshift:
                self.rshift = False
                self.entry_mode = "PRG" if self.entry_mode == "IMM" else "IMM"
            else:
                self.alpha = not self.alpha
                self.lshift = False
                self.rshift = False
            self.mw.refresh()
            return

        used_l = self.lshift
        used_r = self.rshift
        self.lshift = False
        self.rshift = False

        # Si hay una operacion pending (ej. STO 01, RCL 01, FIX 04), enviar directo a MainWindow
        if getattr(self.mw, "pending", None) is not None:
            prev_pending = self.mw.pending
            if key in self._DIGIT_TECLAS:
                was_has_x = self.has_x
                self.mw.press_key(self._DIGIT_TECLAS[key])
                if prev_pending == "RCL" and getattr(self.mw, "pending", None) is None:
                    self._push_object(float(self.mw.stack.X), lift=was_has_x)
                return
            if key == "<-":
                self.mw.press_key("tecla44")
                return
            if key == "ON":
                self.mw.pending = None
                self.mw.typing = False
                self.mw.entry = ""
                self.mw.refresh()
                return

        # Si PyMATH tiene una operacion interactiva pendiente (ej. SIMEQ, POLY, ROOTS, SSS)
        pymath = self.mw.pymodules.get("PyMATH")
        if pymath and hasattr(pymath, "is_pending") and pymath.is_pending():
            out_st = getattr(pymath, "output_state", None)
            if isinstance(out_st, dict) and out_st.get("values"):
                self._pending_output_vals = [float(v) for v in out_st["values"]]
            if key in self._DIGIT_TECLAS:
                self.mw.press_key(self._DIGIT_TECLAS[key])
            elif key in ("+/-", "CHS"):
                self.mw.press_key("tecla42")
            elif key == "<-":
                self.mw.press_key("tecla44")
            elif key == "ENTER":
                self.mw.press_key("tecla41")
            elif key in ("DOWN", "EVAL", "SPC"):
                self.mw.press_key("tecla84")
            elif key == "ON":
                self._pending_output_vals = None
                self.mw.press_key("teclaon")
                if pymath.is_pending():
                    pymath._pending = None
                    if hasattr(pymath, "output_state"):
                        pymath.output_state = None
                    self.mw.refresh()
            out_after = getattr(pymath, "output_state", None)
            if isinstance(out_after, dict) and out_after.get("values"):
                self._pending_output_vals = [float(v) for v in out_after["values"]]
            if not pymath.is_pending():
                if self._pending_output_vals:
                    vals = self._pending_output_vals
                    self._pending_output_vals = None
                    self._save_undo()
                    self._push_object(HP48List(vals), lift=self.has_x)
                else:
                    self._sync_obj_after_unary_mw()
            return

        # Modo ALPHA o teclado fisico en cmd_active: letras A-Z hacia la linea de comandos
        if not used_l and not used_r:
            in_str = self.cmd_active and self.cmd_line.lstrip().startswith('"')
            if (self.alpha or in_str) and raw_key in self.ALPHA_CHAR_MAP:
                self._insert_cmd_text(self.ALPHA_CHAR_MAP[raw_key])
                return
            if (self.alpha or self.cmd_active) and len(raw_key) == 1 and raw_key.isalpha():
                self._insert_cmd_text(raw_key.upper())
                return

        # Edicion dentro de la linea de comandos
        if key == "ON":
            if used_r:
                fn = getattr(self.mw, "close", None)
                if callable(fn):
                    fn()
                return
            if self.cmd_active:
                self._clear_command_line()
                return
            if getattr(self.mw, "typing", False):
                self.mw.typing = False
                self.mw.entry = ""
                self.mw.refresh()
            else:
                self.mw.press_key("teclaon")
            return

        if self.cmd_active:
            if not used_l and not used_r and key in "0123456789.":
                self._insert_cmd_text(key)
                return
            if key == "EEX":
                before = self.cmd_line[:self.cmd_cursor]
                last_sep = max(before.rfind(" "), before.rfind("'"))
                cur_tok = before[last_sep + 1:]
                self._insert_cmd_text("E" if cur_tok else "1E")
                return
            if key in ("+/-", "CHS"):
                self._toggle_cmd_sign()
                return
            if key == "SPC" and not used_l and not used_r:
                self._insert_cmd_text(" ")
                return
            if key == "TICK":
                self._insert_cmd_text("'")
                return
            if key in ("(", "{", "[", '"', "\u00AB"):
                self._insert_cmd_text(key)
                return
            if not used_l and not used_r and key in ("^", "(", ")", "=", ",", '"', "{", "}", "[", "]", "\u00AB", "\u00BB", "#", "_", ":"):
                self._insert_cmd_text(key)
                return
            if key == "LEFT":
                self.cmd_cursor = 0 if (used_l or used_r) else max(0, self.cmd_cursor - 1)
                self.mw.refresh()
                return
            if key == "RIGHT":
                self.cmd_cursor = len(self.cmd_line) if (used_l or used_r) else min(len(self.cmd_line), self.cmd_cursor + 1)
                self.mw.refresh()
                return
            if key == "UP":
                if used_l or used_r:
                    self.cmd_cursor = 0
                    self.mw.refresh()
                    return
                if self.cmd_history:
                    if self.history_idx == -1:
                        self.history_idx = len(self.cmd_history) - 1
                    elif self.history_idx > 0:
                        self.history_idx -= 1
                    self.cmd_line = self.cmd_history[self.history_idx]
                    self.cmd_cursor = len(self.cmd_line)
                    self.mw.refresh()
                return
            if key == "DOWN":
                if used_l or used_r:
                    self.cmd_cursor = len(self.cmd_line)
                    self.mw.refresh()
                    return
                if self.cmd_history and self.history_idx != -1:
                    if self.history_idx < len(self.cmd_history) - 1:
                        self.history_idx += 1
                        self.cmd_line = self.cmd_history[self.history_idx]
                    else:
                        self.history_idx = -1
                        self.cmd_line = ""
                    self.cmd_cursor = len(self.cmd_line)
                    self.mw.refresh()
                return
            if key == "<-" and not used_l and not used_r:
                if self.cmd_cursor > 0:
                    self.cmd_line = (
                        self.cmd_line[:self.cmd_cursor - 1]
                        + self.cmd_line[self.cmd_cursor:]
                    )
                    self.cmd_cursor -= 1
                if not self.cmd_line:
                    self.cmd_active = False
                self.mw.refresh()
                return
            if key == "DEL" and not used_l and not used_r:
                if self.cmd_cursor < len(self.cmd_line):
                    self.cmd_line = (
                        self.cmd_line[:self.cmd_cursor]
                        + self.cmd_line[self.cmd_cursor + 1:]
                    )
                if not self.cmd_line:
                    self.cmd_active = False
                self.mw.refresh()
                return
            if key == "ENTER" and not used_r:
                self._commit_command_line(enter_after=True)
                return
            if key == "EVAL" and not used_l and not used_r:
                self._commit_command_line(enter_after=False, eval_after=True)
                return
            in_prg_lit = self.cmd_line.lstrip().startswith("«")
            in_str_lit = self.cmd_line.lstrip().startswith('"')
            if in_str_lit and not used_l and not used_r and key in ("+", "-", "*", "/", "^"):
                self._insert_cmd_text(key)
                return
            is_alg = self.cmd_line.lstrip().startswith(("'", "(", "[", "{")) or self.alpha
            if is_alg and not in_prg_lit:
                if not used_l and not used_r:
                    if key in ("+", "-", "*", "/"):
                        self._insert_cmd_text(key)
                        return
                    if key == "Y^X":
                        self._insert_cmd_text("^")
                        return
                    if key == "1/X":
                        self._insert_cmd_text("INV()")
                        self.cmd_cursor -= 1
                        self.mw.refresh()
                        return
                    if key in ("SIN", "COS", "TAN", "SQRT"):
                        self._insert_cmd_text(f"{key}()")
                        self.cmd_cursor -= 1
                        self.mw.refresh()
                        return
                elif used_l:
                    l_alg = {
                        "SIN": "ASIN(", "COS": "ACOS(", "TAN": "ATAN(",
                        "SQRT": "^2", "Y^X": "10^(", "1/X": "EXP(",
                    }
                    if key in l_alg:
                        tok = l_alg[key]
                        if tok.endswith("("):
                            self._insert_cmd_text(f"{tok})")
                            self.cmd_cursor -= 1
                            self.mw.refresh()
                        else:
                            self._insert_cmd_text(tok)
                        return
                elif used_r:
                    r_alg = {
                        "SIN": "DERIV(", "COS": "INTG(", "TAN": "SUM(",
                        "Y^X": "LOG(", "1/X": "LN(",
                    }
                    if key in r_alg:
                        self._insert_cmd_text(f"{r_alg[key]})")
                        self.cmd_cursor -= 1
                        self.mw.refresh()
                        return
            elif not used_l and not used_r and (in_prg_lit or self.entry_mode == "PRG"):
                if key in ("+", "-", "*", "/", "SIN", "COS", "TAN", "SQRT", "Y^X", "1/X"):
                    before = self.cmd_line[:self.cmd_cursor]
                    prefix = " " if (before and not before.endswith((" ", "«"))) else ""
                    suffix = "" if self.cmd_line[self.cmd_cursor:].startswith("»") else " "
                    self._insert_cmd_text(f"{prefix}{key}{suffix}")
                    return

        # Abrir linea de comandos desde cero
        if not used_l and not used_r:
            if self.entry_mode == "PRG" and key in ("+", "-", "*", "/", "SIN", "COS", "TAN", "SQRT", "Y^X", "1/X"):
                self._insert_cmd_text(f"{key} ")
                return
            if key in "0123456789.":
                self._insert_cmd_text(key)
                return
            if key == "EEX":
                self._insert_cmd_text("1E")
                return
            if key == "TICK":
                self._insert_cmd_text("'")
                return
            if key in ("(", "{", "[", '"', "\u00AB"):
                self._insert_cmd_text(key)
                return

        if self.entry_mode == "PRG" and not self.alpha:
            is_alg = self.cmd_line.lstrip().startswith(("'", "(", "[", "{"))
            if not is_alg:
                prg_token = None
                if not used_l and not used_r and key in ("+", "-", "*", "/", "SIN", "COS", "TAN", "SQRT", "Y^X", "1/X"):
                    prg_token = key
                elif used_l:
                    l_map = {
                        "SIN": "ASIN", "COS": "ACOS", "TAN": "ATAN",
                        "SQRT": "X^2", "Y^X": "10^X", "1/X": "E^X",
                        "SPC": "PI",
                    }
                    if key in l_map:
                        prg_token = l_map[key]
                    elif key == "RIGHT" and not self.cmd_active:
                        prg_token = "X<>Y"
                elif used_r:
                    r_map = {"Y^X": "LOG", "1/X": "LN"}
                    if key in r_map:
                        prg_token = r_map[key]
                if prg_token is not None:
                    self._insert_prg_token(prg_token)
                    return

        # Combinaciones con Left/Right Shift
        if used_r and key == "MTH":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self._rect_to_polar()
            return
        if used_l and key == "MTH":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            cur = getattr(self.mw, "angle_mode", "DEG")
            self._run_cmd("DEG" if cur == "RAD" else "RAD")
            return
        if used_r and key == "CST":
            self.active_menu = "MODES"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_r and key == "PRG":
            if callable(self._on_chars):
                ch = self._on_chars()
                if ch:
                    self._insert_cmd_text(ch)
            return
        if used_r and key == "VAR":
            self.active_menu = "MEM"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_l and key == "CST":
            self.active_menu = "MEM"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_r and key == "ENTER":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self.active_menu = "MATR"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_l and key == "ENTER":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self._open_eqw()
            return
        if used_l and key == "DEL":
            if self.cmd_active:
                self._clear_command_line()
            self._clear_stack()
            return
        if used_l and key == "<-":
            if self.cmd_active:
                self._clear_command_line()
            self._drop_stack()
            return
        if used_l and key == "RIGHT":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self._run_cmd("X<>Y")
            return
        if used_r and key == "UP":
            self.active_menu = "STACK"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_r and key == "DOWN":
            self._run_cmd("VIEW")
            return
        if used_r and key == "EVAL":
            self._undo()
            return
        if used_l and key == "+/-":
            if self.cmd_active and self.active_menu == "EDIT" and callable(self._on_pyedit):
                self._open_pyedit()
            else:
                self._edit_x()
            return
        if used_r and key == "+/-":
            self._recall_last_cmd()
            return
        if used_l and key == "EEX":
            self._run_cmd("CLRG")
            return
        if used_r and key == "EEX":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self._arg_polar()
            return
        if used_l and key == "DOWN":
            self._open_pyedit()
            return
        if used_l and key == "EVAL":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self._push_lastx()
            return
        if (used_l or used_r) and key == "TICK":
            self.active_menu = "MTH"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_r and key == "STO":
            if self.cmd_active:
                self._commit_command_line(enter_after=False)
            self._run_cmd("RCL")
            return
        if used_l and key == "SPC":
            if self.cmd_active:
                stripped = self.cmd_line.lstrip()
                if stripped.startswith("«") or (self.entry_mode == "PRG" and not stripped.startswith(("'", "(", "[", "{", '"'))):
                    self._insert_prg_token("PI")
                    return
                if stripped.startswith(("'", "(", "[", "{", '"')) or self.alpha:
                    self._insert_cmd_text("π")
                    return
                self._commit_command_line(enter_after=False)
            self._run_cmd("PI")
            return
        if used_l and key == "NXT":
            cmds = self._current_menu_commands()
            total_pages = max(1, (len(cmds) + 5) // 6)
            self.menu_page = (self.menu_page - 1) % total_pages
            self.mw.refresh()
            return
        if used_r and key == "NXT":
            self.active_menu = "MTH"
            self.menu_page = 0
            self.mw.refresh()
            return

        # Shifts de las filas 5-8: delimitadores y simbolos
        if used_l and key in ("/", "*", "-", "+", "0", "."):
            pair_map = {"/": "()", "*": "[]", "-": "\u00AB\u00BB", "+": "{}"}
            if key in pair_map:
                self._insert_cmd_text(pair_map[key])
                self.cmd_cursor -= 1
                self.mw.refresh()
            elif key == "0":
                self._insert_cmd_text("=")
            elif key == ".":
                self._insert_cmd_text(",")
            return
        if used_r and key in ("/", "*", "-", "+", "0", ".", "SPC"):
            if key == "/":
                self._insert_cmd_text("#")
            elif key == "*":
                self._insert_cmd_text("_")
            elif key == "-":
                self._insert_cmd_text('""')
                self.cmd_cursor -= 1
                self.alpha = True
                self.mw.refresh()
            elif key == "+":
                self._insert_cmd_text("::")
                self.cmd_cursor -= 1
                self.mw.refresh()
            elif key == "0":
                self._insert_cmd_text("→")
            elif key == ".":
                if self.cmd_active:
                    self._insert_cmd_text("\n")
            elif key == "SPC":
                self._insert_cmd_text("∠")
            return

        # Shifts de las filas 5-8: menus HP-48GX (Verde + 1..9)
        if used_r and key in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
            menu_map = {
                "1": "I/O",
                "2": "LIBRARY",
                "3": "EQ LIB",
                "4": "TIME",
                "5": "STAT",
                "6": "UNITS",
                "7": "SOLVE",
                "8": "PLOT",
                "9": "SYMBOLIC",
            }
            self.active_menu = menu_map[key]
            self.menu_page = 0
            self.mw.refresh()
            return

        # Si hay cmd_line activa antes de una funcion/operador, comprometerla primero
        if self.cmd_active and key in ("SIN", "COS", "TAN", "SQRT", "Y^X", "1/X", "STO", "+", "-", "*", "/"):
            self._commit_command_line(enter_after=False)

        # Fila 3: funciones cientificas + sus shifts
        if key in ("SIN", "COS", "TAN") and used_r:
            calc_map = {"SIN": "DERIV", "COS": "INTG", "TAN": "SUM"}
            self._insert_cmd_text(f"'{calc_map[key]}()")
            self.cmd_cursor -= 1
            self.mw.refresh()
            return
        if key == "SIN":
            self._run_cmd("ASIN" if used_l else "SIN")
            return
        if key == "COS":
            self._run_cmd("ACOS" if used_l else "COS")
            return
        if key == "TAN":
            self._run_cmd("ATAN" if used_l else "TAN")
            return
        if key == "SQRT":
            if used_r:
                self._x_root_y()
            else:
                self._run_cmd("X^2" if used_l else "SQRT")
            return
        if key == "Y^X":
            if used_l:
                self._run_cmd("10^X")
            elif used_r:
                self._run_cmd("LOG")
            else:
                if len(self.obj_stack) >= 2 and (isinstance(self.obj_stack[0], HP48Complex) or isinstance(self.obj_stack[1], HP48Complex)):
                    self._save_undo()
                    a = self.obj_stack[0]
                    b = self.obj_stack[1]
                    cx = complex(a.re, a.im) if isinstance(a, HP48Complex) else complex(float(a), 0.0)
                    cy = complex(b.re, b.im) if isinstance(b, HP48Complex) else complex(float(b), 0.0)
                    try:
                        res = cy ** cx
                    except Exception:
                        self.mw.display.setText("ERROR")
                        return
                    self.obj_stack = [HP48Complex(float(res.real), float(res.imag))] + self.obj_stack[2:]
                    self._sync_mw_from_obj_stack()
                    self.mw.refresh()
                else:
                    self._run_cmd("Y^X")
                    self._on_binary_pop()
            return
        if key == "1/X":
            if used_l:
                self._run_cmd("E^X")
            elif used_r:
                self._run_cmd("LN")
            else:
                self._run_cmd("1/X")
            return

        if key == "STO":
            self._run_cmd("STO")
            return

        if key in self._OP_TECLAS:
            self._save_undo()
            self._apply_binary_op(key)
            return

        if key == "ENTER":
            self._save_undo()
            top = self.obj_stack[0] if self.obj_stack else 0.0
            self._push_object(top, lift=True)
            return
        if key in ("+/-", "CHS"):
            if self.obj_stack and isinstance(self.obj_stack[0], HP48Complex):
                self._save_undo()
                c = self.obj_stack[0]
                self.obj_stack[0] = HP48Complex(-c.re, -c.im)
                self._sync_mw_from_obj_stack()
                self.mw.refresh()
            else:
                self.mw.press_key("tecla42")
                self._sync_obj_after_unary_mw()
            return
        if key == "<-":
            self._save_undo()
            self._drop_stack()
            return
        if key == "DEL":
            self.mw.clear_x()
            if self.obj_stack:
                self.obj_stack[0] = 0.0
                self._sync_mw_from_obj_stack()
            return
        if key == "DROP":
            self._drop_stack()
            return
        if key in ("MTH", "PRG", "CST", "VAR"):
            self.active_menu = key
            self.menu_page = 0
            self.mw.refresh()
            return
        if key == "MATR":
            self.active_menu = "MATR"
            self.menu_page = 0
            self.mw.refresh()
            return
        if key == "NXT":
            cmds = self._current_menu_commands()
            total_pages = max(1, (len(cmds) + 5) // 6)
            self.menu_page = (self.menu_page + 1) % total_pages
            self.mw.refresh()
            return
        if key == "SPC":
            self._save_undo()
            top = self.obj_stack[0] if self.obj_stack else 0.0
            self._push_object(top, lift=True)
            return
        if key == "RIGHT":
            self._run_cmd("X<>Y")
            return
        if key == "LEFT" and not used_r:
            self._edit_x()
            return
        if key == "DOWN":
            self._roll_down()
            return
        if key == "UP":
            self._roll_up()
            return
        if key == "EVAL":
            self._eval_top()
            return

    def press_softkey(self, index: int):
        labels = self._page_slice()
        if not (0 <= index < len(labels)):
            return
        cmd = labels[index]
        if not cmd:
            return
        self._run_cmd(cmd)

    def get_display_state(self) -> dict:
        angle = getattr(self.mw, "angle_mode", "DEG")
        cmplx = self._is_complex_mode()
        if self.lcd_form is not None:
            menu = (self.lcd_form.softkeys() + [""] * 6)[:6]
            return {
                "header": f"{{ {' '.join(self.dir_path)} }}  {angle}",
                "levels": ["", "", "", ""],
                "menu": menu,
                "cmd_active": False,
                "cmd_line": "",
                "cmd_cursor": 0,
                "lcd_form": self.lcd_form.to_view_dict(),
                "annunciators": {
                    "SHIFT_L": self.lshift,
                    "SHIFT_R": self.rshift,
                    "ALPHA": self.alpha,
                    "RAD": angle == "RAD",
                    "GRAD": angle == "GRAD",
                    "PRG": self.entry_mode == "PRG",
                    "BUSY": False,
                },
            }
        cmds = self._current_menu_commands()
        total_pages = max(1, (len(cmds) + 5) // 6)
        header = f"{{ {' '.join(self.dir_path)} }}  {angle}"
        if cmplx:
            header += "  CMPLX"
        if self.entry_mode == "PRG":
            header += "  PRG"
        header += f"  [{self.active_menu} {self.menu_page + 1}/{total_pages}]"

        fmt = self.mw.format_number
        def _fmt_lvl(idx: int) -> str:
            if idx >= len(self.obj_stack):
                return ""
            obj = self.obj_stack[idx]
            if idx == 0 and isinstance(obj, (int, float)):
                disp = self.mw.display.text().strip()
                return disp or fmt(float(obj))
            return format_hp48_object(obj, fmt, base=self.base_mode, word_size=self.word_size)

        pymath = self.mw.pymodules.get("PyMATH")
        has_pending = (
            getattr(self.mw, "pending", None) is not None
            or (pymath is not None and hasattr(pymath, "is_pending") and pymath.is_pending())
        )
        if has_pending:
            lvl1 = self.mw.display.text().strip() or _fmt_lvl(0) or fmt(0.0)
        elif self.cmd_active and not self.has_x:
            lvl1 = ""
        elif self.obj_stack:
            lvl1 = _fmt_lvl(0)
        else:
            lvl1 = self.mw.display.text().strip() or fmt(0.0)

        levels = [
            _fmt_lvl(3),
            _fmt_lvl(2),
            _fmt_lvl(1),
            lvl1,
        ]
        return {
            "lshift": self.lshift,
            "rshift": self.rshift,
            "alpha": bool(getattr(self.mw, "flag_alpha", False) or self.alpha),
            "user": bool(getattr(self.mw, "flag_user", False)),
            "header": header,
            "levels": levels,
            "menu_labels": self._page_slice(),
            "cmd_active": self.cmd_active,
            "cmd_line": self.cmd_line,
            "cmd_cursor": self.cmd_cursor,
        }

    def export_state(self) -> dict:
        flags_raw = getattr(self.mw, "flags", {})
        flags_num_raw = getattr(self.mw, "flags_numeric", {})
        return {
            "obj_stack": list(self.obj_stack),
            "stack_depth": int(self.stack_depth),
            "has_x": bool(self.has_x),
            "extra_stack": list(self.extra_stack),
            "root_dir": self.root_dir,
            "dir_path": list(self.dir_path),
            "port_capacity": int(self.port_store.port_capacity),
            "ports": {int(p): dict(entries) for p, entries in self.port_store.ports.items()},
            "attached_libs": [int(lid) for lid in sorted(self.port_store.attached.keys())],
            "active_lib_id": self.active_lib_id,
            "flags": {int(k): bool(v) for k, v in flags_raw.items()} if isinstance(flags_raw, dict) else {},
            "flags_numeric": {int(k): bool(v) for k, v in flags_num_raw.items()} if isinstance(flags_num_raw, dict) else {},
            "angle_mode": str(getattr(self.mw, "angle_mode", "DEG")),
            "display_mode": str(getattr(self.mw, "display_mode", "FIX")),
            "display_digits": int(getattr(self.mw, "display_digits", 4)),
            "coord_mode": str(self.coord_mode),
            "base_mode": str(self.base_mode),
            "word_size": int(self.word_size),
            "stat_xcol": int(self.stat_xcol),
            "stat_ycol": int(self.stat_ycol),
            "ppar": dict(self.ppar),
            "iopar": dict(self.iopar),
            "clock_offset_seconds": float(self.clock_offset_seconds),
            "alarms": list(self.alarms),
            "active_menu": str(self.active_menu),
            "menu_page": int(self.menu_page),
            "cmd_history": list(self.cmd_history),
            "rpl_err_state": dict(self._rpl_err_state),
        }

    def import_state(self, state: dict) -> bool:
        if not isinstance(state, dict):
            return False
        if isinstance(state.get("obj_stack"), list):
            self.obj_stack = list(state["obj_stack"])
        if "stack_depth" in state:
            self.stack_depth = int(state["stack_depth"])
        if "has_x" in state:
            self.has_x = bool(state["has_x"])
        if isinstance(state.get("extra_stack"), list):
            self.extra_stack = list(state["extra_stack"])
        if isinstance(state.get("root_dir"), HP48Directory):
            self.root_dir = state["root_dir"]
        raw_path = state.get("dir_path")
        if isinstance(raw_path, list) and raw_path:
            cur = self.root_dir
            valid = ["HOME"]
            for seg in raw_path[1:]:
                nxt = cur.entries.get(seg)
                if isinstance(nxt, HP48Directory):
                    valid.append(seg)
                    cur = nxt
                else:
                    break
            self.dir_path = valid
        else:
            self.dir_path = ["HOME"]

        cap = int(state.get("port_capacity", self.port_store.port_capacity))
        self.port_store = HP48PortStore(port_capacity=cap)
        raw_ports = state.get("ports")
        if isinstance(raw_ports, dict):
            for p_idx, entries in raw_ports.items():
                pid = int(p_idx)
                if pid in self.port_store.ports and isinstance(entries, dict):
                    self.port_store.ports[pid] = dict(entries)
        for lid in state.get("attached_libs", []) or []:
            lib_obj = None
            for pid in (0, 1, 2):
                for val in self.port_store.ports[pid].values():
                    if isinstance(val, HP48Library) and int(val.lib_id) == int(lid):
                        lib_obj = val
                        break
                if lib_obj is not None:
                    break
            if lib_obj is not None:
                self.port_store.attached[int(lid)] = lib_obj
        self.active_lib_id = state.get("active_lib_id")

        if hasattr(self.mw, "flags") and isinstance(state.get("flags"), dict):
            self.mw.flags.clear()
            for k, v in state["flags"].items():
                self.mw.flags[int(k)] = bool(v)
        if hasattr(self.mw, "flags_numeric") and isinstance(state.get("flags_numeric"), dict):
            self.mw.flags_numeric.clear()
            for k, v in state["flags_numeric"].items():
                self.mw.flags_numeric[int(k)] = bool(v)

        angle = state.get("angle_mode")
        if angle in ("DEG", "RAD", "GRAD"):
            try:
                self.mw.angle_mode = angle
            except Exception:
                pass
        if "display_mode" in state:
            try:
                self.mw.display_mode = str(state["display_mode"])
            except Exception:
                pass
        if "display_digits" in state:
            try:
                self.mw.display_digits = int(state["display_digits"])
            except Exception:
                pass

        for attr in ("coord_mode", "base_mode", "active_menu"):
            if attr in state:
                setattr(self, attr, str(state[attr]))
        for attr in ("word_size", "stat_xcol", "stat_ycol", "menu_page"):
            if attr in state:
                setattr(self, attr, int(state[attr]))
        if "clock_offset_seconds" in state:
            self.clock_offset_seconds = float(state["clock_offset_seconds"])
        if isinstance(state.get("ppar"), dict):
            self.ppar = dict(state["ppar"])
        if isinstance(state.get("iopar"), dict):
            self.iopar = dict(state["iopar"])
            self.io_service = HP48IOService(self.iopar)
        if isinstance(state.get("alarms"), list):
            self.alarms = list(state["alarms"])
        if isinstance(state.get("cmd_history"), list):
            self.cmd_history = list(state["cmd_history"])
        if isinstance(state.get("rpl_err_state"), dict):
            self._rpl_err_state = {
                "errn": float(state["rpl_err_state"].get("errn", 0.0)),
                "errm": str(state["rpl_err_state"].get("errm", "")),
            }

        self._sync_mw_from_obj_stack()
        self.mw.refresh()
        return True

    def save_state(self, path=None):
        target = path if path is not None else self.state_path
        return save_hp48_state(target, self.export_state())

    def load_state(self, path=None) -> bool:
        target = path if path is not None else self.state_path
        data = load_hp48_state(target)
        if data is None:
            return False
        return self.import_state(data)
