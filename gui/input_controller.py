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


class InputController:
    """Máquina de estados de entrada desacoplada de Qt."""

    def __init__(self, state: Optional[InputState] = None):
        self.state = state if state is not None else InputState()
