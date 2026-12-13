import math
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from gui.hp48_adapter import HP48Adapter
from gui.hp48_window import HP48GXWindow
from gui.mainwindow import MainWindow


class TestHP48Gui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.mw = MainWindow(continuous_program=False)
        self.adapter = HP48Adapter(self.mw)

    def tearDown(self):
        self.mw.close()

    def test_initial_stack_levels_blank_above_x(self):
        state = self.adapter.get_display_state()
        self.assertEqual(state["levels"][:3], ["", "", ""])
        self.assertEqual(state["levels"][3], "0.0000")

    def test_arithmetic_and_stack_depth(self):
        for k in ("r7c4", "r4c1_enter", "r6c2", "r8c5"):  # 3 ENTER 4 +
            self.adapter.press_key(k)
        self.assertAlmostEqual(self.mw.stack.X, 7.0)

    def test_scientific_and_shifts(self):
        # 5 -> LSHIFT + SQRT (X^2) = 25
        self.adapter.press_key("r6c3")
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r3c4")
        self.assertAlmostEqual(self.mw.stack.X, 25.0)

        # SQRT -> 5
        self.adapter.press_key("r3c4")
        self.assertAlmostEqual(self.mw.stack.X, 5.0)

        # RSHIFT + Y^X -> LOG(100) = 2
        self.adapter.press_key("r7c2")
        self.adapter.press_key("r8c2")
        self.adapter.press_key("r8c2")
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r3c5")
        self.assertAlmostEqual(self.mw.stack.X, 2.0)

    def test_swap_drop_clear_and_pi(self):
        self.adapter.press_key("r7c1_rshift")  # limpiar shift previo si hubiera
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r8c4")  # LSHIFT + SPC -> PI
        self.assertAlmostEqual(self.mw.stack.X, math.pi, places=6)

        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r7c3")  # 2
        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r2c6")  # LSHIFT + RIGHT -> SWAP
        self.assertAlmostEqual(self.mw.stack.X, math.pi, places=6)

        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c6")  # LSHIFT + <- -> DROP
        self.assertAlmostEqual(self.mw.stack.X, 2.0)

        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c5")  # LSHIFT + DEL -> CLEAR
        self.assertEqual(self.mw.stack.X, 0.0)
        self.assertEqual(self.adapter.get_display_state()["levels"][:3], ["", "", ""])

    def test_menus_and_window_render(self):
        # RSHIFT + ENTER -> MATR menu
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.active_menu, "MATR")

        # NXT / PREV
        self.adapter.press_key("r1c6")
        self.assertEqual(self.adapter.menu_page, 1)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r1c6")
        self.assertEqual(self.adapter.menu_page, 0)

        win = HP48GXWindow(self.adapter)
        win.show()
        win.preview.repaint()
        win.close()


    def test_modes_flags_and_sto_rcl(self):
        # RSHIFT + CST -> MODES
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r1c3")
        self.assertEqual(self.adapter.active_menu, "MODES")

        # Softkey B en MODES -> RAD
        self.adapter.press_key("soft_B")
        self.assertEqual(self.mw.angle_mode, "RAD")

        # NXT -> pagina 2 de MODES (CMPLX, DEC,, SF, CF, FS?, FC?)
        self.adapter.press_key("r1c6")
        self.adapter.press_key("soft_A")  # CMPLX -> Flag 9 True
        self.assertTrue(self.mw.flags_numeric.get(9, False))
        self.assertIn("CMPLX", self.adapter.get_display_state()["header"])

        # DEC, -> Flag 28 True
        self.adapter.press_key("soft_B")
        self.assertTrue(self.mw.flags_numeric.get(28, False))

        # STO 01 / RCL 01
        self.adapter.press_key("r5c2")  # 7
        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r2c2")  # STO
        self.adapter.press_key("r8c2")  # 0
        self.adapter.press_key("r7c2")  # 1
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c5")  # CLEAR
        self.assertEqual(self.mw.stack.X, 0.0)
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r2c2")  # RCL
        self.adapter.press_key("r8c2")  # 0
        self.adapter.press_key("r7c2")  # 1
        self.assertAlmostEqual(self.mw.stack.X, 7.0)

    def test_command_line_edit_cancel_multi_token_and_alpha(self):
        # Edicion + cancelacion con ON sin alterar X
        self.adapter.press_key("r7c2")  # 1
        self.adapter.press_key("r7c3")  # 2
        self.assertTrue(self.adapter.get_display_state()["cmd_active"])
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "12")
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "")
        self.adapter.press_key("r4c6")  # <-
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "1")
        self.adapter.press_key("r8c1_on")  # ON cancela
        self.assertFalse(self.adapter.get_display_state()["cmd_active"])
        self.assertEqual(self.mw.stack.X, 0.0)

        # Entrada multi-token RPN: "5 3 +" -> 8.0
        for k in ("r6c3", "r8c4", "r7c4", "r8c4", "r8c5", "r4c1_enter"):
            self.adapter.press_key(k)
        self.assertAlmostEqual(self.mw.stack.X, 8.0)

        # ALPHA A-Z: soft_A..soft_F -> "ABCDEF", luego ON cancela
        self.adapter.press_key("r5c1_alpha")  # ALPHA ON
        for k in ("soft_A", "soft_B", "soft_C", "soft_D", "soft_E", "soft_F"):
            self.adapter.press_key(k)
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "ABCDEF")
        self.adapter.press_key("r8c1_on")  # cancela cmd_line y alpha

        # ALPHA + SQRT real -> "9" ENTER ALPHA S(r3c1) Q(r2c5) R(r2c6) T(r3c2) ENTER -> 3.0
        self.adapter.press_key("r5c4")  # 9
        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r5c1_alpha")  # ALPHA ON
        for k in ("r3c1", "r2c5", "r2c6", "r3c2"):  # S Q R T
            self.adapter.press_key(k)
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "SQRT")
        self.adapter.press_key("r4c1_enter")
        self.assertAlmostEqual(self.mw.stack.X, 3.0)


    def test_hp48_stack_no_t_replication_and_unlimited_depth(self):
        # 1 ENTER no debe mostrar 2: 0.0000
        self.adapter.press_key("r7c2")  # 1
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.get_display_state()["levels"][:3], ["", "", ""])

        # 2 ENTER 3 ENTER 4 ENTER 5 ENTER -> 5 niveles (1 en extra_stack)
        for k in ("r7c3", "r4c1_enter", "r7c4", "r4c1_enter", "r6c2", "r4c1_enter", "r6c3", "r4c1_enter"):
            self.adapter.press_key(k)
        self.assertEqual(len(self.adapter.extra_stack), 1)

        # + + + + -> 15.0 y niveles 4..2 vacios (sin replicar T)
        for _ in range(4):
            self.adapter.press_key("r8c5")
        self.assertAlmostEqual(self.mw.stack.X, 15.0)
        self.assertEqual(self.mw.stack.Y, 0.0)
        self.assertEqual(self.mw.stack.Z, 0.0)
        self.assertEqual(self.mw.stack.T, 0.0)
        self.assertEqual(self.adapter.get_display_state()["levels"][:3], ["", "", ""])


    def test_navigation_history_roll_edit_and_lastx(self):
        # 1 ENTER 2 ENTER 3 ENTER -> R_down (r2c5) y R_up (r1c5)
        for k in ("r7c2", "r4c1_enter", "r7c3", "r4c1_enter", "r7c4", "r4c1_enter"):
            self.adapter.press_key(k)
        self.assertAlmostEqual(self.mw.stack.X, 3.0)
        self.adapter.press_key("r2c5")  # DOWN -> R_down: X=2.0
        self.assertAlmostEqual(self.mw.stack.X, 2.0)
        self.adapter.press_key("r1c5")  # UP -> R_up: X=3.0
        self.assertAlmostEqual(self.mw.stack.X, 3.0)

        # RIGHT sin shift -> SWAP (X pasa a 2.0)
        self.adapter.press_key("r2c6")
        self.assertAlmostEqual(self.mw.stack.X, 2.0)

        # LEFT -> EDIT carga X en cmd_line y ON cancela
        self.adapter.press_key("r2c4")
        self.assertTrue(self.adapter.get_display_state()["cmd_active"])
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "2")
        self.adapter.press_key("r8c1_on")
        self.assertFalse(self.adapter.get_display_state()["cmd_active"])

        # RSHIFT + +/- -> CMD recupera ultimo comando ("3")
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r4c3")
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "3")
        self.adapter.press_key("r8c1_on")

        # LSHIFT + EVAL -> LASTX tras 5 ENTER 3 + (=8.0, lastx=3.0)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c5")  # CLEAR
        for k in ("r6c3", "r4c1_enter", "r7c4", "r8c5"):
            self.adapter.press_key(k)
        self.assertAlmostEqual(self.mw.stack.X, 8.0)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r2c3")  # LSHIFT + EVAL -> LASTX
        self.assertAlmostEqual(self.mw.stack.X, 3.0)
        self.assertAlmostEqual(self.mw.stack.Y, 8.0)


    def test_var_menu_lists_and_recalls_registers(self):
        # Sin registros -> fallback de accesos rapidos
        self.adapter.press_key("r1c4")  # VAR
        self.assertEqual(self.adapter.active_menu, "VAR")
        self.assertIn("STO", self.adapter.get_display_state()["menu_labels"])

        # Guardar 42 en R01 y verificar que VAR lo liste y recupere al pulsar soft_A
        for k in ("r6c2", "r7c3", "r4c1_enter", "r2c2", "r8c2", "r7c2"):  # 4 2 ENTER STO 0 1
            self.adapter.press_key(k)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c5")  # CLEAR
        self.adapter.press_key("r1c4")  # VAR
        labels = self.adapter.get_display_state()["menu_labels"]
        self.assertEqual(labels[0], "R01")
        self.adapter.press_key("soft_A")
        self.assertAlmostEqual(self.mw.stack.X, 42.0)


    def test_rows_5_to_8_delimiters_user_and_menus(self):
        # LSHIFT + ALPHA -> USER anunciador
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r5c1_alpha")
        self.assertTrue(self.adapter.get_display_state()["user"])

        # LSHIFT + * -> "[]" con cursor dentro, luego "1" queda "[1]"
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r6c5")
        self.adapter.press_key("r7c2")
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "[1]")
        self.adapter.press_key("r8c1_on")

        # RSHIFT + 5 -> STAT (?+, MEAN)
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r6c3")
        self.assertEqual(self.adapter.active_menu, "STAT")
        self.assertIn("\u03A3+", self.adapter.get_display_state()["menu_labels"])

        # RSHIFT + 4 -> TIME
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r6c2")
        self.assertEqual(self.adapter.active_menu, "TIME")
        self.assertIn("HMS", self.adapter.get_display_state()["menu_labels"])

        # RSHIFT + 7 -> SOLVE
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r5c2")
        self.assertEqual(self.adapter.active_menu, "SOLVE")
        self.assertIn("MSOLVE", self.adapter.get_display_state()["menu_labels"])


    def test_module_config_dialog_includes_hp48_option(self):
        from gui.module_config_dialog import ModuleConfigDialog
        dlg = ModuleConfigDialog(self.mw.pymodules, ["PyMATH"], gui="hp48")
        self.assertEqual(dlg.get_gui(), "hp48")
        dlg.close()


    def test_eval_expression_xrooty_undo_and_stack_units_menus(self):
        # EVAL de expresion algebraica: '2+3*4' -> 14.0
        self.adapter.press_key("r2c1")  # '
        for k in ("r7c3", "r8c5", "r7c4", "r6c5", "r6c2"):  # 2 + 3 * 4
            self.adapter.press_key(k)
        self.adapter.press_key("r2c1")  # '
        self.adapter.press_key("r2c3")  # EVAL
        self.assertAlmostEqual(self.mw.stack.X, 14.0)

        # UNDO (RSHIFT + EVAL) vuelve a 0.0
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r2c3")
        self.assertAlmostEqual(self.mw.stack.X, 0.0)

        # x?y: 8 ENTER 3 RSHIFT+SQRT -> 2.0
        for k in ("r5c3", "r4c1_enter", "r7c4", "r7c1_rshift", "r3c4"):
            self.adapter.press_key(k)
        self.assertAlmostEqual(self.mw.stack.X, 2.0)
        self.assertEqual(self.mw.stack.Y, 0.0)

        # RSHIFT + UP -> STACK menu, RSHIFT + 6 -> UNITS menu
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r1c5")
        self.assertEqual(self.adapter.active_menu, "STACK")
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r6c4")
        self.assertEqual(self.adapter.active_menu, "UNITS")


    def test_hp48_window_has_options_menu_for_config(self):
        win = HP48GXWindow(self.adapter)
        actions = [a.text() for m in win.menuBar().actions() if m.menu() for a in m.menu().actions() if a.text()]
        self.assertTrue(any("Configuraci" in a for a in actions))
        win.close()


    def test_command_line_cursor_shifts_backspace_and_del(self):
        # Escribir "12345" -> cursor en 5
        for k in ("r7c2", "r7c3", "r7c4", "r6c2", "r6c3"):
            self.adapter.press_key(k)
        self.assertEqual(self.adapter.cmd_cursor, 5)

        # DEL al final no borra nada
        self.adapter.press_key("r4c5")
        self.assertEqual(self.adapter.cmd_line, "12345")

        # LEFT + LEFT -> cursor en 3, DEL borra '4' (en el cursor) -> "1235"
        self.adapter.press_key("r2c4")
        self.adapter.press_key("r2c4")
        self.assertEqual(self.adapter.cmd_cursor, 3)
        self.adapter.press_key("r4c5")
        self.assertEqual(self.adapter.cmd_line, "1235")

        # <- (backspace) borra a la izquierda ('3') -> "125", cursor en 2
        self.adapter.press_key("r4c6")
        self.assertEqual(self.adapter.cmd_line, "125")
        self.assertEqual(self.adapter.cmd_cursor, 2)

        # Verde (RSHIFT) + LEFT -> inicio (0), Morada (LSHIFT) + RIGHT -> final (3)
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r2c4")
        self.assertEqual(self.adapter.cmd_cursor, 0)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r2c6")
        self.assertEqual(self.adapter.cmd_cursor, 3)

        # LSHIFT + UP -> inicio (0), RSHIFT + DOWN -> final (3)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r1c5")
        self.assertEqual(self.adapter.cmd_cursor, 0)
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r2c5")
        self.assertEqual(self.adapter.cmd_cursor, 3)
        self.adapter.press_key("r8c1_on")


    def test_verde_entry_program_mode_enter_and_cancel(self):
        # Verde (RSHIFT) + ALPHA -> modo PRG en header
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r5c1_alpha")
        self.assertEqual(self.adapter.entry_mode, "PRG")
        self.assertIn("PRG", self.adapter.get_display_state()["header"])

        # En modo PRG, 5 SPC 3 + no ejecuta hasta ENTER
        for k in ("r6c3", "r8c4", "r7c4", "r8c5"):  # 5 SPC 3 +
            self.adapter.press_key(k)
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.mw.stack.X, 0.0)
        self.adapter.press_key("r4c1_enter")
        self.assertAlmostEqual(self.mw.stack.X, 8.0)
        self.assertEqual(self.adapter.entry_mode, "IMM")

        # CANCEL (ON) en modo PRG anula toda la linea y vuelve a IMM sin tocar X
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r5c1_alpha")  # PRG
        self.adapter.press_key("r7c2")
        self.adapter.press_key("r3c1")  # SIN
        self.assertTrue(self.adapter.cmd_active)
        self.adapter.press_key("r8c1_on")
        self.assertFalse(self.adapter.cmd_active)
        self.assertEqual(self.adapter.entry_mode, "IMM")
        self.assertAlmostEqual(self.mw.stack.X, 8.0)

        # Ejemplo exacto: 12 SPC 100 VERDE+ENTRY VERDE+LOG -> "12 100 LOG " -> ENTER => X=2.0, Y=12.0
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c5")  # CLEAR
        for k in ("r7c2", "r7c3", "r8c4", "r7c2", "r8c2", "r8c2"):  # 1 2 SPC 1 0 0
            self.adapter.press_key(k)
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r5c1_alpha")  # VERDE + ENTRY -> PRG
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r3c5")  # VERDE + LOG
        self.assertEqual(self.adapter.cmd_line, "12 100 LOG ")
        self.adapter.press_key("r4c1_enter")
        self.assertAlmostEqual(self.mw.stack.X, 2.0)
        self.assertAlmostEqual(self.mw.stack.Y, 12.0)
        self.assertEqual(self.adapter.entry_mode, "IMM")
        self.adapter.press_key("r7c5")  # "-" directo -> 10.0
        self.assertAlmostEqual(self.mw.stack.X, 10.0)


    def test_cmd_history_keeps_last_4_and_picker_loads_selection(self):
        for val_key in ("r7c2", "r7c3", "r7c4", "r6c2", "r6c3"):  # 1, 2, 3, 4, 5
            self.adapter.press_key(val_key)
            self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.cmd_history, ["2", "3", "4", "5"])

        captured = []
        self.adapter._on_cmd_picker = lambda items: (
            captured.extend(items),
            self.adapter.load_command_from_history(items[2]),  # elige "3"
        )
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r4c3")  # Verde + CMD (+/-)
        self.assertEqual(captured, ["5", "4", "3", "2"])
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.cmd_line, "3")



    def test_object_stack_types_eval_and_ops(self):
        from core.hp48_objects import HP48Algebraic, HP48Complex, HP48List, HP48Program, HP48String

        # Algebraico con ENTER queda en pila sin evaluar; EVAL lo evalua
        self.adapter.load_command_from_history("'2+3*4'")
        self.adapter.press_key("r4c1_enter")
        self.assertIsInstance(self.adapter.obj_stack[0], HP48Algebraic)
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "'2+3*4'")
        self.adapter.press_key("r2c3")  # EVAL
        self.assertAlmostEqual(self.adapter.obj_stack[0], 14.0)

        # Complejos: (1,2) ENTER (3,4) ENTER + => (4, 6)
        self.adapter.load_command_from_history("(1,2)")
        self.adapter.press_key("r4c1_enter")
        self.adapter.load_command_from_history("(3,4)")
        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r8c5")  # +
        self.assertEqual(self.adapter.obj_stack[0], HP48Complex(4.0, 6.0))
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "(4.0000, 6.0000)")

        # Cadenas: "HOLA" + " MUNDO" => "HOLA MUNDO"
        self.adapter.load_command_from_history('"HOLA"')
        self.adapter.press_key("r4c1_enter")
        self.adapter.load_command_from_history('" MUNDO"')
        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r8c5")
        self.assertEqual(self.adapter.obj_stack[0], HP48String("HOLA MUNDO"))

        # Listas: { 1 2 } + { 3 4 }
        self.adapter.load_command_from_history("{ 1 2 }")
        self.adapter.press_key("r4c1_enter")
        self.adapter.load_command_from_history("{ 3 4 }")
        self.adapter.press_key("r4c1_enter")
        self.adapter.press_key("r8c5")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([1.0, 2.0, 3.0, 4.0]))

        # Programa: « 5 3 + » con ENTER queda en pila; EVAL lo ejecuta => 8.0
        self.adapter.load_command_from_history("« 5 3 + »")
        self.adapter.press_key("r4c1_enter")
        self.assertIsInstance(self.adapter.obj_stack[0], HP48Program)
        self.adapter.press_key("r2c3")  # EVAL
        self.assertAlmostEqual(self.adapter.obj_stack[0], 8.0)


    def test_complex_comma_via_lshift_dot_and_keyboard(self):
        # Via teclas HP-48: Morada+/ -> (), 1, Morada+. -> ",", 2, ENTER => (1.0000, 2.0000)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r5c5")  # / -> () con cursor en 1
        self.adapter.press_key("r7c2")  # 1
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r8c3")  # Morada + . -> ,
        self.adapter.press_key("r7c3")  # 2
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "(1,2)")
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "(1.0000, 2.0000)")

        # Via teclado fisico directo: (3,4) ENTER + => (4.0000, 6.0000)
        for ch in ("(", "3", ",", "4", ")", "ENTER", "+"):
            self.adapter.press_key(ch)
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "(4.0000, 6.0000)")


    def test_verde_minus_inserts_quotes(self):
        # Verde (RSHIFT) + "-" -> "" con cursor en medio (1)
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r7c5")
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], '""')
        self.assertEqual(self.adapter.cmd_cursor, 1)
        self.assertTrue(self.adapter.alpha)
        self.adapter.press_key("r1c2")  # H
        self.adapter.press_key("r2c3")  # O
        self.adapter.press_key("r1c6")  # L
        self.adapter.press_key("soft_A")  # A
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.get_display_state()["levels"][3], '"HOLA"')


    def test_pc_keyboard_letters_inside_quotes(self):
        # Verde + "-" -> "" y luego letras directas del teclado PC sin activar ALPHA
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("r7c5")
        for ch in ("H", "O", "L", "A"):
            self.adapter.press_key(ch)
        self.adapter.press_key("ENTER")
        self.assertEqual(self.adapter.get_display_state()["levels"][3], '"HOLA"')


    def test_program_delimiters_and_unclosed_algebraic(self):
        # Morada + "-" -> <<>> y dentro 5 SPC 3 + ENTER => << 5 3 + >>, luego EVAL => 8.0
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r7c5")  # <<>>
        for k in ("r6c3", "r8c4", "r7c4", "r8c5"):  # 5 SPC 3 +
            self.adapter.press_key(k)
        self.assertEqual(self.adapter.get_display_state()["cmd_line"], "«5 3 +»")
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "« 5 3 + »")
        self.adapter.press_key("r2c3")  # EVAL
        self.assertAlmostEqual(self.adapter.obj_stack[0], 8.0)

        # '2+3*4 sin comilla final + ENTER => '2+3*4', luego EVAL => 14.0
        self.adapter.press_key("r2c1")  # '
        for k in ("r7c3", "r8c5", "r7c4", "r6c5", "r6c2"):
            self.adapter.press_key(k)
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "'2+3*4'")
        self.adapter.press_key("r2c3")  # EVAL
        self.assertAlmostEqual(self.adapter.obj_stack[0], 14.0)


    def test_pyedit_menu_operations_and_in_place_replace(self):
        # Poner "{ 1 2 3 }" en nivel 1 y "99" en nivel 2
        self.adapter.load_command_from_history("99")
        self.adapter.press_key("r4c1_enter")
        self.adapter.load_command_from_history("{ 1 2 3 }")
        self.adapter.press_key("r4c1_enter")

        # Morada + +/- abre EDIT menu
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c3")
        self.assertEqual(self.adapter.active_menu, "EDIT")
        self.assertEqual(
            self.adapter.get_display_state()["menu_labels"],
            ["BEG", "END", "CUT\u2190", "CUT\u2192", "CLR", "EXIT"],
        )

        # BEG -> cursor 0; SKIP-> avanza token; COPY + END + PASTE
        self.adapter.press_key("soft_A")  # BEG
        self.assertEqual(self.adapter.cmd_cursor, 0)
        self.adapter.press_key("r1c6")  # NXT -> pag 2
        self.assertEqual(
            self.adapter.get_display_state()["menu_labels"],
            ["COPY", "PASTE", "SKIP\u2190", "SKIP\u2192", "INS", "CANCL"],
        )
        self.adapter.press_key("soft_D")  # SKIP->
        self.assertGreater(self.adapter.cmd_cursor, 0)
        self.adapter.press_key("soft_A")  # COPY
        self.adapter.press_key("r1c6")  # NXT -> pag 1

        # CUT-> corta desde cursor hasta el final, luego CANCL restaura pila sin cambios
        self.adapter.press_key("soft_D")  # CUT->
        self.assertLess(len(self.adapter.cmd_line), 15)
        self.adapter.press_key("r1c6")  # pag 2
        self.adapter.press_key("soft_F")  # CANCL
        self.assertFalse(self.adapter.cmd_active)
        self.assertEqual(self.adapter.active_menu, "MTH")
        self.assertEqual(len(self.adapter.obj_stack), 2)

        # Editar de nuevo, CLR + reemplazar texto y confirmar con EXIT (sin duplicar nivel 1)
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c3")  # EDIT
        self.adapter.press_key("soft_E")  # CLR
        self.assertEqual(self.adapter.cmd_line, "")
        self.adapter.load_command_from_history("{ 1 2 4 }")
        self.adapter.press_key("soft_F")  # EXIT
        self.assertFalse(self.adapter.cmd_active)
        self.assertEqual(self.adapter.active_menu, "MTH")
        self.assertEqual(len(self.adapter.obj_stack), 2)
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "{  1.0000  2.0000  4.0000 }")
        self.assertEqual(self.adapter.get_display_state()["levels"][2], " 99.0000")


    def test_equation_writer_morada_enter_stack_edit_and_eval(self):
        from core.hp48_objects import HP48Algebraic
        from gui.hp48_eqw_dialog import HP48EqwDialog

        # Morada + ENTER apila '2+3*4' sin evaluar
        self.adapter._on_eqw = lambda init: ("STACK", "2+3*4")
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("2+3*4"))

        # Morada + ENTER sobre algebraico existente lo edita en sitio y EVAL evalua
        seen = []
        self.adapter._on_eqw = lambda init: (seen.append(init), ("EVAL", f"({init})+1"))[1]
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r4c1_enter")
        self.assertEqual(seen, ["2+3*4"])
        self.assertEqual(len(self.adapter.obj_stack), 1)
        self.assertAlmostEqual(self.adapter.obj_stack[0], 15.0)

        # Dialogo HP48EqwDialog renderiza LaTeX real a QPixmap en vivo
        dlg = HP48EqwDialog("(a+b)/2")
        self.assertEqual(dlg.current_latex, r"\frac{a + b}{2}")
        self.assertIsNotNone(dlg.latex_lbl.pixmap())
        self.assertFalse(dlg.latex_lbl.pixmap().isNull())
        dlg.close()


    def test_pyedit_dialog_and_morada_down(self):
        from core.hp48_objects import HP48Program
        from gui.hp48_edit_dialog import HP48EditDialog

        self.adapter.load_command_from_history("\u00AB 5 3 + \u00BB")
        self.adapter.press_key("r4c1_enter")
        seen = []
        self.adapter._on_pyedit = lambda txt: (seen.append(txt), ("SAVE", "\u00AB 10 2 * \u00BB"))[1]
        self.adapter.press_key("r6c1_lshift")
        self.adapter.press_key("r2c5")  # Morada + DOWN -> _open_pyedit
        self.assertEqual(seen, ["\u00AB 5 3 + \u00BB"])
        self.assertEqual(self.adapter.obj_stack[0], HP48Program("10 2 *"))

        dlg = HP48EditDialog("\u00AB 5 3 + \u00BB")
        self.assertIn("Programa", dlg.kind_lbl.text())
        self.assertIn("OK", dlg.status_lbl.text())
        dlg.close()

    def test_row2_row3_algebraic_shifts_and_clear_cmd(self):
        # Verde + RIGHT en cmd_active mueve cursor al final sin hacer X<>Y
        self.adapter.press_key("1")
        self.adapter.press_key("ENTER")
        self.adapter.press_key("2")
        self.adapter.press_key("ENTER")
        self.adapter.press_key("TICK")
        self.adapter.press_key("X")
        self.adapter.press_key("LEFT")
        self.assertEqual(self.adapter.cmd_cursor, 1)
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("RIGHT")
        self.assertEqual(self.adapter.cmd_cursor, len(self.adapter.cmd_line))
        self.assertTrue(self.adapter.cmd_active)

        # Morada + DEL limpia cmd_line y stack
        self.adapter.press_key("LSHIFT")
        self.adapter.press_key("DEL")
        self.assertFalse(self.adapter.cmd_active)
        self.assertEqual(self.adapter.obj_stack, [])

        # Fila 3 en modo algebraico: 1/X, Morada y Verde
        self.adapter.press_key("TICK")
        self.adapter.press_key("1/X")
        self.assertIn("INV(", self.adapter.cmd_line)
        self.adapter.press_key("LSHIFT")
        self.adapter.press_key("SIN")
        self.assertIn("ASIN(", self.adapter.cmd_line)
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("COS")
        self.assertIn("INTG(", self.adapter.cmd_line)
        self.adapter.press_key("ON")

    def test_row3_complex_scientific_and_powers(self):
        # (1, 2) -> X^2 = (-3, 4)
        self.adapter.load_command_from_history("(1,2)")
        self.adapter.press_key("ENTER")
        self.adapter.press_key("LSHIFT")
        self.adapter.press_key("SQRT")
        top = self.adapter.obj_stack[0]
        self.assertAlmostEqual(top.re, -3.0, places=6)
        self.assertAlmostEqual(top.im, 4.0, places=6)

        # SQRT(-3, 4) -> (1, 2)
        self.adapter.press_key("SQRT")
        top = self.adapter.obj_stack[0]
        self.assertAlmostEqual(top.re, 1.0, places=6)
        self.assertAlmostEqual(top.im, 2.0, places=6)

        # (1, 2) ^ 2 -> (-3, 4)
        self.adapter.press_key("2")
        self.adapter.press_key("ENTER")
        self.adapter.press_key("Y^X")
        top = self.adapter.obj_stack[0]
        self.assertAlmostEqual(top.re, -3.0, places=6)
        self.assertAlmostEqual(top.im, 4.0, places=6)

        # SIN(1, 2) mantiene parte imaginaria no nula
        self.adapter.press_key("SIN")
        top = self.adapter.obj_stack[0]
        self.assertNotAlmostEqual(top.im, 0.0, places=4)


    def test_pc_keyboard_algebraic_fkeys_and_string_ops(self):
        from PySide6.QtCore import Qt
        from PySide6.QtGui import QKeyEvent
        from PySide6.QtCore import QEvent

        win = HP48GXWindow(self.adapter)
        # Teclear 'SIN(X)' usando teclado fisico sin activar ALPHA
        for ch in ("'", "s", "i", "n", "(", "x", ")"):
            ev = QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, ch)
            win.preview.keyPressEvent(ev)
        self.assertEqual(self.adapter.cmd_line, "'SIN(X)")
        self.adapter.press_key("ON")

        # F1 abre TRIG desde MTH y F1 ejecuta SIN(0) = 0
        self.adapter.press_key("0")
        self.adapter.press_key("ENTER")
        ev_f6 = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_F6, Qt.KeyboardModifier.NoModifier, "")
        win.preview.keyPressEvent(ev_f6)  # MTH -> TRIG
        self.assertEqual(self.adapter.active_menu, "TRIG")
        ev_f1 = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_F1, Qt.KeyboardModifier.NoModifier, "")
        win.preview.keyPressEvent(ev_f1)  # SIN
        self.assertAlmostEqual(self.adapter.obj_stack[0], 0.0, places=6)

        # Operador '+' dentro de "..." con alpha=False
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("-")
        self.adapter.alpha = False
        self.adapter.press_key("A")
        self.adapter.press_key("+")
        self.adapter.press_key("B")
        self.adapter.press_key("ENTER")
        self.assertEqual(self.adapter.obj_stack[0].text, "A+B")


    def test_unbalanced_parenthesis_keeps_cmd_line_on_enter(self):
        self.adapter.load_command_from_history("'INTG(X^2,X,0,3")
        self.adapter.press_key("ENTER")
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.cmd_line, "'INTG(X^2,X,0,3")
        self.assertIn("SYNTAX ERR", self.mw.display.text())

        self.adapter.press_key(")")
        self.adapter.press_key("ENTER")
        self.assertFalse(self.adapter.cmd_active)
        self.adapter.press_key("EVAL")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 9.0, places=3)


    def test_algebraic_func_autoclose_parens_cursor_inside(self):
        self.adapter.press_key("TICK")
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("COS")  # inserta INTG() con cursor dentro
        self.assertEqual(self.adapter.cmd_line, "'INTG()")
        for ch in "X^2,X,0,3":
            self.adapter.press_key(ch)
        self.assertEqual(self.adapter.cmd_line, "'INTG(X^2,X,0,3)")
        self.adapter.press_key("ENTER")
        self.assertFalse(self.adapter.cmd_active)
        self.adapter.press_key("EVAL")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 9.0, places=3)


    def test_verde_calc_from_stack_morada_var_and_chars(self):
        # Verde + COS desde el stack abre 'INTG() con cursor adentro
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("COS")
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.cmd_line, "'INTG()")
        self.assertEqual(self.adapter.cmd_cursor, len("'INTG("))
        self.adapter.press_key("ON")

        # Verde + VAR abre menu MEM
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("VAR")
        self.assertEqual(self.adapter.active_menu, "MEM")

        # Verde + PRG invoca _on_chars e inserta el simbolo elegido
        self.adapter._on_chars = lambda: "∠"
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("PRG")
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.cmd_line, "∠")


    def test_algebraic_pi_via_morada_spc_and_eval(self):
        self.adapter.press_key("TICK")
        self.adapter.press_key("LSHIFT")
        self.adapter.press_key("SPC")
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.cmd_line, "'π")
        self.adapter.press_key("ENTER")
        self.assertFalse(self.adapter.cmd_active)
        self.adapter.press_key("EVAL")
        self.assertAlmostEqual(self.adapter.obj_stack[0], math.pi, places=6)


    def test_stack_menu_hp48_operations(self):
        # Apilar 10, 20, 30 -> nivel 1=30, 2=20, 3=10
        for n in ("10", "20", "30"):
            self.adapter.load_command_from_history(n)
            self.adapter.press_key("ENTER")

        # OVER -> [20, 30, 20, 10]
        self.adapter._run_cmd("OVER")
        self.assertEqual(self.adapter.obj_stack[:4], [20.0, 30.0, 20.0, 10.0])

        # DROP -> [30, 20, 10]; ROT -> [10, 30, 20]
        self.adapter._run_cmd("DROP")
        self.adapter._run_cmd("ROT")
        self.assertEqual(self.adapter.obj_stack[:3], [10.0, 30.0, 20.0])

        # PICK 3 -> copia nivel 3 (20) al nivel 1 -> [20, 10, 30, 20]
        self.adapter.load_command_from_history("3")
        self.adapter.press_key("ENTER")
        self.adapter._run_cmd("PICK")
        self.assertEqual(self.adapter.obj_stack[:4], [20.0, 10.0, 30.0, 20.0])

        # DEPTH -> [4, 20, 10, 30, 20]
        self.adapter._run_cmd("DEPTH")
        self.assertEqual(self.adapter.obj_stack[0], 4.0)

        # DROP2 -> [10, 30, 20]
        self.adapter._run_cmd("DROP2")
        self.assertEqual(self.adapter.obj_stack, [10.0, 30.0, 20.0])

        # DUP2 -> [10, 30, 10, 30, 20]
        self.adapter._run_cmd("DUP2")
        self.assertEqual(self.adapter.obj_stack, [10.0, 30.0, 10.0, 30.0, 20.0])

        # 2 DUPN -> duplica los 2 superiores -> [10, 30, 10, 30, 10, 30, 20]
        self.adapter.load_command_from_history("2")
        self.adapter.press_key("ENTER")
        self.adapter._run_cmd("DUPN")
        self.assertEqual(self.adapter.obj_stack[:4], [10.0, 30.0, 10.0, 30.0])

        # 4 DROPN -> elimina los 4 superiores -> [10, 30, 20]
        self.adapter.load_command_from_history("4")
        self.adapter.press_key("ENTER")
        self.adapter._run_cmd("DROPN")
        self.assertEqual(self.adapter.obj_stack, [10.0, 30.0, 20.0])


    def test_hp48gx_full_menus_and_submenus(self):
        # Verde + 1..9 abren los 9 menus estandar HP-48GX
        expected_verde = {
            "1": "I/O", "2": "LIBRARY", "3": "EQ LIB",
            "4": "TIME", "5": "STAT", "6": "UNITS",
            "7": "SOLVE", "8": "PLOT", "9": "SYMBOLIC",
        }
        for k, mname in expected_verde.items():
            self.adapter.press_key("RSHIFT")
            self.adapter.press_key(k)
            self.assertEqual(self.adapter.active_menu, mname)

        # MTH tiene submenus originales HP-48GX navegables
        self.adapter.press_key("MTH")
        self.assertEqual(self.adapter.get_display_state()["menu_labels"], ["VECTR", "MATR", "CMPLX", "HYPR", "REAL", "TRIG"])
        self.adapter.press_key("soft_D")  # HYPR
        self.assertEqual(self.adapter.active_menu, "HYPR")
        self.assertIn("SINH", self.adapter.get_display_state()["menu_labels"])
        self.adapter.press_key("MTH")
        self.assertEqual(self.adapter.active_menu, "MTH")

        # SYMBOLIC -> INTG abre 'INTG()
        self.adapter.press_key("RSHIFT")
        self.adapter.press_key("9")
        self.adapter.press_key("soft_C")
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.cmd_line, "'INTG()")
        self.adapter.press_key("ON")


    def test_triangle_dialog_and_pymath_pending_bridge(self):
        from gui.hp48_triang_dialog import HP48TriangleDialog
        dlg = HP48TriangleDialog(angle_mode="DEG")
        dlg.inputs["a"].setText("3")
        dlg.inputs["b"].setText("4")
        dlg.inputs["c"].setText("5")
        dlg._on_solve()
        self.assertAlmostEqual(float(dlg.inputs["C"].text()), 90.0, places=4)
        self.assertIn("Area=6", dlg.status_lbl.text())
        dlg._on_accept()
        self.assertEqual(len(dlg.result_values), 7)
        self.assertAlmostEqual(dlg.result_values[0], 3.0, places=4)
        self.assertAlmostEqual(dlg.result_values[1], 90.0, places=4)
        self.assertAlmostEqual(dlg.result_values[6], 6.0, places=4)

        # TRIANG con callback apila lista {S1 A1 S2 A2 S3 A3 AREA}
        self.adapter._on_triang = lambda: [3.0, 90.0, 4.0, 36.87, 5.0, 53.13, 6.0]
        self.adapter._run_cmd("TRIANG")
        self.assertEqual(len(self.adapter.obj_stack), 1)

        # PyMATH pending (SSS) recibe digitos y ENTER desde HP48Adapter
        self.adapter._run_cmd("SSS")
        pymath = self.mw.pymodules.get("PyMATH")
        self.assertTrue(pymath.is_pending())
        self.assertEqual(self.adapter.get_display_state()["levels"][3], "S1?")
        for seq in ("3", "ENTER", "4", "ENTER", "5", "ENTER"):
            self.adapter.press_key(seq)
        self.assertEqual(pymath._pending, "OUTPUT")
        for _ in range(10):
            if not pymath.is_pending():
                break
            self.adapter.press_key("ENTER")
        self.assertFalse(pymath.is_pending())
        from core.hp48_objects import HP48List
        self.assertIsInstance(self.adapter.obj_stack[0], HP48List)
        self.assertEqual(len(self.adapter.obj_stack[0].items), 7)
        self.assertAlmostEqual(self.adapter.obj_stack[0].items[-1], 6.0, places=4)


    def test_pymath_sss_stacks_hp48list_and_renders(self):
        from core.hp48_objects import HP48List
        ad = HP48Adapter(self.mw)
        ad._run_cmd("SSS")
        self.assertEqual(ad.get_display_state()["levels"][3], "S1?")
        for k in ("3", "ENTER", "4", "ENTER", "5", "ENTER"):
            ad.press_key(k)
        pymath = self.mw.pymodules.get("PyMATH")
        for _ in range(10):
            if not (pymath and pymath.is_pending()):
                break
            ad.press_key("ENTER")
        self.assertEqual(len(ad.obj_stack), 1)
        self.assertIsInstance(ad.obj_stack[0], HP48List)
        self.assertEqual(len(ad.obj_stack[0].items), 7)
        lvl1 = ad.get_display_state()["levels"][3]
        self.assertTrue(lvl1.startswith("{ "))
        self.assertTrue(lvl1.endswith(" }"))
        win = HP48GXWindow(ad)
        win.resize(296, 598)
        pix = win.grab()
        self.assertFalse(pix.isNull())


    def test_units_menu_and_convert_in_adapter(self):
        from core.hp48_units import HP48UnitValue
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("6")
        self.assertEqual(self.adapter.active_menu, "UNITS")
        self.adapter._push_object(100.0, lift=True)
        self.adapter._run_cmd("LENG")
        self.assertEqual(self.adapter.active_menu, "LENG")
        self.adapter._run_cmd("cm")
        self.assertIsInstance(self.adapter.obj_stack[0], HP48UnitValue)
        self.assertEqual(self.adapter.obj_stack[0].unit, "cm")
        self.adapter._run_cmd("m")
        self.assertAlmostEqual(self.adapter.obj_stack[0].value, 1.0, places=6)
        self.assertEqual(self.adapter.obj_stack[0].unit, "m")
        self.adapter._push_object(HP48UnitValue(1.0, "ft"), lift=True)
        self.adapter._run_cmd("CONVERT")
        self.assertAlmostEqual(self.adapter.obj_stack[0].value, 3.280839895, places=4)
        self.assertEqual(self.adapter.obj_stack[0].unit, "ft")
        self.adapter._run_cmd("UVAL")
        self.assertIsInstance(self.adapter.obj_stack[0], float)

    def test_stat_operations_on_list_and_array(self):
        from core.hp48_objects import HP48Array, HP48List
        self.adapter._push_object(HP48List([10.0, 20.0, 30.0]), lift=True)
        self.adapter._run_cmd("MEAN")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 20.0, places=6)

        self.adapter._push_object(HP48Array([[1.0, 3.0], [2.0, 5.0], [3.0, 7.0]]), lift=True)
        self.adapter._run_cmd("LR")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 2.0, places=6)
        self.assertAlmostEqual(self.adapter.obj_stack[1], 1.0, places=6)

        self.adapter._run_cmd("CLΣ")
        self.adapter._push_object(HP48Array([[1.0, 2.0], [3.0, 4.0]]), lift=True)
        self.adapter._run_cmd("Σ+")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 2.0, places=6)


    def test_plot_dialog_and_adapter_roots(self):
        from core.hp48_objects import HP48Algebraic, HP48List
        from gui.hp48_plot_dialog import HP48PlotDialog

        dlg = HP48PlotDialog(expr="X^2 - 4", angle_mode="RAD")
        dlg.compute_roots()
        self.assertEqual(len(dlg._last_roots), 2)
        self.assertAlmostEqual(dlg._last_roots[0], -2.0, places=4)
        self.assertAlmostEqual(dlg._last_roots[1], 2.0, places=4)

        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("8")
        self.assertEqual(self.adapter.active_menu, "PLOT")
        self.adapter._push_object(HP48Algebraic("X^2 - 4"), lift=True)
        self.adapter._run_cmd("ROOTS")
        self.assertIsInstance(self.adapter.obj_stack[0], HP48List)
        self.assertEqual(len(self.adapter.obj_stack[0].items), 2)

        self.adapter._on_plot = lambda expr: [-2.0, 2.0]
        self.adapter._run_cmd("DRAW")
        self.assertIsInstance(self.adapter.obj_stack[0], HP48List)
        self.assertEqual(self.adapter.obj_stack[0].items, [-2.0, 2.0])



    def test_plot_dialog_trig_deg_auto_range(self):
        from gui.hp48_plot_dialog import HP48PlotDialog

        dlg = HP48PlotDialog(expr="SIN(X)", angle_mode="DEG")
        self.assertEqual(dlg.ed_xmin.text(), "-360")
        self.assertEqual(dlg.ed_xmax.text(), "360")
        dlg.cb_mode.setCurrentText("RAD")
        self.assertEqual(dlg.ed_xmin.text(), "-10")
        self.assertEqual(dlg.ed_xmax.text(), "10")


    def test_plot_dialog_pi_bounds(self):
        from gui.hp48_plot_dialog import HP48PlotDialog

        dlg = HP48PlotDialog(expr="SIN(X)", angle_mode="RAD")
        dlg.ed_xmin.setText("-2*PI")
        dlg.ed_xmax.setText("2*PI")
        dlg.draw_plot()
        dlg.compute_roots()
        self.assertGreaterEqual(len(dlg._last_roots), 3)


    def test_rpl_and_symbolic_in_adapter(self):
        from core.hp48_objects import HP48Algebraic, HP48List, HP48Program

        # RPL con FOR .. NEXT y -> local
        self.adapter._push_object(HP48Program("0 1 4 FOR i i + NEXT"), lift=True)
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 10.0)

        # SYMBOLIC: DERIV, EXPAND, FACTOR, SOLVE
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("9")
        self.assertEqual(self.adapter.active_menu, "SYMBOLIC")

        self.adapter._push_object(HP48Algebraic("X^3"), lift=True)
        self.adapter._run_cmd("DERIV")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("3*X^2"))

        self.adapter._push_object(HP48Algebraic("(X + 1)^2"), lift=True)
        self.adapter._run_cmd("EXPAND")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("X^2 + 2*X + 1"))

        self.adapter._run_cmd("FACTOR")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("(X + 1)^2"))

        self.adapter._push_object(HP48Algebraic("X^2 - 9"), lift=True)
        self.adapter._run_cmd("SOLVE")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([-3.0, 3.0]))


    def test_prg_brch_menu_inserts_rpl_keywords(self):
        self.adapter.press_key("PRG")
        self.assertEqual(self.adapter.active_menu, "PRG")
        self.adapter.press_softkey(0)  # BRCH
        self.assertEqual(self.adapter.active_menu, "BRCH")
        self.assertEqual(self.adapter._page_slice(), ["IF", "THEN", "ELSE", "END", "FOR", "NEXT"])

        self.adapter._insert_cmd_text("\u00ab 0 1 5 ")
        self.adapter.press_softkey(4)  # FOR
        self.adapter._insert_cmd_text("i i + ")
        self.adapter.press_softkey(5)  # NEXT
        self.adapter._insert_cmd_text("\u00bb")
        self.adapter.press_key("ENTER")
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 15.0)


    def test_hp48_vars_sto_rcl_purge_case_lists(self):
        from core.hp48_objects import HP48Algebraic, HP48List, HP48Program

        # STO / RCL / VAR / PURGE
        self.adapter._push_object(HP48Program("10 'K' STO K 5 +"), lift=True)
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 15.0)
        self.assertEqual(self.adapter.vars["K"], 10.0)

        self.adapter.press_key("VAR")
        self.assertIn("K", self.adapter._var_menu_commands())
        self.adapter._run_cmd("K")
        self.assertEqual(self.adapter.obj_stack[0], 10.0)

        self.adapter._push_object(HP48Algebraic("K"), lift=True)
        self.adapter._run_cmd("PURGE")
        self.assertNotIn("K", self.adapter.vars)

        # +/- dentro de RPL
        self.adapter._push_object(HP48Program("5 +/- 3 +"), lift=True)
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], -2.0)

        # CASE en adaptador
        self.adapter._push_object(2.0, lift=True)
        self.adapter._push_object(
            HP48Program("CASE DUP 1 == THEN DROP 100 END DUP 2 == THEN DROP 200 END DROP 999 END"),
            lift=True,
        )
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 200.0)

        # Listas: SIZE, HEAD, TAIL, GET, PUT
        self.adapter._push_object(HP48List([10.0, 20.0, 30.0]), lift=True)
        self.adapter._run_cmd("HEAD")
        self.assertEqual(self.adapter.obj_stack[0], 10.0)

        self.adapter._push_object(HP48List([10.0, 20.0, 30.0]), lift=True)
        self.adapter._run_cmd("SIZE")
        self.assertEqual(self.adapter.obj_stack[0], 3.0)

        self.adapter._push_object(HP48List([10.0, 20.0, 30.0]), lift=True)
        self.adapter._push_object(2.0, lift=True)
        self.adapter._push_object(99.0, lift=True)
        self.adapter._run_cmd("PUT")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([10.0, 99.0, 30.0]))


    def test_io_menu_export_and_import(self):
        from core.hp48_objects import HP48Program

        exported = []
        self.adapter._on_export = lambda obj: exported.append(obj)
        self.adapter._on_import = lambda: HP48Program("0 1 3 FOR i i + NEXT")

        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("1")
        self.assertEqual(self.adapter.active_menu, "I/O")

        self.adapter._push_object(HP48Program("2 3 +"), lift=True)
        self.adapter.press_softkey(0)  # EXPORT
        self.assertEqual(exported, [HP48Program("2 3 +")])

        self.adapter.press_softkey(1)  # IMPORT
        self.assertEqual(self.adapter.obj_stack[0], HP48Program("0 1 3 FOR i i + NEXT"))
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 6.0)


    def test_prg_brch_while_typing_in_cmd_line(self):
        from core.hp48_objects import HP48Algebraic

        self.adapter._insert_cmd_text("\u00ab 0 1 5 ")
        self.adapter.press_key("PRG")
        self.assertTrue(self.adapter.cmd_active)
        self.adapter.press_key("soft_A")  # BRCH sin cerrar cmd_line
        self.assertTrue(self.adapter.cmd_active)
        self.assertEqual(self.adapter.active_menu, "BRCH")
        self.adapter.press_key("soft_E")  # FOR
        self.adapter._insert_cmd_text("i i + ")
        self.adapter.press_key("soft_F")  # NEXT
        self.adapter._insert_cmd_text("\u00bb")
        self.adapter.press_key("ENTER")
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 15.0)

        # Tambien si quedo como '<< ... >>' en HP48Algebraic, EVAL lo ejecuta
        self.adapter._push_object(HP48Algebraic("\u00ab 0 1 4 FOR i i + NEXT \u00bb"), lift=True)
        self.adapter.press_key("EVAL")
        self.assertEqual(self.adapter.obj_stack[0], 10.0)


    def test_lcd_forms_triang_modes_solve_multiline(self):
        from core.hp48_objects import HP48Algebraic, HP48List, HP48Program

        # 1) TRIANG en modo LCD: 3-4-5 -> area 6.0
        self.adapter.triang_mode = "lcd"
        self.adapter._run_cmd("TRIANG")
        self.assertIsNotNone(self.adapter.lcd_form)
        self.adapter.press_key("3")
        self.adapter.press_key("DOWN")
        self.adapter.press_key("DOWN")
        self.adapter.press_key("4")
        self.adapter.press_key("DOWN")
        self.adapter.press_key("DOWN")
        self.adapter.press_key("5")
        self.adapter.press_key("soft_D")  # SOLVE
        self.adapter.press_key("soft_F")  # OK
        self.assertIsNone(self.adapter.lcd_form)
        self.assertIsInstance(self.adapter.obj_stack[0], HP48List)
        self.assertAlmostEqual(self.adapter.obj_stack[0].items[-1], 6.0, places=4)

        # 2) MODES FORM
        self.adapter.press_key("r7c1_rshift")
        self.adapter.press_key("CST")
        self.adapter._run_cmd("FORM")
        self.assertEqual(self.adapter.lcd_form.kind, "modes")
        self.adapter.press_key("RIGHT")  # DEG -> RAD
        self.adapter.press_key("soft_F")  # OK
        self.assertIsNone(self.adapter.lcd_form)
        self.assertEqual(self.adapter.mw.angle_mode, "RAD")

        # 3) SOLVE FORM
        self.adapter.active_menu = "SOLVE"
        self.adapter._push_object(HP48Algebraic("X^2 - 16"), lift=True)
        self.adapter._run_cmd("SOLVE")
        self.assertEqual(self.adapter.lcd_form.kind, "solve")
        self.adapter.press_key("soft_F")  # OK
        self.assertIsNone(self.adapter.lcd_form)
        self.assertEqual(self.adapter.obj_stack[0], HP48List([-4.0, 4.0]))

        # 4) EDIT multilinea en LCD para programa largo
        self.adapter._push_object(HP48Program("1 2 +\n3 *"), lift=True)
        self.adapter._edit_x()
        self.assertIsNotNone(self.adapter.lcd_form)
        self.assertEqual(self.adapter.lcd_form.kind, "multiline")
        self.adapter.press_key("soft_F")  # OK
        self.assertIsNone(self.adapter.lcd_form)
        self.assertIsInstance(self.adapter.obj_stack[0], HP48Program)

    def test_hp48_matrix_writer_lcd_and_ops(self):
        from core.hp48_objects import HP48Array
        from gui.hp48_mtrw_dialog import HP48MatrixWriterDialog
        adp = self.adapter
        adp.mtrw_mode = "lcd"
        adp._run_cmd("MTRW")
        self.assertIsNotNone(adp.lcd_form)
        self.assertEqual(adp.lcd_form.kind, "mtrw")
        # Ingresar [[1, 2], [3, 4]] en LCD
        for seq in ("1", "2", "3", "4"):
            adp.press_key(seq)
            adp.press_key("ENTER")
        adp.press_key("ENTER")  # edit_buf vacio -> apila
        self.assertIsNone(adp.lcd_form)
        self.assertIsInstance(adp.obj_stack[0], HP48Array)
        self.assertEqual(adp.obj_stack[0].rows, [[1.0, 2.0], [3.0, 4.0]])
        # Operaciones matriciales sobre HP48Array
        adp._run_cmd("DUP")
        adp._apply_binary_op("+")
        self.assertEqual(adp.obj_stack[0].rows, [[2.0, 4.0], [6.0, 8.0]])
        adp._run_cmd("MDET")
        self.assertAlmostEqual(adp.obj_stack[0], -8.0, places=6)
        # Dialogo PC QTableWidget
        dlg = HP48MatrixWriterDialog(initial_array=HP48Array([[1.0, 2.0], [3.0, 4.0]]))
        self.assertEqual(dlg.table.rowCount(), 2)
        self.assertEqual(dlg.table.columnCount(), 2)
        dlg._accept_matrix()
        self.assertEqual(dlg.result_array.rows, [[1.0, 2.0], [3.0, 4.0]])
        # Matriz compleja en LCD con LSHIFT + +/- para parentesis y CMDET
        adp.obj_stack.clear()
        adp._run_cmd("MTRW")
        adp.press_key("r6c1_lshift")
        adp.press_key("+/-")  # (
        adp.press_key("1")
        adp.press_key("SPC")  # ,
        adp.press_key("2")
        adp.press_key("r6c1_lshift")
        adp.press_key("+/-")  # )
        adp.press_key("ENTER")
        adp.press_key("soft_F")  # OK
        self.assertIsInstance(adp.obj_stack[0], HP48Array)
        self.assertEqual(adp.obj_stack[0].rows[0][0].re, 1.0)
        self.assertEqual(adp.obj_stack[0].rows[0][0].im, 2.0)
        adp._run_cmd("CMDET")
        self.assertEqual(adp.obj_stack[0], 0.0)

    def test_roll_rolld_and_beep_preserve_stack(self):
        adp = self.adapter
        adp.obj_stack = [3.0, 10.0, 20.0, 30.0, 40.0]
        adp._run_cmd("ROLL")
        self.assertEqual(adp.obj_stack, [30.0, 10.0, 20.0, 40.0])

        adp.obj_stack = [3.0, 30.0, 10.0, 20.0, 40.0]
        adp._run_cmd("ROLLD")
        self.assertEqual(adp.obj_stack, [10.0, 20.0, 30.0, 40.0])

        adp._run_cmd("BEEP")
        self.assertEqual(adp.obj_stack, [10.0, 20.0, 30.0, 40.0])

    def test_complex_full_ops_and_cmplx_menu(self):
        from core.hp48_objects import HP48Complex
        adp = self.adapter
        adp.mw.angle_mode = "DEG"

        # R->C y C->R
        adp.obj_stack = []
        adp._push_object(3.0, lift=False)
        adp._push_object(4.0, lift=True)
        adp._run_cmd("R\u2192C")
        self.assertEqual(adp.obj_stack[0], HP48Complex(3.0, 4.0))

        # ABS, RE, IM, CONJ, SIGN, SINH, Y^X sobre HP48Complex
        adp._run_cmd("DUP")
        adp._run_cmd("ABS")
        self.assertAlmostEqual(adp.obj_stack[0], 5.0, places=6)
        adp._run_cmd("DROP")

        adp._run_cmd("DUP")
        adp._run_cmd("CONJ")
        self.assertEqual(adp.obj_stack[0], HP48Complex(3.0, -4.0))
        adp._run_cmd("DROP")

        adp._run_cmd("DUP")
        adp._run_cmd("SIGN")
        self.assertAlmostEqual(adp.obj_stack[0].re, 0.6, places=6)
        self.assertAlmostEqual(adp.obj_stack[0].im, 0.8, places=6)
        adp._run_cmd("DROP")

        adp._run_cmd("DUP")
        adp._run_cmd("SINH")
        self.assertIsInstance(adp.obj_stack[0], HP48Complex)
        adp._run_cmd("DROP")

        adp._run_cmd("C\u2192R")
        self.assertEqual(adp.obj_stack[:2], [4.0, 3.0])

        # Y^X complejo via _run_cmd
        adp.obj_stack = [HP48Complex(2.0, 0.0), HP48Complex(1.0, 1.0)]
        adp._run_cmd("Y^X")
        self.assertAlmostEqual(adp.obj_stack[0].re, 0.0, places=6)
        self.assertAlmostEqual(adp.obj_stack[0].im, 2.0, places=6)

    def test_prob_menu_and_distributions(self):
        adp = self.adapter
        self.assertIn("PROB", adp._menus["MTH"])
        adp.obj_stack = []
        adp._push_object(5.0, lift=False)
        adp._push_object(2.0, lift=True)
        adp._run_cmd("COMB")
        self.assertEqual(adp.obj_stack[0], 10.0)

        adp.obj_stack = []
        adp._push_object(0.0, lift=False)
        adp._push_object(1.0, lift=True)
        adp._push_object(0.0, lift=True)
        adp._run_cmd("UTPN")
        self.assertAlmostEqual(adp.obj_stack[0], 0.5, places=6)

        adp.obj_stack = []
        adp._push_object(123.0, lift=False)
        adp._run_cmd("RDZ")
        adp._run_cmd("RAND")
        r1 = adp.obj_stack[0]
        self.assertTrue(0.0 <= r1 < 1.0)

    def test_real_edge_cases_and_extra_ops(self):
        from core.hp48_objects import HP48Complex
        adp = self.adapter

        # MOD, %, %CH, %T, Y^X consumen ambos operandos
        adp.obj_stack = [3.0, 10.0]
        adp._run_cmd("MOD")
        self.assertEqual(adp.obj_stack, [1.0])

        adp.obj_stack = [125.0, 100.0]
        adp._run_cmd("%CH")
        self.assertEqual(adp.obj_stack, [25.0])

        adp.obj_stack = [50.0, 200.0]
        adp._run_cmd("%T")
        self.assertEqual(adp.obj_stack, [25.0])

        adp.obj_stack = [10.0, 2.0]
        adp._run_cmd("Y^X")
        self.assertEqual(adp.obj_stack, [1024.0])

        # RND respeta display_digits
        adp.mw.display_digits = 2
        adp.obj_stack = [3.14159]
        adp._run_cmd("RND")
        self.assertEqual(adp.obj_stack, [3.14])

        # IP, FP, FLOOR, CEIL, MIN, MAX
        adp.obj_stack = [-3.7]
        adp._run_cmd("FLOOR")
        self.assertEqual(adp.obj_stack, [-4.0])
        adp.obj_stack = [-3.7]
        adp._run_cmd("CEIL")
        self.assertEqual(adp.obj_stack, [-3.0])
        adp.obj_stack = [-3.7]
        adp._run_cmd("IP")
        self.assertEqual(adp.obj_stack, [-3.0])

        adp.obj_stack = [7.0, 3.0]
        adp._run_cmd("MIN")
        self.assertEqual(adp.obj_stack, [3.0])
        adp.obj_stack = [7.0, 3.0]
        adp._run_cmd("MAX")
        self.assertEqual(adp.obj_stack, [7.0])

        # SQRT(-4) en modo CMPLX
        adp.mw.flags_numeric[9] = True
        adp.obj_stack = []
        adp._push_object(-4.0, lift=False)
        adp._run_cmd("SQRT")
        self.assertEqual(adp.obj_stack[0], HP48Complex(0.0, 2.0))

    def test_vectors_fft_and_laplace(self):
        from core.hp48_objects import HP48Algebraic, HP48Array
        adp = self.adapter

        adp.obj_stack = [4.0, 3.0]
        adp._run_cmd("\u2192V2")
        self.assertEqual(adp.obj_stack[0], HP48Array([3.0, 4.0]))

        adp._run_cmd("DUP")
        adp._run_cmd("ABS")
        self.assertAlmostEqual(adp.obj_stack[0], 5.0, places=6)
        adp._run_cmd("DROP")

        adp._run_cmd("V\u2192")
        self.assertEqual(adp.obj_stack[:2], [4.0, 3.0])

        adp.obj_stack = [HP48Array([0.0, 1.0, 0.0]), HP48Array([1.0, 0.0, 0.0])]
        adp._run_cmd("CROSS")
        self.assertEqual(adp.obj_stack[0].rows, [0.0, 0.0, 1.0])

        adp.obj_stack = [HP48Array([1.0, 0.0, 1.0, 0.0])]
        adp._run_cmd("FFT")
        self.assertEqual(adp.obj_stack[0].rows, [2.0, 0.0, 2.0, 0.0])
        adp._run_cmd("IFFT")
        self.assertEqual(adp.obj_stack[0].rows, [1.0, 0.0, 1.0, 0.0])

        adp.obj_stack = [HP48Algebraic("EXP(-2*T)")]
        adp._run_cmd("LAPLACE")
        self.assertIsInstance(adp.obj_stack[0], HP48Algebraic)
        adp._run_cmd("ILAPLACE")
        self.assertIsInstance(adp.obj_stack[0], HP48Algebraic)

    def test_linear_algebra_cmds_on_hp48array(self):
        from core.hp48_objects import HP48Array
        adp = self.adapter
        a = HP48Array([[1.0, 2.0], [3.0, 4.0]])
        adp.obj_stack = [a]
        adp._run_cmd("1/X")
        self.assertAlmostEqual(adp.obj_stack[0].rows[0][0], -2.0, places=6)

        adp.obj_stack = [3.0]
        adp._run_cmd("IDN")
        self.assertEqual(adp.obj_stack[0].rows, [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])

        adp.obj_stack = [a]
        adp._run_cmd("TRACE")
        self.assertEqual(adp.obj_stack[0], 5.0)

        adp.obj_stack = [HP48Array([[2.0, 0.0], [0.0, 5.0]])]
        adp._run_cmd("EGV")
        self.assertIsInstance(adp.obj_stack[0], HP48Array)
        self.assertIsInstance(adp.obj_stack[1], HP48Array)


    def test_base_menu_and_binary_ops(self):
        from core.hp48_objects import HP48Algebraic, HP48Binary

        self.assertIn("BASE", self.adapter._menus["MTH"])
        self.assertIn("BASE", self.adapter._menus)

        self.adapter._push_object(8.0, lift=False)
        self.adapter._run_cmd("STWS")
        self.adapter._run_cmd("RCWS")
        self.assertEqual(self.adapter.obj_stack[0], 8.0)

        self.adapter.obj_stack = [255.0]
        self.adapter._run_cmd("R\u2192B")
        self.assertEqual(self.adapter.obj_stack[0], HP48Binary(255))
        self.adapter._run_cmd("BIN")
        lcd = self.adapter.get_display_state()
        self.assertIn("# 11111111b", lcd["levels"][-1])

        self.adapter.obj_stack = [HP48Binary(0x0F), HP48Binary(0xF0)]
        self.adapter._run_cmd("OR")
        self.assertEqual(self.adapter.obj_stack[0], HP48Binary(0xFF))
        self.adapter._run_cmd("B\u2192R")
        self.assertEqual(self.adapter.obj_stack[0], 255.0)

        self.adapter.obj_stack = [HP48Binary(0x02), HP48Binary(0xFF)]
        self.adapter._apply_binary_op("+")
        self.assertEqual(self.adapter.obj_stack[0], HP48Binary(1))

    def test_algebraic_binary_arithmetic(self):
        from core.hp48_objects import HP48Algebraic

        self.adapter.obj_stack = [HP48Algebraic("X"), HP48Algebraic("X")]
        self.adapter._apply_binary_op("+")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("2*X"))

        self.adapter.obj_stack = [3.0, HP48Algebraic("X")]
        self.adapter._apply_binary_op("+")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("X + 3"))



    def test_time_and_fractions_commands(self):
        import math
        from core.hp48_objects import HP48Algebraic, HP48String

        self.adapter._run_cmd("DATE")
        self.assertIsInstance(self.adapter.obj_stack[0], float)
        self.adapter.obj_stack = []
        self.adapter._run_cmd("TIME")
        self.assertIsInstance(self.adapter.obj_stack[0], float)

        self.adapter.obj_stack = [0.45, 1.30]
        self.adapter._run_cmd("HMS+")
        self.assertEqual(len(self.adapter.obj_stack), 1)
        self.assertAlmostEqual(self.adapter.obj_stack[0], 2.15)

        self.adapter.obj_stack = [12.3609, 12.132026]
        self.adapter._run_cmd("TSTR")
        self.assertEqual(self.adapter.obj_stack[0], HP48String("SUN 12/13/26 12:36:09"))

        self.adapter.obj_stack = [0.5]
        self.adapter._run_cmd("\u2192Q")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("1/2"))

        self.adapter.obj_stack = [HP48Algebraic("1/3"), HP48Algebraic("1/2")]
        self.adapter._apply_binary_op("+")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("5/6"))

        self.adapter.obj_stack = [0.75 * math.pi]
        self.adapter._run_cmd("\u2192Q\u03c0")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("3*pi/4"))



    def test_list_menu_and_sequence_commands(self):
        from core.hp48_objects import HP48Algebraic, HP48List

        self.assertIn("LIST", self.adapter._menus["MTH"])
        self.assertIn("LIST", self.adapter._menus)

        L = HP48List([3.0, 1.0, 4.0, 2.0])
        self.adapter.obj_stack = [L]
        self.adapter._run_cmd("SORT")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([1.0, 2.0, 3.0, 4.0]))

        self.adapter._run_cmd("REVLIST")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([4.0, 3.0, 2.0, 1.0]))

        self.adapter._run_cmd("\u03a3LIST")
        self.assertEqual(self.adapter.obj_stack[0], 10.0)

        self.adapter.obj_stack = [HP48List([1.0, 4.0, 9.0])]
        self.adapter._run_cmd("\u0394LIST")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([3.0, 5.0]))

        self.adapter.obj_stack = [HP48List([10.0, 20.0, 30.0])]
        self.adapter._run_cmd("LIST\u2192")
        self.assertEqual(self.adapter.obj_stack[:4], [3.0, 30.0, 20.0, 10.0])
        self.adapter._run_cmd("\u2192LIST")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([10.0, 20.0, 30.0]))

        self.adapter.obj_stack = [1.0, 4.0, 1.0, HP48Algebraic("X"), HP48Algebraic("X^2")]
        self.adapter._run_cmd("SEQ")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([1.0, 4.0, 9.0, 16.0]))



    def test_solve_menu_and_poly_commands(self):
        import math
        from core.hp48_objects import HP48Algebraic, HP48Array, HP48List

        self.adapter.active_menu = "SOLVE"
        self.adapter.obj_stack = [HP48Algebraic("X"), HP48Algebraic("X^2 - 4 = 0")]
        self.adapter._run_cmd("SOLVE")
        self.assertEqual(self.adapter.obj_stack[0], HP48List([-2.0, 2.0]))

        self.adapter.obj_stack = [HP48Algebraic("X^2 - 5*X + 6")]
        self.adapter._run_cmd("ROOTS")
        self.assertEqual(len(self.adapter.obj_stack[0].items), 2)

        self.adapter.obj_stack = [HP48Array([1.0, -5.0, 6.0])]
        self.adapter._run_cmd("PROOT")
        self.assertEqual(sorted(self.adapter.obj_stack[0].rows), [2.0, 3.0])

        self.adapter._run_cmd("PCOEF")
        self.assertAlmostEqual(self.adapter.obj_stack[0].rows[1], -5.0)

        self.adapter.obj_stack = [3.0, HP48Array([1.0, 0.0, -4.0])]
        self.adapter._run_cmd("PEVAL")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 5.0)

        self.adapter.obj_stack = [1.0, HP48Algebraic("X"), HP48Algebraic("X^2 - 2")]
        self.adapter._run_cmd("ROOT")
        self.assertAlmostEqual(self.adapter.obj_stack[0], math.sqrt(2.0), places=7)



    def test_symbolic_calculus_enhancements(self):
        import math
        from core.hp48_objects import HP48Algebraic

        self.adapter.active_menu = "SYMBOLIC"
        self.adapter.obj_stack = [3.0, 0.0, HP48Algebraic("X^2")]
        self.adapter._run_cmd("INTG")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 9.0)

        self.adapter.obj_stack = [HP48Algebraic("X=3"), HP48Algebraic("X^2 + 1")]
        self.adapter._run_cmd("SUBST")
        self.assertEqual(self.adapter.obj_stack[0], HP48Algebraic("10"))

        self.adapter.obj_stack = [5.0, 1.0, HP48Algebraic("X")]
        self.adapter._run_cmd("SUM")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 15.0)

        self.adapter.obj_stack = [HP48Algebraic("1/(X^2 - 1)")]
        self.adapter._run_cmd("PARTFRAC")
        self.assertIn("X - 1", self.adapter.obj_stack[0].expr)
        self.assertIn("X + 1", self.adapter.obj_stack[0].expr)

        self.adapter.obj_stack = [HP48Algebraic("PI")]
        self.adapter._run_cmd("\u2192NUM")
        self.assertAlmostEqual(self.adapter.obj_stack[0], math.pi)
        self.assertIn("ISOL", self.adapter._menus["SYMBOLIC"])
        self.assertIn("QUAD", self.adapter._menus["SYMBOLIC"])



    def test_stat_extended_sigmadat_commands(self):
        from core.hp48_objects import HP48Array, HP48List

        self.adapter.active_menu = "STAT"
        mat = HP48Array([[1.0, 3.0], [2.0, 5.0], [3.0, 7.0]])
        self.adapter.vars["\u03a3DAT"] = mat

        self.adapter.obj_stack = []
        self.adapter._run_cmd("MEAN")
        self.assertEqual(self.adapter.obj_stack[0], HP48Array([2.0, 5.0]))

        self.adapter.obj_stack = []
        self.adapter._run_cmd("CORR")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 1.0)

        self.adapter.obj_stack = [4.0]
        self.adapter._run_cmd("PREDY")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 9.0)

        self.adapter.obj_stack = [9.0]
        self.adapter._run_cmd("PREDX")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 4.0)

        self.adapter.obj_stack = [2.0, 1.0, 1.0, HP48List([0.5, 1.5, 2.5, 4.5])]
        self.adapter._run_cmd("BINS")
        self.assertEqual(self.adapter.obj_stack[1], HP48List([1.0, 1.0]))
        self.assertEqual(self.adapter.obj_stack[0], HP48List([1.0, 1.0]))



    def test_units_arithmetic_and_ufact_in_adapter(self):
        from core.hp48_units import HP48UnitValue

        self.adapter.obj_stack = [HP48UnitValue(500.0, "m"), HP48UnitValue(2.0, "km")]
        self.adapter._apply_binary_op("+")
        self.assertAlmostEqual(self.adapter.obj_stack[0].value, 2.5)
        self.assertEqual(self.adapter.obj_stack[0].unit, "km")

        self.adapter.obj_stack = [HP48UnitValue(2.0, "s"), HP48UnitValue(10.0, "m")]
        self.adapter._apply_binary_op("/")
        self.assertAlmostEqual(self.adapter.obj_stack[0].value, 5.0)
        self.assertEqual(self.adapter.obj_stack[0].unit, "m/s")

        self.adapter.obj_stack = [HP48UnitValue(1.0, "kW"), HP48UnitValue(1000.0, "W")]
        self.adapter._run_cmd("UFACT")
        self.assertAlmostEqual(self.adapter.obj_stack[0].value, 1.0)
        self.assertEqual(self.adapter.obj_stack[0].unit, "kW")



    def test_plot_ppar_area_slope_isect_commands(self):
        from core.hp48_objects import HP48Algebraic

        self.adapter.active_menu = "PLOT"
        self.adapter.obj_stack = [5.0, -5.0]
        self.adapter._run_cmd("XRNG")
        self.assertEqual((self.adapter.ppar["xmin"], self.adapter.ppar["xmax"]), (-5.0, 5.0))

        self.adapter.obj_stack = [3.0, 0.0, HP48Algebraic("X^2")]
        self.adapter._run_cmd("AREA")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 9.0, places=5)

        self.adapter.obj_stack = [3.0, HP48Algebraic("X^2")]
        self.adapter._run_cmd("SLOPE")
        self.assertAlmostEqual(self.adapter.obj_stack[0], 6.0, places=5)

        self.adapter.obj_stack = [HP48Algebraic("4"), HP48Algebraic("X^2")]
        self.adapter._run_cmd("ISECT")
        self.assertEqual(len(self.adapter.obj_stack[0].items), 2)


if __name__ == "__main__":
    unittest.main()
