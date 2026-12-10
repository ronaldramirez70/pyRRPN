# =========================================================
# pyRRPN - Diálogo de configuración de módulos
# Archivo: gui/module_config_dialog.py
# =========================================================

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton,
    QCheckBox, QLineEdit, QComboBox, QGroupBox, QFormLayout,
)
from PySide6.QtCore import Qt


class ModuleConfigDialog(QDialog):
    """Diálogo para seleccionar qué PyModules cargar.

    Muestra lista con checkboxes. Al aceptar, get_selected() devuelve
    la lista de módulos marcados. get_quiet() devuelve el estado del
    checkbox "Modo silencioso". get_gui() devuelve "bmp" | "hp41" | "hp48".
    """

    def __init__(self, discovered_modules, enabled, quiet=False,
                 vfd_config=None, gui="bmp", matrix_menu=False, parent=None):
        super().__init__(parent)
        self.discovered = discovered_modules
        self.enabled = set(enabled or [])
        self._initial_quiet = quiet
        self._initial_vfd = dict(vfd_config or {})
        self._initial_matrix_menu = bool(matrix_menu)
        self._initial_gui = gui

        self.setWindowTitle("Configuración de módulos")
        self.setMinimumWidth(480)
        self.setMinimumHeight(480)

        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("<b>Selecciona los módulos a cargar:</b>")
        layout.addWidget(title)

        self.list_widget = QListWidget()
        for name in sorted(self.discovered.keys()):
            item = QListWidgetItem(name)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(
                Qt.Checked if name in self.enabled else Qt.Unchecked
            )
            item.setData(Qt.UserRole, name)
            self.list_widget.addItem(item)
        layout.addWidget(self.list_widget)

        # Botones auxiliares
        btn_row = QHBoxLayout()
        btn_all = QPushButton("Seleccionar todo")
        btn_none = QPushButton("Deseleccionar todo")
        btn_all.clicked.connect(self._select_all)
        btn_none.clicked.connect(self._deselect_all)
        btn_row.addWidget(btn_all)
        btn_row.addWidget(btn_none)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # Checkbox quiet
        self.quiet_checkbox = QCheckBox(
            "Modo silencioso (desactiva los print de depuración)"
        )
        self.quiet_checkbox.setChecked(self._initial_quiet)
        layout.addWidget(self.quiet_checkbox)

        # --- Sección VFD ---
        vfd_group = QGroupBox("VFD / Display externo (serial)")
        vfd_form = QFormLayout(vfd_group)

        self.vfd_enabled_cb = QCheckBox("Habilitar VFD")
        self.vfd_enabled_cb.setChecked(bool(self._initial_vfd.get("enabled", False)))
        vfd_form.addRow(self.vfd_enabled_cb)

        self.vfd_port_edit = QLineEdit(str(self._initial_vfd.get("port", "COM3")))
        self.vfd_port_edit.setPlaceholderText("COM3, COM4, /dev/ttyUSB0...")
        vfd_form.addRow("Puerto:", self.vfd_port_edit)

        self.vfd_baud_combo = QComboBox()
        for b in (9600, 19200, 38400, 115200):
            self.vfd_baud_combo.addItem(str(b), b)
        baud = int(self._initial_vfd.get("baud", 9600))
        idx = self.vfd_baud_combo.findData(baud)
        if idx >= 0:
            self.vfd_baud_combo.setCurrentIndex(idx)
        vfd_form.addRow("Baudrate:", self.vfd_baud_combo)

        probe_row = QHBoxLayout()
        self.vfd_probe_btn = QPushButton("Probar conexión")
        self.vfd_probe_btn.clicked.connect(self._probe_vfd)
        self.vfd_status = QLabel("")
        probe_row.addWidget(self.vfd_probe_btn)
        probe_row.addWidget(self.vfd_status, 1)
        vfd_form.addRow(probe_row)

        layout.addWidget(vfd_group)
         
        # --- Sección GUI ---
        gui_group = QGroupBox("Interfaz gráfica")
        gui_form = QFormLayout(gui_group)

        self.gui_combo = QComboBox()
        self.gui_combo.addItem("BMP (actual)", "bmp")
        self.gui_combo.addItem("HP-41 (código)", "hp41")
        self.gui_combo.addItem("HP-48GX (c?digo)", "hp48")
        idx = self.gui_combo.findData(self._initial_gui)
        if idx >= 0:
            self.gui_combo.setCurrentIndex(idx)
        gui_form.addRow("GUI:", self.gui_combo)

        gui_hint = QLabel(
            "<i>El cambio de GUI requiere reiniciar la aplicación.</i>"
        )
        gui_hint.setStyleSheet("color: #888; font-size: 10px;")
        gui_form.addRow(gui_hint)

        self.matrix_menu_cb = QCheckBox(
            "Habilitar panel lateral de Matrices (estilo HP-48)"
        )
        self.matrix_menu_cb.setChecked(self._initial_matrix_menu)
        self.matrix_menu_cb.setToolTip("Requiere que el modulo PyMATH este habilitado")
        gui_form.addRow(self.matrix_menu_cb)
        self.list_widget.itemChanged.connect(self._update_matrix_menu_state)
        self._update_matrix_menu_state()

        layout.addWidget(gui_group)

        self.vfd_enabled_cb.toggled.connect(self._update_vfd_fields)
        self._update_vfd_fields(self.vfd_enabled_cb.isChecked())

        # Botones principales

        self.vfd_enabled_cb.toggled.connect(self._update_vfd_fields)
        self._update_vfd_fields(self.vfd_enabled_cb.isChecked())

        # Botones principales
        main_row = QHBoxLayout()
        btn_cancel = QPushButton("Cancelar")
        btn_save = QPushButton("Guardar")
        btn_cancel.clicked.connect(self.reject)
        btn_save.clicked.connect(self.accept)
        main_row.addStretch()
        main_row.addWidget(btn_cancel)
        main_row.addWidget(btn_save)
        layout.addLayout(main_row)

    def _select_all(self):
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(Qt.Checked)

    def _deselect_all(self):
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(Qt.Unchecked)

    def _update_vfd_fields(self, enabled: bool):
        self.vfd_port_edit.setEnabled(enabled)
        self.vfd_baud_combo.setEnabled(enabled)
        self.vfd_probe_btn.setEnabled(enabled)
        if not enabled:
            self.vfd_status.setText("")

    def _probe_vfd(self):
        try:
            from vfd.vfd import VFD
        except ImportError as exc:
            self.vfd_status.setText(
                f"<span style='color:red'>✗ módulo VFD no disponible: {exc}</span>"
            )
            return
        port = self.vfd_port_edit.text().strip() or "COM3"
        baud = int(self.vfd_baud_combo.currentData())
        ok, msg = VFD.probe(port, baud)
        if ok:
            self.vfd_status.setText(f"<span style='color:green'>✓ {msg}</span>")
        else:
            self.vfd_status.setText(f"<span style='color:red'>✗ {msg}</span>")

    def _update_matrix_menu_state(self, _item=None):
        pymath_checked = False
        for i in range(self.list_widget.count()):
            it = self.list_widget.item(i)
            if it.data(Qt.UserRole) == "PyMATH" and it.checkState() == Qt.Checked:
                pymath_checked = True
                break
        self.matrix_menu_cb.setEnabled(pymath_checked)
        if not pymath_checked:
            self.matrix_menu_cb.setChecked(False)

    def get_matrix_menu(self):
        return self.matrix_menu_cb.isEnabled() and self.matrix_menu_cb.isChecked()

    def get_vfd_config(self):
        return {
            "enabled": self.vfd_enabled_cb.isChecked(),
            "port": self.vfd_port_edit.text().strip() or "COM3",
            "baud": int(self.vfd_baud_combo.currentData()),
        }

    def get_selected(self):
        selected = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.Checked:
                selected.append(item.data(Qt.UserRole))
        return selected

    def get_quiet(self):
        return self.quiet_checkbox.isChecked()

    def get_gui(self):
        return self.gui_combo.currentData()   # "bmp" | "hp41" | "hp48"

