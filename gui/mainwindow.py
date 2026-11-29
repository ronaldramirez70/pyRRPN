# =========================================================
# pyRRPN - MainWindow
# Archivo: gui/mainwindow.py
# =========================================================

from PySide6.QtWidgets import QMainWindow, QLabel, QWidget, QDialog, QMessageBox, QInputDialog
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt

import math
import re
from pathlib import Path

from core.stack import Stack
from core.operators import OPERATORS
from core.program import Instruction, Op, Program, VMContext, save_program, load_program, MODULE_FUNCTIONS
from core.stats import StatsBlock
from typing import Optional
from gui.assets import bmp
from gui.input_controller import InputController
from gui.input_controller import (
    Backspace,
    ClearEntry,
    ClearX,
    ExecutePendingOp,
    ExecuteXeq,
    InputController,
    NegateX,
    RecordInstruction,
    RefreshAnnunciators,
    RefreshDisplay,
    SetDisplay,
    SetLastX,
    SetNumericFlag,
    SetPending,
    SetProgramPc,
    ShowProgramLine,
    ShowStackX,
    ToggleAlpha,
    TogglePrgm,
)


class MainWindow(QMainWindow):

 # Fuente HP-41C (se setea desde main.py al cargar fonts/41chrset.ttf)
    HP41_FONT_FAMILY: str | None = None

    # =====================================================
    # GRID SYSTEM
    # =====================================================
    GRID_Y = 110
    CELL_H = 60
    TOP_X = 42
    CELL_W_TOP = 60
    BOTTOM_X = 38
    CELL_W_BOTTOM = 76
    SMALL_KEYS_Y = 110

    # =====================================================
    # INIT
    # =====================================================
    def __init__(self, pymodules=None):
        super().__init__()
        self.input_controller = InputController()
        self.stack = Stack()
        self.entry = ""
        self.typing = False
        self.pending = None
        self.pending_digits = ""
        self.quiet = False
        self.fix_digits = 4
        self.display_mode = "FIX"

        # FLAGS HP41
        self.flag_user = False
        self.flag_shift = False
        self.flag_prgm = False
        self.flag_alpha = False

        # Fase 16.8: 56 flags (0-55), como HP-41C
        self.flags_numeric = {i: False for i in range(56)}
        # Fase 20.4: persistencia de flags 00-10
        self._flags_path = Path(__file__).resolve().parent.parent / "config" / "flags.json"
        self._load_flags()

        self.registers = {}
        config = None
        # Fase 13.2: VM de programas (Sesión A — estado)
        self.program: Optional[Program] = None
        self.run_mode: bool = False
        self.output_state = {"status": "idle", "values": [], "index": 0}

        # XEQ registry
        from gui.xeq_registry import build_xeq_registry
        self.xeq_registry = build_xeq_registry(self)

        # Keymap
        self.create_keymap()

        self.alpha_buffer = ""   # Fase 17.7: alpha_buffer persistente entre run() calls

        self._pending_lbl_alpha = None

        # Fase 20.6: visor secuencial de CATALOG
        self.catalog_active = False
        self.catalog_list = []
        self.catalog_index = 0
        self.catalog_title = ""

        # Fase 21: estadísticas Σ (HP-41C)
        # El dict de registers es COMPARTIDO con StatsBlock para que
        # RCL 01 muestre el n real y STO 03 pise Σx² (comportamiento HP-41C).
        self.stats = StatsBlock(base=1)
        self.stats.registers = self.registers

        # =================================================
        # CARGA DE MÓDULOS VIRTUALES
        # =================================================
        from core.modules import AVAILABLE_PYMODULES
        from gui.config_loader import load_config

        if pymodules is not None:
            modules = pymodules
            print(f"PyModules (inyectados): {', '.join(sorted(modules.keys())) or '(ninguno)'}")
        else:
            config = load_config()
            enabled = config.get("enabled", [])
            disabled = config.get("disabled", [])
            self.quiet = config.get("quiet", False)

            if not enabled:
                modules = {}
                print("PyModules: ninguno cargado (config mínima)")
            else:
                modules = {
                    k: v for k, v in AVAILABLE_PYMODULES.items()
                    if k in enabled and k not in disabled
                }
                print(f"PyModules cargados: {', '.join(sorted(modules.keys())) or '(ninguno)'}")

        self.pymodules = {}
        self.pymodule_catalog = {}

        for name, cls in modules.items():
            mod = cls(self)
            self.pymodules[name] = mod

            for fname, fcall in mod.functions().items():
                self.xeq_registry[fname] = fcall

            self.pymodule_catalog[name] = mod.catalog()
            for key_id, fname in mod.key_assignments().items():
                if key_id in self.keymap:
                    current = self.keymap[key_id].get("shift")
                    if current is None or current == self.not_implemented:
                        self.keymap[key_id]["shift"] = mod.functions()[fname]


        self.xeq_registry["CATALOG"] = self.xeq_catalog_prompt
        self.xeq_registry["CATALOG 1"] = self.catalog_programs
        self.xeq_registry["CATALOG 2"] = self.catalog_registers
        self.xeq_registry["CATALOG 3"] = self.catalog_flags

        self.xeq_registry["PSE"] = self.xeq_pse
        self.xeq_registry["PROMPT"] = self.xeq_prompt
        self.xeq_registry["SAVE"] = self.xeq_save
        self.xeq_registry["LOAD"] = self.xeq_load
        # Fase 15.1
        self.xeq_registry["%"] = self.xeq_percent
        self.xeq_registry["%CH"] = self.xeq_percent_change
        self.xeq_registry["MOD"] = self.xeq_mod
        self.xeq_registry["RND"] = self.xeq_round
        self.xeq_registry["R^"] = self.xeq_roll_up
        self.xeq_registry["RUP"] = self.xeq_roll_up
        self.xeq_registry["RDN"] = self.xeq_roll_down
        self.xeq_registry["X<>Y"] = self.xeq_swap
        self.xeq_registry["CHS"] = self.xeq_chs
        self.xeq_registry["D-R"] = self.xeq_deg_to_rad
        self.xeq_registry["R-D"] = self.xeq_rad_to_deg
        self.xeq_registry["P-R"] = self.p2r
        self.xeq_registry["R-P"] = self.r2p
        # Fase 15.2 — alias unarios HP-41C con ^
        self.xeq_registry["1/X"] = lambda: self.unary("inv")
        self.xeq_registry["10^X"] = lambda: self.unary("exp10")
        self.xeq_registry["E^X"] = lambda: self.unary("exp")
        self.xeq_registry["X^2"] = lambda: self.unary("square")
        self.xeq_registry["Y^X"] = self.power

        # Fase 15.3 — registros XEQ
        self.xeq_registry["ST+"] = self.xeq_sto_add
        self.xeq_registry["ST-"] = self.xeq_sto_sub
        self.xeq_registry["ST*"] = self.xeq_sto_mul
        self.xeq_registry["ST/"] = self.xeq_sto_div
        self.xeq_registry["ARCL"] = self.xeq_arcl
        self.xeq_registry["CLRG"] = self.xeq_clrg
        self.xeq_registry["VIEW"] = self.xeq_view

        # Fase 15.4 — flags XEQ
        self.xeq_registry["SF"] = self.xeq_sf
        self.xeq_registry["CF"] = self.xeq_cf
        self.xeq_registry["FS?"] = self.xeq_fs_question
        self.xeq_registry["FC?"] = self.xeq_fc_question
        self.xeq_registry["FC?C"] = self.xeq_fc_question_c

        # Fase 16.3 — ALPHA
        self.xeq_registry["CLA"] = self.xeq_cla
        self.xeq_registry["ASTO"] = self.xeq_asto
        self.xeq_registry["ISG"] = self._handle_isg_prgm
        self.xeq_registry["DSE"] = self._handle_dse_prgm
        self.xeq_registry["RCL IND"] = self._handle_rcl_ind_prgm
        self.xeq_registry["STO IND"] = self._handle_sto_ind_prgm
        self.xeq_registry["ASTO IND"] = self._handle_asto_ind_prgm
        self.xeq_registry["EXPORT"] = self.xeq_export_hp41
        self.xeq_registry["IMPORT"] = self.xeq_import_hp41

        # Fase 22++++++: RCL/VIEW sobre registros de pila y LASTX
        self.xeq_registry["RCL X"] = lambda: self._rcl_register("X")
        self.xeq_registry["RCL Y"] = lambda: self._rcl_register("Y")
        self.xeq_registry["RCL Z"] = lambda: self._rcl_register("Z")
        self.xeq_registry["RCL T"] = lambda: self._rcl_register("T")
        self.xeq_registry["RCL L"] = lambda: self._rcl_register("L")
        self.xeq_registry["VIEW X"] = lambda: self._view_register("X")
        self.xeq_registry["VIEW Y"] = lambda: self._view_register("Y")
        self.xeq_registry["VIEW Z"] = lambda: self._view_register("Z")
        self.xeq_registry["VIEW T"] = lambda: self._view_register("T")
        self.xeq_registry["VIEW L"] = lambda: self._view_register("L")

        # =================================================
        # CARGA DE PUENTES (bridges)
        # =================================================
        from core.bridges import AVAILABLE_BRIDGES
        from core.bridges.base_bridge import BaseBridge

        self.bridges = {}
        self.bridges_available = {}

        for name, cls in AVAILABLE_BRIDGES.items():
            if not (isinstance(cls, type) and issubclass(cls, BaseBridge)):
                print(f"BRIDGE: {name} no hereda de BaseBridge, se omite")
                continue
            try:
                bridge = cls(self)
                self.bridges[name] = bridge
                self.bridges_available[name] = bridge.available()
                print(f"BRIDGE: {name} disponible={self.bridges_available[name]}")
            except Exception as e:
                print(f"BRIDGE: {name} falló al instanciar: {e}")

        # VFD (display físico opcional por serial) — configurable
        self.vfd = None
        vfd_cfg = config.get("vfd", {}) if config else {}
        if vfd_cfg.get("enabled", False):
            self._connect_vfd(
                vfd_cfg.get("port", "COM3"),
                int(vfd_cfg.get("baud", 9600)),
            )
        else:
            self._log("VFD: deshabilitada en config")

        # v1.8.0: VMContext persistente (al final, después de todos los widgets)
        from core.program import VMContext
        self.vm_context = VMContext(
            stack=self.stack,
            registers=self.registers,
            flags=self.flags_numeric,
            alpha_buffer=self.alpha_buffer,
            angle_mode="RAD",   # valor inicial
            dispatch=self._xeq_dispatch_vm,
            unary_dispatch=self._unary_dispatch_vm,
            binary_dispatch=self._binary_dispatch_vm,
            on_display=self._on_vm_display,
        )

        # Crear la UI
        self.init_ui()

    @property
    def angle_mode(self):
        """v1.8.0: delega a vm_context (fuente de verdad única)."""
        return self.vm_context.angle_mode

    @angle_mode.setter
    def angle_mode(self, value):
        self.vm_context.angle_mode = value

    def _state_prop(attr):
        return property(
            lambda self: getattr(self.input_controller.state, attr),
            lambda self, val: setattr(self.input_controller.state, attr, val),
        )

    catalog_active = _state_prop("catalog_active")
    catalog_index = _state_prop("catalog_index")
    catalog_list = _state_prop("catalog_list")
    flag_prgm = _state_prop("flag_prgm")
    flag_alpha = _state_prop("flag_alpha")
    flag_shift = _state_prop("flag_shift")
    flag_user = _state_prop("flag_user")
    pending = _state_prop("pending")
    pending_required = _state_prop("pending_required")
    pending_digits = _state_prop("pending_digits")
    _pending_lbl_alpha = _state_prop("_pending_lbl_alpha")
    typing = _state_prop("typing")
    entry = _state_prop("entry")
    alpha_buffer = _state_prop("alpha_buffer")
    run_mode = _state_prop("run_mode")
    del _state_prop

    # =====================================================
    # UI (delegada)
    # =====================================================
    def init_ui(self):
        from gui.ui_builder import build_ui
        build_ui(self)

    # =====================================================
    # KEYMAP (delegado)
    # =====================================================
    def create_keymap(self):
        from gui.keymap import build_keymap
        self.keymap = build_keymap(self)

    # =====================================================
    # CONFIGURACIÓN DE MÓDULOS (menú)
    # =====================================================
    def open_config(self):
        from gui.module_config_dialog import ModuleConfigDialog
        from gui.config_loader import load_config, save_config
        from core.modules import AVAILABLE_PYMODULES

        config = load_config()
        dialog = ModuleConfigDialog(
            AVAILABLE_PYMODULES,
            config.get("enabled", []),
            quiet=config.get("quiet", False),
            vfd_config=config.get("vfd", {}),
            gui=config.get("gui", "bmp"),          # ← NUEVO
            parent=self,
        )
        if dialog.exec() == QDialog.Accepted:
            selected = dialog.get_selected()
            quiet = dialog.get_quiet()
            vfd_cfg = dialog.get_vfd_config()
            gui = dialog.get_gui()                  # ← NUEVO
            save_config(selected, quiet=quiet, vfd=vfd_cfg, gui=gui)

            # Reconectar VFD en caliente
            if vfd_cfg.get("enabled"):
                self._connect_vfd(vfd_cfg["port"], int(vfd_cfg["baud"]))
            else:
                if self.vfd is not None:
                    try:
                        self.vfd.close()
                    except Exception:
                        pass
                    self.vfd = None
                self._log("VFD: deshabilitada")

            vfd_txt = (
                f"habilitada ({vfd_cfg['port']}, {vfd_cfg['baud']})"
                if vfd_cfg.get("enabled") else "deshabilitada"
            )
            QMessageBox.information(
                self,
                "Configuración guardada",
                f"Módulos: {', '.join(selected) or '(ninguno)'}\n"
                f"Modo silencioso: {'sí' if quiet else 'no'}\n"
                f"VFD: {vfd_txt}\n\n"
                "Reinicia la app para aplicar cambios de módulos.",
            )

    def show_about(self):
        QMessageBox.about(
            self,
            "Acerca de pyRRPN",
            "pyRRPN — Emulador de HP-41C\n"
            "Versión 1.0\n\n"
            "Módulos cargados: " + ", ".join(sorted(self.pymodules.keys()))
        )

    # =====================================================
    # INPUT
    # =====================================================

    def input_digit(self, d):
        self._apply_actions(self.input_controller.input_digit(d))

