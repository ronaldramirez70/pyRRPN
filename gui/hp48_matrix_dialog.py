"""Dialogo MatrixWriter estilo HP-48GX para pyRRPN."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.complex_matrix import (
    _fmt_num,
    format_hp48_matrix,
    parse_hp48_element,
    parse_hp48_matrix,
)
from core.matrix import Matrix


class HP48MatrixWriterDialog(QDialog):
    """Editor y visor de matrices estilo HP-48GX (MatrixWriter / MTRW)."""

    def __init__(self, pymath, parent=None, initial_tab=0, force_complex=False):
        super().__init__(parent)
        self.pymath = pymath
        self.saved_name = None
        self.saved_matrix = None
        self._syncing = False
        self._force_complex = force_complex
        flags = getattr(getattr(pymath, "w", None), "flags_numeric", None)
        try:
            flag9_on = bool(flags[9]) if flags is not None else False
        except (KeyError, IndexError, TypeError):
            flag9_on = False
        try:
            flag28_on = bool(flags[28]) if flags is not None else False
        except (KeyError, IndexError, TypeError):
            flag28_on = False
        self._decimal_comma = flag28_on
        self._prefer_complex = bool(force_complex or flag9_on)
        zero_init = 0j if self._prefer_complex else 0.0
        self._backing_data = [[zero_init, zero_init], [zero_init, zero_init]]

        self.setWindowTitle("pyMatrixWrite (MTRW)")
        self.resize(680, 480)

        root = QVBoxLayout(self)

        # --- Barra superior: selector de matriz, tipo y dimensiones ---
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("Matriz:"))
        self.combo_matrix = QComboBox()
        self.combo_matrix.setMinimumWidth(180)
        top_bar.addWidget(self.combo_matrix)

        top_bar.addWidget(QLabel("Tipo:"))
        self.combo_type = QComboBox()
        self.combo_type.addItem("Compleja (CM*)", True)
        self.combo_type.addItem("Real (M*)", False)
        self.combo_type.setCurrentIndex(0 if self._prefer_complex else 1)
        top_bar.addWidget(self.combo_type)

        top_bar.addWidget(QLabel("Filas:"))
        self.spin_rows = QSpinBox()
        self.spin_rows.setRange(1, 14)
        self.spin_rows.setValue(2)
        top_bar.addWidget(self.spin_rows)

        top_bar.addWidget(QLabel("Cols:"))
        self.spin_cols = QSpinBox()
        self.spin_cols.setRange(1, 14)
        self.spin_cols.setValue(2)
        top_bar.addWidget(self.spin_cols)

        self.btn_resize = QPushButton("Redimensionar")
        top_bar.addWidget(self.btn_resize)

        top_bar.addWidget(QLabel("Formato:"))
        self.combo_fmt = QComboBox()
        self.combo_fmt.addItem("Auto", None)
        for d in range(10):
            self.combo_fmt.addItem(f"FIX {d}", d)
        w = getattr(pymath, "w", None)
        if getattr(w, "display_mode", None) == "FIX":
            fd = getattr(w, "fix_digits", None)
            if isinstance(fd, int) and 0 <= fd <= 9:
                self.combo_fmt.setCurrentIndex(fd + 1)
        top_bar.addWidget(self.combo_fmt)
        root.addLayout(top_bar)

        # --- Pesta?as: Grilla (MatrixWriter) vs Texto HP-48GX ---
        self.tabs = QTabWidget()

        # Pesta?a 0: Grilla
        tab_grid = QWidget()
        grid_layout = QVBoxLayout(tab_grid)
        self.table = QTableWidget(2, 2)
        self.table.setAlternatingRowColors(True)
        grid_layout.addWidget(self.table)

        grid_tools = QHBoxLayout()
        self.btn_identity = QPushButton("Identidad")
        self.btn_zeros = QPushButton("Ceros")
        grid_tools.addWidget(self.btn_identity)
        grid_tools.addWidget(self.btn_zeros)
        grid_tools.addStretch()
        grid_layout.addLayout(grid_tools)
        self.tabs.addTab(tab_grid, "Grilla (MatrixWriter)")

        # Pesta?a 1: Texto / Formula HP-48GX
        tab_text = QWidget()
        text_layout = QVBoxLayout(tab_text)
        if self._decimal_comma:
            hint_txt = (
                "Notacion HP-48GX (coma decimal): [[ (1,5;2) (3;-1) ] [ (0;4) (5,2;0) ]] "
                "(separa elementos con espacio o ';')"
            )
            ph_txt = "[[ (1,5;2) (3;-1) ] [ (0;4) (5,2;0) ]]"
        else:
            hint_txt = (
                "Notacion HP-48GX: [[ (1,2) (3,-1) ] [ (0,4) (5,0) ]] "
                "(separa elementos con espacio o coma)"
            )
            ph_txt = "[[ (1,2) (3,-1) ] [ (0,4) (5,0) ]]"
        hint = QLabel(hint_txt)
        hint.setWordWrap(True)
        text_layout.addWidget(hint)

        self.text_edit = QPlainTextEdit()
        mono = QFont("Consolas", 11)
        mono.setStyleHint(QFont.StyleHint.Monospace)
        self.text_edit.setFont(mono)
        self.text_edit.setPlaceholderText(ph_txt)
        text_layout.addWidget(self.text_edit)

        text_tools = QHBoxLayout()
        self.btn_import = QPushButton("Importar archivo...")
        self.btn_export = QPushButton("Exportar...")
        self.btn_copy = QPushButton("Copiar HP-48")
        text_tools.addWidget(self.btn_import)
        text_tools.addWidget(self.btn_export)
        text_tools.addWidget(self.btn_copy)
        text_tools.addStretch()
        text_layout.addLayout(text_tools)
        self.tabs.addTab(tab_text, "Texto / Formula HP-48GX")

        root.addWidget(self.tabs)

        # --- Barra de estado en vivo ---
        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        root.addWidget(self.lbl_status)

        # --- Botones de accion ---
        bottom_bar = QHBoxLayout()
        self.btn_save_new = QPushButton("Guardar como nueva")
        self.btn_update = QPushButton("Actualizar seleccionada")
        self.btn_cancel = QPushButton("Cerrar")
        bottom_bar.addStretch()
        bottom_bar.addWidget(self.btn_update)
        bottom_bar.addWidget(self.btn_save_new)
        bottom_bar.addWidget(self.btn_cancel)
        root.addLayout(bottom_bar)

        # --- Conexiones ---
        self.combo_matrix.currentIndexChanged.connect(self._on_matrix_selected)
        self.combo_type.currentIndexChanged.connect(self._on_type_changed)
        self.combo_fmt.currentIndexChanged.connect(self._on_fmt_changed)
        self.btn_resize.clicked.connect(self._on_resize_clicked)
        self.btn_identity.clicked.connect(self._fill_identity)
        self.btn_zeros.clicked.connect(self._fill_zeros)
        self.btn_import.clicked.connect(self._import_file)
        self.btn_export.clicked.connect(self._export_file)
        self.btn_copy.clicked.connect(self._copy_hp48)
        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.table.itemChanged.connect(self._on_table_item_changed)
        self.text_edit.textChanged.connect(self._validate_text_live)
        self.btn_save_new.clicked.connect(self._save_as_new)
        self.btn_update.clicked.connect(self._update_selected)
        self.btn_cancel.clicked.connect(self.reject)

        self._populate_matrix_selector()
        if initial_tab == 1:
            self.text_edit.setPlainText(ph_txt)
            self.tabs.setCurrentIndex(1)
            self._sync_text_to_grid(silent=True)
            self._validate_text_live()
            self.text_edit.selectAll()
            self.text_edit.setFocus()
        else:
            self.tabs.setCurrentIndex(0)
            self._load_default_or_empty()

    def _is_complex_mode(self) -> bool:
        return bool(self.combo_type.currentData())

    def _populate_matrix_selector(self):
        self._syncing = True
        try:
            self.combo_matrix.clear()
            self.combo_matrix.addItem("(Nueva matriz)", None)
            for name, m in self.pymath.cmatrices.items():
                self.combo_matrix.addItem(
                    f"{name} ({m.rows}x{m.cols} compleja)", ("C", name)
                )
            for name, m in self.pymath.matrices.items():
                self.combo_matrix.addItem(
                    f"{name} ({m.rows}x{m.cols} real)", ("R", name)
                )
        finally:
            self._syncing = False

    def _load_default_or_empty(self):
        target_kind = "C" if self._prefer_complex else "R"
        match_idx = None
        if not self._force_complex:
            for idx in range(1, self.combo_matrix.count()):
                data = self.combo_matrix.itemData(idx)
                if data and data[0] == target_kind:
                    match_idx = idx
                    break
        if match_idx is not None:
            self.combo_matrix.setCurrentIndex(match_idx)
        else:
            is_c = self._is_complex_mode()
            self._set_grid_data([[0j, 0j], [0j, 0j]] if is_c else [[0.0, 0.0], [0.0, 0.0]], is_c)
            self._sync_grid_to_text()
            self._update_buttons_state()
            self._set_status_ok("Lista para editar.")

    def _on_matrix_selected(self):
        if self._syncing:
            return
        sel = self.combo_matrix.currentData()
        if sel is None:
            is_c = self._is_complex_mode()
            rows, cols = self.spin_rows.value(), self.spin_cols.value()
            zero = 0j if is_c else 0.0
            self._set_grid_data([[zero for _ in range(cols)] for _ in range(rows)], is_c)
            self._sync_grid_to_text()
            self._update_buttons_state()
            self._set_status_ok("Nueva matriz lista.")
            return

        kind, name = sel
        m = self.pymath.cmatrices[name] if kind == "C" else self.pymath.matrices[name]
        is_c = kind == "C"
        self._syncing = True
        try:
            self.combo_type.setCurrentIndex(0 if is_c else 1)
            self.spin_rows.setValue(m.rows)
            self.spin_cols.setValue(m.cols)
        finally:
            self._syncing = False
        self._set_grid_data(m.to_list(), is_c)
        self._sync_grid_to_text()
        self._update_buttons_state()
        self._set_status_ok(f"Cargada {name} ({m.rows}x{m.cols}).")

    def _current_fix_digits(self):
        return self.combo_fmt.currentData()

    def _on_fmt_changed(self):
        if self._syncing:
            return
        is_c = self._is_complex_mode()
        if self.tabs.currentIndex() == 1:
            if not self._sync_text_to_grid(silent=True):
                return
        self._set_grid_data(self._backing_data, is_c)
        self._sync_grid_to_text()
        fd = self._current_fix_digits()
        self._set_status_ok("Formato: Auto" if fd is None else f"Formato: FIX {fd}")

    def _on_type_changed(self):
        if self._syncing:
            return
        is_c = self._is_complex_mode()
        data = [
            [complex(v) if is_c else (v.real if isinstance(v, complex) else float(v)) for v in row]
            for row in self._backing_data
        ]
        self._set_grid_data(data, is_c)
        self._sync_grid_to_text()
        self._update_buttons_state()

    def _update_buttons_state(self):
        sel = self.combo_matrix.currentData()
        self.btn_update.setEnabled(sel is not None)

    def _format_cell(self, val, is_complex: bool) -> str:
        fd = self._current_fix_digits()
        if is_complex:
            z = complex(val)
            sep = ';' if self._decimal_comma else ','
            return f"({_fmt_num(z.real, fix_digits=fd, decimal_comma=self._decimal_comma)}{sep}{_fmt_num(z.imag, fix_digits=fd, decimal_comma=self._decimal_comma)})"
        if isinstance(val, complex):
            val = val.real
        return _fmt_num(float(val), fix_digits=fd, decimal_comma=self._decimal_comma)

    def _set_grid_data(self, data, is_complex: bool):
        self._syncing = True
        try:
            self._backing_data = [
                [complex(v) if is_complex else (v.real if isinstance(v, complex) else float(v)) for v in row]
                for row in data
            ]
            rows = len(self._backing_data)
            cols = len(self._backing_data[0]) if rows else 1
            self.spin_rows.setValue(rows)
            self.spin_cols.setValue(cols)
            self.table.setRowCount(rows)
            self.table.setColumnCount(cols)
            self.table.setHorizontalHeaderLabels([str(j + 1) for j in range(cols)])
            self.table.setVerticalHeaderLabels([str(i + 1) for i in range(rows)])
            for i in range(rows):
                for j in range(cols):
                    item = QTableWidgetItem(self._format_cell(data[i][j], is_complex))
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                    self.table.setItem(i, j, item)
        finally:
            self._syncing = False

    def _read_grid_data(self, force_complex=None):
        if force_complex is None:
            force_complex = self._is_complex_mode()
        rows = self.table.rowCount()
        cols = self.table.columnCount()
        data = []
        for i in range(rows):
            row = []
            for j in range(cols):
                item = self.table.item(i, j)
                raw = item.text() if item else "0"
                try:
                    val = parse_hp48_element(raw, force_complex=force_complex, decimal_comma=self._decimal_comma)
                except ValueError as exc:
                    self._set_status_err(f"Celda ({i+1},{j+1}): {exc}")
                    return None
                row.append(val)
            data.append(row)
        return data

    def _on_table_item_changed(self, item):
        if self._syncing:
            return
        is_c = self._is_complex_mode()
        try:
            val = parse_hp48_element(item.text(), force_complex=is_c, decimal_comma=self._decimal_comma)
        except ValueError as exc:
            self._set_status_err(f"Celda ({item.row()+1},{item.column()+1}): {exc}")
            return
        r, c = item.row(), item.column()
        if 0 <= r < len(self._backing_data) and 0 <= c < len(self._backing_data[0]):
            self._backing_data[r][c] = val
        self._syncing = True
        try:
            item.setText(self._format_cell(val, is_c))
        finally:
            self._syncing = False
        self._sync_grid_to_text()
        self._set_status_ok(
            f"Valida: {'Compleja' if is_c else 'Real'} {self.table.rowCount()}x{self.table.columnCount()}"
        )

    def _on_resize_clicked(self):
        new_r = self.spin_rows.value()
        new_c = self.spin_cols.value()
        is_c = self._is_complex_mode()
        old = self._backing_data
        if old is None:
            old = []
        old_r = len(old)
        old_c = len(old[0]) if old_r else 0
        zero = 0j if is_c else 0.0
        new_data = [
            [old[i][j] if (i < old_r and j < old_c) else zero for j in range(new_c)]
            for i in range(new_r)
        ]
        self._set_grid_data(new_data, is_c)
        self._sync_grid_to_text()
        self._set_status_ok(f"Redimensionada a {new_r}x{new_c}.")

    def _fill_identity(self):
        r = self.spin_rows.value()
        c = self.spin_cols.value()
        is_c = self._is_complex_mode()
        one = (1 + 0j) if is_c else 1.0
        zero = 0j if is_c else 0.0
        data = [[one if i == j else zero for j in range(c)] for i in range(r)]
        self._set_grid_data(data, is_c)
        self._sync_grid_to_text()
        self._set_status_ok(f"Identidad {r}x{c}.")

    def _fill_zeros(self):
        r = self.spin_rows.value()
        c = self.spin_cols.value()
        is_c = self._is_complex_mode()
        zero = 0j if is_c else 0.0
        data = [[zero for _ in range(c)] for _ in range(r)]
        self._set_grid_data(data, is_c)
        self._sync_grid_to_text()
        self._set_status_ok(f"Ceros {r}x{c}.")

    def _sync_grid_to_text(self):
        is_c = self._is_complex_mode()
        data = self._backing_data
        if not data:
            return
        m = Matrix(len(data), len(data[0]), data, name="TMP")
        fd = self._current_fix_digits()
        self._syncing = True
        try:
            self.text_edit.setPlainText(
                format_hp48_matrix(m, is_complex=is_c, multiline=True, fix_digits=fd, decimal_comma=self._decimal_comma)
            )
        finally:
            self._syncing = False

    def _sync_text_to_grid(self, silent=False):
        raw = self.text_edit.toPlainText()
        try:
            data, detected_complex = parse_hp48_matrix(raw, decimal_comma=self._decimal_comma)
        except ValueError as exc:
            if not silent:
                self._set_status_err(str(exc))
            return False
        is_c = True if self._force_complex else detected_complex
        if is_c:
            data = [[complex(v) for v in row] for row in data]
        self._syncing = True
        try:
            self.combo_type.setCurrentIndex(0 if is_c else 1)
        finally:
            self._syncing = False
        self._set_grid_data(data, is_c)
        return True

    def _on_tab_changed(self, index):
        if self._syncing:
            return
        if index == 1:
            self._sync_grid_to_text()
            self._validate_text_live()
        else:
            self._sync_text_to_grid()

    def _validate_text_live(self):
        if self._syncing:
            return
        raw = self.text_edit.toPlainText()
        try:
            data, detected_complex = parse_hp48_matrix(raw, decimal_comma=self._decimal_comma)
        except ValueError as exc:
            self._set_status_err(str(exc))
            return
        rows = len(data)
        cols = len(data[0])
        is_c = True if self._force_complex else detected_complex
        tipo = "Compleja" if is_c else "Real"
        self._set_status_ok(f"Valida: {tipo} {rows}x{cols}")

    def _set_status_ok(self, msg: str):
        self.lbl_status.setStyleSheet("color: #1b6e2d; font-weight: bold;")
        self.lbl_status.setText(msg)

    def _set_status_err(self, msg: str):
        self.lbl_status.setStyleSheet("color: #b3261e; font-weight: bold;")
        self.lbl_status.setText(f"Error: {msg}")

    def _import_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Importar matriz HP-48GX",
            "",
            "Matrices / Texto (*.txt *.hp48 *.mat);;Todos (*.*)",
        )
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "Error al leer archivo", str(exc))
            return
        self.text_edit.setPlainText(content.strip())
        self._sync_text_to_grid()

    def _export_file(self):
        if self.tabs.currentIndex() == 0:
            self._sync_grid_to_text()
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar matriz HP-48GX",
            "matriz.hp48",
            "Matrices HP-48 (*.hp48 *.txt);;Todos (*.*)",
        )
        if not path:
            return
        try:
            Path(path).write_text(self.text_edit.toPlainText() + "\n", encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(self, "Error al guardar archivo", str(exc))

    def _copy_hp48(self):
        if self.tabs.currentIndex() == 0:
            self._sync_grid_to_text()
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(self.text_edit.toPlainText())
        self._set_status_ok("Notacion HP-48GX copiada al portapapeles.")

    def _collect_matrix_payload(self):
        if self.tabs.currentIndex() == 1:
            raw = self.text_edit.toPlainText()
            data, detected_complex = parse_hp48_matrix(raw, decimal_comma=self._decimal_comma)
            is_c = True if self._force_complex else detected_complex
            if is_c:
                data = [[complex(v) for v in row] for row in data]
            return data, is_c
        is_c = self._is_complex_mode()
        if not self._backing_data:
            raise ValueError("Corrige las celdas con error antes de guardar.")
        return [row[:] for row in self._backing_data], is_c

    def _save_as_new(self):
        try:
            data, is_c = self._collect_matrix_payload()
        except ValueError as exc:
            QMessageBox.warning(self, "Matriz invalida", str(exc))
            return
        rows, cols = len(data), len(data[0])
        if is_c:
            name = self.pymath._next_cmatrix_name()
            m = Matrix(rows, cols, data, name=name)
            self.pymath.cmatrices[name] = m
        else:
            name = self.pymath._next_matrix_name()
            m = Matrix(rows, cols, data, name=name)
            self.pymath.matrices[name] = m
        self.saved_name = name
        self.saved_matrix = m
        print(f"MTRW: creada {name} ({rows}x{cols})")
        self.accept()

    def _update_selected(self):
        sel = self.combo_matrix.currentData()
        if sel is None:
            self._save_as_new()
            return
        kind, name = sel
        try:
            data, is_c = self._collect_matrix_payload()
        except ValueError as exc:
            QMessageBox.warning(self, "Matriz invalida", str(exc))
            return
        if (kind == "C") != is_c:
            QMessageBox.warning(
                self,
                "Tipo distinto",
                f"{name} es {'compleja' if kind == 'C' else 'real'}; usa 'Guardar como nueva' para cambiar de tipo.",
            )
            return
        rows, cols = len(data), len(data[0])
        m = Matrix(rows, cols, data, name=name)
        if is_c:
            self.pymath.cmatrices[name] = m
        else:
            self.pymath.matrices[name] = m
        self.saved_name = name
        self.saved_matrix = m
        print(f"MTRW: actualizada {name} ({rows}x{cols})")
        self.accept()


def run_matrixwriter_dialog(window, pymath, initial_tab: int = 0, force_complex: bool = False):
    dlg = HP48MatrixWriterDialog(
        pymath,
        parent=window,
        initial_tab=initial_tab,
        force_complex=force_complex,
    )
    if dlg.exec() and dlg.saved_name and dlg.saved_matrix is not None:
        m = dlg.saved_matrix
        window._set_display(f"{dlg.saved_name} {m.rows}X{m.cols}")
    else:
        window.refresh()
