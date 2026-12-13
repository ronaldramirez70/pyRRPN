import ast
import pathlib
import unittest


class TestHP48MES(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_mes.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_mes_kinematics_chain_solve(self):
        from core.hp48_mes import get_eqlib_system, mes_solve_system

        eqs = get_eqlib_system("Cinematica (Movimiento)")
        res = mes_solve_system(eqs, {"v0": 0.0, "a": 2.0, "t": 5.0, "x0": 0.0})
        self.assertAlmostEqual(res["solved"]["v"], 10.0, places=5)
        self.assertAlmostEqual(res["solved"]["x"], 25.0, places=5)
        self.assertEqual(res["remaining"], [])

    def test_mes_electricity_and_dialog(self):
        from core.hp48_mes import get_eqlib_system, mes_solve_system
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_mes_dialog import HP48MesDialog

        eqs = get_eqlib_system("Electricidad y Circuitos")
        res = mes_solve_system(eqs, {"V": 12.0, "R": 4.0})
        self.assertAlmostEqual(res["solved"]["I"], 3.0, places=5)
        self.assertAlmostEqual(res["solved"]["P"], 36.0, places=5)

        dlg = HP48MesDialog()
        dlg.cb_category.setCurrentText("Electricidad y Circuitos")
        for r in range(dlg.table_vars.rowCount()):
            vn = dlg.table_vars.item(r, 0).text()
            if vn == "V":
                dlg.table_vars.item(r, 1).setText("12")
            elif vn == "R":
                dlg.table_vars.item(r, 1).setText("4")
        dlg.solve_all()
        self.assertAlmostEqual(dlg.last_solved["I"], 3.0, places=5)
        self.assertAlmostEqual(dlg.last_solved["P"], 36.0, places=5)
        dlg.close()


if __name__ == "__main__":
    unittest.main()