##    def input_digit(self, d):
##        if not self.typing:
##            self.entry = ""
##            self.typing = True
##
##        if "e" in self.entry.lower():
##            mant, exp = self.entry.lower().split("e", 1)   # ← ya tiene maxsplit=1 ✅
##            exp_digits = exp.lstrip("-")
##            if len(exp_digits) >= 2:
##                self._log(f"input_digit: exponente lleno (2 dígitos), ignoro '{d}'")
##                return
##        else:
##            # Sin exponente: máximo 10 dígitos significativos (HP-41C)
##            ndigits = sum(c.isdigit() for c in self.entry)
##            if ndigits >= 10:
##                self._log(f"input_digit: mantisa llena (10 dígitos), ignoro '{d}'")
##                return
##        self.entry += d
##        self.flags_numeric[22] = True
##        self.flags_numeric[23] = False
##        self._log(f"input_digit({d}): entry={self.entry}, typing={self.typing}")
##        if "e" in self.entry.lower():
##            mant, exp = self.entry.lower().split("e", 1)   # ← AGREGAR maxsplit=1
##            self._set_display(f"{mant}   {exp}")
##        else:
##            self._set_display(self.entry)

    def input_decimal(self):
        self._apply_actions(self.input_controller.input_decimal())

##    def input_decimal(self):
##        if not self.typing:
##            self.entry = "0"
##            self.typing = True
##        if "." in self.entry:
##            return
##        if "e" in self.entry.lower():
##            return
##        # v1.4.12: no permitir punto si ya hay 10 dígitos
##        ndigits = sum(c.isdigit() for c in self.entry)
##        if ndigits >= 10:
##            self._log(f"input_decimal: mantisa llena (10 dígitos), ignoro '.'")
##            return
##        self.entry += "."
##        self._set_display(self.entry)

    # =====================================================
    # ENTER
    # =====================================================
    def enter(self):
        for name, mod in self.pymodules.items():
            if mod.is_pending():
                if mod.handle_pending_key("tecla41", self.entry, self.typing):
                    self._clear_entry()
                    return


        if self.typing and self.entry not in ["", "-"]:
            try:
                self.stack.push(float(self.entry))
            except ValueError:
                self._log(f"ENTER: entry inválido '{self.entry}', pusheando X")
                self.stack.push(self.stack.X)
        else:
            self.stack.push(self.stack.X)

        self._clear_entry()
        self.refresh()

    # =====================================================
    # MEMORY REGISTER
    # =====================================================
    def sto(self, reg=0):
        self.registers[reg] = self.stack.X
        print(f"STO {reg:02d} = {self.stack.X}")

    def rcl(self, reg=0):
        value = self.registers.get(reg, 0)
        self.stack.push(value)
        print(f"RCL {reg:02d} = {value}")
        self.refresh()

    # =====================================================
    # DISPLAY MODES
    # =====================================================
    def set_fix(self):
        self.display_mode = "FIX"
        self.refresh()

    def set_sci(self):
        self.display_mode = "SCI"
        self.refresh()

    def set_eng(self):
        self.display_mode = "ENG"
        self.refresh()

    def to_radians(self, x):
        if self.angle_mode == "DEG":
            return math.radians(x)
        elif self.angle_mode == "GRAD":
            return x * math.pi / 200
        return x

    # =====================================================
    # BINARY OPERATIONS
    # =====================================================

    # v1.11.0: Redireccionamiento de teclado complejo (Flag 9 ON)
    COMPLEX_KEY_OPS = {
        "+":   "C+",
        "-":   "C-",
        "*":   "C*",
        "/":   "C/",
    }

    def op(self, s):
        # v1.11.0: Si Flag 9 ON, redirigir a operaciones complejas
        if self.flags_numeric[9]:
            cname = self.COMPLEX_KEY_OPS.get(s)
            if cname is not None:
                pymath = self.pymodules.get("PyMATH")
                if pymath is not None:
                    fn = pymath.functions().get(cname)
                    if fn is not None:
                        self._ensure_not_typing()  # Volcar entry a pila
                        fn()
                        return

        # Código original sin cambios
        self._ensure_not_typing()
        try:
            self.stack.binary_op(OPERATORS[s])
        except Exception as e:
            print("ERROR OP:", e)
        self.refresh()

    # =====================================================
    # UNARY OPERATIONS
    # =====================================================
    
    COMPLEX_UNARY_OPS = {
            "inv": "CINV",
            "sin": "SINZ",
            "cos": "COSZ",
            "tan": "TANZ",
            "exp": "EZ",
            "ln": "LNZ",
            "log": "LOGZ",
        }
    def unary(self, s):
        if self.flags_numeric[9]:
            cname = self.COMPLEX_UNARY_OPS.get(s)
            if cname is not None:
                pymath = self.pymodules.get("PyMATH")
                if pymath is not None:
                    fn = pymath.functions().get(cname)
                    if fn is not None:
                        self._ensure_not_typing()
                        fn()
                        return
        try:
            if self.typing:
                try:
                    x = float(self.entry)
                except ValueError:
                    self._log(f"unary({s}): entry inválido '{self.entry}', ignorado")
                    self._clear_entry()
                    self.refresh()
                    return
            else:
                x = self.stack.X

            # v1.4.2: no-op silencioso si X es string (HP-41C fiel)
            if isinstance(x, str):
                self._log(f"unary({s}): X es string '{x}', no-op")
                self._clear_entry()
                self.refresh()
                return

            if s == "sin":
                x = self.to_radians(x)
                result = math.sin(x)
            elif s == "cos":
                x = self.to_radians(x)
                result = math.cos(x)
            elif s == "tan":
                x = self.to_radians(x)
                result = math.tan(x)

            elif s == "inv":
                if x == 0:
                    result = float("inf")
                elif not isinstance(x, (int, float)):
                    result = float("nan")
                else:
                    result = 1 / x
            elif s == "log":
                if x <= 0:
                    result = float("nan")
                else:
                    result = math.log10(x)
            elif s == "ln":
                if x <= 0:
                    result = float("nan")
                else:
                    result = math.log(x)
            elif s == "sqrt":
                if x < 0:
                    result = float("nan")
                else:
                    result = math.sqrt(x)
            elif s == "square":
                result = x * x
            elif s == "exp10":
                result = 10 ** x
            elif s == "exp":
                result = math.exp(x)
            elif s == "abs":
                result = abs(x)
            elif s == "int":
                result = float(int(x))
            elif s == "frc":
                result = x - float(int(x))
            elif s == "sign":
                result = (x > 0) - (x < 0)
            elif s == "round":
                result = round(x)
            elif s == "fact":
                if x >= 0 and x == int(x):
                    result = float(math.factorial(int(x)))
                else:
                    result = float("nan")
            elif s == "asin":
                if -1 <= x <= 1:
                    result = math.asin(x)
                else:
                    result = float("nan")
            elif s == "acos":
                if -1 <= x <= 1:
                    result = math.acos(x)
                else:
                    result = float("nan")
            elif s == "atan":
                result = math.atan(x)
            else:
                return

            self.stack.lastx = self.stack.X
            self.stack.X = result
            self._clear_entry()
        except Exception as e:
            print("ERROR UNARY:", e)
        self.refresh()

    # =====================================================
    # SWAP / CHS / BACKSPACE / CLX
    # =====================================================
    def do_swap(self):
        self._ensure_not_typing()
        self.stack.swap()
        self.refresh()

    def chs(self):
        self._apply_actions(self.input_controller.chs())

##    def chs(self):
##        if self.typing:
##            # v1.4.8: si entry tiene 'e', negar el EXPONENTE (no la mantisa)
##            if "e" in self.entry.lower():
##             # v1.4.15: actualizar lastx con el valor antes del cambio de signo (HP-41C)
##                try:
##                    self.stack.lastx = float(self.entry)
##                except ValueError:
##                    pass   # entry inválido (ej. "1e-", "1e")
##                parts = self.entry.lower().split("e", 1)
##                mant = parts[0]
##                exp = parts[1] if len(parts) > 1 else ""
##                # v1.4.10: limitar exp a 2 dígitos
##                exp_digits = exp.lstrip("-")
##                if len(exp_digits) > 2:
##                    exp_digits = exp_digits[:2]
##                    exp = ("-" if exp.startswith("-") else "") + exp_digits
##                if exp == "":
##                    self.entry = f"{mant}e-"
##                elif exp.startswith("-"):
##                    self.entry = f"{mant}e{exp[1:]}"
##                else:
##                    self.entry = f"{mant}e-{exp}"
##                self._log(f"chs() typing (exponente): entry={self.entry}")
##            else:
##                # Sin 'e' → negar mantisa (siempre, sin límite de dígitos)
##                val = float(self.entry) if self.entry not in ("", "-") else 0.0
##                self.stack.lastx = val
##                if self.entry.startswith("-"):
##                    self.entry = self.entry[1:]           # quitar '-' (siempre entra)
##                else:
##                    self.entry = "-" + self.entry         # v1.4.14: siempre agrega '-'
##                self._log(f"chs() typing: {val} -> entry={self.entry}")
##            self._set_display(self.entry)   # aplica a ambas ramas (exp y mantisa)
##        else:
##            self._log(f"chs() X: X={self.stack.X}")
##            self.stack.lastx = self.stack.X
##            self.stack.X = -self.stack.X
##            self.refresh()

    def backspace(self):
        self._apply_actions(self.input_controller.backspace())

