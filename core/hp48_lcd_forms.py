from __future__ import annotations

from typing import Any, Dict, List, Optional

from core.hp48_symbolic import sym_solve
from core.hp48_triang import TriangleSolution, solve_triangle


class HP48TriangForm:
    """Formulario nativo en LCD para resolver triangulos (dual con HP48TriangleDialog)."""

    FIELD_KEYS = ["a", "A", "b", "B", "c", "C"]

    def __init__(self, angle_mode: str = "DEG") -> None:
        self.kind = "triang"
        self.angle_mode = angle_mode if angle_mode in ("DEG", "RAD", "GRAD") else "DEG"
        self.values: Dict[str, str] = {k: "" for k in self.FIELD_KEYS}
        self.cursor_idx = 0
        self.solutions: List[TriangleSolution] = []
        self.sol_idx = 0
        self.area_str = ""
        self.status = "Ingrese 3 datos (1+ lado)"

    def softkeys(self) -> List[str]:
        return ["CLR", "ALT", "VIEW", "SOLVE", "CANCL", "OK"]

    def move(self, direction: str) -> None:
        if direction in ("DOWN", "RIGHT"):
            self.cursor_idx = (self.cursor_idx + 1) % len(self.FIELD_KEYS)
        elif direction in ("UP", "LEFT"):
            self.cursor_idx = (self.cursor_idx - 1) % len(self.FIELD_KEYS)

    def input_char(self, ch: str) -> None:
        k = self.FIELD_KEYS[self.cursor_idx]
        if ch in "0123456789":
            self.values[k] += ch
        elif ch == "." and "." not in self.values[k]:
            self.values[k] = (self.values[k] or "0") + "."
        elif ch == "<-":
            self.values[k] = self.values[k][:-1]
        elif ch in ("+/-", "CHS"):
            if self.values[k].startswith("-"):
                self.values[k] = self.values[k][1:]
            elif self.values[k]:
                self.values[k] = "-" + self.values[k]

    def clear_field(self) -> None:
        k = self.FIELD_KEYS[self.cursor_idx]
        if self.values[k]:
            self.values[k] = ""
        else:
            for fk in self.FIELD_KEYS:
                self.values[fk] = ""
            self.solutions = []
            self.area_str = ""
            self.status = "Campos limpiados"

    def _apply_solution(self, sol: TriangleSolution) -> None:
        self.values["a"] = f"{sol.a:.4g}"
        self.values["b"] = f"{sol.b:.4g}"
        self.values["c"] = f"{sol.c:.4g}"
        self.values["A"] = f"{sol.A:.4g}"
        self.values["B"] = f"{sol.B:.4g}"
        self.values["C"] = f"{sol.C:.4g}"
        self.area_str = f"{sol.area:.4g}"

    def solve(self) -> bool:
        parsed: Dict[str, Optional[float]] = {}
        for k in self.FIELD_KEYS:
            txt = self.values[k].strip()
            if txt:
                try:
                    parsed[k] = float(txt)
                except ValueError:
                    self.status = f"Valor invalido en {k}"
                    return False
            else:
                parsed[k] = None
        try:
            sol = solve_triangle(
                a=parsed["a"],
                b=parsed["b"],
                c=parsed["c"],
                A=parsed["A"],
                B=parsed["B"],
                C=parsed["C"],
                angle_mode=self.angle_mode,
            )
            self.solutions = [sol] + ([sol.alt] if sol.alt is not None else [])
            self.sol_idx = 0
            self._apply_solution(self.solutions[0])
            self.status = f"Area={self.area_str}" + (" (ALT disp)" if len(self.solutions) > 1 else "")
            return True
        except Exception as exc:
            self.status = str(exc)[:28]
            return False

    def toggle_alt(self) -> bool:
        if len(self.solutions) <= 1:
            return False
        self.sol_idx = (self.sol_idx + 1) % len(self.solutions)
        self._apply_solution(self.solutions[self.sol_idx])
        self.status = f"Sol {self.sol_idx + 1}/{len(self.solutions)} A={self.area_str}"
        return True

    def result_list(self) -> Optional[List[float]]:
        if not self.solutions:
            if not self.solve():
                return None
        cur = self.solutions[self.sol_idx]
        return [
            float(cur.a),
            float(cur.C),
            float(cur.b),
            float(cur.A),
            float(cur.c),
            float(cur.B),
            float(cur.area),
        ]

    def to_view_dict(self) -> Dict[str, Any]:
        return {
            "kind": "triang",
            "title": f"TRIANGLE ({self.angle_mode})",
            "fields": [(k, self.values[k]) for k in self.FIELD_KEYS],
            "cursor_idx": self.cursor_idx,
            "status": self.status,
            "area": self.area_str,
        }


