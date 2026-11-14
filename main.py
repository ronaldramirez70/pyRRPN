import os
os.environ["QT_SCALE_FACTOR"] = "1.0"
import sys

from pathlib import Path

from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontDatabase

from gui.mainwindow import MainWindow


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _load_hp41_font() -> str | None:
    """Carga fonts/41chrset.ttf y devuelve el nombre de la familia.

    Devuelve None si el archivo no existe o no se puede cargar.
    """
    font_path = Path(__file__).resolve().parent / "fonts" / "41chrset.ttf"
    if not font_path.exists():
        print(f"Fuente HP-41C: no existe {font_path}")
        return None
    font_id = QFontDatabase.addApplicationFont(str(font_path))
    if font_id == -1:
        print(f"Fuente HP-41C: no se pudo cargar {font_path}")
        return None
    families = QFontDatabase.applicationFontFamilies(font_id)
    if not families:
        print("Fuente HP-41C: sin familias")
        return None
    print(f"Fuente HP-41C cargada: {families[0]}")
    return families[0]


app = QApplication(sys.argv)

# Cargar fuente HP-41C y pasarla a MainWindow (solo para el display)
MainWindow.HP41_FONT_FAMILY = _load_hp41_font()

window = MainWindow()
window.show()
sys.exit(app.exec())
