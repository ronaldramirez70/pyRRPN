"""
pyRRPN - HP-48GX GUI
Archivo: gui/hp48_window.py
"""

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont, QFontMetrics,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QMainWindow, QWidget


class HP48GXPreview(QWidget):

    DESIGN_WIDTH = 296
    DESIGN_HEIGHT = 598

    LCD_Y = 36
    LCD_HEIGHT = 134
    LCD_GLASS_MARGIN = 4

    SOFT_KEY_Y = 182
    SOFT_KEY_H = 15
    SOFT_KEY_W = 28
    SOFT_KEY_X0 = 22
    SOFT_KEY_PITCH = 44.0
    SOFT_LABEL_Y = 199

    KB_PANEL_Y = 214
    KB_PANEL_H = 370

    ROW_PITCH = 45
    KEY_H = 25
    ROW1_Y = 228

    KEY_W_TOP = 30
    COL_TOP_X0 = 22
    COL_TOP_PITCH = 44.0

    ENTER_W = 74.0

    KEY_W_NUM = 40
    NUM_COL_X0 = 72
    NUM_COL_PITCH = 53
    LEFT_COL_X = 22
    LEFT_COL_W = 30

    LEGEND_H = 9
    LETTER_H = 9

    PURPLE = "#C79AEF"
    TEAL = "#8FE3D2"
    WHITE = "#F4F4F4"
    LCD_BG = "#9AA78A"
    LCD_DK = "#3F4433"

    def __init__(self, adapter=None, lcd_font_family=None):
        super().__init__()
        self.adapter = adapter
        self.lcd_font_family = lcd_font_family
        self.setMinimumSize(296, 598)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.pressed_key = None

        if adapter is not None and hasattr(adapter, "mw"):
            adapter.mw._on_ui_change = self.update

        self.annunciator_states = {
            "SHIFT_L": False,
            "SHIFT_R": False,
            "ALPHA": False,
            "BUSY": False,
            "USER": False,
        }

        self._calculate_layout()

    def set_annunciator(self, name: str, state: bool):
        if name in self.annunciator_states:
            self.annunciator_states[name] = state
            self.update()

    def _calculate_layout(self):
        self.row_y = [self.ROW1_Y + i * self.ROW_PITCH for i in range(8)]
        self.last_key_bottom = self.row_y[-1] + self.KEY_H + self.LETTER_H + 2
        self.col_top = [self.COL_TOP_X0 + i * self.COL_TOP_PITCH for i in range(6)]
        self.col_num = [self.NUM_COL_X0 + i * self.NUM_COL_PITCH for i in range(4)]
        self.keys = self._build_keys()

    def _build_keys(self):
        keys = []

        for i in range(6):
            keys.append({
                "x": self.SOFT_KEY_X0 + i * self.SOFT_KEY_PITCH,
                "y": self.SOFT_KEY_Y,
                "w": self.SOFT_KEY_W,
                "h": self.SOFT_KEY_H,
                "main": "",
                "type": "soft",
                "key_id": f"soft_{chr(65 + i)}",
            })

        r1, r2, r3, r4, r5, r6, r7, r8 = self.row_y
        ct = self.col_top

        row1 = ["MTH", "PRG", "CST", "VAR", ("arrow", "up"), "NXT"]
        letters1 = "GHIJKL"
        for i, main in enumerate(row1):
            keys.append(self._top_key(ct[i], r1, main, letters1[i], f"r1c{i+1}"))

        row2 = ["'", "STO", "EVAL", ("arrow", "left"), ("arrow", "down"), ("arrow", "right")]
        letters2 = "MNOPQR"
        for i, main in enumerate(row2):
            keys.append(self._top_key(ct[i], r2, main, letters2[i], f"r2c{i+1}"))

        row3 = ["SIN", "COS", "TAN", "\u221Ax", "y^x", "1/x"]
        letters3 = "STUVWX"
        for i, main in enumerate(row3):
            keys.append(self._top_key(ct[i], r3, main, letters3[i], f"r3c{i+1}"))

        keys.append({
            "x": ct[0], "y": r4, "w": self.ENTER_W, "h": self.KEY_H,
            "main": "ENTER", "sub": "", "type": "normal",
            "key_id": "r4c1_enter",
        })
        keys.append(self._top_key(ct[2], r4, "+/-", "Y", "r4c3"))
        keys.append(self._top_key(ct[3], r4, "EEX", "Z", "r4c4"))
        keys.append(self._top_key(ct[4], r4, "DEL", "", "r4c5"))
        keys.append(self._top_key(ct[5], r4, ("arrow", "back"), "", "r4c6"))

        keys.append(self._left_key(r5, "\u03B1", kind="normal", key_id="r5c1_alpha"))
        for i, main in enumerate(["7", "8", "9", "\u00F7"]):
            keys.append(self._num_key(i, r5, main, f"r5c{i+2}"))

        keys.append(self._left_key(r6, ("arrow", "left"), kind="lshift", key_id="r6c1_lshift"))
        for i, main in enumerate(["4", "5", "6", "\u00D7"]):
            keys.append(self._num_key(i, r6, main, f"r6c{i+2}"))

        keys.append(self._left_key(r7, ("arrow", "right"), kind="rshift", key_id="r7c1_rshift"))
        for i, main in enumerate(["1", "2", "3", "\u2212"]):
            keys.append(self._num_key(i, r7, main, f"r7c{i+2}"))

        keys.append(self._left_key(r8, "ON", kind="normal", key_id="r8c1_on"))
        for i, main in enumerate(["0", ".", "SPC", "+"]):
            keys.append(self._num_key(i, r8, main, f"r8c{i+2}"))

        return keys

    def _top_key(self, x, y, main, letter, key_id):
        return {"x": x, "y": y, "w": self.KEY_W_TOP, "h": self.KEY_H,
                "main": main, "letter": letter, "type": "normal", "key_id": key_id}

    def _num_key(self, col, y, main, key_id):
        return {"x": self.col_num[col], "y": y, "w": self.KEY_W_NUM, "h": self.KEY_H,
                "main": main, "letter": "", "type": "normal", "key_id": key_id}

    def _left_key(self, y, main, kind, key_id):
        return {"x": self.LEFT_COL_X, "y": y, "w": self.LEFT_COL_W, "h": self.KEY_H,
                "main": main, "letter": "", "type": kind, "key_id": key_id}

    def _dispatch_key(self, key):
        if self.adapter is None:
            return
        key_id = key.get("key_id")
        if key_id:
            self.adapter.press_key(key_id)

    def _rounded_rect(self, painter, x, y, w, h, fill, border="#777777", radius=1, no_border=False):
        painter.setBrush(QColor(fill))
        if no_border:
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setPen(QPen(QColor(border), 0.8))
        painter.drawRoundedRect(QRectF(x, y, w, h), radius, radius)

    def _text(self, painter, text, x, y, w, h, size=8, color="#FFFFFF",
              bold=False, align=Qt.AlignmentFlag.AlignCenter, italic=False, family="Arial"):
        if not text:
            return
        if not isinstance(text, str):
            text = str(text)
        font = QFont(family, size)
        font.setBold(bold)
        font.setItalic(italic)
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(QRectF(x, y, w, h), align, text)

    def _draw_arrow(self, painter, cx, cy, direction, size, color):
        s = size
        if direction == "up":
            pts = [(0, -s), (s * 0.9, s * 0.7), (-s * 0.9, s * 0.7)]
        elif direction == "down":
            pts = [(0, s), (s * 0.9, -s * 0.7), (-s * 0.9, -s * 0.7)]
        elif direction == "left":
            pts = [(-s, 0), (s * 0.7, -s * 0.9), (s * 0.7, s * 0.9)]
        elif direction == "right":
            pts = [(s, 0), (-s * 0.7, -s * 0.9), (-s * 0.7, s * 0.9)]
        elif direction == "back":
            w = s * 1.1
            h = s * 0.85
            pts = [(-w, 0), (-w * 0.2, -h), (-w * 0.2, -h * 0.35),
                   (w, -h * 0.35), (w, h * 0.35), (-w * 0.2, h * 0.35),
                   (-w * 0.2, h)]
        else:
            return
        poly = QPolygonF([QPointF(cx + px, cy + py) for px, py in pts])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawPolygon(poly)

    def _draw_case(self, painter):
        gradient = QLinearGradient(0, 0, 0, self.DESIGN_HEIGHT)
        gradient.setColorAt(0, QColor("#4A4F4D"))
        gradient.setColorAt(0.5, QColor("#333736"))
        gradient.setColorAt(1, QColor("#1E2120"))

        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#101211"), 2))
        painter.drawRoundedRect(QRectF(6, 6, 284, 586), 8, 8)

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#5A605D"), 1))
        painter.drawRoundedRect(QRectF(9, 9, 278, 580), 6, 6)

        self._rounded_rect(painter, 12, self.KB_PANEL_Y, 272, self.KB_PANEL_H,
                           "#3A3F3D", "#222524", 2)

    def _draw_branding(self, painter):
        self._rounded_rect(painter, 20, 10, 22, 18, "#D8DCD6", "#B9BEB8", 2)
        self._text(painter, "hp", 20, 10, 22, 18, 11, "#4E5452", True, italic=True)

        self._text(painter, "HEWLETT", 46, 10, 52, 10, 7, "#D5D9D3", True, Qt.AlignmentFlag.AlignLeft)
        self._text(painter, "PACKARD", 46, 20, 52, 10, 7, "#D5D9D3", True, Qt.AlignmentFlag.AlignLeft)
        self._text(painter, "48GX", 100, 10, 42, 18, 12, "#E4E8E2", True, Qt.AlignmentFlag.AlignLeft)


    def _draw_display(self, painter):
        self._rounded_rect(painter, 18, self.LCD_Y, 256, self.LCD_HEIGHT,
                           "#565B52", "#1C1E1A", 3)
        gx = 18 + self.LCD_GLASS_MARGIN
        gy = self.LCD_Y + 6
        gw = 256 - 2 * self.LCD_GLASS_MARGIN
        gh = self.LCD_HEIGHT - 12
        glass = QLinearGradient(0, gy, 0, gy + gh)
        glass.setColorAt(0, QColor("#A6B294"))
        glass.setColorAt(1, QColor("#93A084"))
        painter.setBrush(glass)
        painter.setPen(QPen(QColor("#4E5344"), 1))
        painter.drawRect(QRectF(gx, gy, gw, gh))

        dk = self.LCD_DK

        if self.adapter is not None and hasattr(self.adapter, "get_display_state"):
            state = self.adapter.get_display_state()
            self.annunciator_states["SHIFT_L"] = state.get("lshift", False)
            self.annunciator_states["SHIFT_R"] = state.get("rshift", False)
            self.annunciator_states["ALPHA"] = state.get("alpha", False)
            self.annunciator_states["USER"] = state.get("user", False)
            header = state.get("header", "{ HOME }")
            levels = state.get("levels", ["", "", "", "0.0000"])
            menu = state.get("menu_labels", ["", "", "", "", "", ""])
        else:
            header = "{ HOME }"
            levels = ["", "", "", ""]
            menu = ["VECTR", "MATR", "LIST", "HYP", "REAL", "BASE"]

        self._draw_annunciators(painter, gx, gy)

        self._text(painter, header, gx + 4, gy + 13, gw - 8, 12, 7, dk, True,
                  Qt.AlignmentFlag.AlignLeft)
        painter.setPen(QPen(QColor(dk), 1))
        painter.drawLine(QPointF(gx + 3, gy + 26), QPointF(gx + gw - 3, gy + 26))

        stack_family = "Lucida Console"
        stack_font = QFont(stack_family, 9)
        stack_font.setBold(True)
        stack_fm = QFontMetrics(stack_font)
        stack_max_w = int(gw - 28)
        def _elide_stack(txt):
            if stack_fm.horizontalAdvance(txt) > stack_max_w:
                return stack_fm.elidedText(txt, Qt.TextElideMode.ElideRight, stack_max_w)
            return txt
        cmd_max_w = int(gw - 10)
        def _scroll_cmd(line, cursor):
            disp = line[:cursor] + "_" + line[cursor:]
            if stack_fm.horizontalAdvance(disp) <= cmd_max_w:
                return disp
            start = 0
            end = len(disp)
            cpos = cursor
            while start < cpos and stack_fm.horizontalAdvance(("..." if start > 0 else "") + disp[start:cpos + 1]) > cmd_max_w:
                start += 1
            while end > cpos + 1 and stack_fm.horizontalAdvance(("..." if start > 0 else "") + disp[start:end] + ("..." if end < len(disp) else "")) > cmd_max_w:
                end -= 1
            prefix = "..." if start > 0 else ""
            suffix = "..." if end < len(disp) else ""
            return prefix + disp[start:end] + suffix
        lcd_form = state.get("lcd_form") if self.adapter is not None and hasattr(self.adapter, "get_display_state") else None
        cmd_active = bool(state.get("cmd_active", False)) if self.adapter is not None and hasattr(self.adapter, "get_display_state") else False
        if lcd_form:
            self._draw_lcd_form(painter, lcd_form, gx, gy, gw, gh, dk)
        elif cmd_active:
            cmd_line = state.get("cmd_line", "")
            cmd_cursor = max(0, min(len(cmd_line), state.get("cmd_cursor", len(cmd_line))))
            for i, (lvl, lvl_idx) in enumerate([("3", 1), ("2", 2), ("1", 3)]):
                y_row = gy + 30 + i * 19
                self._text(painter, lvl + ":", gx + 4, y_row, 18, 13,
                          8, dk, False, Qt.AlignmentFlag.AlignLeft)
                val = levels[lvl_idx] if lvl_idx < len(levels) else ""
                if val:
                    self._text(painter, _elide_stack(val), gx + 22, y_row, gw - 28, 13,
                              9, dk, True, Qt.AlignmentFlag.AlignRight | Qt.TextFlag.TextSingleLine, family=stack_family)
            y_cmd = gy + 30 + 3 * 19
            cmd_disp = _scroll_cmd(cmd_line, cmd_cursor)
            self._text(painter, cmd_disp, gx + 4, y_cmd, gw - 10, 13,
                      9, dk, True, Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextSingleLine, family=stack_family)
        else:
            for i, lvl in enumerate(["4", "3", "2", "1"]):
                y_row = gy + 30 + i * 19
                self._text(painter, lvl + ":", gx + 4, y_row, 18, 13,
                          8, dk, False, Qt.AlignmentFlag.AlignLeft)
                val = levels[i] if i < len(levels) else ""
                if val:
                    self._text(painter, _elide_stack(val), gx + 22, y_row, gw - 28, 13,
                              9, dk, True, Qt.AlignmentFlag.AlignRight | Qt.TextFlag.TextSingleLine, family=stack_family)

        mw = (gw - 11) / 6
        my = gy + gh - 15
        for i, label in enumerate((menu + [""] * 6)[:6]):
            mx = gx + 3 + i * (mw + 1.0)
            painter.setBrush(QColor(dk))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRect(QRectF(mx, my, mw, 13))
            self._text(painter, label[:5], mx, my, mw, 13, 6, "#C9CFAF", True)

    def _draw_lcd_form(self, painter, form: dict, gx: float, gy: float, gw: float, gh: float, dk: str):
        painter.setBrush(QColor(dk))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(QRectF(gx + 3, gy + 28, gw - 6, 12))
        self._text(painter, form.get("title", ""), gx + 4, gy + 28, gw - 8, 12, 7, "#C9CFAF", True)

        kind = form.get("kind", "")
        cur = int(form.get("cursor_idx", 0))
        if kind == "triang":
            fields = form.get("fields", [])
            col_w = (gw - 62) / 2
            for idx, (k, v) in enumerate(fields[:6]):
                r = idx // 2
                c = idx % 2
                fx = gx + 4 + c * col_w
                fy = gy + 42 + r * 15
                active = (idx == cur)
                if active:
                    painter.setBrush(QColor(dk))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawRect(QRectF(fx, fy, col_w - 2, 13))
                fg = "#C9CFAF" if active else dk
                self._text(painter, f"{k}:{v or '_'}", fx + 2, fy, col_w - 4, 13, 7, fg, active, Qt.AlignmentFlag.AlignLeft)
            # Mini diagrama del triangulo a la derecha
            dx, dy, dw, dh = gx + gw - 54, gy + 43, 48, 42
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(dk), 1.2))
            p1 = QPointF(dx + 4, dy + dh - 6)
            p2 = QPointF(dx + dw - 4, dy + dh - 6)
            p3 = QPointF(dx + dw * 0.42, dy + 6)
            painter.drawPolygon([p1, p2, p3])
            self._text(painter, "c", dx + dw * 0.45, dy + dh - 13, 12, 10, 6, dk, True)
            self._text(painter, "a", dx + dw * 0.68, dy + 16, 12, 10, 6, dk, True)
            self._text(painter, "b", dx + 4, dy + 16, 12, 10, 6, dk, True)
            self._text(painter, form.get("status", ""), gx + 4, gy + gh - 28, gw - 8, 11, 6, dk, False, Qt.AlignmentFlag.AlignLeft)
        elif kind in ("modes", "solve"):
            fields = form.get("fields", [])
            for idx, (k, v) in enumerate(fields[:4]):
                fy = gy + 42 + idx * 14
                active = (idx == cur)
                if active:
                    painter.setBrush(QColor(dk))
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.drawRect(QRectF(gx + 4, fy, gw - 8, 13))
                fg = "#C9CFAF" if active else dk
                self._text(painter, f"{k}: {v}", gx + 6, fy, gw - 12, 13, 8, fg, active, Qt.AlignmentFlag.AlignLeft)
            self._text(painter, form.get("status", ""), gx + 4, gy + gh - 28, gw - 8, 11, 6, dk, False, Qt.AlignmentFlag.AlignLeft)
        elif kind == "mtrw":
            grid = form.get("grid", [])
            r0 = int(form.get("r0", 0))
            c0 = int(form.get("c0", 0))
            ncols_vis = max((len(r) for r in grid), default=1)
            hdr_w = 18
            cell_w = (gw - 8 - hdr_w) / max(1, ncols_vis)
            y_hdr = gy + 42
            for j in range(ncols_vis):
                self._text(painter, str(c0 + j + 1), gx + 4 + hdr_w + j * cell_w, y_hdr, cell_w, 10, 6, dk, True)
            for ri, row_items in enumerate(grid[:3]):
                ry = gy + 53 + ri * 14
                self._text(painter, f"{r0 + ri + 1}:", gx + 4, ry, hdr_w, 12, 6, dk, True, Qt.AlignmentFlag.AlignLeft)
                for ci, cell in enumerate(row_items):
                    cx = gx + 4 + hdr_w + ci * cell_w
                    active = bool(cell.get("active", False))
                    if active:
                        painter.setBrush(QColor(dk))
                        painter.setPen(Qt.PenStyle.NoPen)
                        painter.drawRect(QRectF(cx + 1, ry, cell_w - 2, 12))
                    fg = "#C9CFAF" if active else dk
                    self._text(painter, cell.get("text", "0")[:8], cx + 2, ry, cell_w - 4, 12, 7, fg, active, Qt.AlignmentFlag.AlignRight)
            eb = form.get("edit_buf", "")
            cr = int(form.get("cur_row", 0)) + 1
            cc = int(form.get("cur_col", 0)) + 1
            status = f"({cr},{cc}): {eb}_" if eb else f"({cr},{cc}) [ENTER=apilar]"
            self._text(painter, status, gx + 4, gy + gh - 24, gw - 8, 11, 7, dk, False, Qt.AlignmentFlag.AlignLeft)
        elif kind == "multiline":
            vis_lines = form.get("lines", [])
            scroll_top = int(form.get("scroll_top", 0))
            crow = int(form.get("cursor_row", 0))
            ccol = int(form.get("cursor_col", 0))
            for idx, ln in enumerate(vis_lines[:3]):
                fy = gy + 43 + idx * 16
                if scroll_top + idx == crow:
                    pos = max(0, min(len(ln), ccol))
                    disp_ln = ln[:pos] + "_" + ln[pos:]
                else:
                    disp_ln = ln
                self._text(painter, disp_ln, gx + 4, fy, gw - 8, 14, 8, dk, True, Qt.AlignmentFlag.AlignLeft, family="Lucida Console")
            self._text(painter, "F1:NL  F3:PyEdit  F6:OK", gx + 4, gy + gh - 28, gw - 8, 11, 6, dk, False, Qt.AlignmentFlag.AlignLeft)

    def _draw_annunciators(self, painter, gx, gy):
        states = self.annunciator_states
        dk = self.LCD_DK
        y = gy + 4
        x = gx + 6

        color_l = dk if states["SHIFT_L"] else "#B9C1A4"
        self._draw_arrow(painter, x, y + 3, "up", 3, color_l)

        color_r = dk if states["SHIFT_R"] else "#B9C1A4"
        self._draw_arrow(painter, x + 10, y + 3, "down", 3, color_r)

        alpha_c = dk if states["ALPHA"] else "#B9C1A4"
        self._text(painter, "\u03B1", x + 18, y, 10, 8, 6, alpha_c, True,
                  Qt.AlignmentFlag.AlignLeft)

        user_c = dk if states["USER"] else "#B9C1A4"
        self._text(painter, "USER", gx + 212, y, 22, 8, 5, user_c, False,
                  Qt.AlignmentFlag.AlignLeft)

    def _draw_legends(self, painter):
        f = QFont("Arial", 5)
        f.setBold(True)
        for row_idx, segments in enumerate(self._legend_data()):
            y = self.row_y[row_idx] - 10
            for (x, w, parts) in segments:
                non_empty = [(t.strip(), c) for t, c in parts if t and t.strip()]
                if not non_empty:
                    continue
                if len(non_empty) == 1:
                    text, color = non_empty[0]
                    self._text(painter, text, x - 8, y, w + 16, self.LEGEND_H, 5,
                              color, True, Qt.AlignmentFlag.AlignCenter)
                else:
                    left_t, left_c = non_empty[0]
                    right_t, right_c = non_empty[1]
                    painter.setFont(f)
                    fm = painter.fontMetrics()
                    if "^" in left_t:
                        base_t, _ = left_t.split("^", 1)
                        lw = fm.horizontalAdvance(base_t) + 3
                    else:
                        lw = fm.horizontalAdvance(left_t)
                    if right_t == "x\u221Ay":
                        rw = fm.horizontalAdvance("\u221Ay") + 3
                    else:
                        rw = fm.horizontalAdvance(right_t)
                    if w >= 38 and w < 60:
                        sym_sz = 8 if row_idx >= 4 else 5
                        is_bold = sym_sz == 5
                        if sym_sz != 5:
                            sf = QFont("Arial", sym_sz)
                            sf.setBold(False)
                            painter.setFont(sf)
                            sfm = painter.fontMetrics()
                            lw = sfm.horizontalAdvance(left_t)
                            rw = sfm.horizontalAdvance(right_t)
                        gap = 7
                        total_w = lw + gap + rw
                        x0 = x + (w - total_w) / 2
                        has_delim = any(ch in (left_t + right_t) for ch in ('(', '{', '[', '_', '"'))
                        yy = (y - 2.5 if has_delim else y - 1) if sym_sz == 8 else y
                        v_align = (Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom) if sym_sz == 8 else Qt.AlignmentFlag.AlignLeft
                        self._text(painter, left_t, x0, yy, lw + 3, self.LEGEND_H + 1, sym_sz,
                                  self.PURPLE, is_bold, v_align)
                        self._text(painter, right_t, x0 + lw + gap, yy, rw + 3, self.LEGEND_H + 1, sym_sz,
                                  self.TEAL, is_bold, v_align)
                    else:
                        gap = 8 if w >= 60 else 3
                        total_w = lw + gap + rw
                        x0 = x + (w - total_w) / 2
                        if "^" in left_t:
                            base_t, sup_t = left_t.split("^", 1)
                            wb = fm.horizontalAdvance(base_t)
                            self._text(painter, base_t, x0, y + 0.5, wb + 2, self.LEGEND_H, 5,
                                      self.PURPLE, True, Qt.AlignmentFlag.AlignLeft)
                            self._text(painter, sup_t, x0 + wb, y - 1.8, 6, self.LEGEND_H, 4,
                                      self.PURPLE, True, Qt.AlignmentFlag.AlignLeft)
                        else:
                            self._text(painter, left_t, x0, y, lw + 2, self.LEGEND_H, 5,
                                      self.PURPLE, True, Qt.AlignmentFlag.AlignLeft)
                        if right_t == "x\u221Ay":
                            rx0 = x0 + lw + gap
                            self._text(painter, "x", rx0, y - 1.8, 5, self.LEGEND_H, 4,
                                      self.TEAL, True, Qt.AlignmentFlag.AlignLeft)
                            self._text(painter, "\u221Ay", rx0 + 2.8, y + 0.5, rw + 2, self.LEGEND_H, 5,
                                      self.TEAL, True, Qt.AlignmentFlag.AlignLeft)
                        else:
                            self._text(painter, right_t, x0 + lw + gap, y, rw + 2, self.LEGEND_H, 5,
                                      self.TEAL, True, Qt.AlignmentFlag.AlignLeft)

    def _legend_data(self):
        ct = self.col_top
        w6 = self.KEY_W_TOP
        cn = self.col_num
        wn = self.KEY_W_NUM
        P, T, W = self.PURPLE, self.TEAL, self.WHITE

        rows = []
        rows.append([
            (ct[0], w6, [("RAD", P), ("POLAR", T)]),
            (ct[1], w6, [("CHARS", T)]),
            (ct[2], w6, [("MODES", T)]),
            (ct[3], w6, [("MEMORY", T)]),
            (ct[4], w6, [("ST ACK", T)]),
            (ct[5], w6, [("PREV", P), ("MENU", T)]),
        ])
        rows.append([
            (ct[0], w6, [("UP", P), ("HOME", T)]),
            (ct[1], w6, [("DEF", W), ("RCL", P)]),
            (ct[2], w6, [("\u2192NUM", W), ("UNDO", T)]),
            (ct[3], w6, [("PICTURE", P)]),
            (ct[4], w6, [("VIEW", P)]),
            (ct[5], w6, [("SWAP", P)]),
        ])
        rows.append([
            (ct[0], w6, [("ASIN", P), (" \u2202", W)]),
            (ct[1], w6, [("ACOS", P), (" \u222B", W)]),
            (ct[2], w6, [("ATAN", P), (" \u03A3", W)]),
            (ct[3], w6, [("x\u00B2", P), (" x\u221Ay", T)]),
            (ct[4], w6, [("10^x", P), ("LOG", T)]),
            (ct[5], w6, [("e^x", P), ("LN", T)]),
        ])
        rows.append([
            (ct[0], self.ENTER_W, [("EQUATION", P), ("MATRIX", T)]),
            (ct[2], w6, [("EDIT", W), ("CMD", T)]),
            (ct[3], w6, [("PURG", W), ("ARG", T)]),
            (ct[4], w6, [("CLEAR", P)]),
            (ct[5], w6, [("DROP", P)]),
        ])
        rows.append([
            (self.LEFT_COL_X, self.LEFT_COL_W, [("USER", P), ("ENTRY", T)]),
            (cn[0], wn, [("SOLVE", T)]),
            (cn[1], wn, [("PLOT", T)]),
            (cn[2], wn, [("SYMBOLIC", T)]),
            (cn[3], wn, [("(   )", P), ("#", T)]),
        ])
        rows.append([
            (self.LEFT_COL_X, self.LEFT_COL_W, [("", W)]),
            (cn[0], wn, [("TIME", T)]),
            (cn[1], wn, [("ST AT", T)]),
            (cn[2], wn, [("UNITS", T)]),
            (cn[3], wn, [("[   ]", P), ("_", T)]),
        ])
        rows.append([
            (self.LEFT_COL_X, self.LEFT_COL_W, [("", W)]),
            (cn[0], wn, [("I/O", T)]),
            (cn[1], wn, [("LIBRARY", T)]),
            (cn[2], wn, [("EQ LIB", T)]),
            (cn[3], wn, [("\u00AB \u00BB", P), ('" "', T)]),
        ])
        rows.append([
            (self.LEFT_COL_X, self.LEFT_COL_W, [("CONT", P), ("OFF", T)]),
            (cn[0], wn, [("=", P), ("\u2192", T)]),
            (cn[1], wn, [(",", W), ("\u2190", T)]),
            (cn[2], wn, [("\u03C0", P), (" \u0394", T)]),
            (cn[3], wn, [("{ }", P), (": :", T)]),
        ])
        return rows

    def _draw_soft_key(self, painter, key):
        x, y, w, h = key["x"], key["y"], key["w"], key["h"]
        if self.pressed_key is key:
            y += 1.5
        self._rounded_rect(painter, x + 1, y + 2, w, h, "#0A0B0A", "#0A0B0A", 4)
        self._rounded_rect(painter, x, y, w, h, "#1B1E1E", "#6E736D", 4)
        top_white = QLinearGradient(0, y, 0, y + h * 0.48)
        top_white.setColorAt(0, QColor("#F4F5EF"))
        top_white.setColorAt(1, QColor("#D2D6CE"))
        painter.setBrush(top_white)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(x + 1.5, y + 1.2, w - 3, h * 0.46), 2.5, 2.5)

    def _draw_shift_key(self, painter, key, colors):
        x, y, w, h = key["x"], key["y"], key["w"], key["h"]
        if self.pressed_key is key:
            y += 1.5
        self._rounded_rect(painter, x + 1, y + 2, w, h, "#0A0B0A", "#0A0B0A", 4)
        body = QLinearGradient(0, y, 0, y + h)
        body.setColorAt(0, QColor(colors[0]))
        body.setColorAt(1, QColor(colors[1]))
        painter.setBrush(body)
        painter.setPen(QPen(QColor("#1B1D1C"), 1))
        painter.drawRoundedRect(QRectF(x, y, w, h), 4, 4)

        cx = x + w / 2
        cy = y + h / 2
        fg = QColor("#101215")
        pen = QPen(fg, 2.3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        path = QPainterPath()
        if key["type"] == "lshift":
            path.moveTo(cx + 5.5, cy + 4.5)
            path.lineTo(cx + 5.5, cy - 0.5)
            path.quadTo(cx + 5.5, cy - 2.5, cx + 3.0, cy - 2.5)
            path.lineTo(cx - 2.5, cy - 2.5)
            painter.drawPath(path)
            tri = QPolygonF([
                QPointF(cx - 7.0, cy - 2.5),
                QPointF(cx - 1.5, cy - 5.8),
                QPointF(cx - 1.5, cy + 0.8),
            ])
        else:
            path.moveTo(cx - 5.5, cy + 4.5)
            path.lineTo(cx - 5.5, cy - 0.5)
            path.quadTo(cx - 5.5, cy - 2.5, cx - 3.0, cy - 2.5)
            path.lineTo(cx + 2.5, cy - 2.5)
            painter.drawPath(path)
            tri = QPolygonF([
                QPointF(cx + 7.0, cy - 2.5),
                QPointF(cx + 1.5, cy - 5.8),
                QPointF(cx + 1.5, cy + 0.8),
            ])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(fg)
        painter.drawPolygon(tri)

    def _draw_key(self, painter, key):
        if key["type"] == "soft":
            self._draw_soft_key(painter, key)
            return
        if key["type"] == "lshift":
            self._draw_shift_key(painter, key, ("#8F83D8", "#6C5FB9"))
            return
        if key["type"] == "rshift":
            self._draw_shift_key(painter, key, ("#6FD0C2", "#3FA295"))
            return

        x, y, w, h = key["x"], key["y"], key["w"], key["h"]
        if self.pressed_key is key:
            y += 1.5

        self._rounded_rect(painter, x + 1, y + 2, w, h, "#0A0B0A", "#0A0B0A", 4)
        self._rounded_rect(painter, x, y, w, h, "#26292B", "#848A86", 4)

        top = QLinearGradient(0, y, 0, y + h * 0.55)
        top.setColorAt(0, QColor("#5A6060"))
        top.setColorAt(1, QColor("#3A3F3F"))
        painter.setBrush(top)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(QRectF(x + 1.5, y + 1.5, w - 3, h * 0.55 - 1), 3, 3)

        bottom = QLinearGradient(0, y + h * 0.5, 0, y + h)
        bottom.setColorAt(0, QColor("#2C3030"))
        bottom.setColorAt(1, QColor("#1B1E1E"))
        painter.setBrush(bottom)
        painter.drawRoundedRect(QRectF(x + 1.5, y + h * 0.5, w - 3, h * 0.5 - 1.5), 3, 3)

        main = key["main"]
        if isinstance(main, tuple) and main[0] == "arrow":
            direction = main[1]
            size = min(w, h) * (0.30 if direction == "back" else 0.34)
            self._draw_arrow(painter, x + w / 2, y + h / 2, direction, size, "#F2F4F2")
        else:
            if not isinstance(main, str):
                main = str(main)
            size = 10
            if len(main) >= 4:
                size = 6
            elif len(main) == 3:
                size = 8
            if main == "y^x":
                fy = QFont("Arial", 9)
                fx = QFont("Arial", 6)
                painter.setFont(fy)
                wy = painter.fontMetrics().horizontalAdvance("y")
                painter.setFont(fx)
                wx = painter.fontMetrics().horizontalAdvance("x")
                kx0 = x + (w - (wy + wx)) / 2
                self._text(painter, "y", kx0, y + 1, wy + 2, h, 9, "#F2F4F2", False, Qt.AlignmentFlag.AlignLeft)
                self._text(painter, "x", kx0 + wy, y + 0.5, wx + 2, h, 6, "#F2F4F2", False, Qt.AlignmentFlag.AlignLeft)
            else:
                self._text(painter, main, x, y - 1, w, h, size, "#F2F4F2", False)

        letter = key.get("letter")
        if letter:
            self._text(painter, letter, x + w + 2, y + h + 1, 10, self.LETTER_H,
                      6, "#F4F4F4", True, Qt.AlignmentFlag.AlignLeft)

        if key["type"] == "normal" and main == "ON":
            self._text(painter, "CANCEL", x - 8, y + h + 1, w + 16, self.LETTER_H,
                      6, "#F4F4F4", False, Qt.AlignmentFlag.AlignCenter)

    def _draw_soft_labels(self, painter):
        for i, letter in enumerate("ABCDEF"):
            x = self.SOFT_KEY_X0 + i * self.SOFT_KEY_PITCH
            self._text(painter, letter, x + self.SOFT_KEY_W + 2,
                      self.SOFT_LABEL_Y, 10, 9, 6, "#F4F4F4", True,
                      Qt.AlignmentFlag.AlignLeft)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#202020"))

        scale = min(self.width() / self.DESIGN_WIDTH,
                    self.height() / self.DESIGN_HEIGHT)
        offset_x = (self.width() - self.DESIGN_WIDTH * scale) / 2
        offset_y = (self.height() - self.DESIGN_HEIGHT * scale) / 2

        painter.translate(offset_x, offset_y)
        painter.scale(scale, scale)

        self._draw_case(painter)
        self._draw_branding(painter)
        self._draw_display(painter)
        self._draw_legends(painter)
        self._draw_soft_labels(painter)

        for key in self.keys:
            self._draw_key(painter, key)

        painter.end()

    def _to_design(self, position):
        scale = min(self.width() / self.DESIGN_WIDTH,
                    self.height() / self.DESIGN_HEIGHT)
        offset_x = (self.width() - self.DESIGN_WIDTH * scale) / 2
        offset_y = (self.height() - self.DESIGN_HEIGHT * scale) / 2
        return ((position.x() - offset_x) / scale,
                (position.y() - offset_y) / scale)

    def _hit_test(self, position):
        x, y = self._to_design(position)
        for key in self.keys:
            if key.get("type") == "soft":
                if QRectF(key["x"], key["y"], key["w"], key["h"]).contains(x, y):
                    return key
        for key in self.keys:
            if QRectF(key["x"], key["y"], key["w"], key["h"]).contains(x, y):
                return key
        return None

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.pressed_key = self._hit_test(event.position())
            if self.pressed_key:
                self._dispatch_key(self.pressed_key)
            self.update()

    def mouseReleaseEvent(self, event):
        self.pressed_key = None
        self.update()

    def keyPressEvent(self, event):
        if self.adapter is None:
            super().keyPressEvent(event)
            return
        key_text = event.text()
        k = event.key()
        if key_text and key_text in "0123456789.+-*/'^()=,{}[]\"_#:\u00AB\u00BB":
            self.adapter.press_key("TICK" if key_text == "'" else key_text)
            self.update()
        elif key_text and key_text.isalpha() and (
            getattr(self.adapter, "alpha", False)
            or getattr(self.adapter, "cmd_active", False)
        ):
            self.adapter.press_key(key_text.upper())
            self.update()
        elif Qt.Key.Key_F1 <= k <= Qt.Key.Key_F6:
            idx = k - Qt.Key.Key_F1
            self.adapter.press_key(f"soft_{chr(65 + idx)}")
            self.update()
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.adapter.press_key("ENTER")
            self.update()
        elif k == Qt.Key.Key_Space:
            self.adapter.press_key("SPC")
            self.update()
        elif k == Qt.Key.Key_Backspace:
            self.adapter.press_key("<-")
            self.update()
        elif k == Qt.Key.Key_Delete:
            self.adapter.press_key("DEL")
            self.update()
        elif k == Qt.Key.Key_Left:
            self.adapter.press_key("LEFT")
            self.update()
        elif k == Qt.Key.Key_Right:
            self.adapter.press_key("RIGHT")
            self.update()
        elif k == Qt.Key.Key_Up:
            self.adapter.press_key("UP")
            self.update()
        elif k == Qt.Key.Key_Down:
            self.adapter.press_key("DOWN")
            self.update()
        elif k == Qt.Key.Key_Escape:
            self.adapter.press_key("ON")
            self.update()
        else:
            super().keyPressEvent(event)


class HP48GXWindow(QMainWindow):
    LCD_FONT_FAMILY = None

    def __init__(self, adapter=None):
        super().__init__()
        self.adapter = adapter
        self.setWindowTitle("pyRRPN - HP-48GX")
        self.preview = HP48GXPreview(adapter, lcd_font_family=self.LCD_FONT_FAMILY)
        self.setCentralWidget(self.preview)
        self._build_menu_bar()
        if self.adapter is not None:
            self.adapter._on_cmd_picker = self._open_cmd_picker
            self.adapter._on_eqw = self._open_eqw_dialog
            self.adapter._on_pyedit = self._open_edit_dialog
            self.adapter._on_chars = self._open_chars_dialog
            self.adapter._on_triang = self._open_triang_dialog
            self.adapter._on_mtrw = self._open_mtrw_dialog
            self.adapter.mtrw_mode = getattr(self.adapter.mw, "config", {}).get("hp48_mtrw_mode", "lcd")
            self.adapter.triang_mode = getattr(self.adapter.mw, "config", {}).get("hp48_triang_mode", "lcd")
            self.adapter._on_export = self._open_export_dialog
            self.adapter._on_import = self._open_import_dialog
            self.adapter._on_plot = self._open_plot_dialog
        self.resize(370, 768)

    def _build_menu_bar(self):
        menubar = self.menuBar()
        opts = menubar.addMenu("Opciones")
        act_cfg = opts.addAction("Configuraci?n de m?dulos / GUI...")
        act_cfg.setShortcut("Ctrl+,")
        act_cfg.triggered.connect(self._open_config)
        opts.addSeparator()
        act_exit = opts.addAction("Salir")
        act_exit.triggered.connect(self.close)

    def _open_config(self):
        if self.adapter is not None:
            fn = getattr(self.adapter.mw, "open_config", None)
            if callable(fn):
                fn()

    def _open_plot_dialog(self, initial: str = ""):
        from PySide6.QtWidgets import QDialog
        from gui.hp48_plot_dialog import HP48PlotDialog
        mode = getattr(self.adapter.mw, "angle_mode", "RAD") if self.adapter else "RAD"
        dlg = HP48PlotDialog(expr=initial, angle_mode=mode, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_roots is not None:
            return dlg.result_roots
        return None

    def _hp48_programs_dir(self) -> str:
        from pathlib import Path
        d = Path(__file__).resolve().parent.parent / "config" / "programs"
        d.mkdir(parents=True, exist_ok=True)
        return getattr(self, "_last_hp48_dir", str(d))

    def _open_export_dialog(self, obj):
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        from core.hp48_io import save_hp48_file

        path_str, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar objeto/programa HP-48GX",
            self._hp48_programs_dir(),
            "Programas/Objetos HP-48 (*.hp48 *.txt);;Todos (*.*)",
        )
        if not path_str:
            return
        path = Path(path_str)
        if path.suffix.lower() not in (".hp48", ".txt"):
            path = path.with_suffix(".hp48")
        self._last_hp48_dir = str(path.parent)
        mode = getattr(self.adapter.mw, "angle_mode", "DEG") if self.adapter else "DEG"
        try:
            save_hp48_file(obj, path, angle_mode=mode)
        except OSError as exc:
            QMessageBox.warning(self, "Error", f"No se pudo exportar: {exc}")

    def _open_import_dialog(self):
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        from core.hp48_io import load_hp48_file

        path_str, _ = QFileDialog.getOpenFileName(
            self,
            "Importar objeto/programa HP-48GX",
            self._hp48_programs_dir(),
            "Programas/Objetos HP-48 (*.hp48 *.txt);;Todos (*.*)",
        )
        if not path_str:
            return None
        path = Path(path_str)
        self._last_hp48_dir = str(path.parent)
        try:
            obj, _mode = load_hp48_file(path)
            return obj
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Error", f"Archivo invalido: {exc}")
            return None

    def _open_mtrw_dialog(self, initial_array=None):
        from PySide6.QtWidgets import QDialog
        from gui.hp48_mtrw_dialog import HP48MatrixWriterDialog
        dlg = HP48MatrixWriterDialog(initial_array=initial_array, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_array is not None:
            return dlg.result_array
        return None

    def _open_triang_dialog(self):
        from PySide6.QtWidgets import QDialog
        from gui.hp48_triang_dialog import HP48TriangleDialog
        mode = getattr(self.adapter.mw, "angle_mode", "DEG") if self.adapter else "DEG"
        dlg = HP48TriangleDialog(angle_mode=mode, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_values:
            return dlg.result_values
        return None

    def _open_chars_dialog(self):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QGridLayout, QPushButton
        dlg = QDialog(self)
        dlg.setWindowTitle("CHARS - Caracteres HP-48GX")
        lay = QVBoxLayout(dlg)
        grid = QGridLayout()
        symbols = [
            "π", "∠", "√", "∫", "∂", "Σ",
            "Π", "→", "≤", "≥", "≠", "∞",
            "°", "«", "»", "α", "β", "θ",
            "Δ", "Ω", "^2", "EXP(", "LN(", "LOG(",
        ]
        chosen = {"val": None}
        for idx, sym in enumerate(symbols):
            btn = QPushButton(sym, dlg)
            btn.setMinimumWidth(42)
            def _pick(checked=False, s=sym):
                chosen["val"] = s
                dlg.accept()
            btn.clicked.connect(_pick)
            grid.addWidget(btn, idx // 6, idx % 6)
        lay.addLayout(grid)
        btn_cancel = QPushButton("Cancelar", dlg)
        btn_cancel.clicked.connect(dlg.reject)
        lay.addWidget(btn_cancel)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            return chosen["val"]
        return None

    def _open_edit_dialog(self, initial_text: str = ""):
        from PySide6.QtWidgets import QDialog
        from gui.hp48_edit_dialog import HP48EditDialog
        dlg = HP48EditDialog(initial_text=initial_text, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            return (dlg.result_mode, dlg.result_text)
        return None

    def _open_eqw_dialog(self, initial_expr: str = ""):
        from PySide6.QtWidgets import QDialog
        from gui.hp48_eqw_dialog import HP48EqwDialog
        dlg = HP48EqwDialog(initial_expr=initial_expr, parent=self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.result_expr:
            return (dlg.result_mode, dlg.result_expr)
        return None

    def _open_cmd_picker(self, items):
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton
        dlg = QDialog(self)
        dlg.setWindowTitle("CMD - Ultimas 4 lineas")
        dlg.setMinimumWidth(280)
        lay = QVBoxLayout(dlg)
        lw = QListWidget(dlg)
        for it in items[:4]:
            lw.addItem(it)
        if lw.count() > 0:
            lw.setCurrentRow(0)
        lay.addWidget(lw)
        btns = QHBoxLayout()
        btn_ok = QPushButton("OK", dlg)
        btn_cancel = QPushButton("Cancelar", dlg)
        btn_ok.setDefault(True)
        btns.addWidget(btn_ok)
        btns.addWidget(btn_cancel)
        lay.addLayout(btns)
        btn_ok.clicked.connect(dlg.accept)
        btn_cancel.clicked.connect(dlg.reject)
        lw.itemDoubleClicked.connect(lambda _: dlg.accept())
        if dlg.exec() == QDialog.DialogCode.Accepted and lw.currentItem() is not None:
            self.adapter.load_command_from_history(lw.currentItem().text())
            self.preview.update()


    def closeEvent(self, event):
        if getattr(self.adapter, "_auto_persist", False):
            self.adapter.save_state()
        super().closeEvent(event)


HP48Window = HP48GXWindow
