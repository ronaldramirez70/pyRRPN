import ast
import pathlib
import unittest

from core.hp48_lcd_forms import (
    HP48ModesForm,
    HP48MultilineEditForm,
    HP48SolveForm,
    HP48TriangForm,
)


class TestHP48LCDForms(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_lcd_forms.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_triang_form_3_4_5(self):
        form = HP48TriangForm(angle_mode="DEG")
        for ch in "3":
            form.input_char(ch)
        form.move("DOWN")
        form.move("DOWN")  # b
        form.input_char("4")
        form.move("DOWN")
        form.move("DOWN")  # c
        form.input_char("5")
        self.assertTrue(form.solve())
        res = form.result_list()
        self.assertIsNotNone(res)
        self.assertAlmostEqual(res[6], 6.0, places=4)

    def test_modes_and_solve_forms(self):
        m = HP48ModesForm(angle_mode="DEG", disp_mode="FIX", digits=4, cmplx=False)
        m.cycle_current(1)
        self.assertEqual(m.angle_mode, "RAD")
        m.move("DOWN")
        m.move("DOWN")
        m.input_char("6")
        self.assertEqual(m.digits, 6)
        m.move("DOWN")
        m.cycle_current(1)
        self.assertTrue(m.cmplx)
        m.move("DOWN")
        m.cycle_current(1)
        self.assertEqual(m.coord_mode, "CYLIN")
        m.move("DOWN")
        m.cycle_current(1)
        self.assertTrue(m.fm_comma)

        s = HP48SolveForm(eq="X^2 - 9", var="X")
        self.assertTrue(s.solve())
        self.assertEqual(s.solutions, ["-3", "3"])

    def test_multiline_edit_form(self):
        ed = HP48MultilineEditForm("line1\nline2\nline3\nline4")
        ed.move("DOWN")
        ed.insert_text("_x")
        ed.newline()
        ed.insert_text("new")
        self.assertIn("line2_x\nnew", ed.get_text())
        ed.backspace()
        ed.backspace()
        ed.backspace()
        ed.backspace()
        self.assertIn("line2_x", ed.get_text())


if __name__ == "__main__":
    unittest.main()
