import ast
import math
import pathlib
import unittest

from core.hp48_triang import solve_triangle


class TestHP48Triang(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_triang.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith(("PySide6", "gui")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui")))

    def test_sss_3_4_5(self):
        sol = solve_triangle(a=3.0, b=4.0, c=5.0, angle_mode="DEG")
        self.assertEqual(sol.case, "SSS")
        self.assertAlmostEqual(sol.C, 90.0, places=6)
        self.assertAlmostEqual(sol.area, 6.0, places=6)
        self.assertAlmostEqual(sol.A + sol.B + sol.C, 180.0, places=6)

    def test_sas_and_rad_mode(self):
        sol = solve_triangle(a=5.0, b=5.0, C=math.pi / 3.0, angle_mode="RAD")
        self.assertEqual(sol.case, "SAS")
        self.assertAlmostEqual(sol.c, 5.0, places=6)
        self.assertAlmostEqual(sol.A, math.pi / 3.0, places=6)

    def test_asa_and_saa(self):
        sol = solve_triangle(c=10.0, A=30.0, B=60.0, angle_mode="DEG")
        self.assertEqual(sol.case, "ASA")
        self.assertAlmostEqual(sol.C, 90.0, places=6)
        self.assertAlmostEqual(sol.a, 5.0, places=6)

    def test_ssa_ambiguous_case_provides_alt(self):
        sol = solve_triangle(a=7.0, b=10.0, A=30.0, angle_mode="DEG")
        self.assertEqual(sol.case, "SSA")
        self.assertIsNotNone(sol.alt)
        self.assertAlmostEqual(sol.B + sol.alt.B, 180.0, places=5)

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            solve_triangle(a=1.0, b=2.0)
        with self.assertRaises(ValueError):
            solve_triangle(a=1.0, b=2.0, c=10.0)
