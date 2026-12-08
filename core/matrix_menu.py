"""Definicion declarativa del menu de etiquetas HP-48GX para matrices."""

MATRIX_MENU_REAL_PAGES = [
    (
        "Reales 1",
        [
            ("MTRW", "MTRW", "Abrir pyMatrixWrite (grilla y texto HP-48GX)"),
            ("MATRIX", "MATRIX", "Crear matriz real paso a paso (N?)"),
            ("MLIST", "MLIST", "Listar matrices reales en consola"),
            ("MVIEW", "MVIEW", "Ver matriz real 2x2 en pila (M?)"),
            ("MDET", "MDET", "Determinante real (M?)"),
            ("MINV", "MINV", "Inversa real (M?)"),
            ("MSOLVE", "MSOLVE", "Resolver A*x = b real (A?, b?)"),
            ("MMUL", "MMUL", "Multiplicar matrices reales (A?, B?)"),
            ("MADD", "MADD", "Sumar matrices reales (A?, B?)"),
            ("MSUB", "MSUB", "Restar matrices reales (A?, B?)"),
        ],
    ),
    (
        "Reales 2",
        [
            ("MTRN", "MTRN", "Transpuesta real (M?)"),
            ("MEDIT", "MEDIT", "Editar celda de matriz real (M?, i?, j?, v?)"),
            ("MDEL", "MDEL", "Borrar matriz real (M?)"),
            ("SIMEQ", "SIMEQ", "Sistema lineal NxN paso a paso (N?)"),
            ("VMAT", "VMAT", "Ver matriz real elemento por elemento (M?)"),
            ("VCOL", "VCOL", "Ver columna de matriz real (M?, col?)"),
            ("PVT", "PVT", "Triangularizar matriz con pivoteo (M?)"),
            ("TRANS", "TRANS", "Transponer in-place (M?)"),
            ("MSTO", "MSTO", "Guardar matriz 2x2 en registro (M?, r?)"),
            ("MRCL", "MRCL", "Recuperar matriz 2x2 desde registro (r?)"),
        ],
    ),
]

MATRIX_MENU_COMPLEX_PAGES = [
    (
        "Complejas 1",
        [
            ("MTRW", "MTRW", "Abrir pyMatrixWrite (grilla y texto HP-48GX)"),
            ("CMATIN", "CMATIN", "Ingresar o importar matriz compleja HP-48GX"),
            ("CMATRIX", "CMATRIX", "Crear matriz compleja paso a paso (N?)"),
            ("CMLIST", "CMLIST", "Listar matrices complejas en consola"),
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
]


def get_matrix_menu_pages(complex_mode: bool = False):
    """Retorna las paginas segun Flag 9 (CZ): complejas si True, reales si False."""
    src = MATRIX_MENU_COMPLEX_PAGES if complex_mode else MATRIX_MENU_REAL_PAGES
    return [(title, list(items)) for title, items in src]


def get_matrix_menu_commands(complex_mode=None):
    """Retorna comandos XEQ (todos si complex_mode es None)."""
    if complex_mode is None:
        pages = MATRIX_MENU_REAL_PAGES + MATRIX_MENU_COMPLEX_PAGES
        seen = []
        for _, items in pages:
            for _, cmd, _ in items:
                if cmd not in seen:
                    seen.append(cmd)
        return seen
    return [cmd for _, items in get_matrix_menu_pages(bool(complex_mode)) for _, cmd, _ in items]
