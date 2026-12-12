"""Dialogo Triangle Solver estilo HP-48GX (EQ LIB -> TRIANG)."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.hp48_triang import solve_triangle


class _TriangleDiagram(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(110)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#b7c4a1"))
        w, h = self.width(), self.height()
        p1 = (w * 0.18, h * 0.80)   # A
        p2 = (w * 0.82, h * 0.80)   # B
        p3 = (w * 0.42, h * 0.20)   # C
        pen = QPen(QColor("#182412"), 2)
        p.setPen(pen)
        from PySide6.QtCore import QPointF
        p.drawPolygon(QPolygonF([QPointF(*p1), QPointF(*p2), QPointF(*p3)]))
        p.setFont(QFont("Consolas", 10, QFont.Weight.Bold))
        p.drawText(int(p1[0]) - 16, int(p1[1]) + 4, "A")
        p.drawText(int(p2[0]) + 6, int(p2[1]) + 4, "B")
        p.drawText(int(p3[0]) - 4, int(p3[1]) - 6, "C")
        p.drawText(int((p2[0] + p3[0]) / 2) + 6, int((p2[1] + p3[1]) / 2), "a")
        p.drawText(int((p1[0] + p3[0]) / 2) - 14, int((p1[1] + p3[1]) / 2), "b")
        p.drawText(int((p1[0] + p2[0]) / 2) - 4, int(p1[1]) + 15, "c")


class HP48TriangleDialog(QDialog):
    """Solver visual de triangulos HP-48GX."""

    def __init__(self, angle_mode: str = "DEG", parent=None):
        super().__init__(parent)
        self.angle_mode = (angle_mode or "DEG").upper()
        self.setWindowTitle(f"Triangle Solver HP-48GX ({self.angle_mode})")
        self.setMinimumWidth(360)
        self._sol = None
        self._showing_alt = False
        self.result_values = None

        lay = QVBoxLayout(self)

        frame = QFrame(self)
        frame.setStyleSheet(
            "QFrame { background-color: #b7c4a1; border: 2px solid #2b3526; border-radius: 4px; }"
            "QLabel { color: #182412; font-family: Consolas; font-weight: bold; border: none; }"
            "QLineEdit { background-color: #c9d5b4; color: #182412; border: 1px solid #4a5a3d; "
            "font-family: Consolas; font-size: 12px; padding: 3px; }"
        )
        fl = QVBoxLayout(frame)
        self.diagram = _TriangleDiagram(frame)
        fl.addWidget(self.diagram)

        form = QFormLayout()
        self.inputs = {}
        for key, label in [
            ("a", "Lado a:"),
            ("b", "Lado b:"),
            ("c", "Lado c:"),
            ("A", f"Angulo A ({self.angle_mode}):"),
            ("B", f"Angulo B ({self.angle_mode}):"),
            ("C", f"Angulo C ({self.angle_mode}):"),
        ]:
            edit = QLineEdit(frame)
            edit.setPlaceholderText("opcional (ingresa 3 datos)")
            self.inputs[key] = edit
            form.addRow(label, edit)
        fl.addLayout(form)

        self.status_lbl = QLabel("Ingresa 3 datos (al menos 1 lado) y pulsa SOLVE.", frame)
        self.status_lbl.setWordWrap(True)
        fl.addWidget(self.status_lbl)
        lay.addWidget(frame)

        row1 = QHBoxLayout()
        self.btn_solve = QPushButton("SOLVE", self)
        self.btn_alt = QPushButton("Alt (2da sol.)", self)
        self.btn_alt.setEnabled(False)
        self.btn_clr = QPushButton("CLR", self)
        row1.addWidget(self.btn_solve)
        row1.addWidget(self.btn_alt)
        row1.addWidget(self.btn_clr)
        lay.addLayout(row1)

        row2 = QHBoxLayout()
        self.btn_enter = QPushButton("ENTER (Apilar {S1 A1 S2 A2 S3 A3 AREA})", self)
        self.btn_cancel = QPushButton("Cerrar", self)
        row2.addWidget(self.btn_enter)
        row2.addWidget(self.btn_cancel)
        lay.addLayout(row2)

        self.btn_solve.clicked.connect(self._on_solve)
        self.btn_alt.clicked.connect(self._on_toggle_alt)
        self.btn_clr.clicked.connect(self._on_clear)
        self.btn_enter.clicked.connect(self._on_accept)
        self.btn_cancel.clicked.connect(self.reject)

    def _parse_val(self, key: str):
        txt = self.inputs[key].text().strip().replace(",", ".")
        if not txt:
            return None
        return float(txt)

    def _apply_solution(self, sol):
        for k in ("a", "b", "c", "A", "B", "C"):
            self.inputs[k].setText(f"{getattr(sol, k):.6g}")
        tag = " (Sol. 2)" if self._showing_alt else ""
        self.status_lbl.setText(
            f"[{sol.case}{tag}] Area={sol.area:.6g} | Perim={sol.perimeter:.6g}"
        )

    def _on_solve(self):
        try:
            vals = {k: self._parse_val(k) for k in ("a", "b", "c", "A", "B", "C")}
            sol = solve_triangle(**vals, angle_mode=self.angle_mode)
        except Exception as exc:
            self._sol = None
            self.btn_alt.setEnabled(False)
            self.status_lbl.setText(f"Error: {exc}")
            return
        self._sol = sol
        self._showing_alt = False
        self.btn_alt.setEnabled(sol.alt is not None)
        self._apply_solution(sol)

    def _on_toggle_alt(self):
        if self._sol is None or self._sol.alt is None:
            return
        self._showing_alt = not self._showing_alt
        self._apply_solution(self._sol.alt if self._showing_alt else self._sol)

    def _on_clear(self):
        for ed in self.inputs.values():
            ed.clear()
        self._sol = None
        self._showing_alt = False
        self.btn_alt.setEnabled(False)
        self.status_lbl.setText("Ingresa 3 datos (al menos 1 lado) y pulsa SOLVE.")

    def _on_accept(self):
        if self._sol is None:
            self._on_solve()
        if self._sol is None:
            return
        cur = self._sol.alt if (self._showing_alt and self._sol.alt is not None) else self._sol
        self.result_values = [cur.a, cur.C, cur.b, cur.A, cur.c, cur.B, cur.area]
        self.accept()
