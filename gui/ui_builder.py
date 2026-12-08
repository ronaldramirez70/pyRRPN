# =========================================================
# pyRRPN - Construcción de la UI (display, annunciators, teclado)
# Archivo: gui/ui_builder.py
#
# Todo el posicionamiento y creación de widgets de la HP-41C.
# Requiere que `win` (MainWindow) tenga:
#   - press_key(), refresh(), open_config(), show_about()
#   - GRID_Y, CELL_H, TOP_X, CELL_W_TOP, BOTTOM_X, CELL_W_BOTTOM,
#     SMALL_KEYS_Y
#
# Todo el posicionamiento y creación de widgets de la HP-41C.
# =========================================================

from PySide6.QtWidgets import QLabel, QWidget
##from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QFont

from gui.assets import bmp
from gui.hp_button import HPButton

# =========================================================
# Builders
# =========================================================

def build_ui(win):
    """Construye la UI de la HP-41C. `win` es la MainWindow."""
    win.setWindowTitle("pyRRPN — HP-41C Emulator")
    win.setFixedSize(380, 700)

    _build_menu(win)
    central = _build_central(win)
    _build_background(win, central)
    _build_annunciators(win, central)
    _build_display(win, central)
    _build_grid_bg(win, central)
    _build_small_keys(win, central)
    _build_top_matrix(win, central)
    _build_bottom_matrix(win, central)
    _build_top_labels(win, central)
    _build_bottom_labels(win, central)
    win.refresh()


def _build_menu(win):
    menubar = win.menuBar()
    menu_config = menubar.addMenu("&Configuración")
    action_modules = menu_config.addAction("&Módulos...")
    action_modules.triggered.connect(win.open_config)
    menu_help = menubar.addMenu("A&yuda")
    action_about = menu_help.addAction("&Acerca de...")
    action_about.triggered.connect(win.show_about)


def _build_central(win):
    central = QWidget()
    win.setCentralWidget(central)
    return central


def _build_background(win, central):
    win.background = QLabel(central)
    win.background.setGeometry(0, 0, win.width(), win.height())
    pix = QPixmap(bmp("fondo4.bmp"))
    win.background.setPixmap(
        pix.scaled(
            win.width(),
            win.height(),
            Qt.IgnoreAspectRatio,
            Qt.SmoothTransformation,
        )
    )
    win.background.setScaledContents(True)
    win.background.lower()


def _build_annunciators(win, central):
    win.annunciators = QLabel(central)
    win.annunciators.setGeometry(38, 90, 302, 18)
    win.annunciators.setAlignment(Qt.AlignVCenter)
    win.annunciators.setStyleSheet("""
        background-color: #c9d0b0;
        color: black;
        font-size: 10px;
        padding-left: 4px;
        border-top: 2px solid #444;
        border-left: 2px solid #444;
        border-right: 2px solid #444;
    """)



def _build_display(win, central):
    win.display = QLabel("0.0000", central)
    win.display.setGeometry(38, 40, 302, 56)
    win.display.setAlignment(Qt.AlignRight | Qt.AlignBottom)
##    padding-right: 10px;
##    win.display.setAlignment(Qt.AlignCenter)
    win.display.setStyleSheet("""
        background-color: #c9d0b0;
        color: black;
        font-size: 24px;
        font-weight: bold;
        border: 2px solid #444;
    """)
    # Fase 15.0: fuente HP-41C con fallback a Courier New
    if getattr(win, "HP41_FONT_FAMILY", None):
        font = QFont(win.HP41_FONT_FAMILY)
        font.setPointSize(24)
        font.setBold(True)
        win.display.setFont(font)
    else:
        font = QFont("Courier New")
        font.setPointSize(24)
        font.setBold(True)
        win.display.setFont(font)


def _build_grid_bg(win, central):
    GRID_WIDTH = 280
    BLOCK_GAP = 40
    GRID_HEIGHT = (9 * win.CELL_H) + BLOCK_GAP
    win.grid_bg = QLabel(central)
    win.grid_bg.setGeometry(
        win.TOP_X - 42,
        win.GRID_Y + 5,
        GRID_WIDTH + 10,
        GRID_HEIGHT + 10,
    )
    win.grid_bg.setStyleSheet("""
        background-color: black;
        border: 2px solid #111;
        border-radius: 10px;
    """)
    win.grid_bg.lower()


def _build_small_keys(win, central):
    SMALL_W = 52
    SMALL_STEP = SMALL_W
    BLOCK_GAP = 86
    base_x = win.TOP_X

    left_block = [("teclaon.bmp", 0), ("teclauser.bmp", 1)]
    right_block = [("teclaprgm.bmp", 2), ("teclaalpha.bmp", 3)]

    for i, (file, _) in enumerate(left_block):
        key_id = file.replace(".bmp", "")
        cb = lambda k=key_id: win.press_key(k)
        _make_small_key(win, central, file, base_x + i * SMALL_STEP, cb)

    right_start_x = base_x + (2 * SMALL_STEP) + BLOCK_GAP
    for i, (file, _) in enumerate(right_block):
        key_id = file.replace(".bmp", "")
        cb = lambda k=key_id: win.press_key(k)
        y_off = -2 if file == "teclaalpha.bmp" else 0
        _make_small_key(win, central, file, right_start_x + i * SMALL_STEP, cb, y_offset=y_off)


