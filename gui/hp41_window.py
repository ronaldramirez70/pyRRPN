
"""
pyRRPN - HP-41 Visual Window
Archivo: gui/hp41_window.py
Version: 1.6.0
Python: 3.12
Framework: PySide6

Prototipo visual HP-41.

Extensiones:
- Superficie de diseño 256 x 512.
- Teclas small (ON, USER, PRGM, ALPHA) dibujadas programáticamente.
- Adaptacion geometrica del teclado original.
- Integracion de teclas small con MainWindow real.
- Annunciators sincronizados con MainWindow.
- Fuente HP-41 Character Set (41chrset.ttf) aplicada al LCD.
- Conservacion de HP41Adapter como intermediario del motor.
"""

import sys
import re

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QColor,
    QFont,
    QPainter,
    QPen,
    QLinearGradient,
)
from PySide6.QtWidgets import QApplication, QMainWindow, QWidget


class HP41Preview(QWidget):

    # =====================================================
    # SUPERFICIE DE DISEÑO
    # =====================================================

    DESIGN_WIDTH = 256
    DESIGN_HEIGHT = 512

    # =====================================================
    # DISPLAYS
    # =====================================================

    LCD_X = 14
    LCD_Y = 15
    LCD_WIDTH = 228
    LCD_HEIGHT = 40

    LCD_ANNUNCIATOR_X = 14
    LCD_ANNUNCIATOR_Y = 56
    LCD_ANNUNCIATOR_WIDTH = 228
    LCD_ANNUNCIATOR_HEIGHT = 14

    # =====================================================
    # SMALL KEYS (dibujadas programáticamente)
    # =====================================================

    SMALL_KEY_WIDTH = 45
    SMALL_KEY_HEIGHT = 16
    SMALL_KEY_Y = 79

    SMALL_KEYS = (
        ("ON", "on"),
        ("USER", "user"),
        ("PRGM", "prgm"),
        ("ALPHA", "alpha"),
    )

    # =====================================================
    # TECLADO PRINCIPAL
    # =====================================================

    KEY_WIDTH = 32
    KEY_HEIGHT = 28
    ENTER_WIDTH = 72

    BLOCK1_START_Y = 120
    ROW_SPACING = 46
    BLOCK_GAP = 54

    COL1_X = 23
    COL2_X = 69
    COL3_X = 116
    COL4_X = 162
    COL5_X = 208

    NUM_COL1_X = 23
    NUM_COL2_X = 83
    NUM_COL3_X = 143
    NUM_COL4_X = 203

    KEYBOARD_MARGIN_LEFT = 11
    KEYBOARD_WIDTH = 234
    KEYBOARD_MARGIN_TOP = 15
    KEYBOARD_MARGIN_BOTTOM = 15

    FOOTER_Y_OFFSET = 12

    # =====================================================
    # ANNUNCIATORS
    # =====================================================

    ANNUNCIATOR_LABELS = (
        "BAT",
        "USER",
        "G",
        "RAD",
        "SHIFT",
        "0",
        "1",
        "2",
        "3",
        "4",
        "PRGM",
        "ALPHA",
    )

    def __init__(self, adapter=None):

        super().__init__()

        self.adapter = adapter

        self.setFixedSize(
            self.DESIGN_WIDTH,
            self.DESIGN_HEIGHT
        )

        self.setMouseTracking(True)

        self.pressed_key = None

        self._calculate_layout()

        self.keys = self._build_keys()
        self.small_keys = self._build_small_keys()

        self.annunciator_states = {
            label: False
            for label in self.ANNUNCIATOR_LABELS
        }



    # =====================================================
    # ACCESO A MAINWINDOW
    # =====================================================

    def _get_main_window(self):
        """
        Obtiene el MainWindow real a traves de HP41Adapter.

        No crea otro motor.
        No modifica HP41Adapter.
        No modifica MainWindow.
        """

        if self.adapter is None:
            return None

        return getattr(
            self.adapter,
            "mw",
            None
        )

    # =====================================================
    # FUENTE DEL LCD HP-41
    # =====================================================

    def _get_lcd_font_family(self):
        """
        Obtiene la familia tipografica registrada por main.py.

        main.py carga fonts/41chrset.ttf y asigna la familia
        a MainWindow.HP41_FONT_FAMILY.

        Si la fuente no esta disponible, devuelve None para
        utilizar la fuente alternativa Courier New.

        No carga ni registra nuevamente la fuente.
        """

        main_window = self._get_main_window()

        if main_window is None:
            return None

        return getattr(
            main_window.__class__,
            "HP41_FONT_FAMILY",
            None
        )

    # =====================================================
    # CALCULO GEOMETRICO
    # =====================================================

    def _calculate_layout(self):
        """Calcula todas las posiciones derivadas"""

        self.row1_y = self.BLOCK1_START_Y

        self.row2_y = (
            self.row1_y + self.ROW_SPACING
        )

        self.row3_y = (
            self.row2_y + self.ROW_SPACING
        )

        self.row4_y = (
            self.row3_y + self.ROW_SPACING
        )

        self.num_row1_y = (
            self.row4_y + self.BLOCK_GAP
        )

        self.num_row2_y = (
            self.num_row1_y + self.ROW_SPACING
        )

        self.num_row3_y = (
            self.num_row2_y + self.ROW_SPACING
        )

        self.num_row4_y = (
            self.num_row3_y + self.ROW_SPACING
        )

        self.last_key_bottom = (
            self.num_row4_y + self.KEY_HEIGHT
        )

        self.keyboard_y = (
            self.BLOCK1_START_Y
            - self.KEYBOARD_MARGIN_TOP
        )

        self.keyboard_height = (
            self.last_key_bottom
            - self.keyboard_y
            + self.KEYBOARD_MARGIN_BOTTOM
        )

        self.yellow_border_y = (
            self.keyboard_y + 2
        )

        self.yellow_border_height = (
            self.keyboard_height - 4
        )

        self.footer_y = (
            self.last_key_bottom
            + self.FOOTER_Y_OFFSET
        )

    # =====================================================
    # TECLAS PRINCIPALES
    # =====================================================

    def _build_keys(self):

        keys = []

        # -------------------------------------------------
        # PRIMERA FILA
        # -------------------------------------------------

        row1 = [
            (self.COL1_X, "Σ+", "A"),
            (self.COL2_X, "1/x", "B"),
            (self.COL3_X, "√x", "C"),
            (self.COL4_X, "LOG", "D"),
            (self.COL5_X, "LN", "E"),
        ]

        labels1 = [
            "Σ−", "y^x", "x^2", "10^x", "e^x"
        ]

        for i, (x, main, sub) in enumerate(row1):

            keys.append({
                "x": x,
                "y": self.row1_y,
                "w": self.KEY_WIDTH,
                "h": self.KEY_HEIGHT,
                "main": main,
                "sub": sub,
                "secondary": labels1[i],
                "key_id": f"tecla1{i+1}",
            })

        # -------------------------------------------------
        # SEGUNDA FILA
        # -------------------------------------------------

        row2 = [
            (self.COL1_X, "x<>y", "F"),
            (self.COL2_X, "R↓", "G"),
            (self.COL3_X, "SIN", "H"),
            (self.COL4_X, "COS", "I"),
            (self.COL5_X, "TAN", "J"),
        ]

        labels2 = [
            "CLx", "%", "ASIN", "ACOS", "ATAN"
        ]

        for i, (x, main, sub) in enumerate(row2):

            keys.append({
                "x": x,
                "y": self.row2_y,
                "w": self.KEY_WIDTH,
                "h": self.KEY_HEIGHT,
                "main": main,
                "sub": sub,
                "secondary": labels2[i],
                "key_id": f"tecla2{i+1}",
            })

        # -------------------------------------------------
        # TERCERA FILA
        # -------------------------------------------------

        keys.append({
            "x": self.COL1_X,
            "y": self.row3_y,
            "w": self.KEY_WIDTH,
            "h": self.KEY_HEIGHT,
            "main": "",
            "sub": "",
            "secondary": "",
            "special": "shift",
            "key_id": "tecla31",
        })

        row3 = [
            (self.COL2_X, "XEQ", "K", "ASN"),
            (self.COL3_X, "STO", "L", "LBL"),
            (self.COL4_X, "RCL", "M", "GTO"),
            (self.COL5_X, "SST", "", "BST"),
        ]

        for i, (x, main, sub, secondary) in enumerate(row3):

            keys.append({
                "x": x,
                "y": self.row3_y,
                "w": self.KEY_WIDTH,
                "h": self.KEY_HEIGHT,
                "main": main,
                "sub": sub,
                "secondary": secondary,
                "key_id": f"tecla3{i+2}",
            })

        # -------------------------------------------------
        # CUARTA FILA
        # -------------------------------------------------

        keys.append({
            "x": self.COL1_X,
            "y": self.row4_y,
            "w": self.ENTER_WIDTH,
            "h": self.KEY_HEIGHT,
            "main": "ENTER↑",
            "sub": "N",
            "secondary": "CATALOG",
            "key_id": "tecla41",
        })

        row4 = [
            (self.COL3_X, "CHS", "O", "ISG"),
            (self.COL4_X, "EEX", "P", "RTN"),
            (self.COL5_X, "←", "", "CLx"),
        ]

        for i, (x, main, sub, secondary) in enumerate(row4):

            keys.append({
                "x": x,
                "y": self.row4_y,
                "w": self.KEY_WIDTH,
                "h": self.KEY_HEIGHT,
                "main": main,
                "sub": sub,
                "secondary": secondary,
                "key_id": f"tecla4{i+2}",
            })

        # -------------------------------------------------
        # FILAS NUMERICAS
        # -------------------------------------------------

        numeric_rows = [
            (
                self.num_row1_y,
                [
                    ("−", "Q", "x=y?"),
                    ("7", "R", "SF"),
                    ("8", "S", "CF"),
                    ("9", "T", "FS?"),
                ],
            ),
            (
                self.num_row2_y,
                [
                    ("+", "U", "x<=y?"),
                    ("4", "V", "BEEP"),
                    ("5", "W", "P-R"),
                    ("6", "X", "R-P"),
                ],
            ),
            (
                self.num_row3_y,
                [
                    ("×", "Y", "x>y?"),
                    ("1", "Z", "FIX"),
                    ("2", "=", "SCI"),
                    ("3", "?", "ENG"),
                ],
            ),
            (
                self.num_row4_y,
                [
                    ("÷", ":", "x=0?"),
                    ("0", "sp", "π"),
                    (".", ",", "LASTx"),
                    ("R/S", "", "VIEW"),
                ],
            ),
        ]

        numeric_x = [
            self.NUM_COL1_X,
            self.NUM_COL2_X,
            self.NUM_COL3_X,
            self.NUM_COL4_X,
        ]

        for r, (y, row) in enumerate(numeric_rows):

            for i, (main, sub, secondary) in enumerate(row):

                keys.append({
                    "x": numeric_x[i],
                    "y": y,
                    "w": self.KEY_WIDTH,
                    "h": self.KEY_HEIGHT,
                    "main": main,
                    "sub": sub,
                    "secondary": secondary,
                    "key_id": f"tecla{5+r}{i+1}",
                })

        return keys

    # =====================================================
    # SMALL KEYS
    # =====================================================

    def _build_small_keys(self):

        positions = [
            14,
            60,
            150,
            196,
        ]

        small_keys = []

        for definition, x in zip(
            self.SMALL_KEYS,
            positions
        ):

            name, key_id = definition

            small_keys.append({
                "name": name,
                "key_id": key_id,
                "x": x,
                "y": self.SMALL_KEY_Y,
                "w": self.SMALL_KEY_WIDTH,
                "h": self.SMALL_KEY_HEIGHT,
            })

        return small_keys

    # =====================================================
    # INTEGRACION SMALL KEYS
    # =====================================================

    def _dispatch_small_key(self, key):
        """
        Envia las cuatro teclas pequenas al MainWindow real.

        ON:
            MainWindow.on_key()

        USER:
            MainWindow.toggle_user()

        PRGM:
            MainWindow.toggle_prgm()

        ALPHA:
            HP41Adapter.press_key("teclaalpha")

        ALPHA conserva el mecanismo de pending
        implementado en MainWindow.press_key().
        """

        if self.adapter is None:
            return

        main_window = self._get_main_window()

        key_id = key.get("key_id")

        if key_id == "on":

            if main_window is None:
                return

            main_window.on_key()

        elif key_id == "user":

            if main_window is None:
                return

            main_window.toggle_user()

        elif key_id == "prgm":

            if main_window is None:
                return

            main_window.toggle_prgm()

        elif key_id == "alpha":

            self.adapter.press_key(
                "teclaalpha"
            )

        else:
            return

        self.update()

    # =====================================================
    # FUNCIONES DE DIBUJO
    # =====================================================

    def _rounded_rect(
        self,
        painter,
        x,
        y,
        w,
        h,
        fill,
        border="#777777",
        radius=1,
        no_border=False
    ):

        painter.setBrush(QColor(fill))

        if no_border:
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setPen(
                QPen(QColor(border), 0.8)
            )

        painter.drawRoundedRect(
            QRectF(x, y, w, h),
            radius,
            radius
        )

    def _text(
        self,
        painter,
        text,
        x,
        y,
        w,
        h,
        size=8,
        color="#FFFFFF",
        bold=False,
        alignment=Qt.AlignmentFlag.AlignCenter
    ):

        if not text:
            return

        font = QFont("Arial", size)
        font.setBold(bold)

        painter.setFont(font)
        painter.setPen(QColor(color))

        painter.drawText(
            QRectF(x, y, w, h),
            alignment,
            text
        )

    # =====================================================
    # CARCASA
    # =====================================================

    def _draw_case(self, painter):

        # Carcasa exterior
        gradient = QLinearGradient(0, 0, 256, 512)
        gradient.setColorAt(0, QColor("#555555"))
        gradient.setColorAt(0.5, QColor("#242424"))
        gradient.setColorAt(1, QColor("#090909"))

        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#050505"), 2))

        painter.drawRoundedRect(
            QRectF(5, 5, 246, 502), 4, 4
        )

        # Borde exterior
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#777777"), 1))

        painter.drawRect(QRectF(8, 8, 240, 496))

        # Marco del teclado
        self._rounded_rect(
            painter,
            self.KEYBOARD_MARGIN_LEFT,
            self.keyboard_y,
            self.KEYBOARD_WIDTH,
            self.keyboard_height,
            "#363636",
            "#080808",
            1
        )

        # Borde amarillo interior
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#E5B84E"), 1.2))
        painter.drawRect(QRectF(
            12,
            self.yellow_border_y,
            232,
            self.yellow_border_height
        ))

        # -------------------------------------------------
        # DISPLAY DE NUMEROS (LCD principal)
        # -------------------------------------------------

        self._rounded_rect(
            painter,
            self.LCD_X,
            self.LCD_Y,
            self.LCD_WIDTH,
            self.LCD_HEIGHT,
            "#c9d0b0",
            "#444444",
            1
        )

        # -------------------------------------------------
        # DISPLAY DE ANNUNCIATORS (LCD secundario)
        # -------------------------------------------------

        painter.setBrush(QColor("#c9d0b0"))
        painter.setPen(Qt.PenStyle.NoPen)

        painter.drawRect(QRectF(
            self.LCD_ANNUNCIATOR_X,
            self.LCD_ANNUNCIATOR_Y,
            self.LCD_ANNUNCIATOR_WIDTH,
            self.LCD_ANNUNCIATOR_HEIGHT
        ))

        # Bordes del annunciator
        painter.setPen(QPen(QColor("#444444"), 1))

        ax = self.LCD_ANNUNCIATOR_X
        ay = self.LCD_ANNUNCIATOR_Y
        aw = self.LCD_ANNUNCIATOR_WIDTH
        ah = self.LCD_ANNUNCIATOR_HEIGHT

        painter.drawLine(
            QPointF(ax, ay),
            QPointF(ax + aw, ay)
        )

        painter.drawLine(
            QPointF(ax, ay),
            QPointF(ax, ay + ah)
        )

        painter.drawLine(
            QPointF(ax + aw, ay),
            QPointF(ax + aw, ay + ah)
        )

    # =====================================================
    # DISPLAY
    # =====================================================

    def _draw_display(self, painter):

        display_text = (
            self.adapter.get_display()
            if self.adapter
            else "0.0000"
        )

        # -------------------------------------------------
        # FUENTE HP-41
        # -------------------------------------------------
        #
        # main.py registra 41chrset.ttf y almacena el nombre
        # de la familia en MainWindow.HP41_FONT_FAMILY.
        #
        # Se obtiene desde la clase del MainWindow real.
        # No se crea otra instancia del motor.
        #
        # Si no se pudo cargar la fuente, se utiliza
        # Courier New como alternativa.
        # -------------------------------------------------

        font_family = self._get_lcd_font_family()

        if font_family:
            font = QFont(font_family, 16)
        else:
            font = QFont("Courier New", 16)

        font.setBold(True)

        painter.setFont(font)
        painter.setPen(QColor("#000000"))

        painter.drawText(
            QRectF(
                self.LCD_X,
                self.LCD_Y + 4,
                self.LCD_WIDTH,
                self.LCD_HEIGHT - 8
            ),
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter,
            display_text
        )

    # =====================================================
    # ANNUNCIATORS
    # =====================================================

    def _read_annunciator_states(self):
        """
        Lee los annunciators reales de MainWindow.

        HP41Adapter.get_annunciators() devuelve:

            MainWindow.annunciators.text()

        No establece estados artificiales.
        No activa RAD o SHIFT por defecto.
        """

        states = {
            label: False
            for label in self.ANNUNCIATOR_LABELS
        }

        if self.adapter is None:
            self.annunciator_states = states
            return states

        annunciator_text = (
            self.adapter.get_annunciators()
        )

        if annunciator_text is None:
            self.annunciator_states = states
            return states

        # Se extraen las etiquetas presentes en el texto.
        #
        # Ejemplo:
        # "BAT USER G RAD SHIFT 01234 PRGM ALPHA"
        #
        # Los indicadores numericos se separan
        # individualmente para reconocer 01234.

        tokens = set(
            re.findall(
                r"[A-Z]+|[0-4]",
                str(annunciator_text).upper()
            )
        )

        for label in self.ANNUNCIATOR_LABELS:

            states[label] = (
                label in tokens
            )

        self.annunciator_states = states

        return states

    def _draw_annunciators(self, painter):

        # Obtener el estado actual del motor.
        states = self._read_annunciator_states()

        ann_font_size = 6
        ann_y = self.LCD_ANNUNCIATOR_Y
        ann_h = self.LCD_ANNUNCIATOR_HEIGHT

        # Orden HP-41C:
        # BAT USER G RAD SHIFT 01234 PRGM ALPHA

        visible_annunciators = [
            ("BAT", 18, 18),
            ("USER", 38, 22),
            ("G", 62, 6),
            ("RAD", 70, 18),
            ("SHIFT", 100, 26),
        ]

        for label, x, w in visible_annunciators:

            active = states.get(label, False)

            color = (
                "#000000"
                if active
                else "#a8b09a"
            )

            self._text(
                painter,
                label,
                x,
                ann_y,
                w,
                ann_h,
                ann_font_size,
                color,
                active,
                Qt.AlignmentFlag.AlignLeft
                | Qt.AlignmentFlag.AlignVCenter
            )

        # -------------------------------------------------
        # FLAGS NUMERICOS (01234)
        # -------------------------------------------------

        flags_start_x = 128
        flag_spacing = 7

        for i in range(5):

            digit = str(i)

            x = (
                flags_start_x
                + (i * flag_spacing)
            )

            active = states.get(
                digit,
                False
            )

            color = (
                "#000000"
                if active
                else "#a8b09a"
            )

            self._text(
                painter,
                digit,
                x,
                ann_y,
                7,
                ann_h,
                ann_font_size,
                color,
                active,
                Qt.AlignmentFlag.AlignCenter
                | Qt.AlignmentFlag.AlignVCenter
            )

        # -------------------------------------------------
        # PRGM
        # -------------------------------------------------

        prgm_x = (
            flags_start_x
            + (5 * flag_spacing)
            + 14
        )

        active = states.get(
            "PRGM",
            False
        )

        color = (
            "#000000"
            if active
            else "#a8b09a"
        )

        self._text(
            painter,
            "PRGM",
            prgm_x,
            ann_y,
            26,
            ann_h,
            ann_font_size,
            color,
            active,
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter
        )

        # -------------------------------------------------
        # ALPHA
        # -------------------------------------------------

        alpha_x = prgm_x + 32

        active = states.get(
            "ALPHA",
            False
        )

        color = (
            "#000000"
            if active
            else "#a8b09a"
        )

        self._text(
            painter,
            "ALPHA",
            alpha_x,
            ann_y,
            30,
            ann_h,
            ann_font_size,
            color,
            active,
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter
        )

    # =====================================================
    # SMALL KEYS
    # =====================================================

    def _draw_small_key(self, painter, key):
        """Dibuja una small_key con efecto 3D"""

        x = key["x"]
        y = key["y"]
        w = key["w"]
        h = key["h"]

        if self.pressed_key is key:
            y += 2

        # Sombra
        self._rounded_rect(
            painter,
            x + 1,
            y + 2,
            w,
            h,
            "#050505",
            "#050505",
            1
        )

        # Cuerpo
        self._rounded_rect(
            painter,
            x,
            y,
            w,
            h,
            "#1A1A1A",
            "#666666",
            1
        )

        # Mitad superior
        self._rounded_rect(
            painter,
            x + 1,
            y + 1,
            w - 2,
            h // 2,
            "#2A2A2A",
            "#1A1A1A",
            0
        )

        # Texto
        self._text(
            painter,
            key["name"],
            x,
            y,
            w,
            h,
            7,
            "#CCCCCC",
            True
        )

    def _draw_small_keys(self, painter):

        for key in self.small_keys:
            self._draw_small_key(
                painter,
                key
            )

    # =====================================================
    # SHIFT
    # =====================================================

    def _draw_shift(self, painter, key):

        x = key["x"]
        y = key["y"]
        w = key["w"]
        h = key["h"]

        self._rounded_rect(
            painter,
            x,
            y,
            w,
            h,
            "#E7A82E",
            "#F5D27C",
            1
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            QColor("#F8C75D")
        )

        painter.drawRect(
            QRectF(
                x + 2,
                y + 2,
                w - 4,
                12
            )
        )

        painter.setBrush(
            QColor("#C98723")
        )

        painter.drawRect(
            QRectF(
                x + 2,
                y + 15,
                w - 4,
                11
            )
        )

    # =====================================================
    # TECLAS PRINCIPALES
    # =====================================================

    def _draw_key(self, painter, key):

        x = key["x"]
        y = key["y"]
        w = key["w"]
        h = key["h"]

        if self.pressed_key is key:
            y += 2

        if key.get("special") == "shift":

            self._draw_shift(
                painter,
                key
            )

            return

        self._text(
            painter,
            key["secondary"],
            x - 8,
            y - 13,
            w + 16,
            12,
            8,
            "#E5B84E",
            True
        )

        # Sombra
        self._rounded_rect(
            painter,
            x + 1,
            y + 2,
            w,
            h,
            "#050505",
            "#050505"
        )

        # Cuerpo
        self._rounded_rect(
            painter,
            x,
            y,
            w,
            h,
            "#111111",
            "#999999"
        )

        # Mitad superior
        self._rounded_rect(
            painter,
            x + 2,
            y + 2,
            w - 4,
            12,
            "#353A39",
            "#252525",
            0
        )

        # Mitad inferior
        self._rounded_rect(
            painter,
            x + 2,
            y + 15,
            w - 4,
            11,
            "#211E1B",
            "#252525",
            0
        )

        main = key["main"]
        sub = key["sub"]

        main_size = 10

        if len(main) >= 5:
            main_size = 6

        elif len(main) == 4:
            main_size = 8

        self._text(
            painter,
            main,
            x + 1,
            y + 1,
            w - 2,
            14,
            main_size,
            "#FFFFFF",
            True
        )

        self._text(
            painter,
            sub,
            x + 1,
            y + 14,
            w - 2,
            12,
            9,
            "#76C9C9",
            True
        )

    # =====================================================
    # FOOTER
    # =====================================================

    def _draw_footer(self, painter):

        self._text(
            painter,
            "py41C",
            179,
            self.footer_y,
            59,
            14,
            9,
            "#D7B957",
            True
        )

        painter.setPen(
            QPen(QColor("#D7B957"), 1)
        )

        painter.drawLine(
            QPointF(13, self.footer_y + 9),
            QPointF(174, self.footer_y + 9)
        )

        painter.drawLine(
            QPointF(237, self.footer_y + 9),
            QPointF(243, self.footer_y + 9)
        )

    # =====================================================
    # RENDERIZADO
    # =====================================================

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform
        )

        painter.fillRect(
            self.rect(),
            QColor("#202020")
        )

        scale = min(
            self.width() / self.DESIGN_WIDTH,
            self.height() / self.DESIGN_HEIGHT
        )

        offset_x = (
            self.width()
            - self.DESIGN_WIDTH * scale
        ) / 2

        offset_y = (
            self.height()
            - self.DESIGN_HEIGHT * scale
        ) / 2

        painter.translate(
            offset_x,
            offset_y
        )

        painter.scale(
            scale,
            scale
        )

        self._draw_case(painter)
        self._draw_display(painter)
        self._draw_annunciators(painter)
        self._draw_small_keys(painter)

        for key in self.keys:

            self._draw_key(
                painter,
                key
            )

        self._draw_footer(painter)

        painter.end()

    # =====================================================
    # HIT TEST
    # =====================================================

    def _hit_test(self, position):

        scale = min(
            self.width() / self.DESIGN_WIDTH,
            self.height() / self.DESIGN_HEIGHT
        )

        offset_x = (
            self.width()
            - self.DESIGN_WIDTH * scale
        ) / 2

        offset_y = (
            self.height()
            - self.DESIGN_HEIGHT * scale
        ) / 2

        x = (
            position.x() - offset_x
        ) / scale

        y = (
            position.y() - offset_y
        ) / scale

        # Primero: teclas pequeñas.

        for key in self.small_keys:

            rect = QRectF(
                key["x"],
                key["y"],
                key["w"],
                key["h"]
            )

            if rect.contains(x, y):
                return key

        # Despues: teclado principal.

        for key in self.keys:

            rect = QRectF(
                key["x"],
                key["y"],
                key["w"],
                key["h"]
            )

            if rect.contains(x, y):
                return key

        return None

    # =====================================================
    # INTERACCION
    # =====================================================

    def mousePressEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:

            self.pressed_key = self._hit_test(
                event.position()
            )

            if self.pressed_key and self.adapter:

                key_id = self.pressed_key.get(
                    "key_id",
                    ""
                )

                # -----------------------------------------
                # SMALL KEYS
                # -----------------------------------------

                if key_id in (
                    "on",
                    "user",
                    "prgm",
                    "alpha",
                ):

                    self._dispatch_small_key(
                        self.pressed_key
                    )

                # -----------------------------------------
                # TECLADO PRINCIPAL
                # -----------------------------------------

                else:

                    if key_id:
                        self.adapter.press_key(key_id)

            self.update()

    def mouseReleaseEvent(self, event):

        self.pressed_key = None

        self.update()


