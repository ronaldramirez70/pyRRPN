"""Dialogo PySide6 editor multilinea estilo LCD HP-48GX."""

from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from core.hp48_edit import check_delimiters_balanced, detect_object_kind


class HP48EditDialog(QDialog):
    def __init__(self, initial_text: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("EDIT / pyEDIT (HP-48GX)")
        self.setMinimumSize(460, 360)
        self.result_mode = None
        self.result_text = ""

        lay = QVBoxLayout(self)

        top_bar = QHBoxLayout()
        self.kind_lbl = QLabel("", self)
        self.pos_lbl = QLabel("Lin 1, Col 1", self)
        top_bar.addWidget(self.kind_lbl)
        top_bar.addStretch()
        top_bar.addWidget(self.pos_lbl)
        lay.addLayout(top_bar)

        self.editor = QPlainTextEdit(self)
        self.editor.setFont(QFont("Consolas", 12))
        self.editor.setStyleSheet(
            "QPlainTextEdit { background: #b7c4a1; color: #1a2414; border: 2px solid #2b3326; padding: 8px; }"
        )
        self.editor.setPlainText(initial_text)
        self.editor.textChanged.connect(self._on_text_changed)
        self.editor.cursorPositionChanged.connect(self._update_cursor_pos)
        lay.addWidget(self.editor)

        self.status_lbl = QLabel("", self)
        lay.addWidget(self.status_lbl)

        tools = QHBoxLayout()
        for label, fn in (
            ("BEG", lambda: self._move(QTextCursor.MoveOperation.Start)),
            ("END", lambda: self._move(QTextCursor.MoveOperation.End)),
            ("COPY", self._copy_all),
            ("PASTE", self._paste),
            ("CLR", self.editor.clear),
            ("\u00AB \u00BB", lambda: self._insert_pair("\u00AB ", " \u00BB")),
            ("{ }", lambda: self._insert_pair("{ ", " }")),
            ("[ ]", lambda: self._insert_pair("[ ", " ]")),
            ("( )", lambda: self._insert_pair("(", ")")),
        ):
            b = QPushButton(label, self)
            b.clicked.connect(fn)
            tools.addWidget(b)
        lay.addLayout(tools)

        btns = QHBoxLayout()
        self.btn_enter = QPushButton("ENTER (Guardar)", self)
        self.btn_eval = QPushButton("EVAL (Evaluar)", self)
        self.btn_cancel = QPushButton("Cancelar", self)
        self.btn_enter.clicked.connect(lambda: self._accept_with("SAVE"))
        self.btn_eval.clicked.connect(lambda: self._accept_with("EVAL"))
        self.btn_cancel.clicked.connect(self.reject)
        btns.addWidget(self.btn_enter)
        btns.addWidget(self.btn_eval)
        btns.addWidget(self.btn_cancel)
        lay.addLayout(btns)

        self._on_text_changed()
        self._update_cursor_pos()

    def _move(self, op):
        cur = self.editor.textCursor()
        cur.movePosition(op)
        self.editor.setTextCursor(cur)
        self.editor.setFocus()

    def _copy_all(self):
        QApplication.clipboard().setText(self.editor.toPlainText())
        self.editor.setFocus()

    def _paste(self):
        self.editor.paste()
        self.editor.setFocus()

    def _insert_pair(self, left: str, right: str):
        cur = self.editor.textCursor()
        cur.insertText(left + right)
        cur.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.MoveAnchor, len(right))
        self.editor.setTextCursor(cur)
        self.editor.setFocus()

    def _update_cursor_pos(self):
        cur = self.editor.textCursor()
        self.pos_lbl.setText(f"Lin {cur.blockNumber() + 1}, Col {cur.positionInBlock() + 1}")

    def _on_text_changed(self):
        txt = self.editor.toPlainText()
        self.kind_lbl.setText(f"Tipo: {detect_object_kind(txt)}")
        ok, msg = check_delimiters_balanced(txt)
        self.status_lbl.setText(msg)
        self.status_lbl.setStyleSheet("color: #1b5e20;" if ok else "color: #b71c1c;")

    def _accept_with(self, mode: str):
        self.result_mode = mode
        self.result_text = self.editor.toPlainText().strip()
        self.accept()
