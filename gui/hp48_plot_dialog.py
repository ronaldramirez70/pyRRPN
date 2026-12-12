"""Dialogo de graficacion 2D (PLOT) para HP-48GX con Matplotlib (capa gui)."""

import math
from typing import List, Optional

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from core.hp48_plot import find_extrema, find_roots, sample_function
from core.hp48_plot import parse_plot_bound
from core.hp48_plot import default_plot_range


class HP48PlotDialog(QDialog):
    """Graficador 2D estilo LCD HP-48GX con calculo de raices y extremos."""

    def __init__(self, expr: str = "", angle_mode: str = "RAD", parent=None):
        super().__init__(parent)
        self.setWindowTitle("HP-48GX PLOT 2D")
        self.setMinimumSize(520, 420)
        self.result_roots: Optional[List[float]] = None
        self._last_roots: List[float] = []

        root = QVBoxLayout(self)

        top = QHBoxLayout()
        top.addWidget(QLabel("f(X) =", self))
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
        top.addWidget(self.cb_mode)
        root.addLayout(top)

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
        self.btn_enter = QPushButton("ENTER (Apilar raices)", self)
        self.btn_close = QPushButton("Cerrar", self)
        btns.addWidget(self.btn_draw)
        btns.addWidget(self.btn_roots)
        btns.addStretch(1)
        btns.addWidget(self.btn_enter)
        btns.addWidget(self.btn_close)
        root.addLayout(btns)

        self.btn_draw.clicked.connect(self.draw_plot)
        self.btn_roots.clicked.connect(self.compute_roots)
        self.btn_enter.clicked.connect(self._on_accept)
        self.btn_close.clicked.connect(self.reject)
        self.ed_expr.returnPressed.connect(self.draw_plot)

        self.draw_plot()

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
            xs, ys = sample_function(expr, xmin, xmax, num_points=400, angle_mode=mode)
        except Exception as exc:
            self.lbl_status.setText(f"Error: {exc}")
            return

        self._last_roots = []
        self.ax.clear()
        self.ax.set_facecolor("#b7c4a1")
        self.ax.axhline(0.0, color="#4b5740", linewidth=0.9)
        self.ax.axvline(0.0, color="#4b5740", linewidth=0.9)
        self.ax.grid(True, color="#8fa07a", linestyle=":", linewidth=0.7)
        self.ax.plot(xs, ys, color="#1f2618", linewidth=1.8)
        self.ax.set_xlim(xmin, xmax)
        self.ax.tick_params(colors="#1f2618", labelsize=8)

        ext = find_extrema(xs, ys)
        if ext is not None:
            self.lbl_status.setText(
                f"f(X)={expr} [{mode}] | min={ext['y_min']:.4g} | max={ext['y_max']:.4g}"
            )
        else:
            self.lbl_status.setText(f"Sin valores finitos en [{xmin}, {xmax}]")
        self.figure.tight_layout(pad=0.8)
        self.canvas.draw_idle()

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
