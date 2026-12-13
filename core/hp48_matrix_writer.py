"""Motor puro de MatrixWriter (MTRW) y algebra matricial HP-48GX."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, List, Optional, Tuple

from core.hp48_objects import HP48Array, HP48Complex


def _to_complex(val: Any) -> complex:
    if isinstance(val, HP48Complex):
        return complex(val.re, val.im)
    if isinstance(val, complex):
        return val
    return complex(float(val), 0.0)


def _from_complex(val: complex, tol: float = 1e-12) -> Any:
    re = 0.0 if abs(val.real) < tol else float(val.real)
    im = 0.0 if abs(val.imag) < tol else float(val.imag)
    if im == 0.0:
        return re
    return HP48Complex(re, im)


def _parse_num_token(tok: str, decimal_comma: bool = False) -> float:
    t = tok.strip()
    if decimal_comma:
        t = t.replace(",", ".")
    return float(t)


def parse_cell_value(text: str, decimal_comma: bool = False) -> Any:
    s = (text or "").strip()
    if not s:
        return 0.0
    if s.upper() == "PI":
        return math.pi
    if s.startswith("(") and not s.endswith(")"):
        s = s + ")"
    elif s.endswith(")") and not s.startswith("("):
        s = "(" + s
    if s.startswith("(") and s.endswith(")"):
        inner = s[1:-1].strip()
        if ";" in inner:
            p0, p1 = inner.split(";", 1)
            return HP48Complex(_parse_num_token(p0, True), _parse_num_token(p1, True))
        if "," in inner:
            p0, p1 = inner.split(",", 1)
            return HP48Complex(_parse_num_token(p0, False), _parse_num_token(p1, False))
        return _parse_num_token(inner, decimal_comma)
    if ";" in s and not s.startswith("["):
        p0, p1 = s.split(";", 1)
        return HP48Complex(_parse_num_token(p0, True), _parse_num_token(p1, True))
    if "," in s and not decimal_comma and not s.startswith("["):
        p0, p1 = s.split(",", 1)
        return HP48Complex(_parse_num_token(p0, False), _parse_num_token(p1, False))
    if "j" in s.lower() or ("i" in s.lower() and s.lower() != "pi"):
        c = complex(s.replace(",", ".").replace("i", "j").replace("I", "j").replace(" ", ""))
        return _from_complex(c)
    return _parse_num_token(s, decimal_comma)


def format_cell_value(val: Any, decimal_comma: bool = False) -> str:
    sep = ";" if decimal_comma else ","
    if isinstance(val, HP48Complex):
        r = f"{val.re:g}"
        i = f"{val.im:g}"
        if decimal_comma:
            r = r.replace(".", ",")
            i = i.replace(".", ",")
        return f"({r}{sep}{i})"
    if isinstance(val, complex):
        return format_cell_value(_from_complex(val), decimal_comma=decimal_comma)
    f = float(val)
    if f == 0.0:
        return "0"
    out = str(int(f)) if f.is_integer() else f"{f:.4g}"
    return out.replace(".", ",") if decimal_comma else out


def array_to_2d(arr: HP48Array) -> List[List[Any]]:
    if not arr.rows:
        return [[0.0]]
    if isinstance(arr.rows[0], list):
        ncols = max((len(r) for r in arr.rows), default=1)
        out: List[List[Any]] = []
        for r in arr.rows:
            row = [v for v in r]
            while len(row) < ncols:
                row.append(0.0)
            out.append(row)
        return out
    return [[v for v in arr.rows]]


def twod_to_array(mat: List[List[Any]], keep_vector_1d: bool = True) -> HP48Array:
    if not mat:
        return HP48Array([0.0])
    if keep_vector_1d and len(mat) == 1:
        return HP48Array(list(mat[0]))
    return HP48Array([list(r) for r in mat])


def matrix_neg(a: HP48Array) -> HP48Array:
    ma = array_to_2d(a)
    res = [[_from_complex(-_to_complex(v)) for v in row] for row in ma]
    return twod_to_array(res, keep_vector_1d=(len(a.rows) > 0 and not isinstance(a.rows[0], list)))


def matrix_transpose(a: HP48Array) -> HP48Array:
    ma = array_to_2d(a)
    r, c = len(ma), len(ma[0])
    res = [[ma[i][j] for i in range(r)] for j in range(c)]
    return twod_to_array(res, keep_vector_1d=False)


def matrix_add(a: HP48Array, b: HP48Array) -> HP48Array:
    ma, mb = array_to_2d(a), array_to_2d(b)
    if len(ma) != len(mb) or len(ma[0]) != len(mb[0]):
        raise ValueError("Dimensiones incompatibles")
    res = [
        [_from_complex(_to_complex(ma[i][j]) + _to_complex(mb[i][j])) for j in range(len(ma[0]))]
        for i in range(len(ma))
    ]
    vec = len(a.rows) > 0 and not isinstance(a.rows[0], list) and len(res) == 1
    return twod_to_array(res, keep_vector_1d=vec)


def matrix_sub(a: HP48Array, b: HP48Array) -> HP48Array:
    ma, mb = array_to_2d(a), array_to_2d(b)
    if len(ma) != len(mb) or len(ma[0]) != len(mb[0]):
        raise ValueError("Dimensiones incompatibles")
    res = [
        [_from_complex(_to_complex(ma[i][j]) - _to_complex(mb[i][j])) for j in range(len(ma[0]))]
        for i in range(len(ma))
    ]
    vec = len(a.rows) > 0 and not isinstance(a.rows[0], list) and len(res) == 1
    return twod_to_array(res, keep_vector_1d=vec)


def matrix_mul(a: Any, b: Any) -> HP48Array:
    if isinstance(a, HP48Array) and not isinstance(b, HP48Array):
        s = _to_complex(b)
        ma = array_to_2d(a)
        res = [[_from_complex(_to_complex(v) * s) for v in row] for row in ma]
        vec = len(a.rows) > 0 and not isinstance(a.rows[0], list) and len(res) == 1
        return twod_to_array(res, keep_vector_1d=vec)
    if not isinstance(a, HP48Array) and isinstance(b, HP48Array):
        s = _to_complex(a)
        mb = array_to_2d(b)
        res = [[_from_complex(s * _to_complex(v)) for v in row] for row in mb]
        vec = len(b.rows) > 0 and not isinstance(b.rows[0], list) and len(res) == 1
        return twod_to_array(res, keep_vector_1d=vec)
    ma, mb = array_to_2d(a), array_to_2d(b)
    ra, ca = len(ma), len(ma[0])
    rb, cb = len(mb), len(mb[0])
    if ca != rb:
        raise ValueError("Dimensiones incompatibles")
    res: List[List[Any]] = []
    for i in range(ra):
        row = []
        for j in range(cb):
            acc = 0j
            for k in range(ca):
                acc += _to_complex(ma[i][k]) * _to_complex(mb[k][j])
            row.append(_from_complex(acc))
        res.append(row)
    return twod_to_array(res, keep_vector_1d=False)


def matrix_det(a: HP48Array) -> Any:
    ma = array_to_2d(a)
    n = len(ma)
    if n == 0 or len(ma[0]) != n:
        raise ValueError("Matriz debe ser cuadrada")
    m = [[_to_complex(ma[i][j]) for j in range(n)] for i in range(n)]
    det = 1.0 + 0j
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[piv][i]) < 1e-12:
            return 0.0
        if piv != i:
            m[i], m[piv] = m[piv], m[i]
            det = -det
        det *= m[i][i]
        for r in range(i + 1, n):
            factor = m[r][i] / m[i][i]
            for c in range(i, n):
                m[r][c] -= factor * m[i][c]
    return _from_complex(det)


def matrix_inv(a: HP48Array) -> HP48Array:
    ma = array_to_2d(a)
    n = len(ma)
    if n == 0 or len(ma[0]) != n:
        raise ValueError("Matriz debe ser cuadrada")
    aug = [
        [_to_complex(ma[i][j]) for j in range(n)] + [1.0 + 0j if i == j else 0j for j in range(n)]
        for i in range(n)
    ]
    for i in range(n):
        piv = max(range(i, n), key=lambda r: abs(aug[r][i]))
        if abs(aug[piv][i]) < 1e-12:
            raise ValueError("Matriz singular")
        if piv != i:
            aug[i], aug[piv] = aug[piv], aug[i]
        div = aug[i][i]
        for c in range(2 * n):
            aug[i][c] /= div
        for r in range(n):
            if r != i and abs(aug[r][i]) > 0:
                factor = aug[r][i]
                for c in range(2 * n):
                    aug[r][c] -= factor * aug[i][c]
    res = [[_from_complex(aug[i][n + j]) for j in range(n)] for i in range(n)]
    return twod_to_array(res, keep_vector_1d=False)


def matrix_div(a: Any, b: Any) -> HP48Array:
    if isinstance(a, HP48Array) and not isinstance(b, HP48Array):
        s = _to_complex(b)
        if abs(s) < 1e-15:
            raise ValueError("Division por cero")
        ma = array_to_2d(a)
        res = [[_from_complex(_to_complex(v) / s) for v in row] for row in ma]
        vec = len(a.rows) > 0 and not isinstance(a.rows[0], list) and len(res) == 1
        return twod_to_array(res, keep_vector_1d=vec)
    if isinstance(a, HP48Array) and isinstance(b, HP48Array):
        return matrix_mul(a, matrix_inv(b))
    raise ValueError("Operacion no soportada")


def matrix_solve(a: HP48Array, b: HP48Array) -> HP48Array:
    ma = array_to_2d(a)
    mb = array_to_2d(b)
    n = len(ma)
    if n == 0 or len(ma[0]) != n:
        raise ValueError("A debe ser cuadrada")
    if len(mb) == 1 and len(mb[0]) == n and n > 1:
        mb = [[mb[0][i]] for i in range(n)]
    if len(mb) != n:
        raise ValueError("Dimensiones incompatibles")
    return matrix_mul(matrix_inv(a), twod_to_array(mb, keep_vector_1d=False))


@dataclass
class HP48MatrixWriterForm:
    cells: List[List[Any]] = field(default_factory=lambda: [[0.0, 0.0], [0.0, 0.0]])
    cur_row: int = 0
    cur_col: int = 0
    go_right: bool = True
    edit_buf: str = ""
    title: str = "MATRIX WRITER"
    kind: str = "mtrw"
    max_dim: int = 50
    _auto_added_row: bool = False
    _auto_added_col: bool = False
    page: int = 0
    decimal_comma: bool = False

    @classmethod
    def from_array(cls, arr: Optional[HP48Array] = None, decimal_comma: bool = False) -> "HP48MatrixWriterForm":
        if arr is None or not arr.rows:
            return cls(cells=[[0.0, 0.0], [0.0, 0.0]], decimal_comma=decimal_comma)
        return cls(cells=array_to_2d(arr), decimal_comma=decimal_comma)

    @property
    def nrows(self) -> int:
        return len(self.cells)

    @property
    def ncols(self) -> int:
        return len(self.cells[0]) if self.cells else 0

    @property
    def complex_sep(self) -> str:
        return ";" if self.decimal_comma else ","

    def softkeys(self) -> List[str]:
        if self.page % 2 == 1:
            return ["+COL", "-ROW", "-COL", "CLR", "VIEW", "OK"]
        dir_lbl = "\u2192ROW" if self.go_right else "\u2192COL"
        return [dir_lbl, "( )", self.complex_sep, "+ROW", "VIEW", "OK"]

    def next_page(self) -> None:
        self.page = (self.page + 1) % 2

    def toggle_parens(self) -> None:
        if "(" not in self.edit_buf:
            self.edit_buf = "(" + self.edit_buf
        elif ")" not in self.edit_buf:
            self.edit_buf += ")"

    def toggle_direction(self) -> None:
        self.go_right = not self.go_right

    def commit_edit(self) -> bool:
        if not self.edit_buf:
            return False
        try:
            val = parse_cell_value(self.edit_buf, decimal_comma=self.decimal_comma)
        except ValueError:
            return False
        self.cells[self.cur_row][self.cur_col] = val
        self.edit_buf = ""
        self._auto_added_row = False
        self._auto_added_col = False
        return True

    def add_row(self) -> None:
        if self.nrows < self.max_dim:
            self.cells.append([0.0] * self.ncols)

    def add_col(self) -> None:
        if self.ncols < self.max_dim:
            for r in self.cells:
                r.append(0.0)

    def del_row(self) -> None:
        if self.nrows > 1:
            self.cells.pop(self.cur_row)
            self.cur_row = min(self.cur_row, self.nrows - 1)
            self.edit_buf = ""

    def del_col(self) -> None:
        if self.ncols > 1:
            for r in self.cells:
                r.pop(self.cur_col)
            self.cur_col = min(self.cur_col, self.ncols - 1)
            self.edit_buf = ""

    def resize(self, rows: int, cols: int) -> None:
        rows = max(1, min(self.max_dim, rows))
        cols = max(1, min(self.max_dim, cols))
        new_cells: List[List[Any]] = []
        for r in range(rows):
            row: List[Any] = []
            for c in range(cols):
                if r < self.nrows and c < self.ncols:
                    row.append(self.cells[r][c])
                else:
                    row.append(0.0)
            new_cells.append(row)
        self.cells = new_cells
        self.cur_row = min(self.cur_row, rows - 1)
        self.cur_col = min(self.cur_col, cols - 1)

    def move(self, direction: str) -> None:
        self.commit_edit()
        if direction == "LEFT":
            self.cur_col = max(0, self.cur_col - 1)
        elif direction == "UP":
            self.cur_row = max(0, self.cur_row - 1)
        elif direction == "RIGHT":
            if self.cur_col + 1 >= self.ncols and self.ncols < self.max_dim:
                self.add_col()
            if self.cur_col + 1 < self.ncols:
                self.cur_col += 1
        elif direction == "DOWN":
            if self.cur_row + 1 >= self.nrows and self.nrows < self.max_dim:
                self.add_row()
            if self.cur_row + 1 < self.nrows:
                self.cur_row += 1

    def enter_step(self) -> bool:
        """Si edit_buf tiene texto, lo guarda y avanza segun ->ROW/->COL.
        Retorna True si avanzo (permanece en MTRW), False si edit_buf estaba vacio (salir y apilar).
        """
        if not self.edit_buf:
            return False
        if not self.commit_edit():
            return True
        if self.go_right:
            if self.cur_col + 1 < self.ncols:
                self.cur_col += 1
            elif self.nrows == 1 and self.ncols < self.max_dim:
                self.add_col()
                self.cur_col += 1
            else:
                self.cur_col = 0
                if self.cur_row + 1 >= self.nrows and self.nrows < self.max_dim:
                    self.add_row()
                    self._auto_added_row = True
                if self.cur_row + 1 < self.nrows:
                    self.cur_row += 1
        else:
            if self.cur_row + 1 < self.nrows:
                self.cur_row += 1
            elif self.ncols == 1 and self.nrows < self.max_dim:
                self.add_row()
                self.cur_row += 1
            else:
                self.cur_row = 0
                if self.cur_col + 1 >= self.ncols and self.ncols < self.max_dim:
                    self.add_col()
                    self._auto_added_col = True
                if self.cur_col + 1 < self.ncols:
                    self.cur_col += 1
        return True

    def insert_complex_sep(self) -> None:
        sep = self.complex_sep
        if not self.edit_buf:
            self.edit_buf = "("
            return
        if not self.edit_buf.startswith("("):
            self.edit_buf = "(" + self.edit_buf
        if sep not in self.edit_buf:
            self.edit_buf += sep

    def input_char(self, ch: str) -> None:
        if ch in ("<-", "DEL"):
            if self.edit_buf:
                self.edit_buf = self.edit_buf[:-1]
            else:
                self.cells[self.cur_row][self.cur_col] = 0.0
            return
        if ch in ("+/-", "CHS"):
            if self.edit_buf:
                sep = self.complex_sep
                if sep in self.edit_buf:
                    idx = self.edit_buf.rfind(sep) + 1
                elif self.edit_buf.startswith("("):
                    idx = 1
                else:
                    idx = 0
                head, tail = self.edit_buf[:idx], self.edit_buf[idx:]
                if tail.startswith("-"):
                    self.edit_buf = head + tail[1:]
                else:
                    self.edit_buf = head + "-" + tail
            else:
                cur = self.cells[self.cur_row][self.cur_col]
                if isinstance(cur, HP48Complex):
                    self.cells[self.cur_row][self.cur_col] = HP48Complex(-cur.re, -cur.im)
                else:
                    self.cells[self.cur_row][self.cur_col] = -float(cur)
            return
        if ch in ("SPC", ",", ";"):
            self.insert_complex_sep()
            return
        if ch in "0123456789.eE+-()":
            self.edit_buf += ch

    def to_array(self) -> HP48Array:
        self.commit_edit()
        cells = [list(r) for r in self.cells]
        if self._auto_added_row and len(cells) > 1 and all(v == 0.0 for v in cells[-1]):
            cells.pop()
        if self._auto_added_col and cells and len(cells[0]) > 1 and all(r[-1] == 0.0 for r in cells):
            for r in cells:
                r.pop()
        return twod_to_array(cells, keep_vector_1d=(len(cells) == 1))

    def visible_window(self, vis_rows: int = 3, vis_cols: int = 4) -> Tuple[int, int]:
        r0 = max(0, min(self.cur_row - vis_rows + 1, self.nrows - vis_rows))
        c0 = max(0, min(self.cur_col - vis_cols + 1, self.ncols - vis_cols))
        return r0, c0

    def to_view_dict(self) -> dict:
        r0, c0 = self.visible_window(3, 4)
        grid = []
        for r in range(r0, min(self.nrows, r0 + 3)):
            row_items = []
            for c in range(c0, min(self.ncols, c0 + 4)):
                is_cur = (r == self.cur_row and c == self.cur_col)
                txt = self.edit_buf if (is_cur and self.edit_buf) else format_cell_value(self.cells[r][c], decimal_comma=self.decimal_comma)
                row_items.append({"r": r, "c": c, "text": txt, "active": is_cur})
            grid.append(row_items)
        dir_lbl = "\u2192ROW" if self.go_right else "\u2192COL"
        return {
            "kind": "mtrw",
            "title": f"MTRW [{self.nrows}x{self.ncols}] {dir_lbl}",
            "nrows": self.nrows,
            "ncols": self.ncols,
            "r0": r0,
            "c0": c0,
            "cur_row": self.cur_row,
            "cur_col": self.cur_col,
            "edit_buf": self.edit_buf,
            "grid": grid,
        }


def matrix_identity(n: int) -> HP48Array:
    if n < 1 or n > 50:
        raise ValueError("Dimension invalida")
    return HP48Array([[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)])


def matrix_conj(a: HP48Array) -> HP48Array:
    ma = array_to_2d(a)
    res = [[_from_complex(_to_complex(v).conjugate()) for v in row] for row in ma]
    vec = len(a.rows) > 0 and not isinstance(a.rows[0], list) and len(res) == 1
    return twod_to_array(res, keep_vector_1d=vec)


def matrix_hermitian(a: HP48Array) -> HP48Array:
    return matrix_conj(matrix_transpose(a))


def matrix_trace(a: HP48Array) -> Any:
    ma = array_to_2d(a)
    n = len(ma)
    if n == 0 or len(ma[0]) != n:
        raise ValueError("Matriz debe ser cuadrada")
    acc = sum((_to_complex(ma[i][i]) for i in range(n)), 0j)
    return _from_complex(acc)


def matrix_rnorm(a: HP48Array) -> float:
    ma = array_to_2d(a)
    return float(max(sum(abs(_to_complex(v)) for v in row) for row in ma))


def matrix_cnorm(a: HP48Array) -> float:
    ma = array_to_2d(a)
    r, c = len(ma), len(ma[0])
    return float(max(sum(abs(_to_complex(ma[i][j])) for i in range(r)) for j in range(c)))


def matrix_rref(a: HP48Array, tol: float = 1e-12) -> HP48Array:
    ma = array_to_2d(a)
    rows, cols = len(ma), len(ma[0])
    m = [[_to_complex(ma[i][j]) for j in range(cols)] for i in range(rows)]
    r = 0
    for c in range(cols):
        if r >= rows:
            break
        piv = max(range(r, rows), key=lambda i: abs(m[i][c]))
        if abs(m[piv][c]) < tol:
            continue
        m[r], m[piv] = m[piv], m[r]
        pv = m[r][c]
        m[r] = [v / pv for v in m[r]]
        for i in range(rows):
            if i != r and abs(m[i][c]) >= tol:
                fac = m[i][c]
                m[i] = [m[i][j] - fac * m[r][j] for j in range(cols)]
        r += 1
    res = [[_from_complex(v) for v in row] for row in m]
    return twod_to_array(res, keep_vector_1d=False)


def matrix_rank(a: HP48Array, tol: float = 1e-10) -> float:
    rr = array_to_2d(matrix_rref(a, tol=tol))
    cnt = sum(1 for row in rr if any(abs(_to_complex(v)) > tol for v in row))
    return float(cnt)


def _to_sympy_matrix(a: HP48Array):
    import sympy as sp
    ma = array_to_2d(a)
    rows = []
    for r in ma:
        srow = []
        for v in r:
            c = _to_complex(v)
            srow.append(sp.Float(c.real) if c.imag == 0 else sp.Float(c.real) + sp.I * sp.Float(c.imag))
        rows.append(srow)
    return sp.Matrix(rows)


def matrix_eigenvalues(a: HP48Array) -> HP48Array:
    ma = array_to_2d(a)
    if len(ma) != len(ma[0]):
        raise ValueError("Matriz debe ser cuadrada")
    sm = _to_sympy_matrix(a)
    evs = []
    for val, mult in sm.eigenvals().items():
        c = complex(val.evalf())
        for _ in range(int(mult)):
            evs.append(_from_complex(c, tol=1e-10))
    return HP48Array(evs)


def matrix_eigenvectors(a: HP48Array) -> Tuple[HP48Array, HP48Array]:
    ma = array_to_2d(a)
    n = len(ma)
    if n != len(ma[0]):
        raise ValueError("Matriz debe ser cuadrada")
    sm = _to_sympy_matrix(a)
    vecs = []
    vals = []
    for val, _mult, vlist in sm.eigenvects():
        cval = _from_complex(complex(val.evalf()), tol=1e-10)
        for v in vlist:
            vals.append(cval)
            col = [_from_complex(complex(v[i, 0].evalf()), tol=1e-10) for i in range(n)]
            vecs.append(col)
    # Transponer columnas a matriz n x m
    mat = [[vecs[j][i] for j in range(len(vecs))] for i in range(n)]
    return twod_to_array(mat, keep_vector_1d=False), HP48Array(vals)