##    def backspace(self):
##        # Caso C: ALFA → borra 1 char de self.entry (buffer ALFA interactivo)
##        if self.flag_alpha:
##            self.entry = self.entry[:-1]
##            self._log(f"backspace alpha: entry={self.entry!r}")
##            self._set_display(self.entry)
##            return
##        # Caso B: tipeando → borra 1 char; si queda vacío, sale de typing
##        if self.typing:
##            self.entry = self.entry[:-1]
##            if self.entry == "":
##                # HP-41C pura: sale de typing, X original intacto
##                self.typing = False
##                self._log("backspace: entry vacío → salgo de typing (X original intacto)")
##            else:
##                self._log(f"backspace: entry={self.entry}")
##            self.refresh()
##            return
##        # Caso A: modo normal sin typing → CLX (delegado a clear_x)
##        self.clear_x()

    def clear_x(self):
        self.stack.lastx = self.stack.X
        self._clear_entry()
        self.stack.X = 0
        self._log(f"clear_x: lastx={self.stack.lastx}, X={self.stack.X}")
        self.refresh()

    # =====================================================
    # ROLL
    # =====================================================
    def roll_down(self):
        self.stack.roll_down()
        self.refresh()

    def roll_up(self):
        self.stack.roll_up()
        self.refresh()

    def clear_stack(self):
        self.stack.X = 0
        self.stack.Y = 0
        self.stack.Z = 0
        self.stack.T = 0
        self.refresh()

    # =====================================================
    # CATALOG
    # =====================================================

    def xeq_catalog_prompt(self):
        """XEQ CATALOG: pide número de catálogo (CAT _), como HP-41C."""
        self.set_pending("CATALOG")


    # =========================================================
    # Fase 20.6 — visor secuencial de CATALOG
    # =========================================================

    def _start_catalog(self, title: str, items: list):
        self._apply_actions(self.input_controller.start_catalog(title, items))

    def _catalog_next(self):
        self._apply_actions(self.input_controller.catalog_next())

    def _catalog_prev(self):
        self._apply_actions(self.input_controller.catalog_prev())

    def _catalog_exit(self):
        self._apply_actions(self.input_controller.catalog_exit())

##    def _start_catalog(self, title: str, items: list):
##        if not items:
##            self._set_display(f"CAT: {title} vacío")
##            self.catalog_active = False
##            return
##        self.catalog_title = title
##        self.catalog_list = list(items)
##        self.catalog_index = 0
##        self.catalog_active = True
##        self._set_display(self.catalog_list[0])
##        self.refresh_annunciators()

##    def _catalog_next(self):
##        if not self.catalog_active:
##            return
##        if self.catalog_index + 1 < len(self.catalog_list):
##            self.catalog_index += 1
##            self._set_display(self.catalog_list[self.catalog_index])
##
##    def _catalog_prev(self):
##        if not self.catalog_active:
##            return
##        if self.catalog_index > 0:
##            self.catalog_index -= 1
##            self._set_display(self.catalog_list[self.catalog_index])
##
##    def _catalog_exit(self):
##        if not self.catalog_active:
##            return
##        self.catalog_active = False
##        self.catalog_list = []
##        self.catalog_index = 0
##        self.catalog_title = ""
##        self._set_display(self.format_number(self.stack.X))

    def _catalog_print_all(self, title: str, items: list):
        """Modo legacy: imprime todo a consola (si quiet=False)."""
        if getattr(self, "quiet", False):
            return
        print(f"{title} ({len(items)}):")
        for it in items:
            print(f"  {it}")

    # =====================================================
    # RTN
    # =====================================================
    def rtn(self):
        """RTN fuera de programa: no-op (no hay subrutina que retornar).

        En PRGM, el handler _handle_rtn_prgm ya graba Op.RTN.
        """
        if self.flag_prgm and self.program is not None:
            self.program.append(Instruction(Op.RTN))
            self._log(f"PRGM: grabado RTN (size={self.program.size})")
        else:
            self._log("RTN: no-op fuera de programa")

    # =====================================================
    # FASE 20.1 — CATALOG 1: PROGRAMAS
    # =====================================================

    def catalog_programs(self):
        programs_dir = self._ensure_programs_dir()
        prgms = sorted(programs_dir.glob("*.prgm"))
        items = []
        for path in prgms:
            try:
                n = path.read_text(encoding="utf-8").count('"op"')
            except OSError:
                n = -1
            items.append(f"{path.name} ({n})")
        self._catalog_print_all("Programas", items)
        self._start_catalog("Programas", items)

    def catalog_extensions(self):
        items = []
        for name, mod in self.pymodules.items():
            funcs = self.pymodule_catalog.get(name, [])
            items.append(f"{name} ({len(funcs)})")
        self._catalog_print_all("Extensiones", items)
        self._start_catalog("Extensiones", items)

    def catalog_pymodules(self):
        print("PyModules cargados:")
        for name, mod in self.pymodules.items():
            funcs = self.pymodule_catalog.get(name, [])
            print(f"  {name} ({len(funcs)} comandos):")
            cats = mod.categories()
            for cat, nombres in cats.items():
                presentes = [n for n in nombres if n in funcs]
                if presentes:
                    print(f"    {cat}: {', '.join(presentes)}")
            categorized = {n for nombres in cats.values() for n in nombres}
            orphans = [n for n in funcs if n not in categorized]
            if orphans:
                print(f"    Otros: {', '.join(orphans)}")

        pymath = self.pymodules.get("PyMATH")
        if pymath is None:
            return
        if getattr(pymath, "matrices", None):
            mats = ", ".join(
                f"{n} ({m.rows}x{m.cols})" for n, m in pymath.matrices.items()
            )
            print(f"Matrices: {mats}")
        if getattr(pymath, "matrix_regs", None):
            regs = ", ".join(
                f"reg {r:02d} → {n}" for r, n in sorted(pymath.matrix_regs.items())
            )
            print(f"Regs:     {regs}")

    def catalog_standard_functions(self):
        exclude = {
            "CATALOG", "CATALOG 1", "CATALOG 2", "CATALOG 3",
            "CATALOG 4", "CATALOG 5",
        }
        items = sorted(k for k in self.xeq_registry.keys() if k not in exclude)
        self._catalog_print_all("Funciones estándar", items)
        self._start_catalog("Funciones estándar", items)


    # =====================================================
    # FASE 20.3 — CATALOG 2: REGISTROS
    # =====================================================
    def catalog_registers(self):
        items = []
        for k in sorted(self.registers, key=lambda k: (isinstance(k, str), str(k))):
            items.append(f"{k!s:>2} = {self.registers[k]!r}")
        self._catalog_print_all("Registros", items)
        self._start_catalog("Registros", items)

    # =====================================================
    # FASE 20.3 — CATALOG 3: FLAGS ACTIVOS
    # =====================================================
    def catalog_flags(self):
        items = [f"{i:02d}" for i in range(56) if self.flags_numeric.get(i, False)]
        self._catalog_print_all("Flags activos", items)
        self._start_catalog("Flags activos", items)

    # =====================================================
    # FASE 20.4 — PERSISTENCIA DE FLAGS 00-10
    # =====================================================
    def _load_flags(self):
        """Carga flags 00-10 desde config/flags.json si existe."""
        try:
            text = self._flags_path.read_text(encoding="utf-8")
        except (FileNotFoundError, OSError):
            return
        try:
            import json
            data = json.loads(text)
        except (ValueError, TypeError):
            return
        flags = data.get("flags", {})
        if not isinstance(flags, dict):
            return
        for i in range(11):
            key = f"{i:02d}"
            if key in flags:
                self.flags_numeric[i] = bool(flags[key])

    def _save_flags(self):
        """Guarda flags 00-10 en config/flags.json (crea dir si falta)."""
        import json
        self._flags_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": 1,
            "flags": {f"{i:02d}": bool(self.flags_numeric.get(i, False)) for i in range(11)},
        }
        try:
            self._flags_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            self._log(f"FLAGS: no se pudo guardar: {exc}")

    def _log(self, *args, **kwargs):
        if not self.quiet:
            print(*args, **kwargs)

    # =====================================================
    # HELPERS (refactor Fase 1)
    # =====================================================
    def _ensure_not_typing(self):
        """Si hay entry en curso, lo commitea al stack (semántica HP-41C)."""
        if self.typing:
            self.enter()

    def _is_prgm(self) -> bool:
        """True si estamos en modo PRGM con un programa activo."""
        return self.flag_prgm and self.program is not None

    def _append_if_prgm(self, op: Op, arg=None) -> bool:
        """Si estamos en PRGM, graba la instrucción y devuelve True.

        Si no estamos en PRGM, no hace nada y devuelve False.
        """
        if not self._is_prgm():
            return False
        instr = Instruction(op, arg) if arg is not None else Instruction(op)
        self.program.append(instr)
        self.program.pc = self.program.size - 1
        self._log(f"PRGM: grabado {op.name} {arg!r} (size={self.program.size})")
        return True