def _build_top_matrix(win, central):
    top_matrix = [
        ["tecla11.bmp", "tecla12.bmp", "tecla13.bmp", "tecla14.bmp", "tecla15.bmp"],
        ["tecla21.bmp", "tecla22.bmp", "tecla23.bmp", "tecla24.bmp", "tecla25.bmp"],
        ["tecla31.bmp", "tecla32.bmp", "tecla33.bmp", "tecla34.bmp", "tecla35.bmp"],
        ["tecla41.bmp", None, "tecla42.bmp", "tecla43.bmp", "tecla44.bmp"],
    ]
    for r, row in enumerate(top_matrix):
        for c, file in enumerate(row):
            if not file:
                continue
            key_id = file.replace(".bmp", "")
            cb = lambda k=key_id: win.press_key(k)
            w = 2 if file == "tecla41.bmp" else 1
            _make_key(
                win, central, file, r + 1, c, cb,
                w=w, cell_w=win.CELL_W_TOP, x0=win.TOP_X,
            )


def _build_bottom_matrix(win, central):
    start_row = 5
    bottom = [
        [("tecla51.bmp", "tecla51"), ("tecla52.bmp", "tecla52"),
         ("tecla53.bmp", "tecla53"), ("tecla54.bmp", "tecla54")],
        [("tecla61.bmp", "tecla61"), ("tecla62.bmp", "tecla62"),
         ("tecla63.bmp", "tecla63"), ("tecla64.bmp", "tecla64")],
        [("tecla71.bmp", "tecla71"), ("tecla72.bmp", "tecla72"),
         ("tecla73.bmp", "tecla73"), ("tecla74.bmp", "tecla74")],
        [("tecla81.bmp", "tecla81"), ("tecla82.bmp", "tecla82"),
         ("tecla83.bmp", "tecla83"), ("tecla84.bmp", "tecla84")],
    ]
    for r, row in enumerate(bottom):
        for c, (file, key_id) in enumerate(row):
            cb = lambda k=key_id: win.press_key(k)
            _make_key(
                win, central, file, start_row + r, c, cb,
                cell_w=win.CELL_W_BOTTOM, x0=win.BOTTOM_X,
            )


def _build_top_labels(win, central):
    # Sobre la matriz superior
    _make_key_text(win, central, "∑-", 1, 0)
    _make_key_text(win, central, "y<sup>x</sup>", 1, 1)
    _make_key_text(win, central, "x<sup>2</sup>", 1, 2)
    _make_key_text(win, central, "10<sup>x</sup>", 1, 3)
    _make_key_text(win, central, "e<sup>x</sup>", 1, 4)

    _make_key_text(win, central, "CL∑", 2, 0)
    _make_key_text(win, central, "%", 2, 1)
    _make_key_text(win, central, "SIN<sup>-1</sup>", 2, 2)
    _make_key_text(win, central, "COS<sup>-1</sup>", 2, 3)
    _make_key_text(win, central, "TAN<sup>-1</sup>", 2, 4)

    _make_key_text(win, central, "ASN", 3, 1, y_offset=-1)
    _make_key_text(win, central, "LBL", 3, 2)
    _make_key_text(win, central, "GTO", 3, 3)
    _make_key_text(win, central, "BST", 3, 4)

    _make_key_text(
        win, central, "CATALOG", 4, 0,
        w=2, cell_w=win.CELL_W_TOP, x0=win.TOP_X, align=Qt.AlignCenter,
    )
    _make_key_text(win, central, "ISG", 4, 2, y_offset=-1)
    _make_key_text(win, central, "RTN", 4, 3)
    _make_key_text(win, central, "CLX/A", 4, 4)


def _build_bottom_labels(win, central):
    TXT_Y = -2
    labels = [
        ("X=Y?", 5, 0), ("SF", 5, 1), ("CF", 5, 2), ("FS?", 5, 3),
        ("X≤Y?", 6, 0), ("BEEP", 6, 1), ("P→R", 6, 2), ("R→P", 6, 3),
        ("X>Y?", 7, 0), ("FIX", 7, 1), ("SCI", 7, 2), ("ENG", 7, 3),
        ("X=0?", 8, 0), ("π", 8, 1), ("LAST X", 8, 2), ("VIEW", 8, 3),
    ]
    for text, row, col in labels:
        _make_key_text(
            win, central, text, row, col,
            y_offset=TXT_Y,
            cell_w=win.CELL_W_BOTTOM, x0=win.BOTTOM_X,
        )


# =========================================================
# Widget factories
# =========================================================

def _make_key(win, parent, file, row, col, callback,
              w=1, cell_w=None, x0=None, x_offset=0, y_offset=0):
    if cell_w is None:
        cell_w = win.CELL_W_TOP
    if x0 is None:
        x0 = win.TOP_X
    x = x0 + (col * cell_w) + x_offset
    y = win.GRID_Y + (row * win.CELL_H) + y_offset
    btn = HPButton(parent, bmp(file), int(x), int(y), callback)
    btn.setFixedSize(int(cell_w * w), win.CELL_H)
    return btn


def _make_small_key(win, parent, file, x, callback, y_offset=0):
    btn = HPButton(parent, bmp(file), x, win.SMALL_KEYS_Y + y_offset, callback)
    btn.setFixedSize(54, 60)
    return btn


def _make_key_text(win, parent, text, row, col, y_offset=0, x_offset=0,
                   cell_w=None, x0=None, color="#d28c2f",
                   align=Qt.AlignCenter, w=1):
    if cell_w is None:
        cell_w = win.CELL_W_TOP
    if x0 is None:
        x0 = win.TOP_X
    x = x0 + (col * cell_w) + x_offset
    y = win.GRID_Y + (row * win.CELL_H) + y_offset
    lbl = QLabel(text, parent)
    lbl.setGeometry(int(x), int(y), int(cell_w * w), 15)
    lbl.setAlignment(align)
    lbl.setStyleSheet(f"""
        background: transparent;
        color: {color};
        font-size: 11px;
        font-weight: bold;
    """)
    return lbl
