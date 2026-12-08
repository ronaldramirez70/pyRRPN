# =========================================================
# pyRRPN - Álgebra de matrices complejas con NumPy (sin Qt)
# Archivo: core/complex_matrix.py
# =========================================================

from typing import Optional
import numpy as np

from core.matrix import Matrix


def matrix_to_complex_array(m: Matrix) -> np.ndarray:
    """Convierte una Matrix (real o compleja) en np.ndarray(dtype=complex)."""
    return np.array(m.to_list(), dtype=complex)


def complex_array_to_matrix(arr: np.ndarray, name: str = "CM0") -> Matrix:
    """Convierte un np.ndarray 2D en Matrix con valores `complex`."""
    arr2d = np.atleast_2d(np.asarray(arr, dtype=complex))
    rows, cols = arr2d.shape
    data = [[complex(arr2d[i, j]) for j in range(cols)] for i in range(rows)]
    return Matrix(rows, cols, data, name=name)


def cmatrix_add(a: Matrix, b: Matrix, name: str = "CM0") -> Matrix:
    if a.rows != b.rows or a.cols != b.cols:
        raise ValueError(f"Dimensiones incompatibles: {a.rows}x{a.cols} vs {b.rows}x{b.cols}")
    res = matrix_to_complex_array(a) + matrix_to_complex_array(b)
    return complex_array_to_matrix(res, name=name)


def cmatrix_sub(a: Matrix, b: Matrix, name: str = "CM0") -> Matrix:
    if a.rows != b.rows or a.cols != b.cols:
        raise ValueError(f"Dimensiones incompatibles: {a.rows}x{a.cols} vs {b.rows}x{b.cols}")
    res = matrix_to_complex_array(a) - matrix_to_complex_array(b)
    return complex_array_to_matrix(res, name=name)


def cmatrix_mul(a: Matrix, b: Matrix, name: str = "CM0") -> Matrix:
    if a.cols != b.rows:
        raise ValueError(f"Dimensiones incompatibles: {a.rows}x{a.cols} x {b.rows}x{b.cols}")
    res = matrix_to_complex_array(a) @ matrix_to_complex_array(b)
    return complex_array_to_matrix(res, name=name)


def cmatrix_det(a: Matrix) -> complex:
    if a.rows != a.cols:
        raise ValueError(f"La matriz debe ser cuadrada: {a.rows}x{a.cols}")
    return complex(np.linalg.det(matrix_to_complex_array(a)))


def cmatrix_inv(a: Matrix, name: str = "CM0") -> Optional[Matrix]:
    if a.rows != a.cols:
        raise ValueError(f"La matriz debe ser cuadrada: {a.rows}x{a.cols}")
    arr = matrix_to_complex_array(a)
    try:
        if abs(np.linalg.det(arr)) < 1e-12:
            return None
        inv = np.linalg.inv(arr)
    except np.linalg.LinAlgError:
        return None
    return complex_array_to_matrix(inv, name=name)


def cmatrix_solve(a: Matrix, b: Matrix, name: str = "CM0") -> Optional[Matrix]:
    if a.rows != a.cols or a.rows != b.rows:
        raise ValueError(f"Dimensiones incompatibles para resolver A*z=B: {a.rows}x{a.cols} y {b.rows}x{b.cols}")
    arr_a = matrix_to_complex_array(a)
    arr_b = matrix_to_complex_array(b)
    try:
        sol = np.linalg.solve(arr_a, arr_b)
    except np.linalg.LinAlgError:
        return None
    return complex_array_to_matrix(sol, name=name)


def cmatrix_transpose(a: Matrix, name: str = "CM0") -> Matrix:
    return complex_array_to_matrix(matrix_to_complex_array(a).T, name=name)


def cmatrix_hermitian(a: Matrix, name: str = "CM0") -> Matrix:
    """Transpuesta conjugada A^H."""
    return complex_array_to_matrix(matrix_to_complex_array(a).conj().T, name=name)


def cmatrix_conjugate(a: Matrix, name: str = "CM0") -> Matrix:
    """Conjugada elemento a elemento."""
    return complex_array_to_matrix(matrix_to_complex_array(a).conj(), name=name)


