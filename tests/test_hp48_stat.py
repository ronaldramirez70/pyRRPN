import ast
import pathlib
import unittest

from core.hp48_objects import HP48Array, HP48Complex, HP48List
from core.hp48_stat import (
    extract_xy_pairs,
    stat_lr,
    stat_mean,
    stat_mean_x,
    stat_mean_y,
    stat_sdev,
    stat_sdev_x,
    stat_sdev_y,
)


class TestHP48Stat(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_stat.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui")))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.assertFalse(mod.startswith(("PySide6", "gui")))

    def test_list_mean_and_sdev(self):
        lst = HP48List([2.0, 4.0, 6.0, 8.0])
        self.assertAlmostEqual(stat_mean(lst), 5.0, places=6)
        self.assertAlmostEqual(stat_sdev(lst), 2.581988897, places=6)

    def test_array_columns_mean_and_sdev(self):
        arr = HP48Array([[1.0, 10.0], [2.0, 20.0], [3.0, 30.0]])
        m = stat_mean(arr)
        s = stat_sdev(arr)
        self.assertIsInstance(m, HP48Array)
        self.assertEqual(m.rows, [2.0, 20.0])
        self.assertAlmostEqual(s.rows[0], 1.0, places=6)
        self.assertAlmostEqual(s.rows[1], 10.0, places=6)

    def test_xy_stats_and_linear_regression(self):
        arr = HP48Array([[1.0, 3.0], [2.0, 5.0], [3.0, 7.0]])
        self.assertAlmostEqual(stat_mean_x(arr), 2.0, places=6)
        self.assertAlmostEqual(stat_mean_y(arr), 5.0, places=6)
        self.assertAlmostEqual(stat_sdev_x(arr), 1.0, places=6)
        self.assertAlmostEqual(stat_sdev_y(arr), 2.0, places=6)
        intercept, slope, r = stat_lr(arr)
        self.assertAlmostEqual(intercept, 1.0, places=6)
        self.assertAlmostEqual(slope, 2.0, places=6)
        self.assertAlmostEqual(r, 1.0, places=6)

    def test_extract_xy_from_complex_list(self):
        lst = HP48List([HP48Complex(1, 2), HP48Complex(3, 6)])
        self.assertEqual(extract_xy_pairs(lst), [(1.0, 2.0), (3.0, 6.0)])


if __name__ == "__main__":
    unittest.main()