##    def _clear_entry(self):
##        """Limpia el entry y sale de typing."""
##        self.entry = ""
##        self.typing = False

    def _clear_entry(self):
        self.input_controller.clear_entry()
        
    def _show(self, text: str):
        """Muestra texto en el display y actualiza annunciators."""
        self._set_display(text)
        self.refresh_annunciators()

    # =====================================================
    # TESTS
    # =====================================================
    def test_xy(self):
        print(f"X=Y? {self.stack.X} == {self.stack.Y} -> {self.stack.X == self.stack.Y}")

    def test_xley(self):
        print(f"X<=Y? {self.stack.X} <= {self.stack.Y} -> {self.stack.X <= self.stack.Y}")

    def test_xgy(self):
        print(f"X>Y? {self.stack.X} > {self.stack.Y} -> {self.stack.X > self.stack.Y}")

    def test_x0(self):
        print(f"X=0? {self.stack.X} == 0 -> {self.stack.X == 0}")

    # =====================================================
    # BEEP
    # =====================================================
    def beep(self):
        print("BEEP")

    # =====================================================
    # P-R / R-P
    # =====================================================
    def p2r(self):
        self._ensure_not_typing()
        r = self.stack.Y
        theta = self.stack.X
        self.stack.Y = r * math.cos(theta)
        self.stack.X = r * math.sin(theta)
        self.refresh()

    def r2p(self):
        self._ensure_not_typing()
        x = self.stack.Y
        y = self.stack.X
        self.stack.Y = math.sqrt(x*x + y*y)
        self.stack.X = math.atan2(y, x)
        self.refresh()

    # =====================================================
    # FASE 21 — ESTADÍSTICAS Σ (HP-41C NATIVAS)
    # =====================================================

    def _stats_add(self):
        """Σ+: consume X e Y, los acumula en el bloque Σ.

        Convención HP-41C: Y es x (independiente), X es y (dependiente).
        """
        x = self.stack.Y
        y = self.stack.X
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            self._set_display("STATS ERROR")
            return
        self.stats.add(float(x), float(y))
        self.stack.drop()
        self.stack.drop()
        self.refresh()

    def _stats_sub(self):
        """Σ−: consume X e Y, los desacumula (corrección).

        Convención HP-41C: Y es x (independiente), X es y (dependiente).
        """
        x = self.stack.Y
        y = self.stack.X
        if not isinstance(x, (int, float)) or not isinstance(y, (int, float)):
            self._set_display("STATS ERROR")
            return
        self.stats.sub(float(x), float(y))
        self.stack.drop()
        self.stack.drop()
        self.refresh()

    def _stats_clear(self):
        """CLΣ: limpia los 6 registros Σ."""
        self.stats.reset()
        self._set_display("CLΣ")
        self._log("CLΣ: registros Σ limpiados")

    def _stats_mean_x(self):
        self.stack.push(self.stats.mean_x())
        self.refresh()

    def _stats_mean_y(self):
        self.stack.push(self.stats.mean_y())
        self.refresh()

    def _stats_sdev_x(self):
        self.stack.push(self.stats.sdev_x())
        self.refresh()

    def _stats_sdev_y(self):
        self.stack.push(self.stats.sdev_y())
        self.refresh()

    def _stats_lr(self):
        """LR: deja b en X y m en Y (HP-41C)."""
        m, b = self.stats.linear_regression()
        self.stack.push(m)   # X = m
        self.stack.push(b)   # X = b, Y = m
        self.refresh()

    def _stats_corr(self):
        self.stack.push(self.stats.correlation())
        self.refresh()

    def _stats_sreg(self):
        """SREG n: pending de 2 dígitos (base del bloque Σ)."""
        self.set_pending("SREG")

    # =====================================================
    # NOT IMPLEMENTED
    # =====================================================
    def not_implemented(self):
        print("NOT IMPLEMENTED")

    # =====================================================
    # FASE 13.2 — PROGRAMACIÓN (Sesión A)
    # =====================================================

    def _handle_prgm_toggle(self):
        """Toggle modo PRGM. Crea Program si es None al entrar."""
        self.flag_prgm = not self.flag_prgm
        if self.flag_prgm and self.program is None:
            self.program = Program()
            self.run_mode = False
        if not self.flag_prgm:
            self.run_mode = False
            if self.program is not None:
                self.program.pc = 0
        self._log(f"PRGM: flag_prgm={self.flag_prgm}, program size={self.program.size if self.program else 0}")
        # Al entrar a PRGM con un programa cargado, mostrar la instrucción
        # actual (pc). Así el usuario ve el listado sin tener que presionar SST.
        if self.flag_prgm and self.program is not None and self.program.size > 0:
            self._show_program_line()
        else:
            self.refresh()


    def _handle_rs_program(self):
        # --- Diagnóstico de entrada ---------------------------------------
        pc_in = self.program.pc if self.program else -1
        halted_in = self.program._halted if self.program else False
        size_in = self.program.size if self.program else 0
        status_in = self.output_state.get("status", "idle")
        self._log(
            f"RS IN: status={status_in}, size={size_in}, pc={pc_in}, "
            f"halted={halted_in}, typing={self.typing}, entry={self.entry!r}, "
            f"alpha_buffer={self.alpha_buffer!r}, flag22={self.flags_numeric[22]}"
        )

        if self.program is None or self.program.size == 0:
            self._log("RS: sin programa, salgo")
            return False
        if self.flag_prgm:
            self._log("RS: en PRGM, salgo")
            return False

        # --- FASE 19.3: no resetear si hay PROMPT pendiente ---------------
        if self.output_state.get("status") == "prompt":
            self._log("RS: reanudo desde PROMPT (sin reset)")
        elif self.program.pc >= self.program.size or self.program._halted:
            self._log("RS: reset (pc>=size o halted)")
            self.program.reset()

        # --- FASE 19.3 Fix 3: PROMPT consume entry Y/O alpha_buffer -------
        # En HP-41C real, lo tecleado durante PROMPT se pushea a X al
        # reanudar con R/S:
        #   - Si es número → push float + flag 22.
        #   - Si es ALPHA  → push string + flag 23.  (NO descartar)
        # Prioridad: self.entry (lo último tecleado) > alpha_buffer
        # (alpha_buffer puede tener residual del PROMPT anterior).
        entry_is_number = False
        entry_is_alpha = False
        prompt_msg = self.output_state.get("prompt_message", "")

        candidate = self.entry
        if not candidate or candidate == "-":
            # Fallback a alpha_buffer solo si no es el mensaje del PROMPT
            if self.alpha_buffer and self.alpha_buffer != prompt_msg:
                candidate = self.alpha_buffer

        if self.typing and candidate not in ("", "-"):
            try:
                val = float(candidate)
                entry_is_number = True
                self.stack.push(val)
                self._log(f"RS: PROMPT pushea numérico {val} al stack")
            except ValueError:
                # Es ALPHA: pushear el STRING tal cual, no descartar.
                entry_is_alpha = True
                self.stack.push(candidate)
                self._log(
                    f"RS: PROMPT pushea alpha {candidate!r} al stack"
                )

        # --- FASE 19.3 Fix 3: flags 22/23 según tipo de input -------------
        # Mutuamente excluyentes: se setean explícitamente a True/False
        # para no arrastrar valores de una corrida anterior.
        if entry_is_number:
            self.flags_numeric[22] = True
            self.flags_numeric[23] = False
            self._log(f"RS: flag22=True (entry numérico={candidate!r})")
        elif entry_is_alpha:
            self.flags_numeric[22] = False
            self.flags_numeric[23] = True
            self._log(f"RS: flag23=True (entry alpha={candidate!r})")
        else:
            # Sin entry: no tocar flags (dejar los que estaban)
            self._log("RS: sin entry, flags 22/23 sin cambios")

        # Limpiar entry/typing/alpha_buffer para no contaminar el próximo ENTER
        self._clear_entry()
        self.alpha_buffer = ""

        # --- FASE 19.3 Fix 11: resetear _halted antes de reanudar ----------
        # PROMPT deja _halted=True; run() lo chequea y retorna sin ejecutar.
        self.program._halted = False

        # --- Ejecutar VM ---------------------------------------------------
        self._sync_vm_context_in()
        result = self.program.run(self.vm_context)
        # Persistir alpha_buffer que devolvió la VM
        self._sync_vm_context_out()

        # --- Diagnóstico de salida -----------------------------------------
        self._log(
            f"RS OUT: status={result.status}, pc={self.program.pc}, "
            f"stack.X={self.stack.X!r}, error={result.error!r}, "
            f"flag22={self.flags_numeric[22]}, flag23={self.flags_numeric[23]}, "
            f"msg={result.message!r}"
        )

        self._show_program_result(result)
        return True

    def _handle_sst(self):
        self._log(f"_handle_sst: flag_prgm={self.flag_prgm}, pc={self.program.pc if self.program else 'None'}")
        if self.program is None:
            return
        if self.flag_prgm:
            if self.program.size > 0:
                self.program.pc = (self.program.pc + 1) % self.program.size
            self._log(f"_handle_sst PRGM: pc={self.program.pc}")
            self._show_program_line()
            return
        self.vm_context.alpha_buffer = self.alpha_buffer
        prev_executing = self.vm_context.executing
        self.vm_context.executing = True
        try:
            result = self.program.step(self.vm_context)
        finally:
            self.vm_context.executing = prev_executing
        self.alpha_buffer = self.vm_context.alpha_buffer
        self._show_program_result(result)

    def _handle_bst(self):
        """BST: retrocede PC sin ejecutar. En PRGM, muestra la instrucción."""
        if self.program is None:
            return
        if self.flag_prgm:
            if self.program.size > 0:
                self.program.pc = (self.program.pc - 1) % self.program.size
            self._show_program_line()
            return
        self.program.pc = max(0, self.program.pc - 1)
        self.refresh()
    def _handle_lbl(self, label: str):
        """LBL nn: graba si PRGM; salta si no."""
        if self._append_if_prgm(Op.LBL, label):
            return
        if self.program is not None:
            idx = self.program.find_label(label)
            if idx is not None:
                self.program.pc = idx
                self.run_mode = True
                self.refresh()

    def _handle_gto(self, label: str):
        """GTO nn: graba si PRGM; salta si no."""
        if self._append_if_prgm(Op.GTO, label):
            return
        if self.program is not None:
            idx = self.program.find_label(label)
            if idx is not None:
                self.program.pc = idx
                self.run_mode = True
                self.refresh()

    def _handle_end(self):
        self._append_if_prgm(Op.END)

    def _handle_stop(self):
        self._append_if_prgm(Op.STOP)

    def _xeq_dispatch_vm(self, label, ctx):
        """Dispatcher inyectado a la VM. Delega al execute_xeq real.

        El execute_xeq() actual usa self.entry + self.xeq_registry.
        Simulamos el estado de XEQ pendiente para reusarlo sin duplicar.
        """
        self.entry = label
        self.execute_xeq()

    def _unary_dispatch_vm(self, op: str, ctx):
        """Dispatcher de operaciones unarias para la VM.

        Aplica la operación directamente sobre ctx.stack usando
        ctx.angle_mode (fuente de verdad única).
        """
        ctx.stack.unary_op(OPERATORS[op], ctx.angle_mode)

    def _binary_dispatch_vm(self, op: str, ctx):
        """Dispatcher de operaciones binarias para la VM."""
        mapping = {
            "add": "+", "sub": "-", "mul": "*", "div": "/",
            "+": "+", "-": "-", "*": "*", "/": "/",
        }
        if op in mapping:
            self.op(mapping[op])
        elif op == "pow":
            self.power()
        elif op == "mod":
            self.stack.binary_op(lambda y, x: y % x if x != 0 else float("nan"))
            self.refresh()
        else:
            raise ValueError(f"unknown binary op: {op}")

    def _sync_vm_context_in(self):
        """GUI → VM: sincroniza alpha_buffer antes de run()."""
        self.vm_context.alpha_buffer = self.alpha_buffer

    def _sync_vm_context_out(self):
        """VM → GUI: sincroniza alpha_buffer después de run()."""
        self.alpha_buffer = self.vm_context.alpha_buffer

    def _on_vm_display(self, msg: str):
        self._set_display(msg)
        self._push_vfd(msg)

    def _set_display(self, text: str):
        """Setea el display y lo manda a la VFD (si hay)."""
        self.display.setText(text)
        self._push_vfd(text)

    def _connect_vfd(self, port: str, baud: int):
        """(Re)conecta la VFD. Cierra la anterior si había. No-op si falla."""
        if self.vfd is not None:
            try:
                self.vfd.close()
            except Exception:
                pass
            self.vfd = None
        try:
            from vfd.vfd import VFD
            self.vfd = VFD(port=port, baud=baud)
            state = "conectada" if self.vfd.is_available() else "no disponible"
            self._log(f"VFD: {state} ({port}, {baud})")
        except ImportError:
            self._log("VFD: módulo no encontrado (vfd/vfd.py)")
        except Exception as exc:
            self._log(f"VFD: error al abrir {port}: {exc}")

    def _push_vfd(self, text: str):
        """Manda el display a la VFD física.

        No-op si la VFD está deshabilitada (self.vfd is None) o si el
        puerto no está abierto (is_available() == False). Solo se envían
        comandos cuando la VFD está realmente activa.
        """
        if self.vfd is None or not self.vfd.is_available():
            return
        try:
            self.vfd.write(text[:20], "")
        except Exception as exc:
            self._log(f"VFD: error: {exc}")
            self.vfd = None

    def _show_program_result(self, result):
        """Muestra el resultado de step/run en el display."""
        if result.status == "completed":
            self._set_display("DONE")
            self._push_vfd("DONE")                          # ← agregar
            self.run_mode = False
            self.output_state = {"status": "completed", "values": [], "index": 0}
        elif result.status == "halted":
            x = self.stack.X
            r_x = self.registers.get('X')
            if result.message and result.message.startswith("VIEW"):
                self._set_display(result.message)
                self._push_vfd(result.message)              # ← agregar
            elif isinstance(r_x, str) and r_x:
                self._set_display(r_x)
                self._push_vfd(r_x)                         # ← agregar
            elif isinstance(x, str):
                self._set_display(x)
                self._push_vfd(x)                           # ← agregar
            elif isinstance(x, (int, float)) and x != 0:
                text = self.format_number(x)
                self._set_display(text)
                self._push_vfd(text)                        # ← agregar
            else:
                self._set_display("HALT")
                self._push_vfd("HALT")                      # ← agregar
            self.run_mode = False
            self.output_state = {"status": "halted", "values": [], "index": 0}
        elif result.status == "prompt":
            msg = result.message or "PROMPT"
            self._set_display(msg)
            self._push_vfd(msg)
            self.run_mode = True
            self.output_state = {
                "status": "prompt",
                "prompt_message": msg,
                "values": [],
                "index": 0,
            }
        elif result.status == "pse":
            msg = result.message or "PSE"
            self._set_display(msg)
            self._push_vfd(msg)
            self.run_mode = True
            self.output_state = {"status": "pse", "values": [], "index": 0}
        elif result.error or result.status == "error":
            err_text = f"ERR: {result.error or 'error'}"
            self._set_display(err_text)
            self._push_vfd(err_text)
            self.run_mode = False
            self.output_state = {"status": "error", "values": [], "index": 0}
        elif result.status == "ok" and result.message:
            self._set_display(result.message)
            self._push_vfd(result.message)                  # ← agregar


    def _show_program_line(self):
        """v1.4.2: en PRGM, muestra la instrucción actual con formato HP-41C."""
        if self.program is None or self.program.size == 0:
            self._set_display("(vacío)")
            self.refresh_annunciators()
            return
        # v1.4.2: usar to_hp41 para el formato HP-41C original
        from core.hp41_translator import to_hp41
        lines = to_hp41(self.program).splitlines()
        if self.program.pc < len(lines):
            line = lines[self.program.pc]
            self._log(f"_show_program_line: display='{self.program.pc:02d} {line}'")   # ← AGREGAR
            self._set_display(f"{self.program.pc:02d} {line}")
        else:
            self._set_display(f"{self.program.pc:02d} (fin)")
        self.refresh_annunciators()

    # =====================================================
    # FASE 13.2 — PROGRAMACIÓN (Sesión B: PRGM handlers)
    # =====================================================
    def _handle_xeq_prgm(self):
        """XEQ en PRGM: graba Instruction(Op.XEQ, label) usando pending XEQ."""
        self.set_pending("XEQ")

    def _handle_sto_lbl_prgm(self):
        """tecla33 en PRGM: STO sin shift, LBL con shift.
        LBL con shift: si ALPHA está activo, captura label alfabético.
        Si no, pending de 2 dígitos (label numérico).
        """
        if self.flag_shift:
            self.flag_shift = False
            if self.flag_alpha:
                self._pending_lbl_alpha = ""
                self._set_display("LBL _")
            else:
                self.set_pending("LBL")
        else:
            self.set_pending("STO")

    def _handle_rcl_gto_prgm(self):
        """tecla34 en PRGM: RCL sin shift, GTO con shift."""
        if self.flag_shift:
            self.flag_shift = False
            self.set_pending("GTO")
        else:
            self.set_pending("RCL")

    def _handle_flag_prgm(self):
        """tecla52/53/54 en PRGM con shift: SF/CF/FS?/FC? nn.

        El shift de tecla52/53/54 ya está mapeado a SF/CF/FS?.
        Este handler unifica: si flag_shift, usa el pending correspondiente.
        """
        # En PRGM, el pending de SF/CF/FS?/FC? ya está en set_pending.
        # Pero necesitamos grabar Op.FLAG en vez de ejecutar.
        # El pending actual (SF/CF/FS?) graba Op.FLAG vía execute_pending.
        pass


    def _handle_rtn_prgm(self):
        """RTN en PRGM: tecla43 + shift → graba RTN."""
        if not self.flag_shift:
            return
        self.flag_shift = False
        self.rtn()

    def _handle_rtn(self):
        self._append_if_prgm(Op.RTN)

    def _handle_enter_prgm(self):
        """ENTER en PRGM: graba el valor actual del entry como PUSH, o Op.ENTER si no hay typing."""
        if not self.typing:
            self._append_if_prgm(Op.ENTER)
            self.refresh()
            return
        try:
            value = float(self.entry)
        except ValueError:
            self._log(f"PRGM: entry={self.entry} no es float, no graba")
            return
        self._append_if_prgm(Op.PUSH, str(value))
        self._clear_entry()
        self.refresh()

    def _handle_digit_prgm(self, d: str):
        """Dígito en PRGM: acumula en entry (se graba con ENTER)."""
        self._log(f"PRGM: dígito {d}")
        self.input_digit(d)

    def _handle_rpn_prgm(self, op: str):
        """Operador (+,-,*,/) en PRGM: graba Instruction(Op.RPN, op)."""
        if self.typing:
            self._handle_enter_prgm()
        self._append_if_prgm(Op.RPN, op)
        self.refresh()

    def _handle_rs_key(self):
        """R/S: programa si hay, enter si no. Reanuda PROMPT con R/S."""
        # Si estamos en run_mode esperando PROMPT, R/S reanuda
        if self.run_mode and self.program is not None and not self.flag_prgm:
            handled = self._handle_rs_program()
            if handled:
                return
        elif self.program is not None and not self.flag_prgm:
            handled = self._handle_rs_program()
            if handled:
                return
        self.enter()

    def _handle_end_prgm(self):
        """END en PRGM: tecla84 + shift → graba END."""
        if not self._append_if_prgm(Op.END):
            self._log(f"PRGM: END ignorado (flag_prgm={self.flag_prgm}, program={self.program is not None})")
        else:
            self.refresh()

    def _handle_sto_prgm(self):
        """STO nn en PRGM: graba Op.STO "nn"."""
        self.set_pending("STO")

    def _handle_rcl_prgm(self):
        """RCL nn en PRGM: graba Op.RCL "nn"."""
        self.set_pending("RCL")

    # =====================================================
    # FASE 13.3 — PSE / PROMPT
    # =====================================================
    def xeq_pse(self):
        """XEQ PSE: graba Op.PSE si PRGM; si no, pausa en ejecución."""
        if not self._append_if_prgm(Op.PSE):
            self._log("PSE: fuera de PRGM, no-op")
        else:
            self.refresh()

    def xeq_prompt(self):
        """XEQ PROMPT: graba Op.PROMPT si PRGM; si no, pausa en ejecución."""
        if not self._append_if_prgm(Op.PROMPT):
            self._log("PROMPT: fuera de PRGM, no-op")
        else:
            self.refresh()

    # =====================================================
    # FASE 15.1 — ARITMÉTICA Y UNARIOS XEQ
    # =====================================================
    def xeq_percent(self):
        """XEQ %: Y * X / 100 → X."""
        self._ensure_not_typing()
        self.stack.X = self.stack.Y * self.stack.X / 100.0
        self.refresh()

    def xeq_percent_change(self):
        """XEQ %CH: (X - Y) / Y * 100 → X."""
        self._ensure_not_typing()
        if self.stack.Y == 0:
            self.stack.X = float("nan")
        else:
            self.stack.X = (self.stack.X - self.stack.Y) / self.stack.Y * 100.0
        self.refresh()

    def xeq_mod(self):
        """XEQ MOD: Y % X → X."""
        self._ensure_not_typing()
        if self.stack.X == 0:
            self.stack.X = float("nan")
        else:
            self.stack.X = self.stack.Y % self.stack.X
        self.refresh()

    def xeq_round(self):
        """XEQ RND: redondea X."""
        self.unary("round")

    def xeq_roll_up(self):
        """XEQ R^ / RUP: roll up."""
        self.roll_up()

    def xeq_roll_down(self):
        """XEQ RDN: roll down."""
        self.roll_down()

    def xeq_swap(self):
        """XEQ X<>Y: swap X e Y."""
        self.do_swap()

    def xeq_chs(self):
        """XEQ CHS: cambia signo de X."""
        self.chs()

    def xeq_deg_to_rad(self):
        """XEQ D-R: grados → radianes."""
        self._ensure_not_typing()
        self.stack.lastx = self.stack.X
        self.stack.X = self.stack.X * math.pi / 180.0
        self.refresh()

    def xeq_rad_to_deg(self):
        """XEQ R-D: radianes → grados."""
        self._ensure_not_typing()
        self.stack.lastx = self.stack.X
        self.stack.X = self.stack.X * 180.0 / math.pi
        self.refresh()

    # =====================================================
    # FASE 15.3 — REGISTROS XEQ
    # =====================================================
    def xeq_sto_add(self):
        """XEQ ST+ nn: registers[n] += stack.X. Usa pending de 2 dígitos."""
        self.set_pending("ST+")

    def xeq_sto_sub(self):
        """XEQ ST- nn: registers[n] -= stack.X."""
        self.set_pending("ST-")

    def xeq_sto_mul(self):
        """XEQ ST* nn: registers[n] *= stack.X."""
        self.set_pending("ST*")

    def xeq_sto_div(self):
        """XEQ ST/ nn: registers[n] /= stack.X."""
        self.set_pending("ST/")

    def xeq_arcl(self):
        """XEQ ARCL nn: entry += str(registers[n]). Usa pending de 2 dígitos."""
        self.set_pending("ARCL")

    def xeq_clrg(self):
        """XEQ CLRG: limpia todos los registros."""
        self.registers.clear()
        self._log("CLRG: registros limpiados")
        self.refresh()

    def xeq_view(self):
        """XEQ VIEW nn: muestra registers[n] en el display. Usa pending de 2 dígitos."""
        self.set_pending("VIEW")



    # =====================================================
    # FASE 22++++++ — RCL/VIEW DE REGISTROS DE PILA
    # =====================================================
    def _rcl_register(self, name: str):
        """RCL X/Y/Z/T/L: pushea el registro al stack.

        - X/Y/Z/T: si el registro no existe, fallback a `stack.<name>`.
        - L: LASTX (si no existe, 0.0).
        """
        if name == "L":
            value = self.registers.get("L", self.stack.lastx)
        elif name == "X":
            value = self.registers.get("X", self.stack.X)
        elif name == "Y":
            value = self.registers.get("Y", self.stack.Y)
        elif name == "Z":
            value = self.registers.get("Z", self.stack.Z)
        elif name == "T":
            value = self.registers.get("T", self.stack.T)
        else:
            value = 0.0
        self.stack.push(value)
        self._log(f"RCL {name} = {value!r}")
        self.refresh()

    def _view_register(self, name: str):
        """VIEW X/Y/Z/T/L: muestra el registro en el display."""
        if name == "L":
            value = self.registers.get("L", self.stack.lastx)
        elif name in ("X", "Y", "Z", "T"):
            value = self.registers.get(name, getattr(self.stack, name))
        else:
            value = 0.0
        text = value if isinstance(value, str) else self.format_number(value)
        self._set_display(text)
        self._push_vfd(text)          # ← agregar
        self._log(f"VIEW {name} = {value!r}")

    def xeq_cla(self):
        """XEQ CLA: limpia el Alpha (o graba Op.CLA en PRGM)."""
        if not self._append_if_prgm(Op.CLA):
            self._clear_entry()
            self.refresh()

    def xeq_asto(self):
        """XEQ ASTO nn: guarda Alpha en registro nn (o graba Op.ASTO en PRGM)."""
        self.set_pending("ASTO")

    def xeq_export_hp41(self):
        """XEQ EXPORT: exporta self.program a config/programs/<nombre>.hp41."""
        if self.program is None or self.program.size == 0:
            self._log("EXPORT: no hay programa")
            return
        name, ok = QInputDialog.getText(self, "Exportar a texto HP-41C", "Nombre:")
        if not ok or not name.strip():
            return
        safe = re.sub(r"[^\w\-.]", "_", name.strip())
        if not safe.endswith(".hp41"):
            safe += ".hp41"
        try:
            from core.hp41_translator import save_hp41
            path = self._ensure_programs_dir() / safe
            save_hp41(self.program, path)
            self._log(f"PRGM: exportado {safe} ({self.program.size} instrucciones)")
        except OSError as exc:
            QMessageBox.warning(self, "Error", f"No se pudo exportar: {exc}")

    def xeq_import_hp41(self):
        """XEQ IMPORT: importa config/programs/<nombre>.hp41 a self.program."""
        name, ok = QInputDialog.getText(self, "Importar texto HP-41C", "Nombre:")
        if not ok or not name.strip():
            return
        safe = re.sub(r"[^\w\-.]", "_", name.strip())
        if not safe.endswith(".hp41"):
            safe += ".hp41"
        try:
            from core.hp41_translator import load_hp41
            path = self._ensure_programs_dir() / safe
            self.program = load_hp41(path)
            self.flag_prgm = False
            self.run_mode = False
            self.alpha_buffer = ""
            self._log(f"PRGM: importado {safe} ({self.program.size} instrucciones)")
            self.refresh()
        except FileNotFoundError:
            QMessageBox.warning(self, "Error", f"No existe: {safe}")
        except ValueError as exc:
            QMessageBox.warning(self, "Error", f"Archivo inválido: {exc}")

    def _handle_unary_prgm(self, op_name: str):
        """Graba Op.UNARY con op_name en PRGM."""
        if not self._append_if_prgm(Op.UNARY, op_name):
            self.unary(op_name)
        else:
            self.refresh()
    def _handle_unary_prgm(self, op_name: str):
        """Graba Op.UNARY con op_name en PRGM."""
        if self._is_prgm() and self.typing:
            self._handle_enter_prgm()
        if not self._append_if_prgm(Op.UNARY, op_name):
            self.unary(op_name)
        else:
            self.refresh()

    def _handle_binary_prgm(self, op_name: str):
        """Graba Op.BINARY con op_name en PRGM."""
        if self._is_prgm() and self.typing:
            self._handle_enter_prgm()
        if not self._append_if_prgm(Op.BINARY, op_name):
            if op_name == "pow":
                self.power()
        else:
            self.refresh()

    def _handle_roll_prgm(self, roll_op: str):
        """Graba Op.ROLL con roll_op en PRGM."""
        if not self._append_if_prgm(Op.ROLL, roll_op):
            if roll_op == "RDN":
                self.roll_down()
            elif roll_op == "RUP" or roll_op == "R^":
                self.roll_up()
            elif roll_op == "X<>Y":
                self.do_swap()
        else:
            self.refresh()


    def _handle_isg_prgm(self):
        """ISG en PRGM (shift de tecla42). Graba Op.ISG."""
        if not self.flag_shift:
            return  # CHS normal en PRGM → pendiente
        self.flag_shift = False
        self.set_pending("ISG")

    def _isg_dse_execute(self, op: str, reg: int) -> None:
        raw = self.registers.get(reg, 0.0)
        try:
            s = f"{float(raw):.5f}"
        except (TypeError, ValueError):
            s = "0.00000"
        if "." in s:
            int_part_str, frac_part_str = s.split(".")
        else:
            int_part_str, frac_part_str = s, "00000"
        frac_part_str = (frac_part_str + "00000")[:5]
        ii = int(frac_part_str[:2])
        ccc = int(frac_part_str[2:])
        fff = float(int_part_str)
        nuevo = fff + ii if op == "ISG" else fff - ii
        self.registers[reg] = nuevo + ii / 100.0 + ccc / 100000.0
        self._log(f"{op} {reg:02d}: {fff} → {nuevo} (inc={ii}, lim={ccc})")
        self.refresh()

    def _handle_dse_prgm(self):
        """Graba Op.DSE con pending de 2 dígitos."""
        self.set_pending("DSE")

    def _handle_rcl_ind_prgm(self):
        """RCL IND nn en PRGM: graba Op.RCL_IND 'nn'."""
        self.set_pending("RCL IND")

    def _handle_sto_ind_prgm(self):
        """STO IND nn en PRGM: graba Op.STO_IND 'nn'."""
        self.set_pending("STO IND")

    def _handle_asto_ind_prgm(self):
        """ASTO IND nn en PRGM: graba Op.ASTO_IND 'nn'."""
        self.set_pending("ASTO IND")

    def xeq_fc_question(self):
        """XEQ FC? nn: verifica flag limpio. Usa pending de 2 dígitos."""
        self.set_pending("FC?")


    # =====================================================
    # FASE 14.2 — PERSISTENCIA (SAVE / LOAD)
    # =====================================================
    def _ensure_programs_dir(self) -> Path:
        """Crea y devuelve config/programs/. Idempotente."""
        base = Path(__file__).resolve().parent.parent
        programs_dir = base / "config" / "programs"
        programs_dir.mkdir(parents=True, exist_ok=True)
        return programs_dir

    def xeq_save(self):
        """XEQ SAVE: guarda self.program a config/programs/<nombre>.prgm."""
        if self.program is None or self.program.size == 0:
            self._log("SAVE: no hay programa para guardar")
            return
        name, ok = QInputDialog.getText(self, "Guardar programa", "Nombre:")
        if not ok or not name.strip():
            self._log("SAVE: cancelado")
            return
        # Sanitizar nombre: solo letras, números, guiones, puntos
        safe_name = re.sub(r"[^\w\-.]", "_", name.strip())
        if not safe_name.endswith(".prgm"):
            safe_name += ".prgm"
        try:
            programs_dir = self._ensure_programs_dir()
            path = programs_dir / safe_name
            save_program(self.program, path)
            self._log(f"PRGM: guardado {safe_name} ({self.program.size} instrucciones)")
        except OSError as exc:
            QMessageBox.warning(self, "Error al guardar", f"No se pudo guardar: {exc}")

    def xeq_load(self):
        """XEQ LOAD: carga config/programs/<nombre>.prgm en self.program."""
        name, ok = QInputDialog.getText(self, "Cargar programa", "Nombre:")
        if not ok or not name.strip():
            self._log("LOAD: cancelado")
            return
        safe_name = re.sub(r"[^\w\-.]", "_", name.strip())
        if not safe_name.endswith(".prgm"):
            safe_name += ".prgm"
        programs_dir = self._ensure_programs_dir()
        path = programs_dir / safe_name
        try:
            self.program = load_program(path)
            self.flag_prgm = False
            self.run_mode = False
            self._log(f"PRGM: cargado {safe_name} ({self.program.size} instrucciones)")
            self.refresh()
        except FileNotFoundError:
            QMessageBox.warning(self, "Error al cargar", f"No existe: {safe_name}")
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, "Error al cargar", f"Archivo inválido: {exc}")


    # =====================================================
    # PENDING OP
    # =====================================================


    def set_pending(self, op):
        self._ensure_not_typing()
        self.pending = op
        self.pending_digits = ""
        # LBL, GTO, STO, RCL, SF, CF, FS?, ST+, ST-, ST*, ST/, ARCL, VIEW, ASTO → 2 dígitos
        self.pending_required = 2 if op in (
            "STO", "RCL", "SF", "CF", "FS?", "FC?", "FC?C", "LBL", "GTO",
            "ST+", "ST-", "ST*", "ST/", "ARCL", "VIEW", "ASTO",
            "ISG", "DSE", "RCL IND", "STO IND", "ASTO IND",
            "SREG",   # Fase 21: SREG n (base del bloque Σ)
        ) else 1
        if op == "XEQ":
            self._set_display("XEQ _")
        elif op == "CATALOG":
            self._set_display("CAT _")
        elif op == "SREG":
            self._set_display("SREG _ _")   # Fase 21
        else:
            self._set_display(f"{op} " + "_ " * self.pending_required)


    def execute_pending(self, op, digit):
        if op == "STO":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.STO, f"{digit:02d}"))
            else:
                self.sto(digit)
        elif op == "RCL":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.RCL, f"{digit:02d}"))
            else:
                self.rcl(digit)
        elif op == "SF":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.FLAG, f"SF:{digit:02d}"))
            else:
                self.flags_numeric[digit] = True
                if digit == 28:
                    self.refresh()
                if digit == 42:
                    self.flags_numeric[43] = False
                    self.angle_mode = "GRAD"
                elif digit == 43:
                    self.flags_numeric[42] = False
                    self.angle_mode = "RAD"
                # Fase 20.4: persistir flags 00-10
                if 0 <= digit <= 10:
                    self._save_flags()

        elif op == "CF":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.FLAG, f"CF:{digit:02d}"))
            else:
                self.flags_numeric[digit] = False
                if digit in (42, 43):
                    if not self.flags_numeric.get(42, False) and not self.flags_numeric.get(43, False):
                        self.angle_mode = "DEG"
                    # Fase 20.4: persistir flags 00-10
                if 0 <= digit <= 10:
                    self._save_flags()

        elif op == "FS?":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.FLAG, f"FS?:{digit:02d}"))
            else:
                print(f"FS? {digit} = {self.flags_numeric.get(digit, False)}")
        elif op == "FC?":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.FLAG, f"FC?:{digit:02d}"))
            else:
                print(f"FC? {digit} = {not self.flags_numeric.get(digit, False)}")
        elif op == "FC?C":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.FLAG, f"FC?C:{digit:02d}"))
            else:
                was_set = self.flags_numeric.get(digit, False)
                self.flags_numeric[digit] = False   # siempre borra
                print(f"FC?C {digit} = {was_set}")
        elif op == "CATALOG":
            dispatch = {
                1: self.catalog_programs,
                2: self.catalog_extensions,
                3: self.catalog_standard_functions,
                4: self.catalog_registers,
                5: self.catalog_flags,
            }
            fn = dispatch.get(digit)
            if fn is None:
                print(f"CATALOG {digit}: catálogo inexistente (use 1-5)")
            else:
                fn()

        elif op == "FIX":
            self.display_mode = "FIX"
            self.fix_digits = digit
        elif op == "SCI":
            self.display_mode = "SCI"
            self.fix_digits = digit
        elif op == "ENG":
            self.display_mode = "ENG"
            self.fix_digits = digit
        elif op == "LBL":
            if self.program is not None and self.flag_prgm:
                self.program.append(Instruction(Op.LBL, f"{digit:02d}"))
        elif op == "GTO":
            if self.program is not None and self.flag_prgm:
                self.program.append(Instruction(Op.GTO, f"{digit:02d}"))
        # Fase 15.3 — registros XEQ (con grabación en PRGM)
        elif op == "ST+":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.STO_ADD, f"{digit:02d}"))
            else:
                self.registers[digit] = self.registers.get(digit, 0.0) + self.stack.X
        elif op == "ST-":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.STO_SUB, f"{digit:02d}"))
            else:
                self.registers[digit] = self.registers.get(digit, 0.0) - self.stack.X
        elif op == "ST*":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.STO_MUL, f"{digit:02d}"))
            else:
                self.registers[digit] = self.registers.get(digit, 0.0) * self.stack.X
        elif op == "ST/":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.STO_DIV, f"{digit:02d}"))
            else:
                if self.stack.X == 0:
                    self.registers[digit] = float("nan")
                else:
                    self.registers[digit] = self.registers.get(digit, 0.0) / self.stack.X
        elif op == "ARCL":
            value = self.registers.get(digit, 0.0)
            self.entry += str(value)
            self._set_display(self.entry)
        elif op == "VIEW":
            value = self.registers.get(digit, 0.0)
            self._set_display(self.format_number(value))

        elif op == "ASTO":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.ASTO, f"{digit:02d}"))
            else:
                self.registers[digit] = self.entry
                self._clear_entry()
        elif op == "ASTO IND":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.ASTO_IND, f"{digit:02d}"))
            else:
                idx = int(self.registers.get(digit, 0))
                self.registers[idx] = self.entry
                self._clear_entry()
        elif op == "ISG":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.ISG, f"{digit:02d}"))
            else:
                self.registers[digit] = self.registers.get(digit, 0.0) + 1
                self._log(f"ISG {digit:02d}: +1 → {self.registers[digit]}")
        elif op == "DSE":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.DSE, f"{digit:02d}"))
            else:
                self.registers[digit] = self.registers.get(digit, 0.0) - 1
                self._log(f"DSE {digit:02d}: -1 → {self.registers[digit]}")
        elif op == "RTN":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.RTN))
            else:
                self._log("RTN: no-op fuera de programa")
        elif op == "RCL IND":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.RCL_IND, f"{digit:02d}"))
            else:
                idx = int(self.registers.get(digit, 0))
                self.stack.push(self.registers.get(idx, 0.0))
                self.refresh()
        elif op == "STO IND":
            if self.flag_prgm and self.program is not None:
                self.program.append(Instruction(Op.STO_IND, f"{digit:02d}"))
            else:
                idx = int(self.registers.get(digit, 0))
                self.registers[idx] = self.stack.X
        elif op == "SREG":
            # Fase 21: SREG nn → mueve el bloque Σ a Rnn..Rnn+5 y lo limpia.
            self.stats.set_base(digit)
            self._set_display(f"SREG {digit:02d}")
            self._log(f"SREG: bloque Σ movido a R{digit:02d}..R{digit+5:02d}")
        self._log(f"EXECUTE_PENDING({op}, {digit})")


    # =====================================================
    # XEQ
    # =====================================================
    def execute_xeq(self):
        label = self.entry.strip().upper()
        if not label:
            return
        # v1.4.3: funciones de módulos externos → error claro
        if label in MODULE_FUNCTIONS:
            module = MODULE_FUNCTIONS[label]
            raise ValueError(
                f"{label}: módulo externo ({module}), no implementado. "
                f"El programa requiere el módulo."
            )
        # v1.4.3-fix: commitear entry numérico pendiente antes de XEQ (semántica HP-41C)
        # (ej. "255 XEQ HEXDEC" → pushea 255.0 al stack antes de ejecutar)
        if self.typing and self.entry not in ["", "-"]:
            try:
                self.stack.push(float(self.entry))
                self._log(f"execute_xeq: pusheado entry '{self.entry}' → X={self.stack.X}")
            except ValueError:
                pass   # si no es numérico, es el label de XEQ (no pushear)
        self.entry = ""
        self.pending = None
        self.flag_alpha = False
        if self.flag_prgm and self.program is not None:
            self.program.append(Instruction(Op.XEQ, label))
            self._log(f"PRGM: grabado XEQ {label}")
        elif self.program is not None:
            # Fase 19.2: buscar label en el programa primero
            idx = self.program.find_label(label)
            if idx is not None:
                self._log(f"XEQ {label}: label en programa (pc={idx})")
                self.program._halted = False   # Fase 19.3: resetear halted
                self.program.pc = idx
                self.run_mode = True
                self._sync_vm_context_in()
                result = self.program.run(self.vm_context)
                self._sync_vm_context_out()
                self._show_program_result(result)
                return

            elif label in self.xeq_registry:
                print(f"XEQ {label}")
                self.xeq_registry[label]()
            else:
                print(f"XEQ {label}: NO ENCONTRADO")
        elif label in self.xeq_registry:
            print(f"XEQ {label}")
            self.xeq_registry[label]()
        else:
            print(f"XEQ {label}: NO ENCONTRADO")
        self.refresh_annunciators()
        any_pending = any(mod.is_pending() for mod in self.pymodules.values())
        if self.pending is None and not any_pending:
            self.refresh()

    # =====================================================
    # LASTX / EEX / PI / POWER
    # =====================================================

    def lastx(self):
        self._log(f"lastx() called: lastx={self.stack.lastx}, X={self.stack.X}, "
                  f"typing={self.typing}, entry={self.entry}")
        # v1.4.3-fix: commitear entry pendiente antes de LASTX (semántica HP-41C)
        if self.typing and self.entry not in ["", "-"]:
            try:
                self.stack.push(float(self.entry))
                self._log(f"lastx: pusheado entry '{self.entry}' → X={self.stack.X}")
            except ValueError:
                self._log(f"lastx: entry inválido '{self.entry}', ignorado")
        self._clear_entry()
        self.stack.last_x()
        self._log(f"lastx() after push: X={self.stack.X}, Y={self.stack.Y}, "
                  f"lastx={self.stack.lastx}")
        self.refresh()

    def eex(self):
        self._apply_actions(self.input_controller.eex())