# =====================================================
# PARSER Y FORMATEADOR HP-48GX (MTRW / CMATIN)
# =====================================================
import re as _re

_HP48_TOKEN_DOT_RE = _re.compile(
    r"\s*(?:([\[\]\(\),])|([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?))"
)
_HP48_TOKEN_COMMA_RE = _re.compile(
    r"\s*(?:([\[\]\(\);])|([+-]?(?:\d+(?:,\d*)?|,\d+)(?:[eE][+-]?\d+)?))"
)


def _tokenize_hp48(text: str, decimal_comma: bool = False):
    tok_re = _HP48_TOKEN_COMMA_RE if decimal_comma else _HP48_TOKEN_DOT_RE
    tokens = []
    pos = 0
    n = len(text)
    while pos < n:
        if text[pos].isspace():
            pos += 1
            continue
        m = tok_re.match(text, pos)
        if not m:
            raise ValueError(f"Caracter inesperado en posicion {pos + 1}: {text[pos]!r}")
        sym, num = m.groups()
        if sym is not None:
            tokens.append(("SYM", sym))
        else:
            if decimal_comma:
                num = num.replace(",", ".")
            tokens.append(("NUM", float(num)))
        pos = m.end()
    return tokens


def parse_hp48_matrix(text: str, decimal_comma: bool = False):
    """Parsea notacion matricial HP-48GX:
    - Punto decimal (Flag 28 OFF): [[ (1.5,2) (3,-1) ] [ (0,4) (5,0) ]]
    - Coma decimal  (Flag 28 ON):  [[ (1,5;2) (3;-1) ] [ (0;4) (5;0) ]]
    Retorna (data, is_complex).
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("La entrada esta vacia.")

    arg_sep = ";" if decimal_comma else ","
    tokens = _tokenize_hp48(text, decimal_comma=decimal_comma)
    idx = 0
    total = len(tokens)
    has_complex = False

    def peek():
        return tokens[idx] if idx < total else None

    def consume(expected_sym=None):
        nonlocal idx
        tok = peek()
        if tok is None:
            if expected_sym:
                raise ValueError(f"Se esperaba {expected_sym!r} antes del final.")
            raise ValueError("Fin inesperado de la entrada.")
        if expected_sym is not None and tok != ("SYM", expected_sym):
            raise ValueError(f"Se esperaba {expected_sym!r}, se encontro {tok[1]!r}.")
        idx += 1
        return tok

    def parse_elem():
        nonlocal has_complex
        tok = peek()
        if tok is None:
            raise ValueError(f"Se esperaba un numero o complejo (re{arg_sep}im).")
        if tok == ("SYM", "("):
            has_complex = True
            consume("(")
            t_re = peek()
            if not t_re or t_re[0] != "NUM":
                raise ValueError("Se esperaba parte real numerica tras '('.")
            re_val = consume()[1]
            consume(arg_sep)
            t_im = peek()
            if not t_im or t_im[0] != "NUM":
                raise ValueError(f"Se esperaba parte imaginaria numerica tras {arg_sep!r}.")
            im_val = consume()[1]
            consume(")")
            return complex(re_val, im_val)
        if tok[0] == "NUM":
            return float(consume()[1])
        raise ValueError(f"Elemento invalido: {tok[1]!r}")

    def parse_elems_until_bracket():
        elems = []
        while True:
            tok = peek()
            if tok is None:
                raise ValueError("Falta ']' de cierre.")
            if tok == ("SYM", "]"):
                break
            if tok == ("SYM", arg_sep):
                if not elems:
                    raise ValueError(f"Separador {arg_sep!r} inesperado al inicio de fila.")
                consume(arg_sep)
                if peek() == ("SYM", "]"):
                    raise ValueError(f"Separador {arg_sep!r} final inesperado antes de ']'.")
                continue
            elems.append(parse_elem())
        if not elems:
            raise ValueError("Fila vacia no permitida.")
        return elems

    consume("[")
    first = peek()
    if first is None:
        raise ValueError("Matriz vacia: falta ']' de cierre.")

    rows = []
    if first == ("SYM", "["):
        while True:
            tok = peek()
            if tok is None:
                raise ValueError("Falta ']' de cierre de matriz.")
            if tok == ("SYM", "]"):
                break
            if tok == ("SYM", arg_sep):
                if not rows:
                    raise ValueError(f"Separador {arg_sep!r} inesperado al inicio de matriz.")
                consume(arg_sep)
                continue
            consume("[")
            rows.append(parse_elems_until_bracket())
            consume("]")
        consume("]")
        if not rows:
            raise ValueError("La matriz no contiene filas.")
    else:
        rows.append(parse_elems_until_bracket())
        consume("]")

    if idx != total:
        raise ValueError(f"Contenido inesperado despues de ']': {tokens[idx][1]!r}")

    cols = len(rows[0])
    for r_idx, row in enumerate(rows, start=1):
        if len(row) != cols:
            raise ValueError(
                f"Fila {r_idx} tiene {len(row)} columnas; se esperaban {cols}."
            )

    if has_complex:
        rows = [[complex(v) for v in row] for row in rows]
    return rows, has_complex


def parse_hp48_complex_matrix(text: str, decimal_comma: bool = False):
    """Parsea notacion HP-48GX y garantiza elementos complex."""
    rows, _ = parse_hp48_matrix(text, decimal_comma=decimal_comma)
    return [[complex(v) for v in row] for row in rows]


def parse_hp48_element(text: str, force_complex: bool = False, decimal_comma: bool = False):
    """Parsea una celda individual: (re,im) o (re;im), re, o a+bj / a+bi."""
    s = (text or "").strip()
    if not s:
        raise ValueError("Celda vacia.")
    if s.startswith("("):
        rows, _ = parse_hp48_matrix(f"[ {s} ]", decimal_comma=decimal_comma)
        return complex(rows[0][0])
    if "i" in s.lower() or "j" in s.lower():
        py_s = s.replace("i", "j").replace("I", "j").replace("J", "j").replace(" ", "")
        if decimal_comma:
            py_s = py_s.replace(",", ".")
        try:
            z = complex(py_s)
            return z if (force_complex or z.imag != 0.0) else float(z.real)
        except ValueError as exc:
            raise ValueError(f"Complejo invalido: {text!r}") from exc
    num_s = s.replace(",", ".") if decimal_comma else s
    try:
        val = float(num_s)
    except ValueError as exc:
        raise ValueError(f"Numero invalido: {text!r}") from exc
    return complex(val, 0.0) if force_complex else val


def _fmt_num(
    x: float,
    precision: int = 8,
    fix_digits: Optional[int] = None,
    decimal_comma: bool = False,
) -> str:
    if fix_digits is not None:
        if abs(round(x, fix_digits)) == 0.0:
            x = 0.0
        s = f"{x:.{fix_digits}f}"
    else:
        if abs(x) == 0.0:
            x = 0.0
        s = f"{x:.{precision}g}"
    return s.replace(".", ",") if decimal_comma else s


def format_hp48_matrix(
    m: Matrix,
    is_complex: Optional[bool] = None,
    multiline: bool = False,
    fix_digits: Optional[int] = None,
    decimal_comma: bool = False,
) -> str:
    """Formatea un Matrix a notacion HP-48GX."""
    if is_complex is None:
        is_complex = m.name.startswith("CM") or any(
            isinstance(m.get(i, j), complex)
            for i in range(m.rows)
            for j in range(m.cols)
        )

    sep = ";" if decimal_comma else ","
    row_strs = []
    for i in range(m.rows):
        elems = []
        for j in range(m.cols):
            val = m.get(i, j)
            if is_complex:
                z = complex(val)
                re_s = _fmt_num(z.real, fix_digits=fix_digits, decimal_comma=decimal_comma)
                im_s = _fmt_num(z.imag, fix_digits=fix_digits, decimal_comma=decimal_comma)
                elems.append(f"({re_s}{sep}{im_s})")
            else:
                elems.append(_fmt_num(float(val), fix_digits=fix_digits, decimal_comma=decimal_comma))
        row_strs.append("[ " + " ".join(elems) + " ]")

    if multiline and len(row_strs) > 1:
        return "[ " + "\n  ".join(row_strs) + " ]"
    return "[ " + " ".join(row_strs) + " ]"
