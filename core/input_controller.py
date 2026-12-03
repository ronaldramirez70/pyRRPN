# =========================================================
# pyRRPN - Controlador puro de entrada de teclado
# Archivo: gui/input_controller.py
#
# Python puro (sin PySide6). Concentra el estado de entrada
# (InputState) y emite acciones declarativas (Action) para
# que MainWindow las ejecute contra la vista y la VM.
# =========================================================

from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple
from core.program import Instruction, Op
##from gui.keymap import ALPHA_KEYMAP, PRGM_KEYMAP
from core.keytables import ALPHA_KEYMAP, PRGM_KEYMAP



_PENDING_DIGIT_MAP = {
    "tecla52": "7", "tecla53": "8", "tecla54": "9",
    "tecla62": "4", "tecla63": "5", "tecla64": "6",
    "tecla72": "1", "tecla73": "2", "tecla74": "3",
    "tecla82": "0",
}

_IND_CAPABLE_PENDING = {
    "STO", "RCL", "SF", "CF", "FS?", "FS?C", "FC?", "FC?C",
    "GTO", "XEQ", "ST+", "ST-", "ST*", "ST/", "VIEW", "ARCL", "ASTO",
    "FIX", "SCI", "ENG", "ISG", "DSE", "TONE", "SREG", "X<>", "CATALOG",
}

_STACK_REG_KEY_MAP = {
    "tecla64": "X",
    "tecla71": "Y",
    "tecla72": "Z",
    "tecla54": "T",
    "tecla33": "L",
}

_STACK_CAPABLE_PENDING = {
    "STO", "RCL", "ST+", "ST-", "ST*", "ST/", "VIEW", "ARCL", "ASTO", "X<>",
}

_DISPLAY_HOLD_PENDING = {
    "VIEW", "VIEW IND", "ARCL", "ARCL IND", "SREG", "SREG IND",
    "FS?", "FS? IND", "FC?", "FC? IND", "FS?C", "FS?C IND", "FC?C", "FC?C IND",
    "CATALOG", "CATALOG IND",
}

_STO_ARITH_MAP = {
    "tecla61": "ST+",
    "tecla51": "ST-",
    "tecla71": "ST*",
    "tecla81": "ST/",
}


@dataclass
class InputState:
    catalog_active: bool = False
    catalog_index: int = 0
    catalog_list: List[Any] = field(default_factory=list)
    catalog_title: str = ""

    flag_prgm: bool = False
    flag_alpha: bool = False
    flag_shift: bool = False
    flag_user: bool = False

    pending: Optional[str] = None
    pending_required: int = 0
    pending_digits: str = ""
    _pending_lbl_alpha: Optional[str] = None

    typing: bool = False
    entry: str = ""
    alpha_buffer: str = ""
    run_mode: bool = False


class Action:
    """Base para acciones declarativas emitidas por InputController."""


@dataclass(frozen=True)
class SetDisplay(Action):
    text: str


@dataclass(frozen=True)
class RefreshDisplay(Action):
    pass


@dataclass(frozen=True)
class RefreshAnnunciators(Action):
    pass


@dataclass(frozen=True)
class RecordInstruction(Action):
    instruction: Any


@dataclass(frozen=True)
class ExecuteXeq(Action):
    label: str = ""


@dataclass(frozen=True)
class ExecutePendingOp(Action):
    op: str
    arg: int


@dataclass(frozen=True)
class ExecuteUnary(Action):
    op: str


@dataclass(frozen=True)
class SetNumericFlag(Action):
    digit: int
    value: bool


@dataclass(frozen=True)
class CommitEntry(Action):
    value: float

@dataclass(frozen=True)
class ShowStackX(Action):
    pass

@dataclass(frozen=True)
class ToggleAlpha(Action):
    pass

@dataclass(frozen=True)
class RecordInstruction(Action):
    instruction: Any
    set_pc: bool = True
    create_if_none: bool = True

@dataclass(frozen=True)
class Backspace(Action):
    pass


@dataclass(frozen=True)
class ClearEntry(Action):
    pass

@dataclass(frozen=True)
class SetLastX(Action):
    value: float


@dataclass(frozen=True)
class NegateX(Action):
    pass


@dataclass(frozen=True)
class ClearX(Action):
    pass

@dataclass(frozen=True)
class SetPending(Action):
    op: str


@dataclass(frozen=True)
class SetProgramPc(Action):
    pc: int


