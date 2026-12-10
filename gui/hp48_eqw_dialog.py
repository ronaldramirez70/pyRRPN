"""Dialogo PySide6 EquationWriter para HP-48GX."""

from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from core.hp48_eqw import build_eqw_ascii_2d, validate_eqw_expr


class HP48EqwDialog(QDialog):
    def __init__(self, initial_expr: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("EquationWriter (HP-48GX)")
        self.setMinimumSize(420, 320)
        self.result_mode = None
        self.result_expr = ""

        lay = QVBoxLayout(self)

        self.preview = QPlainTextEdit(self)
        self.preview.setReadOnly(True)
        self.preview.setMinimumHeight(110)
        font = QFont("Consolas", 13)
        self.preview.setFont(font)
        self.preview.setStyleSheet(
            "QPlainTextEdit { background: #b7c4a1; color: #1a2414; border: 2px solid #2b3326; padding: 8px; }"
        )
        lay.addWidget(self.preview)

        self.status_lbl = QLabel("OK", self)
        lay.addWidget(self.status_lbl)

        self.input_edit = QLineEdit(self)
        self.input_edit.setPlaceholderText("Ej: (a+b)/2  o  SQRT(X^2+Y^2)")
        self.input_edit.setText(initial_expr)
        self.input_edit.textChanged.connect(self._refresh_preview)
        lay.addWidget(self.input_edit)

        grid = QGridLayout()
        tokens = [
            ("+", "+"), ("-", "-"), ("*", "*"), ("/", "/"), ("^", "^"), ("=", "="),
            ("(", "("), (")", ")"), ("\u221A", "SQRT("), ("\u03C0", "PI"), ("X", "X"), ("Y", "Y"),
            ("SIN", "SIN("), ("COS", "COS("), ("TAN", "TAN("), ("LN", "LN("), ("LOG", "LOG("), ("EXP", "EXP("),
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

    def _refresh_preview(self, text: str):
        self.preview.setPlainText(build_eqw_ascii_2d(text))
        ok, msg = validate_eqw_expr(text)
        self.status_lbl.setText("Sintaxis OK" if ok else msg)
        self.status_lbl.setStyleSheet("color: #1b5e20;" if ok else "color: #b71c1c;")

    def _accept_with(self, mode: str):
        text = self.input_edit.text().strip()
        if not text:
            return
        self.result_mode = mode
        self.result_expr = text
        self.accept()
