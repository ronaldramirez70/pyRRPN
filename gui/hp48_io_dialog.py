from __future__ import annotations

from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)


class HP48IODialog(QDialog):
    """Dialogo de configuracion IOPAR (Kermit/XMODEM, ASCII/Binario) HP-48GX."""

    def __init__(self, iopar: Dict[str, Any], parent: Optional[Any] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("HP-48GX I/O (IOPAR)")
        self._iopar = dict(iopar)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.cmb_proto = QComboBox()
        self.cmb_proto.addItems(["KERMIT", "XMODEM"])
        self.cmb_proto.setCurrentText(str(self._iopar.get("protocol", "KERMIT")).upper())

        self.cmb_mode = QComboBox()
        self.cmb_mode.addItems(["ASCII", "BIN"])
        self.cmb_mode.setCurrentText(str(self._iopar.get("transfer_mode", "ASCII")).upper())

        self.cmb_baud = QComboBox()
        self.cmb_baud.addItems(["1200", "2400", "4800", "9600"])
        self.cmb_baud.setCurrentText(str(int(self._iopar.get("baud", 9600))))

        self.cmb_parity = QComboBox()
        self.cmb_parity.addItems(["0 - None", "1 - Odd", "2 - Even"])
        self.cmb_parity.setCurrentIndex(int(self._iopar.get("parity", 0)) % 3)

        form.addRow("Protocolo:", self.cmb_proto)
        form.addRow("Formato:", self.cmb_mode)
        form.addRow("Baudios:", self.cmb_baud)
        form.addRow("Paridad:", self.cmb_parity)
        layout.addLayout(form)

        self.lbl_info = QLabel("Listo para transferencia via buffer o archivo .hp48")
        layout.addWidget(self.lbl_info)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_iopar(self) -> Dict[str, Any]:
        out = dict(self._iopar)
        out["protocol"] = self.cmb_proto.currentText()
        out["transfer_mode"] = self.cmb_mode.currentText()
        out["baud"] = int(self.cmb_baud.currentText())
        out["parity"] = int(self.cmb_parity.currentIndex())
        return out