##    def eex(self):
##        if "e" in self.entry.lower():
##            return   # no-op silencioso
##        self._log(f"EEX llamado, entry={self.entry}")
##        if not self.typing:
##            self.entry = "1"
##
##        if "e" in self.entry.lower():
##            # Ya hay exponente, no hacer nada
##            return
##
##        # v1.4.12: si el entry es entero (sin punto) y ya tiene >= 8 dígitos,
##        # NO aceptar EEX (HP-41C: no hay lugar para el exponente)
##        tiene_punto = "." in self.entry
##        ndigits = sum(c.isdigit() for c in self.entry)
##
##        if not tiene_punto and ndigits >= 8:
##            self._log(f"eex(): entrada entera con {ndigits} dígitos, EEX bloqueado")
##            return   # no se agrega 'e', el entry queda igual
##
##        # v1.4.12: si tiene punto, truncar mantisa a 8 dígitos significativos
##        if tiene_punto:
##            digits_seen = 0
##            truncated = ""
##            for ch in self.entry:
##                if ch.isdigit():
##                    if digits_seen >= 8:
##                        continue   # saltar dígitos de más
##                    digits_seen += 1
##                truncated += ch
##            if truncated != self.entry:
##                self._log(f"eex: mantisa truncada de '{self.entry}' a '{truncated}'")
##                self.entry = truncated
##
##        self.entry += "e"
##        self.typing = True
##        mant = self.entry.split("e")[0]
##        self._set_display(f"{mant}   --")

    def pi_key(self):
        self.stack.push(math.pi)
        self.refresh()

    def power(self):
        if self.flags_numeric[9]:
            pymath = self.pymodules.get("PyMATH")
            if pymath is not None:
                fn = pymath.functions().get("ZW")
                if fn is not None:
                    self._ensure_not_typing()
                    fn()
                    return
        self._ensure_not_typing()
        self.stack.binary_op(OPERATORS["pow"])
        self.refresh()

    # =====================================================
    # TOGGLES
    # =====================================================
    def toggle_shift(self):
        self.flag_shift = not self.flag_shift
        self.refresh()

    def toggle_user(self):
        self.flag_user = not self.flag_user
        self.refresh()

    def toggle_prgm(self):
        self.flag_prgm = not self.flag_prgm
        self.refresh()

    def toggle_complex_mode(self, save: bool = True):
        """CZ: toggle flag 9 (modo complejo) + persistir + refrescar annunciators."""
        self.flags_numeric[9] = not self.flags_numeric[9]
        if save:
            self._save_flags()
        self.refresh_annunciators()
        self._log(f"CZ: flag 9 = {self.flags_numeric[9]} (modo complejo)")

