from PySide6.QtWidgets import QLabel
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt
import os

class HPButton(QLabel):

    def __init__(self, parent, bmp_path, x, y, callback):
        super().__init__(parent)

        self.callback = callback

        if not os.path.exists(bmp_path):
            print("❌ BMP NO ENCONTRADO:", bmp_path)
            self.setText("ERR")
            self.setStyleSheet("""
                color:red;
                background:black;
                border:1px solid red;
            """)
        else:
            pix = QPixmap(bmp_path)
            self.setPixmap(pix)

        self.setGeometry(x, y, 80, 60)
        self.setAlignment(Qt.AlignCenter)

    def mousePressEvent(self, event):
        if self.callback:
            self.callback()
