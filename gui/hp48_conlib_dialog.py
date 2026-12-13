"""Dialogo CONLIB (Biblioteca de Constantes HP-48GX)."""

from typing import Optional, Union

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.hp48_const import get_constant, search_constants
from core.hp48_units import HP48UnitValue


class HP48ConlibDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("HP-48GX CONLIB - Biblioteca de Constantes")
        self.resize(620, 440)
        self.selected_value: Optional[Union[HP48UnitValue, float]] = None
        self.selected_symbol: str = ""

        root = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel("Buscar:", self))
        self.ed_search = QLineEdit(self)
        self.ed_search.setPlaceholderText("Ej: c, h, Planck, Avogadro, eps0...")
        top.addWidget(self.ed_search, stretch=1)

        top.addWidget(QLabel("Sistema:", self))
        self.cb_system = QComboBox(self)
        self.cb_system.addItems(["SI", "ENG"])
        top.addWidget(self.cb_system)

        self.chk_units = QCheckBox("Con unidades", self)
        self.chk_units.setChecked(True)
        top.addWidget(self.chk_units)
        root.addLayout(top)

        self.table = QTableWidget(0, 4, self)
        self.table.setHorizontalHeaderLabels(["Simbolo", "Constante", "Valor", "Unidad"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self.table, stretch=1)

        btns = QHBoxLayout()
        self.btn_enter = QPushButton("ENTER (Apilar)", self)
        self.btn_close = QPushButton("Cerrar", self)
        btns.addStretch(1)
        btns.addWidget(self.btn_enter)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

        self.ed_search.textChanged.connect(self._refresh_table)
        self.cb_system.currentTextChanged.connect(self._refresh_table)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self._accept_selected())
        self.btn_enter.clicked.connect(self._accept_selected)
        self.btn_close.clicked.connect(self.reject)

        self._refresh_table()

    def _refresh_table(self):
        items = search_constants(self.ed_search.text())
        sys_name = self.cb_system.currentText()
        self.table.setRowCount(len(items))
        for row, c in enumerate(items):
            val = c.value_eng if sys_name == "ENG" else c.value_si
            unit = c.unit_eng if sys_name == "ENG" else c.unit_si
            it_sym = QTableWidgetItem(f"{c.symbol} ({c.ascii_alias})" if c.symbol != c.ascii_alias else c.symbol)
            it_sym.setData(Qt.ItemDataRole.UserRole, c.ascii_alias)
            self.table.setItem(row, 0, it_sym)
            self.table.setItem(row, 1, QTableWidgetItem(c.name))
            self.table.setItem(row, 2, QTableWidgetItem(f"{val:.10g}"))
            self.table.setItem(row, 3, QTableWidgetItem(unit or "-"))
        if items:
            self.table.selectRow(0)

    def _accept_selected(self):
        row = self.table.currentRow()
        if row < 0:
            return
        it = self.table.item(row, 0)
        if it is None:
            return
        alias = it.data(Qt.ItemDataRole.UserRole)
        self.selected_symbol = str(alias)
        self.selected_value = get_constant(
            self.selected_symbol,
            system=self.cb_system.currentText(),
            with_units=self.chk_units.isChecked(),
        )
        self.accept()