##    def toggle_alpha(self):
##        was_alpha = self.flag_alpha
##        self.flag_alpha = not self.flag_alpha
##        # Fase 16.3: si salimos de ALPHA en PRGM con entry, grabar Op.ALPHA_APPEND
##        if self.flag_prgm and was_alpha and not self.flag_alpha and self.entry:
##            if self.program is not None:
##                self.program.append(Instruction(Op.ALPHA_APPEND, self.entry))
##                self._log(f"PRGM: grabado ALPHA_APPEND '{self.entry}' (size={self.program.size})")
##            self._clear_entry()
##        if self.pending == "XEQ":
##            if self.flag_alpha:
##                self._set_display(f"XEQ {self.entry}_")
##            else:
##                self._set_display(f"XEQ {self.entry}")
##        else:
##            self.refresh()
##        self.refresh_annunciators()

    def toggle_alpha(self):
        self._apply_actions(self.input_controller.toggle_alpha())
        
    def on_key(self):
        print("ON")

    # =====================================================
    # ANGLE MODE
    # =====================================================
    def set_deg(self):
        self.flags_numeric[42] = False
        self.flags_numeric[43] = False
        self.angle_mode = "DEG"
        self.refresh()

    def set_rad(self):
        self.flags_numeric[42] = False
        self.flags_numeric[43] = True
        self.angle_mode = "RAD"
        self.refresh()

    def set_grad(self):
        self.flags_numeric[42] = True
        self.flags_numeric[43] = False
        self.angle_mode = "GRAD"
        self.refresh()

    # =====================================================
    # FORMAT
    # =====================================================

    DISPLAY_WIDTH = 12

    def _format_exp(self, exp: int) -> str:
        """Exponente HP-41C: 2 dígitos, con '-' si negativo.
        Positivo: ' 85' (espacio separador + 2 díg).
        Negativo: '-85' (signo + 2 díg).
        """
        if exp >= 0:
            return f" {exp:02d}"
        return f"{exp:03d}"

    def _format_fix_with_exp(self, x: float) -> str:
        """FIX n con exponente: mantisa respeta self.fix_digits.
        Ej (FIX 4): -8.8888888e-85 → '-8.8882-85'
        """
        sign = "-" if x < 0 else " "
        av = abs(x)
        exp = int(math.floor(math.log10(av)))
        mant = av / (10 ** exp)
        mant_str = f"{mant:.{self.fix_digits}f}"
        if mant_str.startswith("10."):
            exp += 1
            mant /= 10
            mant_str = f"{mant:.{self.fix_digits}f}"
        # clamp HP-41C (-99..+99)
        if exp > 99:
            # v1.4.11-fix: mantisa de 6 sig para que el exp de 2 díg entre en 12
            return f"{sign}9.99999 99"   # 12 chars exactos
        if exp < -99:
            return f"{sign}0.0000-99"    # 12 chars exactos (FIX 4)
        return f"{sign}{mant_str}{self._format_exp(exp)}"

    def _format_sci_explicit(self, x: float) -> str:
        """SCI n: n dígitos significativos + exponente.
        Ej (SCI 4): -8.8888888e-85 → '-8.889-85'
        """
        if x == 0:
            return f" 0.{'0' * (self.fix_digits - 1)} 00"
        sign = "-" if x < 0 else " "
        av = abs(x)
        exp = int(math.floor(math.log10(av)))
        mant = av / (10 ** exp)
        ndec = max(0, self.fix_digits - 1)   # SCI n = n sig = n-1 decimales
        mant_str = f"{mant:.{ndec}f}"
        if mant_str.startswith("10."):
            exp += 1
            mant /= 10
            mant_str = f"{mant:.{ndec}f}"
        if exp > 99:
            return f"{sign}{'9' * self.fix_digits} 99"
        if exp < -99:
            return f"{sign}0.{'0' * ndec}-99"
        return f"{sign}{mant_str}{self._format_exp(exp)}"

    def _format_eng_explicit(self, x: float) -> str:
        """ENG n: exponente múltiplo de 3, mantisa con n decimales.
        Ej (ENG 3): 8.8888888e-85 → ' 888.889-87'
        """
        if x == 0:
            return f" 0.{'0' * self.fix_digits} 00"
        sign = "-" if x < 0 else " "
        av = abs(x)
        exp = int(math.floor(math.log10(av) / 3) * 3)
        mant = av / (10 ** exp)
        mant_str = f"{mant:.{self.fix_digits}f}"
        if exp > 99:
            return f"{sign}999999 99"
        if exp < -99:
            return f"{sign}0.{'0' * self.fix_digits}-99"
        return f"{sign}{mant_str}{self._format_exp(exp)}"
    
    _RADIX_SWAP = str.maketrans({".": ",", ",": "."})

    def _apply_radix_mark(self, text: str) -> str:
        """Convierte '.' en ',' en el display cuando Flag 28 está activo."""
        if self.flags_numeric.get(28, False):
            return text.translate(self._RADIX_SWAP)
        return text

    def format_number(self, x):
        if isinstance(x, str):
            return x
        try:
            if math.isnan(x):
                return "ERROR"
            if math.isinf(x):
                return "INF"

            # 1. Modos explícitos PRIMERO (el usuario los eligió)
            if self.display_mode == "SCI":
                result = self._format_sci_explicit(x)
            elif self.display_mode == "ENG":
                result = self._format_eng_explicit(x)
            # 2. FIX (default): si entra sin exponente, mostrar normal
            elif abs(x) < 1e9 and (x == 0 or abs(x) >= 1e-9):
                sign = "-" if x < 0 else " "
                result = f"{sign}{abs(x):.{self.fix_digits}f}"
            # 3. FIX con exponente necesario
            else:
                result = self._format_fix_with_exp(x)

            # v1.4.11: truncado a 12 (defensivo)
            result = self._apply_radix_mark(result)
            return result[:self.DISPLAY_WIDTH]
        except Exception:
            return "ERR"

    # =====================================================
    # REFRESH
    # =====================================================
    def refresh_annunciators(self):
        ann = []
        if self.flag_user:
            ann.append("USER")
        if self.flag_shift:
            ann.append("SHIFT")
        ann.append(self.angle_mode)
        for i in range(6):
            if self.flags_numeric[i]:
                ann.append(str(i))
        if self.flag_prgm:
            ann.append("PRGM")
        if self.flag_alpha:
            ann.append("ALPHA")
        if self.flags_numeric[9]:
            ann.append("Z")
        self.annunciators.setText("  ".join(ann))

    def refresh(self):
        text = ""
        if self.catalog_active:
            self.refresh_annunciators()
            return
        if self.flag_prgm and self.typing:
             next_idx = self.program.size if self.program is not None else 0
             self._set_display(f"{next_idx:02d} {self.entry}_")
             self.refresh_annunciators()
             return
        # En PRGM con programa cargado: mostrar la instrucción actual.
        # Evita que refresh() pise el display después de _show_program_line().
        if self.flag_prgm and self.program is not None and self.program.size > 0:
            self._show_program_line()
            return
        # Fase 17.6: si estamos en run_mode esperando PROMPT, no sobrescribir
        if self.run_mode:
            self.refresh_annunciators()
            return
        # Fase 20.5: si hay pending activo, no sobrescribir el display
        # (CAT _, XEQ _, STO _, etc. deben persistir hasta el próximo input)
        if self.pending is not None:
            self.refresh_annunciators()
            return
        output_active = any(
            getattr(mod, "output_state", None) is not None
            for mod in self.pymodules.values()
        )
        if not output_active:
            if self.typing:
                # v1.4.13: tecleo con EEX → mostrar mantisa y exponente sin truncar
                if "e" in self.entry.lower():
                    parts = self.entry.lower().split("e", 1)   # ← maxsplit=1
                    mant = parts[0]
                    exp = parts[1] if len(parts) > 1 else ""
                    if exp == "":
                        text = f"{mant} --"
                    else:
                        text = f"{mant} {exp}"
                    # No truncar el tecleo con exp (el display real scrollea)
                    text = self._apply_radix_mark(text)
                    self._set_display(text)
                else:
                    text = self.entry
                    self._set_display(text[:12])   # solo mantisa sin exp: truncar
            else:
                text = self.format_number(self.stack.X)
                self._set_display(text[:12])       # resultado final: truncar a 12
        self._push_vfd(text)                  # ← usar la variable local
        self.refresh_annunciators()

    # =====================================================
    # KEY DISPATCHER
    # =====================================================

    def _apply_actions(self, actions):
        for action in actions:
            if isinstance(action, SetDisplay):
                self._set_display(action.text)
            elif isinstance(action, RefreshDisplay):
                self.refresh()
            elif isinstance(action, RefreshAnnunciators):
                self.refresh_annunciators()
            elif isinstance(action, ShowStackX):
                self._set_display(self.format_number(self.stack.X))
            elif isinstance(action, RecordInstruction):
                if self.program is None:
                    self.program = Program()
                self.program.append(action.instruction)
                self.program.pc = self.program.size - 1
            elif isinstance(action, ExecuteXeq):
                self.execute_xeq()
            elif isinstance(action, ToggleAlpha):
                self.toggle_alpha()
            elif isinstance(action, ExecutePendingOp):
                self.execute_pending(action.op, action.arg)
            elif isinstance(action, RecordInstruction):
                if self.program is None:
                    if not action.create_if_none:
                        continue
                    self.program = Program()
                self.program.append(action.instruction)
                if action.set_pc:
                    self.program.pc = self.program.size - 1
            elif isinstance(action, Backspace):
                self.backspace()
            elif isinstance(action, ClearEntry):
                self._clear_entry()
            elif isinstance(action, SetNumericFlag):
                self.flags_numeric[action.digit] = action.value
            elif isinstance(action, SetLastX):
                self.stack.lastx = action.value
            elif isinstance(action, NegateX):
                self.stack.lastx = self.stack.X
                self.stack.X = -self.stack.X
            elif isinstance(action, ClearX):
                self.clear_x()
            elif isinstance(action, SetPending):
                self.set_pending(action.op)
            elif isinstance(action, SetProgramPc):
                if self.program is not None:
                    self.program.pc = action.pc
            elif isinstance(action, ShowProgramLine):
                self._show_program_line()
            elif isinstance(action, TogglePrgm):
                self._handle_prgm_toggle()

    def press_key(self, key_id):
        self._log(f"press_key({key_id}) shift={self.flag_shift} alpha={self.flag_alpha} pending={self.pending}")
        # Fase 20.6: si estamos en CATALOG, R/S/SST/BST/CLX controlan el visor
        actions = self.input_controller.handle_catalog_key(key_id)
        if actions is not None:
            self._apply_actions(actions)
            return
