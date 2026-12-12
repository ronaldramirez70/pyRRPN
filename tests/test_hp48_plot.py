import ast
import math
import pathlib
import unittest

from core.hp48_objects import HP48Algebraic
from core.hp48_plot import find_extrema, find_roots, parse_plot_expr, sample_function


class TestHP48Plot(unittest.TestCase):
    def test_core_has_no_qt_matplotlib_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_plot.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.assertFalse(mod.startswith(("PySide6", "gui", "matplotlib")))

    def test_sample_polynomial_and_discontinuity(self):
        xs, ys = sample_function("X^2 - 4", -3.0, 3.0, num_points=7, angle_mode="RAD")
        self.assertEqual(len(xs), 7)
        self.assertAlmostEqual(ys[3], -4.0, places=6)

        _, ys_inv = sample_function("1/X", -1.0, 1.0, num_points=3, angle_mode="RAD")
        self.assertTrue(math.isnan(ys_inv[1]))

    def test_find_roots_quadratic_and_trig(self):
        roots = find_roots("X^2 - 4", -5.0, 5.0, num_samples=201, angle_mode="RAD")
        self.assertEqual(len(roots), 2)
        self.assertAlmostEqual(roots[0], -2.0, places=5)
        self.assertAlmostEqual(roots[1], 2.0, places=5)

        sin_roots = find_roots(HP48Algebraic("SIN(X)"), 2.0, 4.0, num_samples=101, angle_mode="RAD")
        self.assertEqual(len(sin_roots), 1)
        self.assertAlmostEqual(sin_roots[0], math.pi, places=5)

    def test_extrema_and_parse(self):
        self.assertEqual(parse_plot_expr(HP48Algebraic("X+1")), "X+1")
        xs, ys = sample_function("X^2", -2.0, 3.0, num_points=101)
        ext = find_extrema(xs, ys)
        self.assertIsNotNone(ext)
        self.assertAlmostEqual(ext["y_min"], 0.0, places=3)
        self.assertAlmostEqual(ext["y_max"], 9.0, places=5)


if __name__ == "__main__":
    unittest.main()