class HP48ModesForm:
    """INPUT FORM nativo en LCD para MODES (angulo, formato, digitos, CMPLX, COORD, FM,)."""

    ANGLE_MODES = ["DEG", "RAD", "GRAD"]
    DISP_MODES = ["STD", "FIX", "SCI", "ENG"]
    COORD_MODES = ["RECT", "CYLIN", "SPHERE"]

    def __init__(
        self,
        angle_mode: str = "DEG",
        disp_mode: str = "FIX",
        digits: int = 4,
        cmplx: bool = False,
        coord_mode: str = "RECT",
        fm_comma: bool = False,
    ) -> None:
        self.kind = "modes"
        self.angle_mode = angle_mode if angle_mode in self.ANGLE_MODES else "DEG"
        self.disp_mode = disp_mode if disp_mode in self.DISP_MODES else "FIX"
        self.digits = max(0, min(9, int(digits)))
        self.cmplx = bool(cmplx)
        self.coord_mode = coord_mode if coord_mode in self.COORD_MODES else "RECT"
        self.fm_comma = bool(fm_comma)
        self.cursor_idx = 0

    def softkeys(self) -> List[str]:
        return ["CHOOS", "CMPLX", "MENU", "", "CANCL", "OK"]

    def move(self, direction: str) -> None:
        if direction == "DOWN":
            self.cursor_idx = (self.cursor_idx + 1) % 6
        elif direction == "UP":
            self.cursor_idx = (self.cursor_idx - 1) % 6
        elif direction in ("LEFT", "RIGHT"):
            step = 1 if direction == "RIGHT" else -1
            self.cycle_current(step)

    def cycle_current(self, step: int = 1) -> None:
        if self.cursor_idx == 0:
            i = self.ANGLE_MODES.index(self.angle_mode)
            self.angle_mode = self.ANGLE_MODES[(i + step) % len(self.ANGLE_MODES)]
        elif self.cursor_idx == 1:
            i = self.DISP_MODES.index(self.disp_mode)
            self.disp_mode = self.DISP_MODES[(i + step) % len(self.DISP_MODES)]
        elif self.cursor_idx == 2:
            self.digits = max(0, min(9, self.digits + step))
        elif self.cursor_idx == 3:
            self.cmplx = not self.cmplx
        elif self.cursor_idx == 4:
            i = self.COORD_MODES.index(self.coord_mode)
            self.coord_mode = self.COORD_MODES[(i + step) % len(self.COORD_MODES)]
        elif self.cursor_idx == 5:
            self.fm_comma = not self.fm_comma

    def input_char(self, ch: str) -> None:
        if self.cursor_idx == 2 and ch in "0123456789":
            self.digits = int(ch)

    def to_view_dict(self) -> Dict[str, Any]:
        return {
            "kind": "modes",
            "title": "CALCULATOR MODES",
            "fields": [
                ("ANGLE", self.angle_mode),
                ("FMT", self.disp_mode),
                ("DIG", str(self.digits)),
                ("CMPLX", "ON" if self.cmplx else "OFF"),
                ("COORD", self.coord_mode),
                ("FM,", "ON" if self.fm_comma else "OFF"),
            ],
            "cursor_idx": self.cursor_idx,
            "status": "LEFT/RIGHT o CHOOS",
        }