##        if self.catalog_active:
##            if key_id == "tecla84":                            # R/S → pausa (sin timer)
##                self._log("CATALOG: R/S (pausa/reanuda, sin timer)")
##                return
##            if key_id == "tecla35" and not self.flag_shift:   # SST → avanzar
##                self._catalog_next()
##                return
##            if key_id == "tecla35" and self.flag_shift:        # BST → retroceder
##                self.flag_shift = False
##                self._catalog_prev()
##                return
##            if key_id == "tecla44" and self.flag_shift:        # CLX → terminar
##                self.flag_shift = False
##                self._catalog_exit()
##                return

        if key_id == "teclaalpha" and self.pending is None and self._pending_lbl_alpha is None:
            self.toggle_alpha()
            return
        
        actions = self.input_controller.handle_prgm_key(
            key_id,
            has_program=self.program is not None,
            program_size=self.program.size if self.program is not None else 0,
            program_pc=self.program.pc if self.program is not None else 0,
        )
        if actions is not None:
            self._apply_actions(actions)
            return
        # Fase 16.7: LBL alfabético con SHIFT+tecla33 (prioridad sobre ALPHA)
##        if self.flag_prgm and self.flag_shift and key_id == "tecla33":
##            self._handle_sto_lbl_prgm()
##            return
##        # v1.4.2: PRGM (SST/BST/etc.) ANTES de pending y _pending_lbl_alpha
##        if self.flag_prgm and not self.flag_alpha and key_id in self.keymap:
##            if self.flag_shift and key_id == "tecla31":
##                self.flag_shift = False
##                self.refresh()
##                return
##            if self.flag_shift:
##                prgm_action = self.keymap[key_id].get("prgm_shift")
##                if prgm_action is None and key_id == "tecla35":
##                    prgm_action = self._handle_bst
##            else:
##                prgm_action = self.keymap[key_id].get("prgm")
##            self._log(f"PRGM dispatch: key={key_id}, shift={self.flag_shift}, action={prgm_action}")
##            if callable(prgm_action):
##                was_shift = self.flag_shift
##                self.flag_shift = False
##                prgm_action()
##                if key_id != "tecla35" and self.pending is None:
##                    self.refresh()
##                elif was_shift:
##                    self.refresh_annunciators()
##                return
            
        
        # Fase 16.7: captura de label alfabético (ANTES del pending)
        actions = self.input_controller.handle_pending_lbl_alpha_key(key_id)
        if actions is not None:
            self._apply_actions(actions)
            return
