"""Dialogo PySide6 EquationWriter con renderizado LaTeX (matplotlib mathtext) para HP-48GX."""

import io

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
)

from core.hp48_eqw import build_eqw_ascii_2d, expr_to_latex, validate_eqw_expr


class HP48EqwDialog(QDialog):
    def __init__(self, initial_expr: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("EquationWriter (HP-48GX - LaTeX)")
        self.setMinimumSize(480, 410)
        self.result_mode = None
        self.result_expr = ""
        self.current_latex = ""

        lay = QVBoxLayout(self)

        self.scroll = QScrollArea(self)
        self.scroll.setWidgetResizable(True)
        self.scroll.setMinimumHeight(140)
        self.scroll.setStyleSheet(
            "QScrollArea { background: #b7c4a1; border: 2px solid #2b3326; }"
        )
        self.latex_lbl = QLabel(self)
        self.latex_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.latex_lbl.setStyleSheet("background: #b7c4a1; color: #1a2414; padding: 10px;")
        self.scroll.setWidget(self.latex_lbl)
        lay.addWidget(self.scroll)

        self.status_lbl = QLabel("OK", self)
        lay.addWidget(self.status_lbl)

        self.input_edit = QLineEdit(self)
        self.input_edit.setPlaceholderText("Ej: (a+b)/2  o  INTG(X^2, X, 0, 3)")
        self.input_edit.setText(initial_expr)
        self.input_edit.textChanged.connect(self._refresh_preview)
        lay.addWidget(self.input_edit)

        grid = QGridLayout()
        tokens = [
            ("+", "+"), ("-", "-"), ("*", "*"), ("/", "/"), ("^", "^"), ("=", "="),
            ("(", "("), (")", ")"), (",", ", "), ("\u221A", "SQRT("), ("\u03C0", "PI"), ("e", "E"),
            ("SIN", "SIN("), ("COS", "COS("), ("TAN", "TAN("), ("ASIN", "ASIN("), ("ACOS", "ACOS("), ("ATAN", "ATAN("),
            ("LN", "LN("), ("LOG", "LOG("), ("e^x", "EXP("), ("10^x", "10^("), ("x\u00B2", "^2"), ("|x|", "ABS("),
            ("\u222B", "INTG(X^2, X, 0, 1)"), ("\u2202", "DERIV(X^2, X, 1)"), ("\u03A3", "SUM(K, K, 1, 10)"),
            ("\u03A0", "PROD(K, K, 1, 5)"), ("X", "X"), ("Y", "Y"),
        ]
        for idx, (label, tok) in enumerate(tokens):
            btn = QPushButton(label, self)
            btn.clicked.connect(lambda _chk=False, t=tok: self._insert_token(t))
            grid.addWidget(btn, idx // 6, idx % 6)
        lay.addLayout(grid)

        btns = QHBoxLayout()
        self.btn_stack = QPushButton("ENTER (Apilar '...')", self)
        self.btn_eval = QPushButton("EVAL (Evaluar)", self)
        self.btn_cancel = QPushButton("Cancelar", self)
        self.btn_stack.clicked.connect(lambda: self._accept_with("STACK"))
        self.btn_eval.clicked.connect(lambda: self._accept_with("EVAL"))
        self.btn_cancel.clicked.connect(self.reject)
        btns.addWidget(self.btn_stack)
        btns.addWidget(self.btn_eval)
        btns.addWidget(self.btn_cancel)
        lay.addLayout(btns)

        self._refresh_preview(initial_expr)

    def _insert_token(self, tok: str):
        self.input_edit.insert(tok)
        self.input_edit.setFocus()

    def _render_latex_pixmap(self, latex: str) -> QPixmap | None:
        if not latex:
            return None
        try:
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            from matplotlib.figure import Figure

            fig = Figure(figsize=(4.2, 1.2), dpi=150)
            fig.patch.set_alpha(0.0)
            FigureCanvasAgg(fig)
            fig.text(
                0.5, 0.5, f"${latex}$",
                fontsize=18, color="#1a2414", ha="center", va="center",
            )
            buf = io.BytesIO()
            fig.savefig(
                buf, format="png", dpi=150,
                transparent=True, bbox_inches="tight", pad_inches=0.1,
            )
            pm = QPixmap()
            if pm.loadFromData(buf.getvalue(), "PNG"):
                return pm
        except Exception:
            return None
        return None

    def _refresh_preview(self, text: str):
        ok, msg = validate_eqw_expr(text)
        self.status_lbl.setText("Sintaxis OK" if ok else msg)
        self.status_lbl.setStyleSheet("color: #1b5e20;" if ok else "color: #b71c1c;")
        if ok:
            try:
                self.current_latex = expr_to_latex(text)
                pm = self._render_latex_pixmap(self.current_latex)
                if pm is not None and not pm.isNull():
                    self.latex_lbl.setText("")
                    self.latex_lbl.setPixmap(pm)
                    return
            except Exception:
                pass
        self.current_latex = ""
        self.latex_lbl.setPixmap(QPixmap())
        self.latex_lbl.setText(build_eqw_ascii_2d(text))

    def _accept_with(self, mode: str):
        text = self.input_edit.text().strip()
        if not text:
            return
        self.result_mode = mode
        self.result_expr = text
        self.accept()