class HP48SolveForm:
    """INPUT FORM nativo en LCD para SOLVE (EQ, VAR, GUESS -> SymPy)."""

    def __init__(self, eq: str = "", var: str = "X", guess: str = "0") -> None:
        self.kind = "solve"
        self.values: Dict[str, str] = {"eq": eq, "var": var or "X", "guess": guess or "0"}
        self.keys = ["eq", "var", "guess"]
        self.cursor_idx = 0
        self.solutions: List[str] = []
        self.status = "Listo para SOLVE"

    def softkeys(self) -> List[str]:
        return ["CLR", "SOLVE", "", "", "CANCL", "OK"]

    def move(self, direction: str) -> None:
        if direction == "DOWN":
            self.cursor_idx = (self.cursor_idx + 1) % 3
        elif direction == "UP":
            self.cursor_idx = (self.cursor_idx - 1) % 3

    def input_char(self, ch: str) -> None:
        k = self.keys[self.cursor_idx]
        if ch == "<-":
            self.values[k] = self.values[k][:-1]
        elif ch == "DEL":
            self.values[k] = ""
        elif len(ch) == 1:
            self.values[k] += ch

    def solve(self) -> bool:
        eq = self.values["eq"].strip()
        var = self.values["var"].strip() or "X"
        if not eq:
            self.status = "Ingrese EQ"
            return False
        try:
            self.solutions = sym_solve(eq, var)
            if not self.solutions:
                self.status = "Sin soluciones"
                return False
            self.status = f"Sol: {', '.join(self.solutions)[:24]}"
            return True
        except Exception as exc:
            self.status = str(exc)[:28]
            return False

    def to_view_dict(self) -> Dict[str, Any]:
        return {
            "kind": "solve",
            "title": "SOLVE EQUATION",
            "fields": [
                ("EQ", self.values["eq"]),
                ("VAR", self.values["var"]),
                ("GUESS", self.values["guess"]),
            ],
            "cursor_idx": self.cursor_idx,
            "status": self.status,
        }


class HP48MultilineEditForm:
    """Editor multilinea nativo en LCD para listas y programas largos."""

    def __init__(self, text: str) -> None:
        self.kind = "multiline"
        raw_lines = (text or "").splitlines()
        self.lines: List[str] = raw_lines if raw_lines else [""]
        self.row = 0
        self.col = len(self.lines[0])
        self.scroll_top = 0

    def softkeys(self) -> List[str]:
        return ["NL", "DEL", "PYED", "", "CANCL", "OK"]

    def move(self, direction: str) -> None:
        if direction == "UP" and self.row > 0:
            self.row -= 1
            self.col = min(self.col, len(self.lines[self.row]))
        elif direction == "DOWN" and self.row + 1 < len(self.lines):
            self.row += 1
            self.col = min(self.col, len(self.lines[self.row]))
        elif direction == "LEFT":
            if self.col > 0:
                self.col -= 1
            elif self.row > 0:
                self.row -= 1
                self.col = len(self.lines[self.row])
        elif direction == "RIGHT":
            if self.col < len(self.lines[self.row]):
                self.col += 1
            elif self.row + 1 < len(self.lines):
                self.row += 1
                self.col = 0
        self._ensure_scroll()

    def _ensure_scroll(self) -> None:
        if self.row < self.scroll_top:
            self.scroll_top = self.row
        elif self.row >= self.scroll_top + 3:
            self.scroll_top = self.row - 2

    def insert_text(self, s: str) -> None:
        line = self.lines[self.row]
        self.lines[self.row] = line[: self.col] + s + line[self.col :]
        self.col += len(s)

    def newline(self) -> None:
        line = self.lines[self.row]
        head, tail = line[: self.col], line[self.col :]
        self.lines[self.row] = head
        self.lines.insert(self.row + 1, tail)
        self.row += 1
        self.col = 0
        self._ensure_scroll()

    def backspace(self) -> None:
        if self.col > 0:
            line = self.lines[self.row]
            self.lines[self.row] = line[: self.col - 1] + line[self.col :]
            self.col -= 1
        elif self.row > 0:
            prev_len = len(self.lines[self.row - 1])
            self.lines[self.row - 1] += self.lines.pop(self.row)
            self.row -= 1
            self.col = prev_len
            self._ensure_scroll()

    def delete_char(self) -> None:
        line = self.lines[self.row]
        if self.col < len(line):
            self.lines[self.row] = line[: self.col] + line[self.col + 1 :]
        elif self.row + 1 < len(self.lines):
            self.lines[self.row] += self.lines.pop(self.row + 1)

    def get_text(self) -> str:
        return "\n".join(self.lines)

    def to_view_dict(self) -> Dict[str, Any]:
        visible = self.lines[self.scroll_top : self.scroll_top + 3]
        return {
            "kind": "multiline",
            "title": f"EDIT L{self.row + 1}/{len(self.lines)}",
            "lines": visible,
            "scroll_top": self.scroll_top,
            "cursor_row": self.row,
            "cursor_col": self.col,
        }
