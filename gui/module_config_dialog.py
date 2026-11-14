# =========================================================
# pyRRPN - Diálogo de configuración de módulos
# Archivo: gui/module_config_dialog.py
# =========================================================

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPushButton,
    QCheckBox,
)
from PySide6.QtCore import Qt


class ModuleConfigDialog(QDialog):
    """Diálogo para seleccionar qué PyModules cargar.

    Muestra lista con checkboxes. Al aceptar, get_selected() devuelve
    la lista de módulos marcados. get_quiet() devuelve el estado del
    checkbox "Modo silencioso".
    """

    def __init__(self, discovered_modules, enabled, quiet=False, parent=None):
        super().__init__(parent)
        self.discovered = discovered_modules
        self.enabled = set(enabled or [])
        self._initial_quiet = quiet   # ← ahora sí está definido

        self.setWindowTitle("Configuración de módulos")
        self.setMinimumWidth(420)
        self.setMinimumHeight(320)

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

    def get_selected(self):
        selected = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.Checked:
                selected.append(item.data(Qt.UserRole))
        return selected

    def get_quiet(self):
        return self.quiet_checkbox.isChecked()
