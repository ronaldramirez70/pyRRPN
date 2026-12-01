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
