"""Dialogo Multiple Equation Solver (MES / EQ LIB) para HP-48GX."""

from typing import Dict, List

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from core.hp48_mes import (
    get_eqlib_system,
    list_eqlib_categories,
    mes_extract_vars,
    mes_solve_system,
)


class HP48MesDialog(QDialog):
    def __init__(self, parent=None, initial_equations: List[str] | None = None):
        super().__init__(parent)
        self.setWindowTitle("HP-48GX EQ LIB / MES - Multiple Equation Solver")
        self.resize(640, 500)
        self.result_values: List[float] = []
        self.last_solved: Dict[str, float] = {}

        root = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel("Tema EQ LIB:", self))
        self.cb_category = QComboBox(self)
        for cat in list_eqlib_categories():
            self.cb_category.addItem(cat)
        self.cb_category.addItem("Sistema personalizado")
        top.addWidget(self.cb_category, stretch=1)
        root.addLayout(top)

        root.addWidget(QLabel("Ecuaciones del sistema (una por linea):", self))
        self.ed_equations = QPlainTextEdit(self)
        self.ed_equations.setMaximumHeight(110)
        root.addWidget(self.ed_equations)

        root.addWidget(QLabel("Variables (ingresa valores conocidos y pulsa SOLVE ALL):", self))
        self.table_vars = QTableWidget(0, 3, self)
        self.table_vars.setHorizontalHeaderLabels(["Variable", "Valor", "Estado"])
        hdr = self.table_vars.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        root.addWidget(self.table_vars, stretch=1)

        self.lbl_status = QLabel("Listo.", self)
        root.addWidget(self.lbl_status)

        btns = QHBoxLayout()
        self.btn_solve = QPushButton("SOLVE ALL", self)
        self.btn_clear = QPushButton("LIMPIAR", self)
        self.btn_enter = QPushButton("ENTER (Apilar resueltas)", self)
        self.btn_close = QPushButton("Cerrar", self)
        btns.addWidget(self.btn_solve)
        btns.addWidget(self.btn_clear)
        btns.addStretch(1)
        btns.addWidget(self.btn_enter)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

        self.cb_category.currentTextChanged.connect(self._on_category_changed)
        self.ed_equations.textChanged.connect(self._refresh_vars_table)
        self.btn_solve.clicked.connect(self.solve_all)
        self.btn_clear.clicked.connect(self.clear_values)
        self.btn_enter.clicked.connect(self._accept_solved)
        self.btn_close.clicked.connect(self.reject)

        if initial_equations:
            self.cb_category.setCurrentText("Sistema personalizado")
            self.ed_equations.setPlainText("\n".join(initial_equations))
        else:
            self._on_category_changed(self.cb_category.currentText())

    def _on_category_changed(self, cat: str):
        if cat != "Sistema personalizado":
            eqs = get_eqlib_system(cat)
            self.ed_equations.setPlainText("\n".join(eqs))

    def _equations_list(self) -> List[str]:
        return [ln.strip() for ln in self.ed_equations.toPlainText().splitlines() if ln.strip()]

    def _refresh_vars_table(self):
        prev_vals: Dict[str, str] = {}
        for r in range(self.table_vars.rowCount()):
            it_v = self.table_vars.item(r, 0)
            it_val = self.table_vars.item(r, 1)
            if it_v and it_val and it_val.text().strip():
                prev_vals[it_v.text()] = it_val.text().strip()
        try:
            vnames = mes_extract_vars(self._equations_list())
        except Exception:
            return
        self.table_vars.setRowCount(len(vnames))
        for r, vn in enumerate(vnames):
            it_name = QTableWidgetItem(vn)
            it_name.setFlags(it_name.flags() & ~Qt.ItemFlag.ItemIsEditable)
            val_txt = prev_vals.get(vn, "")
            it_val = QTableWidgetItem(val_txt)
            it_st = QTableWidgetItem("Conocida" if val_txt else "Incognita")
            it_st.setFlags(it_st.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table_vars.setItem(r, 0, it_name)
            self.table_vars.setItem(r, 1, it_val)
            self.table_vars.setItem(r, 2, it_st)

    def clear_values(self):
        for r in range(self.table_vars.rowCount()):
            self.table_vars.item(r, 1).setText("")
            self.table_vars.item(r, 2).setText("Incognita")
        self.last_solved = {}
        self.lbl_status.setText("Valores limpiados.")

    def solve_all(self):
        known: Dict[str, float] = {}
        for r in range(self.table_vars.rowCount()):
            vn = self.table_vars.item(r, 0).text()
            raw = self.table_vars.item(r, 1).text().strip()
            if raw:
                try:
                    known[vn] = float(raw)
                except ValueError:
                    self.lbl_status.setText(f"Valor invalido en {vn}: {raw}")
                    return
        try:
            res = mes_solve_system(self._equations_list(), known)
        except Exception as exc:
            self.lbl_status.setText(f"Error MES: {exc}")
            return
        solved = res["solved"]
        self.last_solved = dict(solved)
        for r in range(self.table_vars.rowCount()):
            vn = self.table_vars.item(r, 0).text()
            if vn in solved:
                self.table_vars.item(r, 1).setText(f"{solved[vn]:.10g}")
                self.table_vars.item(r, 2).setText("Resuelta")
            elif vn in known:
                self.table_vars.item(r, 2).setText("Conocida")
            else:
                self.table_vars.item(r, 2).setText("Incognita")
        if solved:
            summary = ", ".join(f"{k}={v:.6g}" for k, v in solved.items())
            self.lbl_status.setText(f"Resueltas: {summary}")
        else:
            self.lbl_status.setText("Faltan datos para despejar incognitas.")

    def _accept_solved(self):
        if not self.last_solved:
            self.solve_all()
        self.result_values = [float(v) for v in self.last_solved.values()]
        self.accept()
