"""
Tests del adaptador HP41Adapter y HP41Preview (v1.9.0).
Valida la integración de la UI visual con la lógica del MainWindow.
"""
import unittest
import os
import sys

# 1. Forzar la ruta absoluta de la raíz de tu proyecto
from pathlib import Path
PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)

# 2. Agregarla al inicio de sys.path para que tenga máxima prioridad
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# 3. Verificación de depuración (esto te confirmará si funciona)
print(f"[*] Ruta del proyecto agregada: {PROJECT_ROOT}")
print(f"[*] ¿Existe la carpeta 'gui'?: {os.path.exists(os.path.join(PROJECT_ROOT, 'gui'))}")
if not os.path.exists(os.path.join(PROJECT_ROOT, 'gui')):
    print("[!] ERROR: No se encuentra la carpeta 'gui' en C:\\pyRRPN. Revisa la estructura de tus carpetas.")

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPointF, Qt
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QMouseEvent

from gui.hp41_window import HP41Preview, SmallKeyDef, KeyDef
from gui.hp41_adapter import HP41Adapter


# ==============================================================================
# MOCKS PARA AISLAR LAS PRUEBAS
# ==============================================================================

class MockMainWindow:
    """Simula el MainWindow real para probar la integración sin dependencias pesadas."""
    def __init__(self):
        self._display = "0.0000"
        self._annunciators = ""
        self.HP41_FONT_FAMILY = None  # Simula que no se cargó la fuente personalizada
        
        # Banderas para verificar llamadas a métodos
        self.on_key_called = False
        self.toggle_user_called = False
        self.toggle_prgm_called = False
        self.last_adapter_key_pressed = None

    def get_display(self):
        return self._display

    def set_display(self, text: str):
        self._display = text

    def get_annunciators(self):
        return self._annunciators

    def set_annunciators(self, text: str):
        self._annunciators = text

    def on_key(self):
        self.on_key_called = True

    def toggle_user(self):
        self.toggle_user_called = True

    def toggle_prgm(self):
        self.toggle_prgm_called = True


class MockAdapter:
    """Simula el HP41Adapter."""
    def __init__(self, mw: MockMainWindow):
        self.mw = mw
        self.last_key_pressed = None

    def get_display(self):
        return self.mw.get_display()

    def get_annunciators(self):
        return self.mw.get_annunciators()

    def press_key(self, key_id: str):
        self.last_key_pressed = key_id


# ==============================================================================
# CASOS DE PRUEBA
# ==============================================================================

class TestHP41AdapterIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        # Asegurar una única instancia de QApplication para todas las pruebas
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.mw = MockMainWindow()
        self.adapter = MockAdapter(self.mw)
        self.preview = HP41Preview(adapter=self.adapter)

    def test_adapter_get_display(self):
        self.mw.set_display("1.2345")
        self.assertEqual(self.adapter.get_display(), "1.2345")

    def test_adapter_get_annunciators(self):
        self.mw.set_annunciators("DEG PRGM")
        self.assertEqual(self.adapter.get_annunciators(), "DEG PRGM")

    def test_adapter_press_key_normal(self):
        self.adapter.press_key("tecla11")
        self.assertEqual(self.adapter.last_key_pressed, "tecla11")


