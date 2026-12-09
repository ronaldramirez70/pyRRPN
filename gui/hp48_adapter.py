"""Adaptador entre HP48GXWindow y MainWindow/PyMATH."""

from core.matrix_menu import get_matrix_menu_commands
from gui.xeq_registry import build_xeq_registry


class HP48Adapter:
    """Puente entre HP48GXWindow/HP48GXPreview y el motor MainWindow + PyMATH."""

    KEY_ID_MAP = {
        "r1c1": "MTH",
        "r1c2": "PRG",
        "r1c3": "CST",
        "r1c4": "VAR",
        "r1c6": "NXT",
        "r2c2": "STO",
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

    def __init__(self, main_window):
        self.mw = main_window
        self._xeq = build_xeq_registry(main_window)
        self.active_menu = "MTH"
        self.menu_page = 0
        self.lshift = False
        self.rshift = False
        self.alpha = False
        self.stack_depth = 1
        self._menus = {
            "MTH": [
                "SIN", "COS", "TAN", "SQRT", "Y^X", "1/X",
                "LN", "EXP", "LOG", "10^X", "MAGZ", "MTRW",
            ],
            "MODES": [
                "DEG", "RAD", "GRAD", "FIX", "SCI", "ENG",
                "CMPLX", "DEC,", "SF", "CF", "FS?", "FC?",
            ],
            "MEM": [
                "STO", "RCL", "X<>", "VIEW", "CLRG", "CLX",
            ],
            "CST": [
                "CMPLX", "MTRW", "MAGZ", "PI", "X<>Y", "CONF",
            ],
            "PRG": [
                "CAT", "CONF", "MTRW", "MMENU", "XEQ", "CMPLX",
            ],
        }

    def _is_complex_mode(self) -> bool:
        flags = getattr(self.mw, "flags_numeric", None)
        return bool(flags and flags.get(9, False))

    def _current_menu_commands(self) -> list[str]:
        if self.active_menu == "MATR":
            return get_matrix_menu_commands(self._is_complex_mode())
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

    def _run_cmd(self, cmd: str):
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
        if cmd in ("SF", "CF", "FS?", "FC?", "FIX", "SCI", "ENG", "STO", "RCL", "X<>", "VIEW", "XEQ"):
            self.mw.set_pending(cmd)
            self.mw.refresh()
            return

        pymath = self.mw.pymodules.get("PyMATH")
        if pymath and cmd in pymath.functions():
            pymath.functions()[cmd]()
            self.mw.refresh()
            return
        if cmd in self._xeq:
            self._xeq[cmd]()
            self.mw.refresh()
            return
        fn = getattr(self.mw, "_execute_xeq", None)
        if callable(fn):
            fn(cmd)

    def _drop_stack(self):
        st = self.mw.stack
        st.X = st.Y
        st.Y = st.Z
        st.Z = st.T
        self.mw.typing = False
        self.mw.entry = ""
        self.stack_depth = max(1, self.stack_depth - 1)
        self.mw.refresh()

    def _clear_stack(self):
        st = self.mw.stack
        st.X = 0.0
        st.Y = 0.0
        st.Z = 0.0
        st.T = 0.0
        self.mw.typing = False
        self.mw.entry = ""
        self.stack_depth = 1
        self.mw.refresh()

    def press_key(self, key: str):
        if key.startswith("soft_") and len(key) == 6:
            idx = ord(key[-1]) - 65
            self.press_softkey(idx)
            return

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
            self.alpha = not self.alpha
            self.mw.press_key("teclaalpha")
            self.lshift = False
            self.rshift = False
            return

        used_l = self.lshift
        used_r = self.rshift
        self.lshift = False
        self.rshift = False

        # Combinaciones con Left/Right Shift
        if used_l and key == "MTH":
            cur = getattr(self.mw, "angle_mode", "DEG")
            self._run_cmd("DEG" if cur == "RAD" else "RAD")
            return
        if used_r and key == "CST":
            self.active_menu = "MODES"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_l and key == "CST":
            self.active_menu = "MEM"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_r and key == "ENTER":
            self.active_menu = "MATR"
            self.menu_page = 0
            self.mw.refresh()
            return
        if used_l and key == "DEL":
            self._clear_stack()
            return
        if used_l and key == "<-":
            self._drop_stack()
            return
        if used_l and key == "RIGHT":
            self._run_cmd("X<>Y")
            return
        if used_l and key == "STO":
            self._run_cmd("RCL")
            return
        if used_l and key == "SPC":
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

        # Fila 3: funciones cientificas + sus shifts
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
            self._run_cmd("X^2" if used_l else "SQRT")
            return
        if key == "Y^X":
            if used_l:
                self._run_cmd("10^X")
            elif used_r:
                self._run_cmd("LOG")
            else:
                self._run_cmd("Y^X")
                self.stack_depth = max(1, self.stack_depth - 1)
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

        key_map = {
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
            "ENTER": "tecla41",
            "+/-": "tecla42",
            "CHS": "tecla42",
            "EEX": "tecla43",
            "<-": "tecla44",
            "-": "tecla51",
            "+": "tecla61",
            "*": "tecla71",
            "/": "tecla81",
        }
        if key in key_map:
            was_typing = getattr(self.mw, "typing", False)
            prev_y = self.mw.stack.Y
            self.mw.press_key(key_map[key])
            if key == "ENTER":
                self.stack_depth = min(4, self.stack_depth + 1)
            elif key in ("+", "-", "*", "/"):
                self.stack_depth = max(1, self.stack_depth - 1)
            elif key in "0123456789." and not was_typing and self.mw.stack.Y != prev_y:
                self.stack_depth = min(4, self.stack_depth + 1)
            return

        if key == "DEL":
            self.mw.clear_x()
            return
        if key == "DROP":
            self._drop_stack()
            return
        if key in ("MTH", "PRG", "CST"):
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
            self.mw.enter()
            self.stack_depth = min(4, self.stack_depth + 1)
            return
        if key == "ON":
            if getattr(self.mw, "pending", None) is not None or getattr(self.mw, "typing", False):
                self.mw.pending = None
                self.mw.typing = False
                self.mw.entry = ""
                self.mw.refresh()
            else:
                self.mw.press_key("teclaon")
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
        cmds = self._current_menu_commands()
        total_pages = max(1, (len(cmds) + 5) // 6)
        header = f"{{ HOME }}  {angle}"
        if cmplx:
            header += "  CMPLX"
        header += f"  [{self.active_menu} {self.menu_page + 1}/{total_pages}]"

        fmt = self.mw.format_number
        stack = self.mw.stack
        lvl1 = self.mw.display.text().strip() or fmt(stack.X)

        depth = self.stack_depth
        if stack.T != 0.0:
            depth = max(depth, 4)
        elif stack.Z != 0.0:
            depth = max(depth, 3)
        elif stack.Y != 0.0:
            depth = max(depth, 2)

        levels = [
            fmt(stack.T) if depth >= 4 else "",
            fmt(stack.Z) if depth >= 3 else "",
            fmt(stack.Y) if depth >= 2 else "",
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
        }
