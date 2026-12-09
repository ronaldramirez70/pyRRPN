"""Panel lateral vertical de 10 etiquetas estilo HP-48GX para matrices."""

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.matrix_menu import get_matrix_menu_pages


class _AnchorFollowFilter(QObject):
    """Mantiene el panel alineado al borde derecho de la calculadora."""

    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel

    def eventFilter(self, obj, event):
        et = event.type()
        if et in (QEvent.Type.Move, QEvent.Type.Resize, QEvent.Type.Show):
            self.panel.align_to_anchor()
        elif et == QEvent.Type.Hide:
            self.panel.hide()
        elif et == QEvent.Type.Close:
            self.panel.close()
        return False


class HP48MatrixMenuPanel(QWidget):
    """Barra lateral vertical de 10 etiquetas estilo HP-48GX alineada con el display."""

    def __init__(self, mw, anchor=None):
        super().__init__(
            None,
            Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint,
        )
        self.mw = mw
        self.anchor = anchor or mw
        self.complex_mode = self._read_complex_flag()
        self.pages = get_matrix_menu_pages(self.complex_mode)
        self.page_index = 0
        self._filter = _AnchorFollowFilter(self)

        self.setObjectName("HP48MatrixMenuPanel")
        self.setStyleSheet(
            """
            #HP48MatrixMenuPanel {
                background-color: #232726;
                border: 2px solid #48504d;
                border-radius: 6px;
            }
            QLabel#PageTitle {
                color: #cfd8d3;
                font-family: Consolas, "Courier New", monospace;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton#NavBtn {
                background-color: #363d3a;
                color: #e6eee9;
                border: 1px solid #59635f;
                border-radius: 3px;
                padding: 1px 3px;
                font-family: Consolas, "Courier New", monospace;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton#NavBtn:hover {
                background-color: #4a5450;
            }
            QPushButton#SoftKey {
                background-color: #161a19;
                color: #e8f2ec;
                border: 1px solid #5d6964;
                border-top: 2px solid #9ab0a5;
                border-radius: 3px;
                padding: 3px 2px;
                                min-height: 22px;
                font-family: Consolas, "Courier New", monospace;
                font-size: 10px;
                font-weight: bold;
            }
            QPushButton#SoftKey:hover {
                background-color: #2b3531;
                border-top-color: #cde3d8;
            }
            QPushButton#SoftKey:pressed {
                background-color: #3c4a44;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(4, 4, 4, 5)
        root.setSpacing(4)

        header = QHBoxLayout()
        header.setSpacing(3)
        self.lbl_page = QLabel("")
        self.lbl_page.setObjectName("PageTitle")
        header.addWidget(self.lbl_page, 1)

        self.btn_prev = QPushButton("<")
        self.btn_prev.setObjectName("NavBtn")
        self.btn_prev.setToolTip("Pagina anterior")
        self.btn_prev.clicked.connect(self.prev_page)
        header.addWidget(self.btn_prev)

        self.btn_nxt = QPushButton(">")
        self.btn_nxt.setObjectName("NavBtn")
        self.btn_nxt.setToolTip("Siguiente pagina (NXT)")
        self.btn_nxt.clicked.connect(self.next_page)
        header.addWidget(self.btn_nxt)

        self.btn_close = QPushButton("x")
        self.btn_close.setObjectName("NavBtn")
        self.btn_close.setToolTip("Ocultar panel de matrices")
        self.btn_close.clicked.connect(self.hide)
        header.addWidget(self.btn_close)
        root.addLayout(header)

        self.lbl_sub = QLabel("")
        self.lbl_sub.setObjectName("PageTitle")
        root.addWidget(self.lbl_sub)

        keys_col = QVBoxLayout()
        keys_col.setSpacing(3)
        fm = QFontMetrics(QFont("Consolas", 10))
        btn_w = fm.horizontalAdvance("M" * 10) + 10
        self.softkeys = []
        for idx in range(11):
            btn = QPushButton("")
            btn.setObjectName("SoftKey")
            btn.setFixedWidth(btn_w)
            btn.clicked.connect(lambda _=False, i=idx: self._trigger_slot(i))
            keys_col.addWidget(btn)
            self.softkeys.append(btn)
        root.addLayout(keys_col)

        self._render_page()
        self.setFixedWidth(btn_w + 12)
        self.adjustSize()
        self.attach_anchor(self.anchor)

    def attach_anchor(self, anchor):
        if self.anchor is not None and isinstance(self.anchor, QWidget):
            self.anchor.removeEventFilter(self._filter)
        self.anchor = anchor
        if isinstance(anchor, QWidget):
            anchor.installEventFilter(self._filter)
        self.align_to_anchor()

    def align_to_anchor(self):
        if not isinstance(self.anchor, QWidget):
            return
        fg = self.anchor.frameGeometry()
        if fg.width() <= 0:
            return
        btns = [b for b in self.anchor.findChildren(QPushButton) if b.isVisible()]
        if btns:
            y_top = min(b.mapToGlobal(QPoint(0, 0)).y() for b in btns)
        else:
            y_top = fg.top() + int(fg.height() * 0.24)
        self.move(fg.right() + 6, y_top - 6)

    def _read_complex_flag(self) -> bool:
        flags = getattr(self.mw, "flags_numeric", None)
        if flags is None:
            return False
        try:
            return bool(flags[9])
        except (KeyError, IndexError, TypeError):
            return False

    def set_complex_mode(self, complex_mode: bool):
        complex_mode = bool(complex_mode)
        if complex_mode == self.complex_mode:
            return
        self.complex_mode = complex_mode
        self.pages = get_matrix_menu_pages(self.complex_mode)
        self.page_index = 0
        self._render_page()

    def _render_page(self):
        title, items = self.pages[self.page_index]
        prefix = "MAT-C" if self.complex_mode else "MAT-R"
        self.lbl_page.setText(f"{prefix} {self.page_index + 1}/{len(self.pages)}")
        self.lbl_sub.setText(title)
        for i, btn in enumerate(self.softkeys):
            if i < len(items):
                label, cmd, tip = items[i]
                btn.setText(label)
                btn.setToolTip(f"{cmd}: {tip}")
                btn.setEnabled(True)
            else:
                btn.setText("")
                btn.setToolTip("")
                btn.setEnabled(False)

    def next_page(self):
        self.page_index = (self.page_index + 1) % len(self.pages)
        self._render_page()

    def prev_page(self):
        self.page_index = (self.page_index - 1) % len(self.pages)
        self._render_page()

    def _trigger_slot(self, slot_idx: int):
        _, items = self.pages[self.page_index]
        if slot_idx >= len(items):
            return
        _, cmd, _ = items[slot_idx]
        if self.mw is not None and hasattr(self.mw, "_execute_xeq_label"):
            self.mw._execute_xeq_label(cmd)


def sync_matrix_menu_panel(mw, enabled: bool, anchor=None):
    """Muestra u oculta el panel lateral de matrices sin recargar MainWindow."""
    panel = getattr(mw, "_matrix_menu_panel", None)
    pymath_ok = "PyMATH" in getattr(mw, "pymodules", {})
    target_anchor = anchor or getattr(mw, "_panel_anchor", None) or mw
    if enabled and pymath_ok:
        if panel is None:
            panel = HP48MatrixMenuPanel(mw, anchor=target_anchor)
            mw._matrix_menu_panel = panel
        else:
            panel.attach_anchor(target_anchor)
        panel.set_complex_mode(panel._read_complex_flag())
        panel.show()
        panel.align_to_anchor()
        panel.raise_()
    elif panel is not None:
        panel.hide()
