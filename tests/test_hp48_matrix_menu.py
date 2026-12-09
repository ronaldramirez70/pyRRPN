import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QWidget

from core.matrix_menu import get_matrix_menu_commands, get_matrix_menu_pages
from core.modules.math_module import PyMATH
from gui import config_loader
from gui.hp48_matrix_menu import HP48MatrixMenuPanel, sync_matrix_menu_panel


class _DummyWin:
    def __init__(self, flag9=False):
        self.executed = []
        self.opened = 0
        self.vm_context = None
        self.pymodules = {"PyMATH": True}
        self.flags_numeric = {9: flag9}

    def _execute_xeq_label(self, cmd):
        self.executed.append(cmd)

    def open_matrix_menu(self):
        self.opened += 1


class TestHP48MatrixMenu(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_core_matrix_menu_pure_and_all_commands_exist_in_pymath(self):
        src = Path("core/matrix_menu.py").read_text(encoding="utf-8")
        self.assertNotIn("PySide6", src)
        self.assertNotIn("from gui", src)

        mod = PyMATH(_DummyWin())
        funcs = mod.functions()
        cmds = get_matrix_menu_commands()
        self.assertGreaterEqual(len(cmds), 30)
        for cmd in cmds:
            self.assertIn(cmd, funcs, f"Etiqueta {cmd} no existe en PyMATH.functions()")
        self.assertIn("MMENU", funcs)

    def test_mmenu_delegates_without_gui_coupling(self):
        win = _DummyWin()
        mod = PyMATH(win)
        mod.mmenu()
        self.assertEqual(win.opened, 1)

    def test_config_loader_matrix_menu_default_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_cfg = Path(tmp) / "pymodules.json"
            with patch.object(config_loader, "CONFIG_PATH", tmp_cfg):
                cfg = config_loader.load_config()
                self.assertFalse(cfg["matrix_menu"])
                config_loader.save_config(["PyMATH"], matrix_menu=True)
                cfg2 = config_loader.load_config()
                self.assertTrue(cfg2["matrix_menu"])

    def test_panel_real_vs_complex_flag9_and_alignment(self):
        win = _DummyWin(flag9=False)
        anchor = QWidget()
        anchor.resize(260, 500)
        anchor.move(100, 120)

        panel = HP48MatrixMenuPanel(win, anchor=anchor)
        self.assertFalse(panel.complex_mode)
        self.assertEqual(panel.softkeys[0].text(), "MTRW")
        self.assertEqual(panel.softkeys[1].text(), "MATRIX")
        self.assertIn("MAT-R", panel.lbl_page.text())

        panel._trigger_slot(1)
        self.assertEqual(win.executed, ["MATRIX"])

        self.assertEqual(len(panel.softkeys), 11)
        panel.next_page()
        self.assertEqual(panel.softkeys[0].text(), "MEDIT")
        panel.prev_page()

        # Al activar Flag 9 / CZ cambia automaticamente a matrices complejas
        panel.set_complex_mode(True)
        self.assertTrue(panel.complex_mode)
        self.assertIn("MAT-C", panel.lbl_page.text())
        self.assertEqual(panel.softkeys[1].text(), "CMATIN")
        self.assertEqual(panel.softkeys[5].text(), "CMDET")
        panel._trigger_slot(5)
        self.assertEqual(win.executed, ["MATRIX", "CMDET"])

        panel.align_to_anchor()
        expected_y = anchor.frameGeometry().top() + int(anchor.frameGeometry().height() * 0.24) - 6
        self.assertEqual(panel.x(), anchor.frameGeometry().right() + 6)
        self.assertEqual(panel.y(), expected_y)

        panel.close()
        anchor.close()

    def test_sync_panel_requires_pymath_loaded(self):
        win = _DummyWin()
        win.pymodules = {}
        win._matrix_menu_panel = None
        sync_matrix_menu_panel(win, True)
        self.assertIsNone(win._matrix_menu_panel)


if __name__ == "__main__":
    unittest.main()
