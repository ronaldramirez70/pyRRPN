"""Dialogo PC MatrixWriter (MTRW) para HP-48GX."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.hp48_matrix_writer import (
    HP48MatrixWriterForm,
    format_cell_value,
    parse_cell_value,
)
from core.hp48_objects import HP48Array


class HP48MatrixWriterDialog(QDialog):
    """Editor de matrices estilo HP-48GX con grilla QTableWidget."""

    def __init__(self, initial_array: Optional[HP48Array] = None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("HP-48GX MatrixWriter (MTRW)")
        self.resize(520, 360)
        self.form = HP48MatrixWriterForm.from_array(initial_array)
        self.result_array: Optional[HP48Array] = None
        self._syncing = False

        self.setStyleSheet(
            "QDialog { background-color: #b7c4a1; color: #1b2416; }"
            "QLabel { color: #1b2416; font-weight: bold; }"
            "QTableWidget { background-color: #c9cfaf; color: #1b2416; gridline-color: #4a593d;"
            " selection-background-color: #1b2416; selection-color: #c9cfaf; font-family: Consolas, monospace; }"
            "QPushButton { background-color: #36422c; color: #e8edd5; border: 1px solid #1b2416;"
            " padding: 4px 10px; border-radius: 3px; font-weight: bold; }"
            "QPushButton:hover { background-color: #4a593d; }"
            "QSpinBox { background-color: #c9cfaf; color: #1b2416; border: 1px solid #4a593d; padding: 2px; }"
        )

        root = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("Filas:"))
        self.sp_rows = QSpinBox()
        self.sp_rows.setRange(1, 50)
        self.sp_rows.setValue(self.form.nrows)
        self.sp_rows.valueChanged.connect(self._on_dim_changed)
        top.addWidget(self.sp_rows)

        top.addWidget(QLabel("Cols:"))
        self.sp_cols = QSpinBox()
        self.sp_cols.setRange(1, 50)
        self.sp_cols.setValue(self.form.ncols)
        self.sp_cols.valueChanged.connect(self._on_dim_changed)
        top.addWidget(self.sp_cols)

        self.btn_dir = QPushButton("\u2192ROW" if self.form.go_right else "\u2192COL")
        self.btn_dir.clicked.connect(self._toggle_dir)
        top.addWidget(self.btn_dir)

        btn_cplx = QPushButton("(a,b)")
        btn_cplx.setToolTip("Convertir celda actual a formato complejo (a,b)")
        btn_cplx.clicked.connect(self._make_complex_cell)
        top.addWidget(btn_cplx)

        btn_clr = QPushButton("Limpiar")
        btn_clr.clicked.connect(self._clear_all)
        top.addWidget(btn_clr)
        top.addStretch(1)
        root.addLayout(top)

        self.table = QTableWidget(self.form.nrows, self.form.ncols)
        self.table.itemChanged.connect(self._on_item_changed)
        root.addWidget(self.table, 1)
        self._reload_table()

        hint = QLabel("Tip: acepta reales (3.5, -2) y complejos (1,2). Enter avanza segun \u2192ROW / \u2192COL.")
        hint.setStyleSheet("font-weight: normal; font-size: 11px;")
        root.addWidget(hint)

        bottom = QHBoxLayout()
        bottom.addStretch(1)
        btn_cancel = QPushButton("Cancelar")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("ENTER -> Pila")
        btn_ok.setDefault(True)
        btn_ok.clicked.connect(self._accept_matrix)
        bottom.addWidget(btn_cancel)
        bottom.addWidget(btn_ok)
        root.addLayout(bottom)

    def _reload_table(self):
        self._syncing = True
        try:
            self.table.setRowCount(self.form.nrows)
            self.table.setColumnCount(self.form.ncols)
            self.table.setHorizontalHeaderLabels([str(c + 1) for c in range(self.form.ncols)])
            self.table.setVerticalHeaderLabels([str(r + 1) for r in range(self.form.nrows)])
            for r in range(self.form.nrows):
                for c in range(self.form.ncols):
                    txt = format_cell_value(self.form.cells[r][c])
                    item = QTableWidgetItem(txt)
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(r, c, item)
        finally:
            self._syncing = False

    def _on_dim_changed(self):
        if self._syncing:
            return
        self.form.resize(self.sp_rows.value(), self.sp_cols.value())
        self._reload_table()

    def _toggle_dir(self):
        self.form.toggle_direction()
        self.btn_dir.setText("\u2192ROW" if self.form.go_right else "\u2192COL")

    def _make_complex_cell(self):
        r = max(0, self.table.currentRow())
        c = max(0, self.table.currentColumn())
        cur = self.table.item(r, c)
        txt = cur.text().strip() if cur else "0"
        if not txt.startswith("("):
            new_txt = f"({txt},0)"
            self._syncing = True
            self.table.setItem(r, c, QTableWidgetItem(new_txt))
            self._syncing = False
            self.form.cells[r][c] = parse_cell_value(new_txt)
        self.table.setCurrentCell(r, c)
        self.table.editItem(self.table.item(r, c))

    def _clear_all(self):
        self.form.cells = [[0.0] * self.form.ncols for _ in range(self.form.nrows)]
        self._reload_table()

    def _on_item_changed(self, item: QTableWidgetItem):
        if self._syncing:
            return
        r, c = item.row(), item.column()
        try:
            val = parse_cell_value(item.text())
        except ValueError:
            QMessageBox.warning(self, "Valor invalido", f"No se pudo interpretar: {item.text()!r}")
            self._syncing = True
            item.setText(format_cell_value(self.form.cells[r][c]))
            self._syncing = False
            return
        self.form.cells[r][c] = val

    def keyPressEvent(self, event: QKeyEvent):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and self.table.hasFocus():
            r, c = self.table.currentRow(), self.table.currentColumn()
            if self.form.go_right:
                c += 1
                if c >= self.form.ncols:
                    c = 0
                    r += 1
            else:
                r += 1
                if r >= self.form.nrows:
                    r = 0
                    c += 1
            if r < self.form.nrows and c < self.form.ncols:
                self.table.setCurrentCell(r, c)
                return
        super().keyPressEvent(event)

    def _accept_matrix(self):
        self.result_array = self.form.to_array()
        self.accept()
