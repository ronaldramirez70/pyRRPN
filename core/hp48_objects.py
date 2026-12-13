"""Modelos y parser puro de objetos para la pila HP-48GX (capa core)."""

from dataclasses import dataclass
import re
from typing import Dict, Optional, Any, Callable, List

_NUM_RE = re.compile(r"^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$")


@dataclass
class HP48Binary:
    value: int

    def format(
        self,
        fmt: Callable[[float], str],
        base: str = "HEX",
        word_size: int = 64,
    ) -> str:
        from core.hp48_base import format_binary_int

        return format_binary_int(self.value, base=base, word_size=word_size)


@dataclass
class HP48Complex:
    re: float
    im: float

    def format(self, fmt: Callable[[float], str]) -> str:
        return f"({fmt(self.re).strip()}, {fmt(self.im).strip()})"


@dataclass
class HP48String:
    text: str

    def format(self, fmt: Callable[[float], str]) -> str:
        return f'"{self.text}"'


@dataclass
class HP48Algebraic:
    expr: str

    def format(self, fmt: Callable[[float], str]) -> str:
        return f"'{self.expr}'"


@dataclass
class HP48List:
    items: List[Any]

    def format(self, fmt: Callable[[float], str]) -> str:
        inner = " ".join(format_hp48_object(x, fmt) for x in self.items)
        return f"{{ {inner} }}" if inner else "{ }"


@dataclass
class HP48Program:
    body: str

    def format(self, fmt: Callable[[float], str]) -> str:
        return f"\u00AB {self.body} \u00BB" if self.body else "\u00AB \u00BB"


@dataclass
class HP48Array:
    rows: List[Any]

    def format(self, fmt: Callable[[float], str]) -> str:
        def _fmt_elem(el: Any) -> str:
            if isinstance(el, list):
                return "[ " + " ".join(_fmt_elem(v) for v in el) + " ]"
            if isinstance(el, (int, float)):
                return fmt(float(el)).strip()
            return format_hp48_object(el, fmt)

        return "[ " + " ".join(_fmt_elem(r) for r in self.rows) + " ]"


class HP48Directory:
    def __init__(self, entries: Optional[Dict[str, Any]] = None):
        self.entries: Dict[str, Any] = dict(entries) if entries else {}

    def format(self, fmt: Callable[[float], str]) -> str:
        return str(self)

    def __str__(self) -> str:
        if not self.entries:
            return "DIR END"
        return "DIR ... END"

    def __repr__(self) -> str:
        return f"HP48Directory({self.entries!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, HP48Directory) and self.entries == other.entries



class HP48Library:
    def __init__(
        self,
        lib_id: int,
        title: str = "LIB",
        commands: Optional[Dict[str, Any]] = None,
        version: str = "1.0",
    ):
        self.lib_id: int = int(lib_id)
        self.title: str = str(title)
        self.commands: Dict[str, Any] = dict(commands) if commands else {}
        self.version: str = str(version)

    def format(self, fmt: Callable[[float], str]) -> str:
        return str(self)

    def __str__(self) -> str:
        return f"Library {self.lib_id}: {self.title}"

    def __repr__(self) -> str:
        return f"HP48Library({self.lib_id}, {self.title!r}, {self.commands!r})"

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, HP48Library)
            and self.lib_id == other.lib_id
            and self.title == other.title
            and self.commands == other.commands
        )


def format_hp48_object(
    obj: Any,
    fmt: Callable[[float], str],
    base: str = "HEX",
    word_size: int = 64,
) -> str:
    if isinstance(obj, (HP48Directory, HP48Library)):
        return str(obj)
    if isinstance(obj, (int, float)):
        return fmt(float(obj))
    if isinstance(obj, HP48Binary):
        return obj.format(fmt, base=base, word_size=word_size)
    if hasattr(obj, "format"):
        return obj.format(fmt)
    return str(obj)


def _split_top_level(text: str) -> List[str]:
    tokens: List[str] = []
    i = 0
    n = len(text)
    while i < n:
        while i < n and text[i].isspace():
            i += 1
        if i >= n:
            break
        ch = text[i]
        if ch in ('"', "'", "\u00AB", "{", "[", "("):
            close = {'"': '"', "'": "'", "\u00AB": "\u00BB", "{": "}", "[": "]", "(": ")"}[ch]
            depth = 1
            j = i + 1
            while j < n and depth > 0:
                if ch in ('"', "'") and text[j] == ch:
                    depth -= 1
                elif ch not in ('"', "'"):
                    if text[j] == ch:
                        depth += 1
                    elif text[j] == close:
                        depth -= 1
                j += 1
            tokens.append(text[i:j])
            i = j
        else:
            j = i
            while j < n and not text[j].isspace():
                j += 1
            tokens.append(text[i:j])
            i = j
    return tokens


def _parse_array_inner(inner: str) -> List[Any]:
    s = inner.strip()
    if not s:
        return []
    if s.startswith("["):
        parts = _split_top_level(s)
        return [_parse_array_inner(p[1:-1]) if p.startswith("[") and p.endswith("]") else p for p in parts]
    out: List[Any] = []
    for tok in _split_top_level(s):
        if _NUM_RE.match(tok):
            out.append(float(tok))
        else:
            out.append(parse_hp48_object(tok))
    return out


def parse_hp48_object(
    raw: str,
    default_base: str = "HEX",
    word_size: int = 64,
) -> Any:
    """Parsea un texto de la linea de comandos a un objeto HP-48GX."""
    s = raw.strip()
    if not s:
        return None
    if s.startswith("#"):
        from core.hp48_base import parse_binary_literal

        bval = parse_binary_literal(s, default_base=default_base, word_size=word_size)
        if bval is not None:
            return HP48Binary(bval)
    if _NUM_RE.match(s):
        return float(s)
    if s.startswith("'") and s.endswith("'") and len(s) >= 2:
        return HP48Algebraic(s[1:-1].strip())
    if s.startswith('"') and s.endswith('"') and len(s) >= 2:
        return HP48String(s[1:-1])
    if s.startswith("\u00AB") and s.endswith("\u00BB") and len(s) >= 2:
        return HP48Program(s[1:-1].strip())
    if s.startswith("{") and s.endswith("}") and len(s) >= 2:
        inner = s[1:-1].strip()
        items = [parse_hp48_object(tok) for tok in _split_top_level(inner)] if inner else []
        return HP48List(items)
    if s.startswith("[") and s.endswith("]") and len(s) >= 2:
        return HP48Array(_parse_array_inner(s[1:-1]))
    if s.startswith("(") and s.endswith(")") and "," in s:
        parts = s[1:-1].split(",", 1)
        if _NUM_RE.match(parts[0].strip()) and _NUM_RE.match(parts[1].strip()):
            return HP48Complex(float(parts[0].strip()), float(parts[1].strip()))
    if "_" in s:
        num_p, unit_p = s.split("_", 1)
        if _NUM_RE.match(num_p.strip()):
            from core.hp48_units import HP48UnitValue, is_known_unit
            if is_known_unit(unit_p.strip()):
                return HP48UnitValue(float(num_p.strip()), unit_p.strip())
    return s
