import os
import sys
from pathlib import Path

if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from gui.config_loader import load_config

config = load_config()
gui = "hp48" if "--hp48" in sys.argv else config.get("gui", "bmp")
os.environ["QT_SCALE_FACTOR"] = "1.2" if gui == "hp41" else (str(config.get("hp48_scale", "0.9")) if gui == "hp48" else "1")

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




def _load_hp48_font() -> str | None:
    """Carga font/LCD4.ttf (o fonts/LCD4.ttf) y devuelve el nombre de la familia."""
    base = Path(__file__).resolve().parent
    for rel in ("font/LCD4.ttf", "fonts/LCD4.ttf"):
        font_path = base / rel
        if font_path.exists():
            font_id = QFontDatabase.addApplicationFont(str(font_path))
            if font_id != -1:
                families = QFontDatabase.applicationFontFamilies(font_id)
                if families:
                    print(f"Fuente HP-48 LCD cargada: {families[0]}")
                    return families[0]
    return None

app = QApplication(sys.argv)

# Cargar fuente HP-41C y pasarla a MainWindow (solo para el display)
MainWindow.HP41_FONT_FAMILY = _load_hp41_font()

# v1.9.0: elegir GUI según config
config = load_config()
gui = "hp48" if "--hp48" in sys.argv else config.get("gui", "bmp")

if gui == "hp41":
    # GUI HP-41: MainWindow (motor) + HP41Window (presentación)
    from gui.hp41_adapter import HP41Adapter
    from gui.hp41_window import HP41Window

    mw = MainWindow(continuous_program=True)
    app.aboutToQuit.connect(mw._save_continuous_program)                  # dueña del motor (no se muestra)
    adapter = HP41Adapter(mw)
    window = HP41Window(adapter)
    mw.set_panel_anchor(window)
elif gui == "hp48":
    from gui.hp48_adapter import HP48Adapter
    from gui.hp48_window import HP48Window
    HP48Window.LCD_FONT_FAMILY = _load_hp48_font()

    mw = MainWindow(continuous_program=True)
    app.aboutToQuit.connect(mw._save_continuous_program)
    adapter = HP48Adapter(mw, auto_load=True)
    app.aboutToQuit.connect(adapter.save_state)
    window = HP48Window(adapter)
    mw.set_panel_anchor(window)
else:
    # GUI actual (BMP) — comportamiento idéntico a v1.8.0
    window = MainWindow(continuous_program=True)
    app.aboutToQuit.connect(window._save_continuous_program)

window.show()
if gui == "hp41" and config.get("matrix_menu", False):
    mw.open_matrix_menu()
sys.exit(app.exec())
