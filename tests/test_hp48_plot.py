import ast
import math
import pathlib
import unittest

from core.hp48_objects import HP48Algebraic
from core.hp48_plot import find_extrema, find_roots, parse_plot_expr, sample_function
from core.hp48_plot import parse_plot_bound
from core.hp48_plot import default_plot_range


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



    def test_default_plot_range_trig_vs_poly(self):
        self.assertEqual(default_plot_range("SIN(X)", "DEG"), (-360.0, 360.0))
        self.assertEqual(default_plot_range("COS(X)", "GRAD"), (-400.0, 400.0))
        self.assertEqual(default_plot_range("SIN(X)", "RAD"), (-10.0, 10.0))
        self.assertEqual(default_plot_range("X^2 - 4", "DEG"), (-10.0, 10.0))


    def test_parse_plot_bound_pi_expressions(self):
        import math
        self.assertAlmostEqual(parse_plot_bound("PI"), math.pi, places=6)
        self.assertAlmostEqual(parse_plot_bound("-2*PI"), -2.0 * math.pi, places=6)
        self.assertAlmostEqual(parse_plot_bound("2PI"), 2.0 * math.pi, places=6)
        self.assertAlmostEqual(parse_plot_bound("PI/2"), math.pi / 2.0, places=6)
        self.assertAlmostEqual(parse_plot_bound("-2\u03c0"), -2.0 * math.pi, places=6)
        with self.assertRaises(ValueError):
            parse_plot_bound("X + 1")


    def test_polar_parametric_area_slope_isect(self):
        import math
        from core.hp48_objects import HP48Array
        from core.hp48_plot import (
            find_intersections,
            numeric_area,
            numeric_slope,
            sample_histogram,
            sample_parametric,
            sample_polar,
            sample_scatter,
        )

        xs, ys = sample_polar("1", 0.0, math.pi, n=20, angle_mode="RAD")
        self.assertAlmostEqual(xs[0], 1.0, places=5)
        self.assertAlmostEqual(ys[0], 0.0, places=5)
        self.assertAlmostEqual(xs[-1], -1.0, places=5)

        px, py = sample_parametric("COS(T)", "SIN(T)", 0.0, math.pi / 2.0, n=10, angle_mode="RAD")
        self.assertAlmostEqual(px[0], 1.0, places=5)
        self.assertAlmostEqual(py[-1], 1.0, places=5)

        sx, sy = sample_scatter(HP48Array([[1.0, 2.0], [3.0, 4.0]]))
        self.assertEqual((sx, sy), ([1.0, 3.0], [2.0, 4.0]))

        centers, counts = sample_histogram(HP48Array([[1.5], [2.5], [2.8]]), 1.0, 1.0, 2)
        self.assertEqual(centers, [1.5, 2.5])
        self.assertEqual(counts, [1.0, 2.0])

        self.assertAlmostEqual(numeric_area("X^2", 0.0, 3.0), 9.0, places=5)
        self.assertAlmostEqual(numeric_slope("X^2", 3.0), 6.0, places=5)
        pts = find_intersections("X^2", "4", -5.0, 5.0)
        self.assertEqual(len(pts), 2)
        self.assertAlmostEqual(pts[0], -2.0, places=4)
        self.assertAlmostEqual(pts[1], 2.0, places=4)



    def test_plot_dialog_type_templates(self):
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog

        QApplication.instance() or QApplication([])
        dlg = HP48PlotDialog(expr="", angle_mode="RAD")
        self.assertEqual(dlg.ed_expr.text(), "X^2 - 4")
        dlg.cb_type.setCurrentText("POLAR")
        self.assertEqual(dlg.ed_expr.text(), "1 + COS(T)")
        self.assertEqual(dlg.lbl_expr1.text(), "r(T) =")
        dlg.cb_type.setCurrentText("PARAMETRIC")
        self.assertEqual(dlg.ed_expr.text(), "COS(T)")
        self.assertEqual(dlg.ed_expr2.text(), "SIN(T)")
        self.assertEqual(dlg.lbl_expr1.text(), "X(T) =")
        dlg.draw_plot()



    def test_plot_options_controls_and_scatter(self):
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from core.hp48_objects import HP48Array
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog

        QApplication.instance() or QApplication([])
        data = HP48Array([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0]])
        dlg = HP48PlotDialog(expr="X^2 - 4", angle_mode="RAD", scatter_data=data)
        self.assertEqual(dlg.ed_indep.text(), "X")
        self.assertTrue(dlg.chk_autoscale.isChecked())
        self.assertTrue(dlg.chk_axes.isChecked())
        self.assertTrue(dlg.chk_connect.isChecked())

        dlg.chk_autoscale.setChecked(False)
        dlg.ed_ymin.setText("-5")
        dlg.ed_ymax.setText("5")
        dlg.cb_type.setCurrentText("SCATTER")
        dlg.draw_plot()
        dlg.cb_type.setCurrentText("HISTOGRAM")
        dlg.draw_plot()



    def test_plot_trace_mode(self):
        import os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog

        QApplication.instance() or QApplication([])
        dlg = HP48PlotDialog(expr="X^2", angle_mode="RAD")
        dlg.draw_plot()
        dlg.toggle_trace(True)
        self.assertTrue(dlg.btn_trace.isChecked())
        self.assertIn("TRACE:", dlg.lbl_status.text())
        idx0 = dlg._trace_idx
        dlg.trace_step(5)
        self.assertEqual(dlg._trace_idx, idx0 + 5)
        self.assertIn("TRACE:", dlg.lbl_status.text())
        dlg.toggle_trace(False)
        self.assertIsNone(dlg._trace_marker)



    def test_diffeq_rk4_and_dialog(self):
        import math, os
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PySide6.QtWidgets import QApplication
        from core.hp48_plot import sample_diffeq, sample_slope_field
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog

        xs, ys = sample_diffeq("-Y", 0.0, 2.0, x0=0.0, y0=1.0, steps=200)
        self.assertAlmostEqual(xs[-1], 2.0, places=5)
        self.assertAlmostEqual(ys[-1], math.exp(-2.0), places=5)
        segs = sample_slope_field("-Y", -2.0, 2.0, -2.0, 2.0, nx=4, ny=4)
        self.assertGreater(len(segs), 10)

        QApplication.instance() or QApplication([])
        dlg = HP48PlotDialog(expr="", angle_mode="RAD")
        dlg.cb_type.setCurrentText("DIFFEQ")
        self.assertEqual(dlg.ed_expr.text(), "-Y")
        self.assertEqual(dlg.ed_expr2.text(), "0, 1")
        dlg.draw_plot()

    def test_conic_truth_bar_core_and_dialog(self):
        from core.hp48_plot import sample_conic_grid, sample_truth_grid, sample_bar

        xs_c, ys_c, gz = sample_conic_grid("X^2 + Y^2 = 4", -2.0, 2.0, -2.0, 2.0, nx=5, ny=5)
        self.assertEqual(len(xs_c), 5)
        self.assertEqual(len(ys_c), 5)
        # Centro (0, 0) -> 0 - 4 = -4; borde (2, 0) -> 4 - 4 = 0
        self.assertAlmostEqual(gz[2][2], -4.0, places=5)
        self.assertAlmostEqual(gz[2][4], 0.0, places=5)

        xs_t, ys_t, gm = sample_truth_grid("Y > X^2 - 1", -2.0, 2.0, -2.0, 2.0, nx=5, ny=5)
        self.assertEqual(gm[4][2], 1)  # (0, 2): 2 > -1
        self.assertEqual(gm[0][2], 0)  # (0, -2): -2 > -1 es False

        bx, by = sample_bar([10, 20, 15])
        self.assertEqual(bx, [1.0, 2.0, 3.0])
        self.assertEqual(by, [10.0, 20.0, 15.0])

        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog
        dlg = HP48PlotDialog("X^2 - 4", "RAD")
        for ptype in ("CONIC", "TRUTH", "BAR"):
            dlg.cb_type.setCurrentText(ptype)
            dlg.draw_plot()
            self.assertNotIn("Error", dlg.lbl_status.text())
        dlg.close()


    def test_slopefield_and_3d_plots(self):
        from core.hp48_plot import (
            sample_surface_grid,
            sample_y_slice,
            sample_gridmap,
            sample_parametric_surface,
        )

        sx, sy, sz = sample_surface_grid("X^2 + Y^2", -1.0, 1.0, -1.0, 1.0, nx=5, ny=5)
        self.assertAlmostEqual(sz[2][2], 0.0, places=5)
        self.assertAlmostEqual(sz[4][4], 2.0, places=5)

        slices = sample_y_slice("X + Y", -1.0, 1.0, 0.0, 2.0, num_slices=3, num_points=5)
        self.assertEqual(len(slices), 3)
        self.assertAlmostEqual(slices[1][0], 1.0, places=5)

        ulines, vlines = sample_gridmap("X^2 - Y^2", "2 * X * Y", -1.0, 1.0, -1.0, 1.0, nu=4, nv=4, samples=5)
        self.assertEqual(len(ulines), 4)
        self.assertEqual(len(vlines), 4)

        px, py, pz = sample_parametric_surface("COS(U)", "SIN(U)", "V", 0.0, 3.14, 0.0, 1.0, nu=5, nv=4)
        self.assertEqual(len(px), 4)
        self.assertEqual(len(px[0]), 5)

        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog
        dlg = HP48PlotDialog("X^2 - 4", "RAD")
        for ptype in (
            "SLOPEFIELD",
            "WIREFRAME",
            "PS-CONTOUR",
            "Y-SLICE",
            "GRIDMAP",
            "PARAMETRIC-SURFACE",
        ):
            dlg.cb_type.setCurrentText(ptype)
            dlg.draw_plot()
            self.assertNotIn("Error", dlg.lbl_status.text())
        dlg.close()

    def test_advanced_plot_options_zoom_res_vpar_and_superpose(self):
        from core.hp48_plot import zoom_range
        from PySide6.QtWidgets import QApplication
        _app = QApplication.instance() or QApplication([])
        from gui.hp48_plot_dialog import HP48PlotDialog

        nx0, nx1 = zoom_range(-10.0, 10.0, 0.5)
        self.assertAlmostEqual(nx0, -5.0)
        self.assertAlmostEqual(nx1, 5.0)
        ox0, ox1 = zoom_range(-5.0, 5.0, 2.0, center=2.0)
        self.assertAlmostEqual(ox0, -8.0)
        self.assertAlmostEqual(ox1, 12.0)

        dlg = HP48PlotDialog("X^2 - 4", "RAD")
        dlg.cb_res.setCurrentText("200")
        dlg.draw_plot()
        dlg.zoom_in()
        self.assertAlmostEqual(float(dlg.ed_xmin.text()), -5.0, places=4)
        self.assertAlmostEqual(float(dlg.ed_xmax.text()), 5.0, places=4)
        dlg.zoom_out()
        self.assertAlmostEqual(float(dlg.ed_xmin.text()), -10.0, places=4)
        dlg.chk_superpose.setChecked(True)
        dlg.ed_expr.setText("2*X")
        dlg.draw_plot()
        self.assertGreaterEqual(len(dlg.ax.lines), 2)

        dlg.cb_type.setCurrentText("WIREFRAME")
        dlg.chk_shade3d.setChecked(True)
        dlg.ed_elev.setText("45")
        dlg.ed_azim.setText("30")
        dlg.draw_plot()
        self.assertNotIn("Error", dlg.lbl_status.text())
        dlg.zoom_std()
        dlg.close()


if __name__ == "__main__":
    unittest.main()
