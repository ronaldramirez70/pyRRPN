# =========================================================
# pyRRPN - MainWindow
# Archivo: gui/mainwindow.py
# =========================================================

from PySide6.QtWidgets import QMainWindow, QDialog, QMessageBox, QInputDialog, QFileDialog
#from PySide6.QtCore import Qt

import math
import re
from pathlib import Path

from core.stack import Stack
from core.operators import OPERATORS
from core.program import Instruction, Op, Program, VMContext, save_program, load_program, MODULE_FUNCTIONS
from core.stats import StatsBlock
from typing import Optional
from core.input_controller import (
    Backspace,
    ClearEntry,
    ClearShift,
    ClearX,
    DeleteProgramInstruction,
    DispatchNormalKey,
    DispatchShiftKey,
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
from core.math_engine import (
    COMPLEX_KEY_OPS as _COMPLEX_KEY_OPS,
    COMPLEX_UNARY_OPS as _COMPLEX_UNARY_OPS,
    eval_unary,
    to_radians as _to_radians,
)
from core.catalog_builder import (
    build_extensions_catalog,
    build_flags_catalog,
    build_programs_catalog,
    build_registers_catalog,
    build_standard_functions_catalog,
)
from core.flags_store import load_numeric_flags, save_numeric_flags
from core.display_formatter import (
    DISPLAY_WIDTH as _DISPLAY_WIDTH,
    apply_radix_mark,
    format_eng_explicit,
    format_exp,
    format_fix_with_exp,
    format_hp41_number,
    format_sci_explicit,
)

from core.program import (
    Instruction, Op, Program, VMContext,
    save_program, load_program, MODULE_FUNCTIONS, step_isg_dse,
)
from core.pending_executor import execute_pending_op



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
    def __init__(self, pymodules=None, continuous_program: bool = False):
        super().__init__()
        self.continuous_program = continuous_program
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
        self.flags_numeric[26] = True  # Audio Enable (encendido por defecto en HP-41C)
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

        self._last_program_dir = None

        # Crear la UI
        self.init_ui()
        self._load_continuous_program()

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
    catalog_title = _state_prop("catalog_title")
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

    def input_decimal(self):
        self._apply_actions(self.input_controller.input_decimal())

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
        self._log(f"ENTER: X={self.stack.X}, Y={self.stack.Y}")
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
        return _to_radians(x, self.angle_mode)

    # =====================================================
    # BINARY OPERATIONS
    # =====================================================

    # v1.11.0: Redireccionamiento de teclado complejo (Flag 9 ON)
    COMPLEX_KEY_OPS = _COMPLEX_KEY_OPS

    def op(self, s):
        if self._dispatch_pymath(self.COMPLEX_KEY_OPS.get(s)):
            return

        self._ensure_not_typing()
        if isinstance(self.stack.X, str) or isinstance(self.stack.Y, str):
            self._log(f"op({s}): ALPHA DATA (X={self.stack.X!r}, Y={self.stack.Y!r})")
            self._set_display("ALPHA DATA")
            return
        try:
            self.stack.binary_op(OPERATORS[s])
            self._log(f"OP {s}: X={self.stack.X}, Y={self.stack.Y}, lastx={self.stack.lastx}")
        except Exception as e:
            print("ERROR OP:", e)
        self.refresh()
        
    # =====================================================
    # UNARY OPERATIONS
    # =====================================================
 
    COMPLEX_UNARY_OPS = _COMPLEX_UNARY_OPS
 
    def unary(self, s):
        if self._dispatch_pymath(self.COMPLEX_UNARY_OPS.get(s)):
            return
        self._ensure_not_typing()
        try:
            x = self.stack.X

            # v1.4.2: no-op silencioso si X es string (HP-41C fiel)
            if isinstance(x, str):
                self._log(f"unary({s}): X es string '{x}', no-op")
                self._clear_entry()
                self.refresh()
                return

            try:
                result = eval_unary(s, x, self.angle_mode)
            except KeyError:
                return

            self.stack.lastx = self.stack.X
            self.stack.X = result
            self._log(f"UNARY {s}: X={self.stack.X}, Y={self.stack.Y}, lastx={self.stack.lastx}")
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



    def backspace(self):
        self._apply_actions(self.input_controller.backspace())


    def clear_x(self):
        if self.run_mode:
            self.run_mode = False
            self.output_state = {"status": "idle", "values": [], "index": 0}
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
        En PRGM, PRGM_KEYMAP graba Op.RTN vía InputController.
        """
        if self.flag_prgm and self.program is not None:
            self.program.insert_after_pc(Instruction(Op.RTN))
            self._log(f"PRGM: grabado RTN (size={self.program.size})")
        else:
            self._log("RTN: no-op fuera de programa")

    # =====================================================
    # FASE 20.1 — CATALOG 1: PROGRAMAS
    # =====================================================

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

    def catalog_programs(self):
        items = build_programs_catalog(self._ensure_programs_dir())
        self._catalog_print_all("Programas", items)
        self._start_catalog("Programas", items)

    def catalog_extensions(self):
        items = build_extensions_catalog(self.pymodules, self.pymodule_catalog)
        self._catalog_print_all("Extensiones", items)
        self._start_catalog("Extensiones", items)

    def catalog_standard_functions(self):
        items = build_standard_functions_catalog(self.xeq_registry)
        self._catalog_print_all("Funciones estándar", items)
        self._start_catalog("Funciones estándar", items)

    def catalog_registers(self):
        items = build_registers_catalog(self.registers)
        self._catalog_print_all("Registros", items)
        self._start_catalog("Registros", items)

    def catalog_flags(self):
        items = build_flags_catalog(self.flags_numeric)
        self._catalog_print_all("Flags activos", items)
        self._start_catalog("Flags activos", items)

    # =====================================================
    # FASE 20.3 — CATALOG 2: REGISTROS
    # FASE 20.3 — CATALOG 3: FLAGS ACTIVOS
    # FASE 20.4 — PERSISTENCIA DE FLAGS 00-10
    # =====================================================
    def _load_flags(self):
        load_numeric_flags(self._flags_path, self.flags_numeric)

    def _save_flags(self):
        err = save_numeric_flags(self._flags_path, self.flags_numeric)
        if err is not None:
            self._log(f"FLAGS: no se pudo guardar: {err}")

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
        #self.program.append(instr)
        #self.program.pc = self.program.size - 1
        self.program.insert_after_pc(instr)
        self._log(f"PRGM: grabado {op.name} {arg!r} (size={self.program.size})")
        return True

    def _clear_entry(self):
        self.input_controller.clear_entry()
        
    def _dispatch_pymath(self, cname: Optional[str]) -> bool:
        """Si Flag 9 (modo complejo) está activo y PyMATH provee `cname`, lo ejecuta."""
        if not self.flags_numeric.get(9, False) or cname is None:
            return False
        pymath = self.pymodules.get("PyMATH")
        if pymath is None:
            return False
        fn = pymath.functions().get(cname)
        if fn is None:
            return False
        self._ensure_not_typing()
        fn()
        return True

    def _sync_angle_from_flags(self):
        """Sincroniza angle_mode desde flags 42 (GRAD) y 43 (RAD)."""
        if self.flags_numeric.get(42, False):
            self.angle_mode = "GRAD"
        elif self.flags_numeric.get(43, False):
            self.angle_mode = "RAD"
        else:
            self.angle_mode = "DEG"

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
    def _play_wav(self, filename: str):
        if self.quiet or not self.flags_numeric.get(26, True):
            return
        wav_path = Path(__file__).resolve().parent.parent / "tones" / filename
        if not wav_path.exists():
            return
        try:
            import winsound
            winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        except Exception:
            pass

    def play_tone(self, digit: int):
        n = max(0, min(9, int(digit)))
        self._log(f"TONE {n}")
        self._play_wav(f"tone{n}.wav")

    def beep(self):
        print("BEEP")
        self._play_wav("beep.wav")

    # =====================================================
    # P-R / R-P
    # =====================================================

    def p2r(self):
        self._ensure_not_typing()
        theta = self.to_radians(self.stack.Y)
        r = self.stack.X
        self.stack.Y = r * math.sin(theta)
        self.stack.X = r * math.cos(theta)
        self.refresh()

    def r2p(self):
        self._ensure_not_typing()
        y = self.stack.Y
        x = self.stack.X
        ang = math.atan2(y, x)
        if self.angle_mode == "DEG":
            ang = math.degrees(ang)
        elif self.angle_mode == "GRAD":
            ang = ang * 200.0 / math.pi
        self.stack.Y = ang
        self.stack.X = math.hypot(x, y)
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
        if self.flag_prgm and self.program is not None:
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

    def _handle_end(self):
        self._append_if_prgm(Op.END)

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
        self.vm_context.display_mode = self.display_mode
        self.vm_context.fix_digits = self.fix_digits

    def _sync_vm_context_out(self):
        """VM → GUI: sincroniza alpha_buffer después de run()."""
        self.alpha_buffer = self.vm_context.alpha_buffer

    def _on_vm_display(self, msg: str):
        self._set_display(msg)
        #self._push_vfd(msg)

    def _set_display(self, text: str):
        """Setea el display y lo manda a la VFD (si hay)."""
        self._log(f"DISPLAY: {text!r}")
        self.display.setText(text)
        if hasattr(self.display, "repaint"):
            self.display.repaint()
        self._push_vfd(text)
        cb = getattr(self, "_on_ui_change", None)
        if cb is not None:
            cb()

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
        if result.status in ("completed", "halted"):
            x = self.stack.X
            r_x = self.registers.get('X')
            if result.message and not result.message.startswith("["):
                self._set_display(result.message)
            elif isinstance(r_x, str) and r_x:
                self._set_display(r_x)
            elif isinstance(x, str):
                self._set_display(x)
            else:
                text = self.format_number(x if isinstance(x, (int, float)) else 0)
                self._set_display(text)
            self.run_mode = False
            self.output_state = {"status": result.status, "values": [], "index": 0}
        elif result.status == "prompt":
            msg = result.message or "PROMPT"
            self._set_display(msg)
            #self._push_vfd(msg)
            self.run_mode = True
            self.output_state = {
                "status": "prompt",
                "prompt_message": msg,
                "values": [],
                "index": 0,
            }
        elif result.status == "pse":
            msg = self.format_number(self.stack.X)
            self._set_display(msg)
            if hasattr(self.display, "repaint"):
                self.display.repaint()
            self.run_mode = True
            self.output_state = {"status": "pse", "values": [], "index": 0}
            if not self.quiet:
                from PySide6.QtCore import QTimer
                QTimer.singleShot(1200, self._resume_from_pse)
        elif result.error or result.status == "error":
            err_text = f"ERR: {result.error or 'error'}"
            self._set_display(err_text)
            #self._push_vfd(err_text)
            self.run_mode = False
            self.output_state = {"status": "error", "values": [], "index": 0}
        elif result.status == "ok" and result.message:
            self._set_display(result.message)
            #self._push_vfd(result.message)                  # ← agregar
        self.refresh_annunciators()


    def _is_pse_active(self) -> bool:
        return (
            self.run_mode
            and not self.flag_prgm
            and self.pending is None
            and not self.typing
            and not self.flag_alpha
            and self.output_state.get("status") == "pse"
        )

    def _resume_from_pse(self):
        if self._is_pse_active():
            if self.quiet:
                self._handle_rs_program()
                return
            self._goose_step(0)

    def _goose_step(self, step: int):
        if not self._is_pse_active():
            return
        frames = ("  \xfe         ", "     \xfe      ", "        \xfe   ")
        if step < len(frames):
            self._set_display(frames[step])
            from PySide6.QtCore import QTimer
            QTimer.singleShot(60, lambda s=step + 1: self._goose_step(s))
        else:
            self._handle_rs_program()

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
            if line.startswith(">"):
                line = "\x60" + line[1:]
            elif line == "?":
                line = "PI"
            self._log(f"_show_program_line: display='{self.program.pc:02d} {line}'")   # ← AGREGAR
            self._set_display(f"{self.program.pc:02d} {line}")
        else:
            self._set_display(f"{self.program.pc:02d} (fin)")
        self.refresh_annunciators()

    # =====================================================
    # FASE 13.2 — PROGRAMACIÓN (Sesión B: PRGM handlers)
    # =====================================================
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

    def xeq_aview(self):
        """XEQ AVIEW: graba Op.AVIEW en PRGM o muestra alpha_buffer."""
        if self._append_if_prgm(Op.AVIEW):
            self.refresh()
            return
        msg = self.alpha_buffer or self.entry or "(alpha)"
        self._set_display(f"AVIEW: {msg}")

    def xeq_tone(self):
        """XEQ TONE n: pide dígito 0-9 y graba TONE nn en PRGM."""
        self.set_pending("TONE")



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
        #self._push_vfd(text)          # ← agregar
        self._log(f"VIEW {name} = {value!r}")

    def xeq_cld(self):
        """XEQ CLD: borra mensaje en pantalla y muestra X (o ALPHA si est? activo)."""
        if self.flag_prgm and self.program is not None:
            self.program.append(Instruction(Op.XEQ, "CLD"))
            self._show_program_line()
            return
        if isinstance(self.registers.get("X"), str):
            self.registers["X"] = 0.0
        if self.flag_alpha:
            self._set_display(self.alpha_buffer)
        else:
            self._set_display(self.format_number(self.stack.X))

    def xeq_cla(self):
        """XEQ CLA: limpia el Alpha (o graba Op.CLA en PRGM)."""
        if not self._append_if_prgm(Op.CLA):
            self._clear_entry()
            self.refresh()

    def xeq_asto(self):
        """XEQ ASTO nn: guarda Alpha en registro nn (o graba Op.ASTO en PRGM)."""
        self.set_pending("ASTO")

    def xeq_xtoa(self):
        """XEQ XTOA: añade carácter ASCII/HP-41 (o string) al registro ALPHA."""
        from core.alpha_ops import xtoa_append
        if self._append_if_prgm(Op.XEQ, "XTOA"):
            self.refresh()
            return
        self._ensure_not_typing()
        nuevo, tone7 = xtoa_append(self.stack.X, self.alpha_buffer)
        self.alpha_buffer = nuevo
        self.entry = nuevo
        if tone7:
            self.beep()
        self._set_display(self.alpha_buffer)

    def _continuous_program_path(self) -> Path:
        return self._ensure_programs_dir().parent / "last_program.prgm"

    def _save_continuous_program(self):
        if not self.continuous_program or self.quiet:
            return
        try:
            path = self._continuous_program_path()
            if self.program is not None and self.program.size > 0:
                save_program(self.program, path)
            elif path.exists():
                path.unlink()
        except Exception as exc:
            self._log(f"PRGM: error guardando memoria continua: {exc}")

    def _load_continuous_program(self):
        if not self.continuous_program or self.quiet:
            return
        path = self._continuous_program_path()
        if not path.exists():
            return
        try:
            self.program = load_program(path)
            self._log(f"PRGM: memoria continua restaurada ({self.program.size} instrucciones)")
        except Exception as exc:
            self._log(f"PRGM: error restaurando memoria continua: {exc}")

    def xeq_export_hp41(self):
        """XEQ EXPORT: exporta self.program a una ruta .hp41 o .prgm."""
        if self.program is None or self.program.size == 0:
            self._log("EXPORT: no hay programa")
            return
        start_dir = self._last_program_dir or str(self._ensure_programs_dir())
        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar programa HP-41C",
            start_dir,
            "Programas HP-41 (*.hp41 *.prgm);;Todos (*.*)",
        )
        if not path_str:
            return
        path = Path(path_str)
        if path.suffix.lower() not in (".hp41", ".prgm"):
            path = path.with_suffix(".hp41")
        self._last_program_dir = str(path.parent)
        try:
            if path.suffix.lower() == ".prgm":
                save_program(self.program, path)
            else:
                from core.hp41_translator import save_hp41
                save_hp41(self.program, path)
            self._log(f"PRGM: exportado {path} ({self.program.size} instrucciones)")
        except OSError as exc:
            QMessageBox.warning(self, "Error", f"No se pudo exportar: {exc}")

    def xeq_import_hp41(self):
        """XEQ IMPORT: importa un archivo .hp41 o .prgm externo a self.program."""
        start_dir = self._last_program_dir or str(self._ensure_programs_dir())
        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Importar programa HP-41C",
            start_dir,
            "Programas HP-41 (*.hp41 *.prgm);;Todos (*.*)",
        )
        if not path_str:
            return
        path = Path(path_str)
        self._last_program_dir = str(path.parent)
        try:
            if path.suffix.lower() == ".prgm":
                self.program = load_program(path)
            else:
                from core.hp41_translator import load_hp41
                self.program = load_hp41(path)
            self.flag_prgm = False
            self.run_mode = False
            self.alpha_buffer = ""
            self._save_continuous_program()
            self._log(f"PRGM: importado {path} ({self.program.size} instrucciones)")
            self.refresh()
        except FileNotFoundError:
            QMessageBox.warning(self, "Error", f"No existe: {path}")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Error", f"Archivo inv?lido: {exc}")

    def xeq_clp(self):
        """XEQ CLP: borra el programa del LBL indicado hasta su END (o todo si est? vac?o)."""
        if self.program is None or self.program.size == 0:
            self._log("CLP: no hay programa")
            return
        name, ok = QInputDialog.getText(
            self, "Clear Program (CLP)", "Etiqueta LBL (vac?o = borrar todo):"
        )
        if not ok:
            return
        target = name.strip().upper()
        if not target:
            self.program = Program()
            self._log("PRGM: memoria de programa limpiada (CLP)")
        else:
            instrs = list(self.program._instructions)
            idx = next(
                (k for k, ins in enumerate(instrs)
                 if ins.op is Op.LBL and (ins.arg or "").upper() == target),
                None,
            )
            if idx is None:
                self._set_display("NONEXISTENT")
                self._log(f"CLP: LBL {target} no encontrado")
                return
            end_idx = next(
                (k for k in range(idx + 1, len(instrs)) if instrs[k].op is Op.END),
                len(instrs) - 1,
            )
            del instrs[idx:end_idx + 1]
            new_prog = Program()
            for ins in instrs:
                new_prog.append(ins)
            self.program = new_prog
            self._log(f"PRGM: borrado LBL {target} ({self.program.size} instrucciones restantes)")
        self.flag_prgm = False
        self.run_mode = False
        self.alpha_buffer = ""
        self._save_continuous_program()
        self.refresh()

    def _handle_isg_prgm(self):
        """ISG en PRGM (shift de tecla42). Graba Op.ISG."""
        if not self.flag_shift:
            return  # CHS normal en PRGM → pendiente
        self.flag_shift = False
        self.set_pending("ISG")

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
            "STO", "RCL", "SF", "CF", "FS?", "FS?C", "FC?", "FC?C", "LBL", "GTO",
            "ST+", "ST-", "ST*", "ST/", "ARCL", "VIEW", "ASTO",
            "ISG", "DSE", "RCL IND", "STO IND", "ASTO IND", "X<>",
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
         execute_pending_op(self, op, digit)
         self._log(f"EXECUTE_PENDING({op}, {digit})")

    # =====================================================
    # XEQ
    # =====================================================

    def _xeq_dispatch_vm(self, label, ctx):
        """Dispatcher inyectado a la VM."""
        self._execute_xeq_label(label)

    def _execute_xeq_label(self, label: str):
        if self.flag_prgm and self.program is not None:
            native_ops = {
                "AVIEW": Op.AVIEW,
                "PSE": Op.PSE,
                "PROMPT": Op.PROMPT,
                "CLA": Op.CLA,
            }
            pending_ops = {
                "STO", "RCL", "SF", "CF", "FS?", "FS?C", "FC?", "FC?C",
                "GTO", "ST+", "ST-", "ST*", "ST/", "VIEW", "ARCL", "ASTO",
                "ISG", "DSE", "TONE", "X<>",
            }
            if label in native_ops:
                self.program.insert_after_pc(Instruction(native_ops[label]))
                self._log(f"PRGM: grabado {label}")
            elif label in pending_ops:
                self.set_pending(label)
                return
            else:
                from core.hp41_translator import _line_to_instruction
                parsed = None
                try:
                    parsed = _line_to_instruction(label)
                except ValueError:
                    parsed = None
                if parsed is not None and parsed.op is not Op.XEQ:
                    self.program.insert_after_pc(parsed)
                    self._log(f"PRGM: grabado {parsed.op.name} {parsed.arg or ''}".strip())
                else:
                    self.program.insert_after_pc(Instruction(Op.XEQ, label))
                    self._log(f"PRGM: grabado XEQ {label}")
        elif self.program is not None:
            idx = self.program.find_label(label)
            if idx is not None:
                self._log(f"XEQ {label}: label en programa (pc={idx})")
                self.program._halted = False
                self.program.pc = idx
                self.run_mode = True
                self._sync_vm_context_in()
                result = self.program.run(self.vm_context)
                self._sync_vm_context_out()
                self._show_program_result(result)
                return
            if label.startswith("TONE ") and label[5:].strip().isdigit():
                self.play_tone(int(label[5:].strip()))
            elif label[:4] in ("FIX ", "SCI ", "ENG ") and label[4:].strip().isdigit():
                self.display_mode = label[:3]
                self.fix_digits = max(0, min(9, int(label[4:].strip())))
            elif label in self.xeq_registry:
                print(f"XEQ {label}")
                self.xeq_registry[label]()
            else:
                print(f"XEQ {label}: NO ENCONTRADO")
                self._set_display("NONEXISTENT")
                self.refresh_annunciators()
                return
        elif label.startswith("TONE ") and label[5:].strip().isdigit():
            self.play_tone(int(label[5:].strip()))
        elif label[:4] in ("FIX ", "SCI ", "ENG ") and label[4:].strip().isdigit():
            self.display_mode = label[:3]
            self.fix_digits = max(0, min(9, int(label[4:].strip())))
        elif label in self.xeq_registry:
            print(f"XEQ {label}")
            self.xeq_registry[label]()
        else:
            print(f"XEQ {label}: NO ENCONTRADO")
            self._set_display("NONEXISTENT")
            self.refresh_annunciators()
            return
        self.refresh_annunciators()
        any_pending = any(mod.is_pending() for mod in self.pymodules.values())
        if self.pending is None and not any_pending:
            self.refresh()

    def execute_xeq(self):
        label = self.entry.strip().upper()
        if not label:
            self.entry = ""
            self.pending = None
            self.flag_alpha = False
            self.flag_shift = False
            self.refresh()
            self.refresh_annunciators()
            return
        if label in MODULE_FUNCTIONS:
            module = MODULE_FUNCTIONS[label]
            raise ValueError(
                f"{label}: módulo externo ({module}), no implementado. "
                f"El programa requiere el módulo."
            )
        if self.typing and self.entry not in ["", "-"]:
            try:
                self.stack.push(float(self.entry))
                self._log(f"execute_xeq: pusheado entry '{self.entry}' → X={self.stack.X}")
            except ValueError:
                pass
        self.entry = ""
        self.pending = None
        self.flag_alpha = False
        self._execute_xeq_label(label)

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

    def pi_key(self):
        self.stack.push(math.pi)
        self.refresh()

    def power(self):
        if self._dispatch_pymath("ZW"):
            return
        self._ensure_not_typing()
        self.stack.binary_op(OPERATORS["pow"])
        self._log(f"Y^X: X={self.stack.X}, Y={self.stack.Y}, lastx={self.stack.lastx}")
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
        self._handle_prgm_toggle()

    def toggle_complex_mode(self, save: bool = True):
        """CZ: toggle flag 9 (modo complejo) + persistir + refrescar annunciators."""
        self.flags_numeric[9] = not self.flags_numeric[9]
        if save:
            self._save_flags()
        self.refresh_annunciators()
        self._log(f"CZ: flag 9 = {self.flags_numeric[9]} (modo complejo)")

    def toggle_alpha(self):
        self._apply_actions(self.input_controller.toggle_alpha())
        
    def on_key(self):
        print("ON")
        if self.run_mode:
            self.run_mode = False
            self.output_state = {"status": "idle", "values": [], "index": 0}
        self.pending = None
        self.pending_digits = ""
        self.flag_alpha = False
        self.flag_shift = False
        self.refresh()
        self.refresh_annunciators()

    # =====================================================
    # ANGLE MODE
    # =====================================================
    def set_deg(self):
         self.flags_numeric[42] = False
         self.flags_numeric[43] = False
         self._sync_angle_from_flags()
         self.refresh()

    def set_rad(self):
         self.flags_numeric[42] = False
         self.flags_numeric[43] = True
         self._sync_angle_from_flags()
         self.refresh()

    def set_grad(self):
         self.flags_numeric[42] = True
         self.flags_numeric[43] = False
         self._sync_angle_from_flags()
         self.refresh()
         
    # =====================================================
    # FORMAT
    # =====================================================

    DISPLAY_WIDTH = _DISPLAY_WIDTH

    def _format_exp(self, exp: int) -> str:
     return format_exp(exp)

    def _format_fix_with_exp(self, x: float) -> str:
     return format_fix_with_exp(x, self.fix_digits)

    def _format_sci_explicit(self, x: float) -> str:
     return format_sci_explicit(x, self.fix_digits)

    def _format_eng_explicit(self, x: float) -> str:
     return format_eng_explicit(x, self.fix_digits)

    def _apply_radix_mark(self, text: str) -> str:
     return apply_radix_mark(text, self.flags_numeric.get(28, False))

    def format_number(self, x):
     return format_hp41_number(
         x,
         display_mode=self.display_mode,
         fix_digits=self.fix_digits,
         comma_radix=self.flags_numeric.get(28, False),
         digit_grouping=self.flags_numeric.get(29, False),
         width=self.DISPLAY_WIDTH,
     )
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
        cb = getattr(self, "_on_ui_change", None)
        if cb is not None:
            cb()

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
        if self.run_mode and self.output_state.get("status") == "prompt":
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
        #self._push_vfd(text)                  # ← usar la variable local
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
                if action.set_pc:
                    self.program.insert_after_pc(action.instruction)
                else:
                    self.program.insert_after_pc(action.instruction)
            elif isinstance(action, DeleteProgramInstruction):
                if self.program is not None:
                    self.program.delete_at_pc()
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
            elif isinstance(action, ClearShift):
                self.input_controller.state.flag_shift = False
            elif isinstance(action, DispatchShiftKey):
                self.handle_shift(action.key_id)
            elif isinstance(action, DispatchNormalKey):
                self.handle_normal(action.key_id)
                if self.pending is None:
                    self.refresh()

    def press_key(self, key_id):
        self._log(f"press_key({key_id}) shift={self.flag_shift} alpha={self.flag_alpha} pending={self.pending}")
        actions = self.input_controller.handle_pre_pending_key(
            key_id,
            has_program=self.program is not None,
            program_size=self.program.size if self.program is not None else 0,
            program_pc=self.program.pc if self.program is not None else 0,
        )
        if actions is not None:
            self._apply_actions(actions)
            return

        for name, mod in self.pymodules.items():
            if mod.is_pending():
                if mod.handle_pending_key(key_id, self.entry, self.typing):
                    self._clear_entry()
                    return

        self._apply_actions(self.input_controller.handle_post_pending_key(key_id))
        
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

    def xeq_fs_question_c(self):
        """XEQ FS?C nn: verifica flag set y lo borra. Usa pending de 2 digitos."""
        self.set_pending("FS?C")

    def closeEvent(self, event):
        self._save_continuous_program()
        if self.vfd is not None:
            self.vfd.close()
        super().closeEvent(event)
