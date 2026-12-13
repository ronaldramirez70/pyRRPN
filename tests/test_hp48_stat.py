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



    def test_1d_and_2d_descriptive_stats(self):
        from core.hp48_stat import (
            col_stat_mean,
            col_stat_sdev,
            stat_max,
            stat_min,
            stat_tot,
            stat_var,
        )
        vec = HP48List([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
        self.assertAlmostEqual(stat_tot(vec), 40.0)
        self.assertAlmostEqual(col_stat_mean(vec), 5.0)
        self.assertAlmostEqual(stat_var(vec, population=True), 4.0)
        self.assertAlmostEqual(col_stat_sdev(vec, population=True), 2.0)
        self.assertAlmostEqual(stat_min(vec), 2.0)
        self.assertAlmostEqual(stat_max(vec), 9.0)

        mat = HP48Array([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0]])
        means = col_stat_mean(mat)
        self.assertIsInstance(means, HP48Array)
        self.assertEqual(means.rows, [2.0, 4.0])

    def test_correlation_covariance_regression_and_bins(self):
        from core.hp48_stat import (
            col_stat_lr,
            stat_bins,
            stat_corr,
            stat_cov,
            stat_predx,
            stat_predy,
        )
        mat = HP48Array([[1.0, 3.0], [2.0, 5.0], [3.0, 7.0]])
        self.assertAlmostEqual(stat_corr(mat), 1.0)
        self.assertAlmostEqual(stat_cov(mat), 2.0)
        self.assertAlmostEqual(stat_cov(mat, population=True), 4.0 / 3.0)
        a, b = col_stat_lr(mat)
        self.assertAlmostEqual(a, 1.0)
        self.assertAlmostEqual(b, 2.0)
        self.assertAlmostEqual(stat_predy(mat, 4.0), 9.0)
        self.assertAlmostEqual(stat_predx(mat, 9.0), 4.0)

        counts, outl = stat_bins(HP48List([0.5, 1.2, 2.8, 3.1, 5.5]), 1.0, 1.0, 3)
        self.assertEqual(counts, [1.0, 1.0, 1.0])
        self.assertEqual(outl, [1.0, 1.0])


if __name__ == "__main__":
    unittest.main()
