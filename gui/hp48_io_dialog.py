from __future__ import annotations

from typing import Any, Dict, Optional

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)


class HP48IODialog(QDialog):
    """Dialogo de configuracion IOPAR y transporte I/O HP-48GX."""

    def __init__(self, iopar: Dict[str, Any], parent: Optional[Any] = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("HP-48GX I/O (IOPAR & Transporte)")
        self._iopar = dict(iopar)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.cmb_transport = QComboBox()
        self.cmb_transport.addItems(["MEMORY", "SERIAL", "SOCKET"])
        self.cmb_transport.setCurrentText(str(self._iopar.get("transport", "MEMORY")).upper())

        self.txt_endpoint = QLineEdit(str(self._iopar.get("endpoint", "COM1")))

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

        self.cmb_checksum = QComboBox()
        self.cmb_checksum.addItems(["1", "2", "3"])
        self.cmb_checksum.setCurrentText(str(int(self._iopar.get("checksum", 3))))

        self.cmb_translate = QComboBox()
        self.cmb_translate.addItems(["0", "1", "2", "3"])
        self.cmb_translate.setCurrentText(str(int(self._iopar.get("translate", 3))))

        form.addRow("Transporte:", self.cmb_transport)
        form.addRow("Puerto / Host:", self.txt_endpoint)
        form.addRow("Protocolo:", self.cmb_proto)
        form.addRow("Formato:", self.cmb_mode)
        form.addRow("Baudios:", self.cmb_baud)
        form.addRow("Paridad:", self.cmb_parity)
        form.addRow("Checksum:", self.cmb_checksum)
        form.addRow("Translate:", self.cmb_translate)
        layout.addLayout(form)

        row_test = QHBoxLayout()
        self.btn_test = QPushButton("Probar enlace")
        self.btn_test.clicked.connect(self._test_link)
        self.lbl_info = QLabel("Listo")
        row_test.addWidget(self.btn_test)
        row_test.addWidget(self.lbl_info)
        layout.addLayout(row_test)

        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMaximumHeight(90)
        layout.addWidget(self.txt_log)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _test_link(self) -> None:
        tr = self.cmb_transport.currentText()
        if tr == "MEMORY":
            self.lbl_info.setText("Loopback en memoria OK")
            self.txt_log.append("[OK] MemoryLoopbackTransport activo")
        else:
            self.lbl_info.setText(f"Configurado para {tr}: {self.txt_endpoint.text()}")
            self.txt_log.append(f"[INFO] Transporte {tr} -> {self.txt_endpoint.text()}")

    def get_iopar(self) -> Dict[str, Any]:
        out = dict(self._iopar)
        out["transport"] = self.cmb_transport.currentText()
        out["endpoint"] = self.txt_endpoint.text().strip() or "COM1"
        out["protocol"] = self.cmb_proto.currentText()
        out["transfer_mode"] = self.cmb_mode.currentText()
        out["baud"] = int(self.cmb_baud.currentText())
        out["parity"] = int(self.cmb_parity.currentIndex())
        out["checksum"] = int(self.cmb_checksum.currentText())
        out["translate"] = int(self.cmb_translate.currentText())
        return out
