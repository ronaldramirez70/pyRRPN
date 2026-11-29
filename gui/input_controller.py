# =========================================================
# pyRRPN - Controlador puro de entrada de teclado
# Archivo: gui/input_controller.py
#
# Python puro (sin PySide6). Concentra el estado de entrada
# (InputState) y emite acciones declarativas (Action) para
# que MainWindow las ejecute contra la vista y la VM.
# =========================================================

from dataclasses import dataclass, field
from typing import Any, List, Optional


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
