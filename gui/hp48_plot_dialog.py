"""Dialogo de graficacion 2D (PLOT) para HP-48GX con Matplotlib (capa gui)."""

import math
from typing import List, Optional

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
import numpy as np
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from core.hp48_plot import find_extrema, find_roots, sample_function, sample_conic_grid, sample_truth_grid, sample_bar, sample_surface_grid, sample_y_slice, sample_gridmap, sample_parametric_surface, zoom_range
from core.hp48_plot import parse_plot_bound
from core.hp48_plot import default_plot_range


from core.hp48_plot import get_plot_template, sample_histogram, sample_parametric, sample_polar, sample_diffeq, sample_scatter, sample_slope_field


class HP48PlotDialog(QDialog):
    """Graficador 2D estilo LCD HP-48GX con calculo de raices y extremos."""

    def __init__(self, expr: str = "", angle_mode: str = "RAD", parent=None, scatter_data=None):
        super().__init__(parent)
        self.setWindowTitle("HP-48GX PLOT 2D")
        self.setMinimumSize(520, 420)
        self.result_roots: Optional[List[float]] = None
        self._last_roots: List[float] = []
        self.scatter_data = scatter_data
        self._trace_xs: List[float] = []
        self._trace_ys: List[float] = []
        self._trace_idx: int = 0
        self._trace_marker = None
        self._has_drawn = False

        root = QVBoxLayout(self)

        top = QHBoxLayout()
        self.lbl_expr1 = QLabel("f(X) =", self)
        top.addWidget(self.lbl_expr1)
        self.ed_expr = QLineEdit(expr or "X^2 - 4", self)
        self.ed_expr.setPlaceholderText("Ej: SIN(X), X^2 - 4, EXP(-X^2)")
        top.addWidget(self.ed_expr, stretch=3)

        top.addWidget(QLabel("Xmin:", self))
        xmin0, xmax0 = default_plot_range(expr, angle_mode)
        s_xmin0 = str(int(xmin0)) if xmin0.is_integer() else str(xmin0)
        s_xmax0 = str(int(xmax0)) if xmax0.is_integer() else str(xmax0)
        self.ed_xmin = QLineEdit(s_xmin0, self)
        self.ed_xmin.setMaximumWidth(64)
        top.addWidget(self.ed_xmin)

        top.addWidget(QLabel("Xmax:", self))
        self.ed_xmax = QLineEdit(s_xmax0, self)
        self.ed_xmax.setMaximumWidth(64)
        top.addWidget(self.ed_xmax)

        self.cb_mode = QComboBox(self)
        self.cb_mode.addItems(["RAD", "DEG", "GRAD"])
        idx = self.cb_mode.findText(angle_mode if angle_mode in ("RAD", "DEG", "GRAD") else "RAD")
        if idx >= 0:
            self.cb_mode.setCurrentIndex(idx)
        self.cb_mode.currentTextChanged.connect(self._on_mode_changed)
        self.cb_type = QComboBox(self)
        self.cb_type.addItems(["FUNCTION", "POLAR", "PARAMETRIC", "DIFFEQ", "SLOPEFIELD", "CONIC", "TRUTH", "BAR", "SCATTER", "HISTOGRAM", "WIREFRAME", "PS-CONTOUR", "Y-SLICE", "GRIDMAP", "PARAMETRIC-SURFACE"])
        self.cb_type.currentTextChanged.connect(self._on_type_changed)
        top.addWidget(self.cb_type)
        top.addWidget(self.cb_mode)
        root.addLayout(top)

        top2 = QHBoxLayout()
        top2.addWidget(QLabel("g(X) / Y(T):", self))
        self.ed_expr2 = QLineEdit("", self)
        self.ed_expr2.setPlaceholderText("Opcional: segunda funcion (ISECT) o Y(T) (PARAMETRIC)")
        top2.addWidget(self.ed_expr2)
        root.addLayout(top2)

        opts = QHBoxLayout()
        opts.addWidget(QLabel("INDEP:", self))
        self.ed_indep = QLineEdit("X", self)
        self.ed_indep.setMaximumWidth(42)
        opts.addWidget(self.ed_indep)

        opts.addWidget(QLabel("Ymin:", self))
        self.ed_ymin = QLineEdit("", self)
        self.ed_ymin.setPlaceholderText("auto")
        self.ed_ymin.setMaximumWidth(58)
        opts.addWidget(self.ed_ymin)

        opts.addWidget(QLabel("Ymax:", self))
        self.ed_ymax = QLineEdit("", self)
        self.ed_ymax.setPlaceholderText("auto")
        self.ed_ymax.setMaximumWidth(58)
        opts.addWidget(self.ed_ymax)

        self.chk_autoscale = QCheckBox("Autoscale", self)
        self.chk_autoscale.setChecked(True)
        opts.addWidget(self.chk_autoscale)

        self.chk_axes = QCheckBox("Axes", self)
        self.chk_axes.setChecked(True)
        opts.addWidget(self.chk_axes)

        self.chk_connect = QCheckBox("Connect", self)
        self.chk_connect.setChecked(True)
        opts.addWidget(self.chk_connect)
        opts.addStretch(1)
        root.addLayout(opts)

        adv = QHBoxLayout()
        adv.addWidget(QLabel("RES:", self))
        self.cb_res = QComboBox(self)
        self.cb_res.addItems(["100", "200", "400", "800"])
        self.cb_res.setCurrentText("400")
        adv.addWidget(self.cb_res)

        adv.addWidget(QLabel("Elev:", self))
        self.ed_elev = QLineEdit("30", self)
        self.ed_elev.setMaximumWidth(42)
        adv.addWidget(self.ed_elev)

        adv.addWidget(QLabel("Azim:", self))
        self.ed_azim = QLineEdit("-60", self)
        self.ed_azim.setMaximumWidth(42)
        adv.addWidget(self.ed_azim)

        self.chk_superpose = QCheckBox("Superpose", self)
        self.chk_superpose.setChecked(False)
        adv.addWidget(self.chk_superpose)

        self.chk_shade3d = QCheckBox("Shade 3D", self)
        self.chk_shade3d.setChecked(False)
        adv.addWidget(self.chk_shade3d)

        self.btn_zin = QPushButton("Z-IN", self)
        self.btn_zout = QPushButton("Z-OUT", self)
        self.btn_zauto = QPushButton("Z-AUTO", self)
        self.btn_zstd = QPushButton("Z-STD", self)
        for zb in (self.btn_zin, self.btn_zout, self.btn_zauto, self.btn_zstd):
            adv.addWidget(zb)
        adv.addStretch(1)
        root.addLayout(adv)

        self.figure = Figure(figsize=(5.2, 3.2), dpi=100, facecolor="#9AA78A")
        self.canvas = FigureCanvas(self.figure)
        self.ax = self.figure.add_subplot(111)
        root.addWidget(self.canvas, stretch=1)

        self.lbl_status = QLabel("Listo.", self)
        self.lbl_status.setStyleSheet("font-family: 'Lucida Console', monospace; font-size: 11px;")
        root.addWidget(self.lbl_status)

        btns = QHBoxLayout()
        self.btn_draw = QPushButton("DRAW", self)
        self.btn_roots = QPushButton("ROOTS", self)
        self.btn_area = QPushButton("AREA", self)
        self.btn_slope = QPushButton("SLOPE", self)
        self.btn_isect = QPushButton("ISECT", self)
        self.btn_trace = QPushButton("TRACE", self)
        self.btn_trace.setCheckable(True)
        self.btn_enter = QPushButton("ENTER (Apilar raices)", self)
        self.btn_close = QPushButton("Cerrar", self)
        btns.addWidget(self.btn_draw)
        btns.addWidget(self.btn_roots)
        btns.addWidget(self.btn_area)
        btns.addWidget(self.btn_slope)
        btns.addWidget(self.btn_isect)
        btns.addWidget(self.btn_trace)
        btns.addStretch(1)
        btns.addWidget(self.btn_enter)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

        self.btn_draw.clicked.connect(self.draw_plot)
        self.btn_zin.clicked.connect(self.zoom_in)
        self.btn_zout.clicked.connect(self.zoom_out)
        self.btn_zauto.clicked.connect(self.zoom_auto)
        self.btn_zstd.clicked.connect(self.zoom_std)
        self.btn_roots.clicked.connect(self.compute_roots)
        self.btn_area.clicked.connect(self.compute_area)
        self.btn_slope.clicked.connect(self.compute_slope)
        self.btn_isect.clicked.connect(self.compute_isect)
        self.btn_trace.clicked.connect(self.toggle_trace)
        self.canvas.mpl_connect("button_press_event", self._on_canvas_click)
        self.btn_enter.clicked.connect(self._on_accept)
        self.btn_close.clicked.connect(self.reject)
        self.ed_expr.returnPressed.connect(self.draw_plot)

        self.draw_plot()

    def _on_type_changed(self, new_type: str) -> None:
        mode = self.cb_mode.currentText() if hasattr(self, "cb_mode") else "RAD"
        tpl = get_plot_template(new_type, mode)
        self.lbl_expr1.setText(tpl["label"])
        if hasattr(self, "ed_indep"):
            self.ed_indep.setText("T" if new_type in ("POLAR", "PARAMETRIC") else "X")
        defaults = {"", "X^2 - 4", "1 + COS(T)", "COS(T)", "-Y", "X - Y", "X^2/9 + Y^2/4 = 1", "Y > X^2 - 2", "2, 5, 3, 7, 4", "SIN(SQRT(X^2 + Y^2))", "X^2 - Y^2", "SIN(X) * COS(Y)", "COS(U) * SIN(V)"}
        if self.ed_expr.text().strip() in defaults:
            self.ed_expr.setText(tpl["expr"])
        if self.ed_expr2.text().strip() in {"", "SIN(T)", "0, 1"}:
            self.ed_expr2.setText(tpl["expr2"])
        xmin, xmax = tpl["xmin"], tpl["xmax"]
        self.ed_xmin.setText(str(int(xmin)) if float(xmin).is_integer() else f"{xmin:.6g}")
        self.ed_xmax.setText(str(int(xmax)) if float(xmax).is_integer() else f"{xmax:.6g}")

    def _on_mode_changed(self, new_mode: str) -> None:
        cur_pair = (self.ed_xmin.text().strip(), self.ed_xmax.text().strip())
        if cur_pair in {("-10", "10"), ("-360", "360"), ("-400", "400")}:
            nx0, nx1 = default_plot_range(self.ed_expr.text(), new_mode)
            self.ed_xmin.setText(str(int(nx0)) if nx0.is_integer() else str(nx0))
            self.ed_xmax.setText(str(int(nx1)) if nx1.is_integer() else str(nx1))
        self.draw_plot()

    def _uses_pi_bounds(self) -> bool:
        txt = (self.ed_xmin.text() + " " + self.ed_xmax.text()).upper()
        return "PI" in txt or "\u03c0" in txt or "\u03a0" in txt

    def _params(self):
        expr = self.ed_expr.text().strip()
        xmin = parse_plot_bound(self.ed_xmin.text())
        xmax = parse_plot_bound(self.ed_xmax.text())
        mode = self.cb_mode.currentText()
        return expr, xmin, xmax, mode

    def draw_plot(self):
        if self._uses_pi_bounds() and self.cb_mode.currentText() != "RAD":
            self.cb_mode.blockSignals(True)
            self.cb_mode.setCurrentText("RAD")
            self.cb_mode.blockSignals(False)
        try:
            expr, xmin, xmax, mode = self._params()
            res_n = int(self.cb_res.currentText()) if hasattr(self, "cb_res") else 400
            n2d = max(31, min(101, res_n // 5))
            n3d = max(15, min(61, res_n // 12))
            np3 = max(15, min(45, res_n // 15))
            ptype = self.cb_type.currentText() if hasattr(self, "cb_type") else "FUNCTION"
            if ptype == "SCATTER" and self.scatter_data is not None:
                xs, ys = sample_scatter(self.scatter_data)
            elif ptype == "HISTOGRAM" and self.scatter_data is not None:
                width = max(1e-6, (xmax - xmin) / 6.0)
                xs, ys = sample_histogram(self.scatter_data, xmin, width, 6)
            elif ptype == "POLAR":
                xs, ys = sample_polar(expr, xmin, xmax, num_points=res_n, angle_mode=mode)
            elif ptype == "PARAMETRIC":
                expr2 = self.ed_expr2.text().strip() or "SIN(T)"
                xs, ys = sample_parametric(expr, expr2, xmin, xmax, num_points=res_n, angle_mode=mode)
            elif ptype == "DIFFEQ":
                raw_ic = self.ed_expr2.text().strip()
                x0, y0 = 0.0, 1.0
                if "," in raw_ic:
                    p0, p1 = raw_ic.split(",", 1)
                    x0, y0 = float(p0.strip()), float(p1.strip())
                xs, ys = sample_diffeq(expr, xmin, xmax, x0=x0, y0=y0, steps=200, angle_mode=mode)
            elif ptype == "CONIC":
                ymin_b, ymax_b = xmin, xmax
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    ymin_b = parse_plot_bound(self.ed_ymin.text())
                    ymax_b = parse_plot_bound(self.ed_ymax.text())
                grid_xs, grid_ys, grid_z = sample_conic_grid(
                    expr, xmin, xmax, ymin_b, ymax_b, nx=n2d, ny=n2d, angle_mode=mode
                )
                xs, ys = [], []
            elif ptype == "TRUTH":
                ymin_b, ymax_b = xmin, xmax
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    ymin_b = parse_plot_bound(self.ed_ymin.text())
                    ymax_b = parse_plot_bound(self.ed_ymax.text())
                grid_xs, grid_ys, grid_mask = sample_truth_grid(
                    expr, xmin, xmax, ymin_b, ymax_b, nx=n2d, ny=n2d, angle_mode=mode
                )
                xs, ys = [], []
            elif ptype == "SLOPEFIELD":
                ymin_b, ymax_b = xmin, xmax
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    ymin_b = parse_plot_bound(self.ed_ymin.text())
                    ymax_b = parse_plot_bound(self.ed_ymax.text())
                sf_segs = sample_slope_field(expr, xmin, xmax, ymin_b, ymax_b, angle_mode=mode)
                xs, ys = [], []
            elif ptype == "BAR":
                if self.scatter_data is not None:
                    xs, ys = sample_bar(self.scatter_data)
                else:
                    try:
                        xs, ys = sample_bar(expr)
                    except ValueError:
                        xs, ys = sample_bar(get_plot_template("BAR", mode)["expr"])
            elif ptype in ("WIREFRAME", "PS-CONTOUR"):
                ymin_b, ymax_b = xmin, xmax
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    ymin_b = parse_plot_bound(self.ed_ymin.text())
                    ymax_b = parse_plot_bound(self.ed_ymax.text())
                grid_xs, grid_ys, grid_z = sample_surface_grid(
                    expr, xmin, xmax, ymin_b, ymax_b, nx=n3d, ny=n3d, angle_mode=mode
                )
                xs, ys = [], []
            elif ptype == "Y-SLICE":
                ymin_b, ymax_b = xmin, xmax
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    ymin_b = parse_plot_bound(self.ed_ymin.text())
                    ymax_b = parse_plot_bound(self.ed_ymax.text())
                slice_data = sample_y_slice(expr, xmin, xmax, ymin_b, ymax_b, num_slices=7, num_points=81, angle_mode=mode)
                xs, ys = [], []
            elif ptype == "GRIDMAP":
                ymin_b, ymax_b = xmin, xmax
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    ymin_b = parse_plot_bound(self.ed_ymin.text())
                    ymax_b = parse_plot_bound(self.ed_ymax.text())
                expr_v = self.ed_expr2.text().strip() or "2 * X * Y"
                gm_u_lines, gm_v_lines = sample_gridmap(expr, expr_v, xmin, xmax, ymin_b, ymax_b, angle_mode=mode)
                xs, ys = [], []
            elif ptype == "PARAMETRIC-SURFACE":
                raw2 = self.ed_expr2.text().strip() or "SIN(U) * SIN(V) ; COS(V)"
                if ";" in raw2:
                    ey, ez = [s.strip() for s in raw2.split(";", 1)]
                else:
                    ey, ez = raw2, "U + V"
                vmin_b, vmax_b = 0.0, 3.14159265
                if hasattr(self, "ed_ymin") and self.ed_ymin.text().strip() and self.ed_ymax.text().strip():
                    vmin_b = parse_plot_bound(self.ed_ymin.text())
                    vmax_b = parse_plot_bound(self.ed_ymax.text())
                px_grid, py_grid, pz_grid = sample_parametric_surface(
                    expr, ey, ez, xmin, xmax, vmin_b, vmax_b, nu=np3, nv=np3, angle_mode=mode
                )
                xs, ys = [], []
            else:
                xs, ys = sample_function(expr, xmin, xmax, num_points=res_n, angle_mode=mode)
        except Exception as exc:
            self.lbl_status.setText(f"Error: {exc}")
            return

        self._last_roots = []
        self._trace_xs = list(xs)
        self._trace_ys = list(ys)
        self._trace_marker = None
        ptype_draw = self.cb_type.currentText() if hasattr(self, "cb_type") else "FUNCTION"
        is_3d = ptype_draw in ("WIREFRAME", "PARAMETRIC-SURFACE")
        was_3d = getattr(self.ax, "name", "") == "3d"
        if is_3d != was_3d or is_3d:
            self.figure.clear()
            if is_3d:
                self.ax = self.figure.add_subplot(111, projection="3d")
            else:
                self.ax = self.figure.add_subplot(111)
        else:
            self.ax.clear()
        self.ax.set_facecolor("#b7c4a1")
        if not is_3d:
            self.ax.axhline(0.0, color="#4b5740", linewidth=0.9)
            self.ax.axvline(0.0, color="#4b5740", linewidth=0.9)
            self.ax.grid(True, color="#8fa07a", linestyle=":", linewidth=0.7)
        if ptype_draw == "DIFFEQ" and xs and ys:
            y_lo = min(ys)
            y_hi = max(ys)
            if abs(y_hi - y_lo) < 1e-6:
                y_lo -= 1.0
                y_hi += 1.0
            for x1, x2, y1, y2 in sample_slope_field(expr, xmin, xmax, y_lo, y_hi, angle_mode=mode):
                self.ax.plot([x1, x2], [y1, y2], color="#6f7d60", linewidth=0.8)
        if ptype_draw == "SLOPEFIELD":
            for x1, x2, y1, y2 in sf_segs:
                self.ax.plot([x1, x2], [y1, y2], color="#1f2618", linewidth=1.0)
            self.ax.set_ylim(ymin_b, ymax_b)
        elif ptype_draw == "WIREFRAME":
            X_m, Y_m = np.meshgrid(grid_xs, grid_ys)
            Z_m = np.array(grid_z, dtype=float)
            if hasattr(self, "chk_shade3d") and self.chk_shade3d.isChecked():
                self.ax.plot_surface(X_m, Y_m, Z_m, cmap="YlGn", edgecolor="#1f2618", linewidth=0.3, alpha=0.9)
            else:
                self.ax.plot_wireframe(X_m, Y_m, Z_m, color="#1f2618", linewidth=0.8)
            self._apply_3d_view()
        elif ptype_draw == "PS-CONTOUR":
            self.ax.contourf(grid_xs, grid_ys, grid_z, levels=12, cmap="YlGn", alpha=0.7)
            self.ax.contour(grid_xs, grid_ys, grid_z, levels=12, colors=["#1f2618"], linewidths=0.7)
            self.ax.set_ylim(grid_ys[0], grid_ys[-1])
        elif ptype_draw == "Y-SLICE":
            for idx_s, (yv, s_xs, s_zs) in enumerate(slice_data):
                offset = idx_s * 0.4
                self.ax.plot(s_xs, [z + offset if np.isfinite(z) else float("nan") for z in s_zs], color="#1f2618", linewidth=1.1)
        elif ptype_draw == "GRIDMAP":
            for us, vs in gm_u_lines:
                self.ax.plot(us, vs, color="#1f2618", linewidth=0.9)
            for us, vs in gm_v_lines:
                self.ax.plot(us, vs, color="#4b5740", linewidth=0.9)
        elif ptype_draw == "PARAMETRIC-SURFACE":
            Xp, Yp, Zp = np.array(px_grid, dtype=float), np.array(py_grid, dtype=float), np.array(pz_grid, dtype=float)
            if hasattr(self, "chk_shade3d") and self.chk_shade3d.isChecked():
                self.ax.plot_surface(Xp, Yp, Zp, cmap="YlGn", edgecolor="#1f2618", linewidth=0.3, alpha=0.9)
            else:
                self.ax.plot_wireframe(Xp, Yp, Zp, color="#1f2618", linewidth=0.7)
            self._apply_3d_view()
        elif ptype_draw == "CONIC":
            self.ax.contour(grid_xs, grid_ys, grid_z, levels=[0.0], colors=["#1f2618"], linewidths=1.8)
            self.ax.set_ylim(grid_ys[0], grid_ys[-1])
        elif ptype_draw == "TRUTH":
            self.ax.contourf(grid_xs, grid_ys, grid_mask, levels=[0.5, 1.5], colors=["#4b5740"], alpha=0.55)
            self.ax.set_ylim(grid_ys[0], grid_ys[-1])
        elif ptype_draw == "BAR" and xs and ys:
            self.ax.bar(xs, ys, width=0.7, color="#4b5740", edgecolor="#1f2618")
        elif ptype_draw == "HISTOGRAM" and xs and ys:
            w_bar = max(1e-6, (xmax - xmin) / max(1, len(xs)) * 0.85)
            self.ax.bar(xs, ys, width=w_bar, color="#4b5740", edgecolor="#1f2618")
        elif ptype_draw == "SCATTER" or (hasattr(self, "chk_connect") and not self.chk_connect.isChecked()):
            self.ax.plot(xs, ys, "o", markersize=3.5, color="#1f2618")
        else:
            self.ax.plot(xs, ys, color="#1f2618", linewidth=1.8)
        if ptype_draw == "BAR" and xs:
            self.ax.set_xlim(0.2, len(xs) + 0.8)
        elif ptype_draw not in ("GRIDMAP", "WIREFRAME", "PARAMETRIC-SURFACE"):
            self.ax.set_xlim(xmin, xmax)
        if hasattr(self, "chk_axes") and not self.chk_axes.isChecked():
            self.ax.axis("off")
        else:
            self.ax.axis("on")
        if not is_3d and hasattr(self, "chk_autoscale") and not self.chk_autoscale.isChecked():
            try:
                ymin_t = self.ed_ymin.text().strip()
                ymax_t = self.ed_ymax.text().strip()
                if ymin_t and ymax_t:
                    self.ax.set_ylim(parse_plot_bound(ymin_t), parse_plot_bound(ymax_t))
            except Exception:
                pass
        self.ax.tick_params(colors="#1f2618", labelsize=8)

        if ptype_draw in ("SLOPEFIELD", "CONIC", "TRUTH", "WIREFRAME", "PS-CONTOUR", "Y-SLICE", "GRIDMAP", "PARAMETRIC-SURFACE"):
            self.lbl_status.setText(f"{ptype_draw}: {expr} [{mode}]")
        else:
            ext = find_extrema(xs, ys)
            if ext is not None:
                self.lbl_status.setText(
                    f"f(X)={expr} [{mode}] | min={ext['y_min']:.4g} | max={ext['y_max']:.4g}"
                )
            else:
                self.lbl_status.setText(f"Sin valores finitos en [{xmin}, {xmax}]")
        self.figure.tight_layout(pad=0.8)
        if hasattr(self, "btn_trace") and self.btn_trace.isChecked():
            self._update_trace_marker(draw=False)
        self._has_drawn = True
        self.canvas.draw_idle()

    def compute_area(self):
        expr, xmin, xmax, mode = self._params()
        try:
            a = numeric_area(expr, xmin, xmax, angle_mode=mode)
            self.lbl_status.setText(f"AREA [{xmin:g}, {xmax:g}] = {a:.6g}")
        except Exception as exc:
            self.lbl_status.setText(f"Error AREA: {exc}")

    def compute_slope(self):
        expr, xmin, xmax, mode = self._params()
        xm = 0.5 * (xmin + xmax)
        try:
            m = numeric_slope(expr, xm, angle_mode=mode)
            self.lbl_status.setText(f"SLOPE en X={xm:g}: {m:.6g}")
        except Exception as exc:
            self.lbl_status.setText(f"Error SLOPE: {exc}")

    def compute_isect(self):
        expr, xmin, xmax, mode = self._params()
        expr2 = self.ed_expr2.text().strip()
        if not expr2:
            self.lbl_status.setText("Ingresa g(X) para calcular ISECT.")
            return
        try:
            pts = find_intersections(expr, expr2, xmin, xmax, angle_mode=mode)
            self._last_roots = pts
            if pts:
                s = ", ".join(f"{r:.4g}" for r in pts[:6])
                self.lbl_status.setText(f"ISECT: {s}")
            else:
                self.lbl_status.setText("Sin intersecciones en el rango.")
        except Exception as exc:
            self.lbl_status.setText(f"Error ISECT: {exc}")

    def compute_roots(self):
        self.draw_plot()
        try:
            expr, xmin, xmax, mode = self._params()
            roots = find_roots(expr, xmin, xmax, num_samples=400, angle_mode=mode)
        except Exception as exc:
            self.lbl_status.setText(f"Error en raices: {exc}")
            return

        self._last_roots = roots
        if roots:
            self.ax.plot(roots, [0.0] * len(roots), "o", color="#9e2a2b", markersize=6)
            self.canvas.draw_idle()
            txt = ", ".join(f"{r:.4g}" for r in roots[:6])
            extra = "..." if len(roots) > 6 else ""
            self.lbl_status.setText(f"Raices ({len(roots)}): {txt}{extra}")
        else:
            self.lbl_status.setText(f"Sin raices reales en [{xmin}, {xmax}]")

    def _on_accept(self):
        if not self._last_roots:
            self.compute_roots()
        self.result_roots = list(self._last_roots)
        self.accept()

    def toggle_trace(self, checked=None):
        if checked is not None:
            self.btn_trace.setChecked(bool(checked))
        if self.btn_trace.isChecked():
            if not self._trace_xs:
                self.draw_plot()
            self._trace_idx = max(0, min(self._trace_idx, len(self._trace_xs) - 1))
            self._update_trace_marker(draw=True)
        else:
            if self._trace_marker is not None:
                try:
                    self._trace_marker.remove()
                except Exception:
                    pass
                self._trace_marker = None
                self.canvas.draw_idle()

    def trace_step(self, delta: int):
        if not self._trace_xs:
            return
        n = len(self._trace_xs)
        idx = max(0, min(n - 1, self._trace_idx + int(delta)))
        import math
        step_dir = 1 if delta >= 0 else -1
        while 0 <= idx < n and (
            math.isnan(self._trace_xs[idx]) or math.isnan(self._trace_ys[idx])
        ):
            idx += step_dir
        if 0 <= idx < n:
            self._trace_idx = idx
            self._update_trace_marker(draw=True)

    def _update_trace_marker(self, draw: bool = True):
        if not self._trace_xs:
            return
        import math
        n = len(self._trace_xs)
        idx = max(0, min(n - 1, self._trace_idx))
        if math.isnan(self._trace_xs[idx]) or math.isnan(self._trace_ys[idx]):
            for i in range(n):
                if not math.isnan(self._trace_xs[i]) and not math.isnan(self._trace_ys[i]):
                    idx = i
                    break
            else:
                return
        self._trace_idx = idx
        xv, yv = self._trace_xs[idx], self._trace_ys[idx]
        if self._trace_marker is not None:
            try:
                self._trace_marker.remove()
            except Exception:
                pass
        (self._trace_marker,) = self.ax.plot([xv], [yv], marker="+", markersize=11, markeredgewidth=2.0, color="#8b0000")
        self.lbl_status.setText(f"TRACE: X={xv:.6g} | Y={yv:.6g}")
        if draw:
            self.canvas.draw_idle()

    def _on_canvas_click(self, event):
        if not (hasattr(self, "btn_trace") and self.btn_trace.isChecked()):
            return
        if event.xdata is None or not self._trace_xs:
            return
        import math
        best_i = None
        best_d = float("inf")
        for i, (xv, yv) in enumerate(zip(self._trace_xs, self._trace_ys)):
            if math.isnan(xv) or math.isnan(yv):
                continue
            d = abs(xv - event.xdata)
            if d < best_d:
                best_d = d
                best_i = i
        if best_i is not None:
            self._trace_idx = best_i
            self._update_trace_marker(draw=True)

    def keyPressEvent(self, event):
        if hasattr(self, "btn_trace") and self.btn_trace.isChecked():
            if event.key() == Qt.Key.Key_Left:
                self.trace_step(-1)
                return
            if event.key() == Qt.Key.Key_Right:
                self.trace_step(1)
                return
        super().keyPressEvent(event)


    def _apply_3d_view(self):
        try:
            elev = float(self.ed_elev.text().strip()) if hasattr(self, "ed_elev") and self.ed_elev.text().strip() else 30.0
        except Exception:
            elev = 30.0
        try:
            azim = float(self.ed_azim.text().strip()) if hasattr(self, "ed_azim") and self.ed_azim.text().strip() else -60.0
        except Exception:
            azim = -60.0
        if hasattr(self.ax, "view_init"):
            self.ax.view_init(elev=elev, azim=azim)

    def _zoom_by(self, factor: float):
        try:
            _, xmin, xmax, _ = self._params()
        except Exception:
            return
        center_x = None
        center_y = None
        if hasattr(self, "btn_trace") and self.btn_trace.isChecked() and self._trace_xs:
            import math
            idx = max(0, min(self._trace_idx, len(self._trace_xs) - 1))
            if not math.isnan(self._trace_xs[idx]) and not math.isnan(self._trace_ys[idx]):
                center_x = self._trace_xs[idx]
                center_y = self._trace_ys[idx]
        nx0, nx1 = zoom_range(xmin, xmax, factor, center=center_x)
        self.ed_xmin.setText(f"{nx0:.6g}")
        self.ed_xmax.setText(f"{nx1:.6g}")
        if (
            hasattr(self, "chk_autoscale")
            and not self.chk_autoscale.isChecked()
            and self.ed_ymin.text().strip()
            and self.ed_ymax.text().strip()
        ):
            try:
                y0 = parse_plot_bound(self.ed_ymin.text())
                y1 = parse_plot_bound(self.ed_ymax.text())
                ny0, ny1 = zoom_range(y0, y1, factor, center=center_y)
                self.ed_ymin.setText(f"{ny0:.6g}")
                self.ed_ymax.setText(f"{ny1:.6g}")
            except Exception:
                pass
        self.draw_plot()

    def zoom_in(self):
        self._zoom_by(0.5)

    def zoom_out(self):
        self._zoom_by(2.0)

    def zoom_auto(self):
        if hasattr(self, "chk_autoscale"):
            self.chk_autoscale.setChecked(True)
        self.draw_plot()

    def zoom_std(self):
        ptype = self.cb_type.currentText() if hasattr(self, "cb_type") else "FUNCTION"
        mode = self.cb_mode.currentText() if hasattr(self, "cb_mode") else "RAD"
        tpl = get_plot_template(ptype, mode)
        xmin, xmax = tpl["xmin"], tpl["xmax"]
        self.ed_xmin.setText(str(int(xmin)) if float(xmin).is_integer() else f"{xmin:.6g}")
        self.ed_xmax.setText(str(int(xmax)) if float(xmax).is_integer() else f"{xmax:.6g}")
        if hasattr(self, "ed_ymin"):
            self.ed_ymin.setText("")
        if hasattr(self, "ed_ymax"):
            self.ed_ymax.setText("")
        if hasattr(self, "chk_autoscale"):
            self.chk_autoscale.setChecked(True)
        self.draw_plot()
