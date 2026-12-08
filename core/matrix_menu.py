"""Definicion declarativa del menu de etiquetas HP-48GX para matrices."""

MATRIX_MENU_PAGES = [
    (
        "Entrada / Lista",
        [
            ("MTRW", "MTRW", "Abrir pyMatrixWrite (grilla y texto HP-48GX)"),
            ("CMATIN", "CMATIN", "Ingresar o importar matriz compleja HP-48GX"),
            ("CMATRIX", "CMATRIX", "Crear matriz compleja paso a paso (N?)"),
            ("MATRIX", "MATRIX", "Crear matriz real paso a paso (N?)"),
            ("CMLIST", "CMLIST", "Listar matrices complejas en consola"),
            ("MLIST", "MLIST", "Listar matrices reales en consola"),
        ],
    ),
    (
        "Complejas 1",
        [
            ("CMVIEW", "CMVIEW", "Ver matriz compleja (CM?)"),
            ("CMDET", "CMDET", "Determinante compleja (CM?)"),
            ("CMINV", "CMINV", "Inversa compleja (CM?)"),
            ("CMSOLVE", "CMSOLVE", "Resolver A*z = B complejo (CA?, CB?)"),
            ("CMMUL", "CMMUL", "Multiplicar matrices complejas (CA?, CB?)"),
            ("CMADD", "CMADD", "Sumar matrices complejas (CA?, CB?)"),
        ],
    ),
    (
        "Complejas 2",
        [
            ("CMSUB", "CMSUB", "Restar matrices complejas (CA?, CB?)"),
            ("CMTRN", "CMTRN", "Transpuesta compleja (CM?)"),
            ("CMH", "CMH", "Hermitica conjugada transpuesta (CM?)"),
            ("CMCONJ", "CMCONJ", "Conjugada elemento a elemento (CM?)"),
            ("CMVEC", "CMVEC", "Crear vector columna complejo (N?)"),
            ("CMDEL", "CMDEL", "Borrar matriz compleja (CM?)"),
        ],
    ),
    (
        "Reales 1",
        [
            ("MVIEW", "MVIEW", "Ver matriz real 2x2 en pila (M?)"),
            ("MDET", "MDET", "Determinante real (M?)"),
            ("MINV", "MINV", "Inversa real (M?)"),
            ("MSOLVE", "MSOLVE", "Resolver A*x = b real (A?, b?)"),
            ("MMUL", "MMUL", "Multiplicar matrices reales (A?, B?)"),
            ("MADD", "MADD", "Sumar matrices reales (A?, B?)"),
        ],
    ),
    (
        "Reales 2",
        [
            ("MSUB", "MSUB", "Restar matrices reales (A?, B?)"),
            ("MTRN", "MTRN", "Transpuesta real (M?)"),
            ("MEDIT", "MEDIT", "Editar celda de matriz real (M?, i?, j?, v?)"),
            ("MDEL", "MDEL", "Borrar matriz real (M?)"),
            ("SIMEQ", "SIMEQ", "Sistema lineal NxN paso a paso (N?)"),
            ("VMAT", "VMAT", "Ver matriz real elemento por elemento (M?)"),
        ],
    ),
]


def get_matrix_menu_pages():
    """Retorna copia de las paginas del menu de matrices."""
    return [(title, list(items)) for title, items in MATRIX_MENU_PAGES]


def get_matrix_menu_commands():
    """Retorna la lista plana de comandos XEQ del menu."""
    return [cmd for _, items in MATRIX_MENU_PAGES for _, cmd, _ in items]