class TestHP41PreviewLogic(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.mw = MockMainWindow()
        self.adapter = MockAdapter(self.mw)
        self.preview = HP41Preview(adapter=self.adapter)

    def test_read_annunciator_states_empty(self):
        states = self.preview._read_annunciator_states()
        self.assertFalse(states["SHIFT"])
        self.assertFalse(states["ALPHA"])
        self.assertFalse(states["G"])
        self.assertFalse(states["RAD"])

    def test_read_annunciator_states_active(self):
        self.mw.set_annunciators("SHIFT ALPHA")
        states = self.preview._read_annunciator_states()
        self.assertTrue(states["SHIFT"])
        self.assertTrue(states["ALPHA"])
        self.assertFalse(states["PRGM"])

    def test_read_annunciator_states_grad_special_case(self):
        # En la HP-41, "GRAD" en el display significa que G y RAD están activos
        self.mw.set_annunciators("GRAD USER")
        states = self.preview._read_annunciator_states()
        self.assertTrue(states["G"])
        self.assertTrue(states["RAD"])
        self.assertTrue(states["USER"])
        self.assertFalse(states["SHIFT"])

    def test_read_annunciator_states_numeric_flags(self):
        self.mw.set_annunciators("SHIFT 2 4")
        states = self.preview._read_annunciator_states()
        self.assertTrue(states["2"])
        self.assertTrue(states["4"])
        self.assertFalse(states["1"])
        self.assertFalse(states["3"])

    def test_dispatch_small_key_on(self):
        key = SmallKeyDef(name="ON", key_id="on", x=14, y=79, w=45, h=16)
        self.preview._dispatch_small_key(key)
        self.assertTrue(self.mw.on_key_called)

    def test_dispatch_small_key_user(self):
        key = SmallKeyDef(name="USER", key_id="user", x=60, y=79, w=45, h=16)
        self.preview._dispatch_small_key(key)
        self.assertTrue(self.mw.toggle_user_called)

    def test_dispatch_small_key_prgm(self):
        key = SmallKeyDef(name="PRGM", key_id="prgm", x=150, y=79, w=45, h=16)
        self.preview._dispatch_small_key(key)
        self.assertTrue(self.mw.toggle_prgm_called)

    def test_dispatch_small_key_alpha(self):
        key = SmallKeyDef(name="ALPHA", key_id="alpha", x=196, y=79, w=45, h=16)
        self.preview._dispatch_small_key(key)
        # ALPHA se envía a través del adapter como una tecla normal
        self.assertEqual(self.adapter.last_key_pressed, "teclaalpha")

    def test_hit_test_small_key(self):
        # Coordenadas dentro de la tecla "ON" (x=14..59, y=79..95)
        pos = QPointF(30.0, 85.0)
        result = self.preview._hit_test(pos)
        
        self.assertIsInstance(result, SmallKeyDef)
        self.assertEqual(result.key_id, "on")

    def test_hit_test_main_key(self):
        # Coordenadas dentro de la tecla "Σ+" (tecla11: x=23..55, y=120..148)
        pos = QPointF(40.0, 130.0)
        result = self.preview._hit_test(pos)
        
        self.assertIsInstance(result, KeyDef)
        self.assertEqual(result.key_id, "tecla11")

    def test_hit_test_miss(self):
        # Coordenadas fuera de cualquier tecla
        pos = QPointF(5.0, 5.0)
        result = self.preview._hit_test(pos)
        self.assertIsNone(result)

    def test_get_lcd_font_family_fallback(self):
        # Setear la familia en el mock (simula main.py)
        self.mw.HP41_FONT_FAMILY = "HP-41 Character Set"

        family = self.preview._get_lcd_font_family()
        self.assertEqual(family, "HP-41 Character Set")

    def test_mouse_interaction_flow(self):
        # Simular un clic en la tecla "USER"
        pos = QPointF(70.0, 85.0)
        
        # 1. Press
        press_event = QMouseEvent(
            QMouseEvent.Type.MouseButtonPress,
            pos,
            pos,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier
        )
        self.preview.mousePressEvent(press_event)
        
        self.assertIsNotNone(self.preview.pressed_key)
        self.assertEqual(self.preview.pressed_key.key_id, "user")
        self.assertTrue(self.mw.toggle_user_called)
        
        # 2. Release
        release_event = QMouseEvent(
            QMouseEvent.Type.MouseButtonRelease,
            pos,
            pos,
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.NoButton,
            Qt.KeyboardModifier.NoModifier
        )
        self.preview.mouseReleaseEvent(release_event)
        
        self.assertIsNone(self.preview.pressed_key)


if __name__ == "__main__":
    unittest.main(verbosity=2)