##        if self._pending_lbl_alpha is not None:
##            if key_id in ("tecla41", "teclaalpha"):
##                if self._pending_lbl_alpha:
##                    if self.program is None:
##                        self.program = Program()
##                    self.program.append(Instruction(Op.LBL, self._pending_lbl_alpha))
##                    self.program.pc = self.program.size - 1
##                    self._log(f"PRGM: grabado LBL '{self._pending_lbl_alpha}' (size={self.program.size})")
##                self._pending_lbl_alpha = None
##                self.flag_alpha = False
##                self.refresh()
##                return
##            if self.flag_alpha:
##                value = self.keymap[key_id].get("alpha")
##                if value:
##                    self._pending_lbl_alpha += value
##                    self._set_display(f"LBL {self._pending_lbl_alpha}_")
##                self.refresh_annunciators()
##                return

        for name, mod in self.pymodules.items():
            if mod.is_pending():
                if mod.handle_pending_key(key_id, self.entry, self.typing):
                    self._clear_entry()
                    return

        actions = self.input_controller.handle_pending_key(key_id)
        if actions is not None:
            self._apply_actions(actions)
            return
##        if self.pending is not None:
##            if self.pending == "XEQ":
##                if key_id == "tecla41" and not self.flag_alpha:
##                    self.execute_xeq()
##                    return
##                if key_id == "teclaalpha":
##                    if self.flag_alpha:
##                        self.execute_xeq()
##                    else:
##                        self.toggle_alpha()
##                    return
##                if key_id == "tecla31":
##                    if self.flag_alpha:
##                        self.flag_shift = not self.flag_shift
##                        self._set_display(f"XEQ {self.entry}_")
##                        self.refresh_annunciators()
##                        return
##                    return
##                if key_id == "tecla44":
##                    if self.entry:
##                        self.entry = self.entry[:-1]
##                    self._set_display(f"XEQ {self.entry}_")
##                    return
##
##                if self.flag_alpha:
##                    if self.flag_shift:
##                        value = self.keymap[key_id].get("alpha_shift")
##                        self.flag_shift = False
##                        if value is None:
##                            value = self.keymap[key_id].get("alpha")
##                    else:
##                        value = self.keymap[key_id].get("alpha")
##                    if value is not None:
##                        if value == "SPACE":
##                            value = " "
##                        self.entry += value
##                        self._set_display(f"XEQ {self.entry}_")
##                        return
##                print(f"XEQ CANCELADO")
##                self.pending = None
##                self.entry = ""
##                self.refresh()
##                return
            
            if self.pending == "LBL" and key_id == "teclaalpha":
                self.pending = None
                self.pending_digits = ""
                self._pending_lbl_alpha = ""
                self.flag_alpha = True
                self._set_display("LBL _")
                self.refresh_annunciators()
                return

            digit_map = {
                "tecla52": "7", "tecla53": "8", "tecla54": "9",
                "tecla62": "4", "tecla63": "5", "tecla64": "6",
                "tecla72": "1", "tecla73": "2", "tecla74": "3",
                "tecla82": "0",
            }

            if key_id in digit_map:
                self.pending_digits += digit_map[key_id]
                print(f"PENDING DIGIT: {self.pending_digits}")
                if len(self.pending_digits) < self.pending_required:
                    self._set_display(f"{self.pending} {self.pending_digits} " + "_ " * (self.pending_required - len(self.pending_digits)))
                    return
                digit = int(self.pending_digits)
                op = self.pending
                self.pending = None
                self.pending_digits = ""
                self.execute_pending(op, digit)
                self.refresh()
                return
            else:
                print(f"PENDING CANCELADO: {self.pending}")
                self.pending = None
                self.pending_digits = ""
                self.refresh()
                return

##        if self.flag_alpha:
##            if key_id == "tecla31":
##                self.flag_shift = not self.flag_shift
##                self.refresh()
##                return
##            self.handle_alpha(key_id)
##            self.refresh()
##            return
        actions = self.input_controller.handle_alpha_key(key_id)
        if actions is not None:
            self._apply_actions(actions)
            return

        if self.flag_shift:
            self.handle_shift(key_id)
            self.flag_shift = False
            self.refresh()
            return

        self.handle_normal(key_id)
        if self.pending is not None:
            return
        self.refresh()
        
    def handle_normal(self, key_id):
        if key_id not in self.keymap:
            self._log(f"KEY NOT MAPPED: {key_id}")
            return
        action = self.keymap[key_id].get("normal")
        if callable(action):
            action()

    def handle_shift(self, key_id):
        self._log(f"handle_shift({key_id})")
        if key_id not in self.keymap:
            return
        action = self.keymap[key_id].get("shift")
        if callable(action):
            action()



    def handle_alpha(self, key_id):
        if key_id not in self.keymap:
            return
        if self.flag_shift:
            value = self.keymap[key_id].get("alpha_shift")
            self.flag_shift = False
            if value is None:
                value = self.keymap[key_id].get("alpha")
        else:
            value = self.keymap[key_id].get("alpha")
        if value is None:
            return
        # Caso callable (ej. tecla44 ← con "alpha": win.backspace)
        if callable(value):
            value()
            self.refresh()
            return
        # Caso string (letra normal)
        if value == "SPACE":
            value = " "
        self.entry += value
        self.typing = True
        self.flags_numeric[23] = True
        self.flags_numeric[22] = False
        self._set_display(self.entry)

    def xeq_sf(self):
        """XEQ SF nn: set flag. Usa pending de 2 dígitos."""
        self.set_pending("SF")

    def xeq_cf(self):
        """XEQ CF nn: clear flag. Usa pending de 2 dígitos."""
        self.set_pending("CF")

    def xeq_fc_question_c(self):
        """XEQ FC?C nn: verifica flag limpio y lo borra. Usa pending de 2 dígitos."""
        self.set_pending("FC?C")

    def xeq_fs_question(self):
        """XEQ FS? nn: verifica flag set. Usa pending de 2 dígitos."""
        self.set_pending("FS?")

    def closeEvent(self, event):
        if self.vfd is not None:
            self.vfd.close()
        super().closeEvent(event)