# =========================================================
# HP41 WINDOW
# =========================================================

class HP41Window(QMainWindow):

    def __init__(self, adapter=None):

        super().__init__()

        self.adapter = adapter

        self.setWindowTitle(
            "pyRRPN - HP-41 Visual Preview 1.1.0"
        )

        self.setCentralWidget(HP41Preview(adapter))

        # HP41Preview.__init__
        self.setFixedSize(256, 532)   # en lugar de setMinimumSize(256, 512)

        # v1.9.0: menú de configuración (para volver a BMP)
        self._build_menu()

    def _build_menu(self):
        """Menú de configuración (permite cambiar GUI y módulos)."""
        menubar = self.menuBar()

        menu_config = menubar.addMenu("&Configuración")
        action_modules = menu_config.addAction("&Módulos...")
        action_modules.triggered.connect(self._open_config)

        menu_help = menubar.addMenu("A&yuda")
        action_about = menu_help.addAction("&Acerca de...")
        action_about.triggered.connect(self._show_about)

    def _open_config(self):
        """Abre el diálogo de configuración (delega a MainWindow)."""
        if self.adapter and self.adapter.mw:
            self.adapter.mw.open_config()

    def _show_about(self):
        """Muestra el diálogo 'Acerca de' (delega a MainWindow)."""
        if self.adapter and self.adapter.mw:
            self.adapter.mw.show_about()


# =========================================================
# EJECUCION INDEPENDIENTE
# =========================================================

def main():

    app = QApplication(sys.argv)

    app.setStyle("Fusion")

    window = HP41Window()

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