@dataclass(frozen=True)
class ShowProgramLine(Action):
    pass


@dataclass(frozen=True)
class TogglePrgm(Action):
    pass


@dataclass(frozen=True)
class ClearShift(Action):
    pass


@dataclass(frozen=True)
class DispatchShiftKey(Action):
    key_id: str


@dataclass(frozen=True)
class DispatchNormalKey(Action):
    key_id: str

@dataclass(frozen=True)
class DeleteProgramInstruction(Action):
    pass




class InputController:
    """Máquina de estados de entrada desacoplada de Qt."""

    def __init__(self, state: Optional[InputState] = None):
        self.state = state if state is not None else InputState()

    def start_catalog(self, title: str, items: list) -> List[Action]:
        if not items:
            self.state.catalog_active = False
            return [SetDisplay(f"CAT: {title} vacío")]
        self.state.catalog_title = title
        self.state.catalog_list = list(items)
        self.state.catalog_index = 0
        self.state.catalog_active = True
        return [SetDisplay(self.state.catalog_list[0]), RefreshAnnunciators()]

    def catalog_next(self) -> List[Action]:
        if not self.state.catalog_active:
            return []
        if self.state.catalog_index + 1 < len(self.state.catalog_list):
            self.state.catalog_index += 1
            return [SetDisplay(self.state.catalog_list[self.state.catalog_index])]
        return []

    def catalog_prev(self) -> List[Action]:
        if not self.state.catalog_active:
            return []
        if self.state.catalog_index > 0:
            self.state.catalog_index -= 1
            return [SetDisplay(self.state.catalog_list[self.state.catalog_index])]
        return []

    def catalog_exit(self) -> List[Action]:
        if not self.state.catalog_active:
            return []
        self.state.catalog_active = False
        self.state.catalog_list = []
        self.state.catalog_index = 0
        self.state.catalog_title = ""
        return [ShowStackX()]

    def handle_catalog_key(self, key_id: str) -> Optional[List[Action]]:
        """Maneja teclas de catálogo. Devuelve None si no consumió la tecla."""
        if not self.state.catalog_active:
            return None
        if key_id == "tecla84":
            return []
        if key_id == "tecla35" and not self.state.flag_shift:
            return self.catalog_next()
        if key_id == "tecla35" and self.state.flag_shift:
            self.state.flag_shift = False
            return self.catalog_prev()
        if key_id == "tecla44" and self.state.flag_shift:
            self.state.flag_shift = False
            return self.catalog_exit()
        return None

    def handle_pending_lbl_alpha_key(self, key_id: str) -> Optional[List[Action]]:
        """Captura de label alfabético tras LBL en PRGM. Devuelve None si no aplica."""
        if self.state._pending_lbl_alpha is None:
            return None
        if key_id in ("tecla41", "teclaalpha"):
            actions: List[Action] = []
            if self.state._pending_lbl_alpha:
                actions.append(
                    RecordInstruction(Instruction(Op.LBL, self.state._pending_lbl_alpha))
                )
            self.state._pending_lbl_alpha = None
            self.state.flag_alpha = False
            actions.append(RefreshDisplay())
            return actions
        if self.state.flag_alpha:
            if key_id == "tecla44":
                if self.state._pending_lbl_alpha:
                    self.state._pending_lbl_alpha = self.state._pending_lbl_alpha[:-1]
                    return [SetDisplay(f"LBL {self.state._pending_lbl_alpha}_"), RefreshAnnunciators()]
                self.state._pending_lbl_alpha = None
                self.state.flag_alpha = False
                return [RefreshDisplay(), RefreshAnnunciators()]
            value = ALPHA_KEYMAP.get(key_id, {}).get("alpha")
            actions = []
            if value:
                self.state._pending_lbl_alpha += value
                actions.append(SetDisplay(f"LBL {self.state._pending_lbl_alpha}_"))
            actions.append(RefreshAnnunciators())
            return actions
        return None

    def handle_pending_key(self, key_id: str) -> Optional[List[Action]]:
        """Maneja estados pending (XEQ _, LBL->ALPHA, dígitos). Devuelve None si no hay pending."""
        if self.state.pending is None:
            return None
        if (
               key_id == "tecla31"
               and not self.state.flag_alpha
               and not self.state.pending_digits
               and not self.state.entry
               and self.state.pending in _IND_CAPABLE_PENDING
           ):
               self.state.pending = f"{self.state.pending} IND"
               self.state.pending_required = 2
               return [SetDisplay(f"{self.state.pending} _ _")]
        if (
            self.state.pending == "STO"
            and not self.state.flag_alpha
            and not self.state.pending_digits
            and not self.state.entry
            and key_id in _STO_ARITH_MAP
        ):
            self.state.pending = _STO_ARITH_MAP[key_id]
            self.state.pending_required = 2
            return [SetDisplay(f"{self.state.pending} _ _")]
        if self.state.pending == "XEQ":
            if key_id == "tecla41" and not self.state.flag_alpha:
                return [ExecuteXeq()]
            if key_id == "teclaalpha":
                if self.state.flag_alpha:
                    return [ExecuteXeq()]
                return [ToggleAlpha()]
            if key_id == "tecla31":
                if self.state.flag_alpha:
                    self.state.flag_shift = not self.state.flag_shift
                    return [
                        SetDisplay(f"XEQ {self.state.entry}_"),
                        RefreshAnnunciators(),
                    ]
                return []
            if key_id == "tecla44":
                if self.state.entry:
                    self.state.entry = self.state.entry[:-1]
                    return [SetDisplay(f"XEQ {self.state.entry}_")]
                self.state.pending = None
                self.state.flag_alpha = False
                self.state.flag_shift = False
                return [RefreshDisplay(), RefreshAnnunciators()]

            if self.state.flag_alpha:
                entry = ALPHA_KEYMAP.get(key_id, {})
                if self.state.flag_shift:
                    value = entry.get("alpha_shift")
                    self.state.flag_shift = False
                    if value is None:
                        value = entry.get("alpha")
                else:
                    value = entry.get("alpha")
                if value is not None:
                    if value == "SPACE":
                        value = " "
                    self.state.entry += value
                    return [SetDisplay(f"XEQ {self.state.entry}_")]

            self.state.pending = None
            self.state.entry = ""
            return [RefreshDisplay()]

        if self.state.pending == "LBL" and key_id == "teclaalpha":
            self.state.pending = None
            self.state.pending_digits = ""
            self.state._pending_lbl_alpha = ""
            self.state.flag_alpha = True
            return [SetDisplay("LBL _"), RefreshAnnunciators()]

        if self.state.pending == "GTO" and key_id == "tecla83" and not self.state.pending_digits:
           self.state.pending = "GTO_DOT"
           self.state.pending_required = 3
           return [SetDisplay("GTO . _ _ _")]

        if self.state.pending == "GTO_DOT":
           if key_id == "tecla83" and not self.state.pending_digits:
               self.state.pending = None
               self.state.pending_digits = ""
               return [ExecutePendingOp("GTO_END", 0), RefreshDisplay()]
           if key_id in _PENDING_DIGIT_MAP:
               self.state.pending_digits += _PENDING_DIGIT_MAP[key_id]
               if len(self.state.pending_digits) < 3:
                   rem = "_ " * (3 - len(self.state.pending_digits))
                   return [SetDisplay(f"GTO . {self.state.pending_digits} {rem}")]
               line = int(self.state.pending_digits)
               self.state.pending = None
               self.state.pending_digits = ""
               return [ExecutePendingOp("GTO_LINE", line), RefreshDisplay()]
           self.state.pending = None
           self.state.pending_digits = ""
           return [RefreshDisplay()]

        if self.state.pending_digits == ".":
            if key_id in _STACK_REG_KEY_MAP:
                reg = _STACK_REG_KEY_MAP[key_id]
                op = self.state.pending
                self.state.pending = None
                self.state.pending_digits = ""
                if not self.state.flag_prgm and op in _DISPLAY_HOLD_PENDING:
                    return [ExecutePendingOp(op, reg), RefreshAnnunciators()]
                return [ExecutePendingOp(op, reg), RefreshDisplay()]
            self.state.pending = None
            self.state.pending_digits = ""
            return [RefreshDisplay()]

        if (
            key_id == "tecla83"
            and not self.state.pending_digits
            and self.state.pending is not None
            and (
                self.state.pending in _STACK_CAPABLE_PENDING
                or self.state.pending.endswith(" IND")
            )
        ):
            self.state.pending_digits = "."
            return [SetDisplay(f"{self.state.pending} . _")]

        if key_id in _PENDING_DIGIT_MAP:
            self.state.pending_digits += _PENDING_DIGIT_MAP[key_id]
            if len(self.state.pending_digits) < self.state.pending_required:
                underscores = "_ " * (self.state.pending_required - len(self.state.pending_digits))
                return [SetDisplay(f"{self.state.pending} {self.state.pending_digits} {underscores}")]
            digit = int(self.state.pending_digits)
            op = self.state.pending
            self.state.pending = None
            self.state.pending_digits = ""
            if not self.state.flag_prgm and op in _DISPLAY_HOLD_PENDING:
                return [ExecutePendingOp(op, digit), RefreshAnnunciators()]
            return [ExecutePendingOp(op, digit), RefreshDisplay()]

        self.state.pending = None
        self.state.pending_digits = ""
        return [RefreshDisplay()]

    def toggle_alpha(self) -> List[Action]:
        was_alpha = self.state.flag_alpha
        self.state.flag_alpha = not self.state.flag_alpha
        actions: List[Action] = []
        if (
            self.state.flag_prgm
            and was_alpha
            and not self.state.flag_alpha
            and self.state.entry
        ):
            actions.append(
                RecordInstruction(
                    Instruction(Op.ALPHA_APPEND, self.state.entry),
                    set_pc=False,
                    create_if_none=False,
                )
            )
            actions.append(ClearEntry())
        if self.state.pending == "XEQ":
            suffix = "_" if self.state.flag_alpha else ""
            actions.append(SetDisplay(f"XEQ {self.state.entry}{suffix}"))
        else:
            actions.append(RefreshDisplay())
        actions.append(RefreshAnnunciators())
        return actions

    def handle_alpha_key(self, key_id: str) -> Optional[List[Action]]:
        """Maneja entrada en modo ALPHA. Devuelve None si flag_alpha es False."""
        if not self.state.flag_alpha:
            return None
        if key_id == "tecla31":
            self.state.flag_shift = not self.state.flag_shift
            return [RefreshDisplay()]

        was_shift = self.state.flag_shift
        if was_shift:
            self.state.flag_shift = False

        if key_id == "tecla44":
            return [Backspace(), RefreshDisplay()]

        entry = ALPHA_KEYMAP.get(key_id)
        if entry is None:
            return [RefreshDisplay()]

        value = entry.get("alpha_shift") if was_shift else entry.get("alpha")
        if was_shift and value is None:
            value = entry.get("alpha")
        if value is None:
            return [RefreshDisplay()]

        if value == "SPACE":
            value = " "
        self.state.entry += value
        self.state.typing = True
        return [
            SetNumericFlag(23, True),
            SetNumericFlag(22, False),
            SetDisplay(self.state.entry),
            RefreshDisplay(),
        ]

    def clear_entry(self) -> List[Action]:
        self.state.entry = ""
        self.state.typing = False
        return []

    def input_digit(self, d: str) -> List[Action]:
        if not self.state.typing:
            self.state.entry = ""
            self.state.typing = True

        if "e" in self.state.entry.lower():
            _, exp = self.state.entry.lower().split("e", 1)
            if len(exp.lstrip("-")) >= 2:
                return []
        else:
            if sum(c.isdigit() for c in self.state.entry) >= 10:
                return []

        self.state.entry += d
        if "e" in self.state.entry.lower():
            mant, exp = self.state.entry.lower().split("e", 1)
            disp = f"{mant}   {exp}"
        else:
            disp = self.state.entry
        return [
            SetNumericFlag(22, True),
            SetNumericFlag(23, False),
            SetDisplay(disp),
        ]

    def input_decimal(self) -> List[Action]:
        if not self.state.typing:
            self.state.entry = "0"
            self.state.typing = True
        if "." in self.state.entry or "e" in self.state.entry.lower():
            return []
        if sum(c.isdigit() for c in self.state.entry) >= 10:
            return []
        self.state.entry += "."
        return [SetDisplay(self.state.entry)]

    def eex(self) -> List[Action]:
        if "e" in self.state.entry.lower():
            return []
        if not self.state.typing:
            self.state.entry = "1"
        if "e" in self.state.entry.lower():
            return []

        tiene_punto = "." in self.state.entry
        ndigits = sum(c.isdigit() for c in self.state.entry)
        if not tiene_punto and ndigits >= 8:
            return []

        if tiene_punto:
            digits_seen = 0
            truncated = ""
            for ch in self.state.entry:
                if ch.isdigit():
                    if digits_seen >= 8:
                        continue
                    digits_seen += 1
                truncated += ch
            if truncated != self.state.entry:
                self.state.entry = truncated

        self.state.entry += "e"
        self.state.typing = True
        mant = self.state.entry.split("e")[0]
        return [SetDisplay(f"{mant}   --")]

    def chs(self) -> List[Action]:
        if self.state.typing:
            actions: List[Action] = []
            if "e" in self.state.entry.lower():
                try:
                    actions.append(SetLastX(float(self.state.entry)))
                except ValueError:
                    pass
                parts = self.state.entry.lower().split("e", 1)
                mant = parts[0]
                exp = parts[1] if len(parts) > 1 else ""
                exp_digits = exp.lstrip("-")
                if len(exp_digits) > 2:
                    exp_digits = exp_digits[:2]
                    exp = ("-" if exp.startswith("-") else "") + exp_digits
                if exp == "":
                    self.state.entry = f"{mant}e-"
                elif exp.startswith("-"):
                    self.state.entry = f"{mant}e{exp[1:]}"
                else:
                    self.state.entry = f"{mant}e-{exp}"
            else:
                val = float(self.state.entry) if self.state.entry not in ("", "-") else 0.0
                actions.append(SetLastX(val))
                if self.state.entry.startswith("-"):
                    self.state.entry = self.state.entry[1:]
                else:
                    self.state.entry = "-" + self.state.entry
            actions.append(SetDisplay(self.state.entry))
            return actions
        return [NegateX(), RefreshDisplay()]

    def backspace(self) -> List[Action]:
        if self.state.flag_alpha:
            self.state.entry = self.state.entry[:-1]
            return [SetDisplay(self.state.entry)]
        if self.state.typing:
            self.state.entry = self.state.entry[:-1]
            if self.state.entry == "":
                self.state.typing = False
            return [RefreshDisplay()]
        return [ClearX()]

    def _enter_prgm_actions(self, has_program: bool) -> Tuple[List[Action], bool]:
        """Construye acciones de ENTER en PRGM. Devuelve (acciones, ok)."""
        if not self.state.typing:
            actions: List[Action] = []
            if has_program:
                actions.append(RecordInstruction(Instruction(Op.ENTER)))
            return actions, True
        try:
            value = float(self.state.entry)
        except ValueError:
            return [], False
        actions = []
        if has_program:
            actions.append(RecordInstruction(Instruction(Op.PUSH, str(value))))
        self.clear_entry()
        return actions, True

    def handle_prgm_key(
        self,
        key_id: str,
        *,
        has_program: bool,
        program_size: int,
        program_pc: int,
    ) -> Optional[List[Action]]:
        """Maneja teclas en PRGM (y SHIFT+tecla33). Devuelve None si no consumió."""
        if self.state.pending is not None:
            return None
        if self.state.flag_prgm and self.state.flag_shift and key_id == "tecla33":
            self.state.flag_shift = False
            if self.state.flag_alpha:
                self.state._pending_lbl_alpha = ""
                return [SetDisplay("LBL _")]
            return [SetPending("LBL")]

        if not (self.state.flag_prgm and not self.state.flag_alpha):
            return None
        if key_id not in PRGM_KEYMAP:
            return None

        if self.state.flag_shift and key_id == "tecla31":
            self.state.flag_shift = False
            return [RefreshDisplay()]

        was_shift = self.state.flag_shift
        spec = PRGM_KEYMAP[key_id].get("prgm_shift" if was_shift else "prgm")
        if spec is None:
            return None

        self.state.flag_shift = False
        kind = spec[0]
        actions: List[Action] = []
        opened_pending = False

        if kind == "prgm_toggle":
            return [TogglePrgm()]
        elif kind == "sst":
            if has_program:
                new_pc = (program_pc + 1) % program_size if program_size > 0 else program_pc
                actions.extend([SetProgramPc(new_pc), ShowProgramLine()])
        elif kind == "bst":
            if has_program:
                new_pc = (program_pc - 1) % program_size if program_size > 0 else program_pc
                actions.extend([SetProgramPc(new_pc), ShowProgramLine()])
        elif kind == "enter_prgm":
            enter_actions, ok = self._enter_prgm_actions(has_program)
            if not ok:
                return []
            actions.extend(enter_actions)
        elif kind == "unary_prgm":
            if has_program:
                actions.append(RecordInstruction(Instruction(Op.UNARY, spec[1])))
        elif kind == "binary_prgm":
            if has_program and self.state.typing:
                enter_actions, _ = self._enter_prgm_actions(has_program)
                actions.extend(enter_actions)
            if has_program:
                actions.append(RecordInstruction(Instruction(Op.BINARY, spec[1])))
        elif kind == "roll_prgm":
            if has_program:
                actions.append(RecordInstruction(Instruction(Op.ROLL, spec[1])))
        elif kind == "rpn_prgm":
            if self.state.typing:
                enter_actions, _ = self._enter_prgm_actions(has_program)
                actions.extend(enter_actions)
            if has_program:
                actions.append(RecordInstruction(Instruction(Op.RPN, spec[1])))
        elif kind == "xeq_prgm":
            actions.append(SetPending("XEQ"))
            opened_pending = True
        elif kind == "sto_lbl_prgm":
            actions.append(SetPending("STO"))
            opened_pending = True
        
        elif kind == "delete_prgm":
             if self.state.typing:
                 return self.backspace()
             if has_program and program_size > 0:
                 actions.append(DeleteProgramInstruction())
        elif kind == "test_prgm":
             if has_program:
                 actions.append(RecordInstruction(Instruction(Op.TEST, spec[1])))
        elif kind == "op_prgm":
             if has_program:
                 actions.append(RecordInstruction(Instruction(Op[spec[1]])))
        elif kind == "xeq_const_prgm":
             if has_program and self.state.typing:
                 enter_actions, _ = self._enter_prgm_actions(has_program)
                 actions.extend(enter_actions)
             if has_program:
                 actions.append(RecordInstruction(Instruction(Op.XEQ, spec[1])))
        elif kind == "pending_prgm":
             if has_program and self.state.typing:
                 enter_actions, _ = self._enter_prgm_actions(has_program)
                 actions.extend(enter_actions)
             actions.append(SetPending(spec[1]))
             opened_pending = True
        elif kind == "isg_prgm":
             if was_shift:
                 actions.append(SetPending("ISG"))
                 opened_pending = True
        elif kind == "rtn_prgm":
             if was_shift and has_program:
                 actions.append(RecordInstruction(Instruction(Op.RTN)))
        elif kind == "rcl_gto_prgm":
           actions.append(SetPending("GTO" if was_shift else "RCL"))
           opened_pending = True

        if key_id != "tecla35" and not opened_pending:
            actions.append(RefreshDisplay())
        elif was_shift:
            actions.append(RefreshAnnunciators())
        return actions

    def handle_pre_pending_key(
        self,
        key_id: str,
        *,
        has_program: bool = False,
        program_size: int = 0,
        program_pc: int = 0,
    ) -> Optional[List[Action]]:
        """Evalúa catálogo, toggle ALPHA, PRGM y _pending_lbl_alpha."""
        actions = self.handle_catalog_key(key_id)
        if actions is not None:
            return actions

        if (
            key_id == "teclaalpha"
            and self.state.pending is None
            and self.state._pending_lbl_alpha is None
        ):
            return self.toggle_alpha()

        actions = self.handle_prgm_key(
            key_id,
            has_program=has_program,
            program_size=program_size,
            program_pc=program_pc,
        )
        if actions is not None:
            return actions

        return self.handle_pending_lbl_alpha_key(key_id)

    def handle_post_pending_key(self, key_id: str) -> List[Action]:
        """Evalúa pending, ALPHA, SHIFT y modo numérico normal."""
        actions = self.handle_pending_key(key_id)
        if actions is not None:
            return actions

        actions = self.handle_alpha_key(key_id)
        if actions is not None:
            return actions

        if self.state.flag_shift:
            return [DispatchShiftKey(key_id), ClearShift(), RefreshDisplay()]

        return [DispatchNormalKey(key_id)]

    def handle_key(
        self,
        key_id: str,
        *,
        has_program: bool = False,
        program_size: int = 0,
        program_pc: int = 0,
    ) -> List[Action]:
        """Punto de entrada unificado (Python puro) con precedencia explícita."""
        actions = self.handle_pre_pending_key(
            key_id,
            has_program=has_program,
            program_size=program_size,
            program_pc=program_pc,
        )
        if actions is not None:
            return actions
        return self.handle_post_pending_key(key_id)
    

    

