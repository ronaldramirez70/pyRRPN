import ast
import pathlib
import unittest


class TestHP48Const(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        src = pathlib.Path("core/hp48_const.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.assertFalse(mod.startswith(("PySide6", "gui", "matplotlib")))

    def test_catalog_count_and_case_sensitivity(self):
        from core.hp48_const import list_constants, get_constant
        from core.hp48_units import HP48UnitValue

        all_c = list_constants()
        self.assertEqual(len(all_c), 40)

        g_small = get_constant("g", system="SI", with_units=True)
        g_big = get_constant("G", system="SI", with_units=True)
        self.assertIsInstance(g_small, HP48UnitValue)
        self.assertIsInstance(g_big, HP48UnitValue)
        self.assertAlmostEqual(g_small.value, 9.80665, places=5)
        self.assertEqual(g_small.unit, "m/s^2")
        self.assertAlmostEqual(g_big.value, 6.67259e-11, places=16)

        c_eng = get_constant("c", system="ENG", with_units=True)
        self.assertAlmostEqual(c_eng.value, 9.8357105643e8, places=1)
        self.assertEqual(c_eng.unit, "ft/s")

        alpha_num = get_constant("alpha", system="SI", with_units=True)
        self.assertIsInstance(alpha_num, float)
        self.assertAlmostEqual(alpha_num, 7.29735308e-3, places=10)

        h_val = get_constant("h", system="SI", with_units=False)
        self.assertIsInstance(h_val, float)
        self.assertAlmostEqual(h_val, 6.6260755e-34, places=40)

    def test_search_constants(self):
        from core.hp48_const import search_constants

        res = search_constants("Planck")
        syms = {c.ascii_alias for c in res}
        self.assertIn("h", syms)
        self.assertIn("hbar", syms)

    def test_conlib_dialog_and_adapter_const(self):
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_conlib_dialog import HP48ConlibDialog
        from core.hp48_units import HP48UnitValue

        dlg = HP48ConlibDialog()
        self.assertEqual(dlg.table.rowCount(), 40)
        dlg.ed_search.setText("Avogadro")
        self.assertEqual(dlg.table.rowCount(), 1)
        dlg._accept_selected()
        self.assertIsInstance(dlg.selected_value, HP48UnitValue)
        self.assertAlmostEqual(dlg.selected_value.value, 6.0221367e23, places=17)
        dlg.close()


if __name__ == "__main__":
    unittest.main()
