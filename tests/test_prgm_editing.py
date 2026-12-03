# =========================================================
# pyRRPN - Tests de edición e instrucciones PRGM (PR B)
# Archivo: tests/test_prgm_editing.py
# =========================================================

import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from core.program import Instruction, Op, Program
from gui.mainwindow import MainWindow


class TestProgramEditPure(unittest.TestCase):
    def test_insert_after_pc_and_delete_at_pc(self):
        p = Program()
        p.insert_after_pc(Instruction(Op.PUSH, "1.0"))
        p.insert_after_pc(Instruction(Op.PUSH, "3.0"))
        self.assertEqual(p.pc, 1)

        # Navegar a línea 0 e insertar en medio
        p.pc = 0
        p.insert_after_pc(Instruction(Op.PUSH, "2.0"))
        self.assertEqual(p.pc, 1)
        self.assertEqual(
            [i.arg for i in p._instructions],
            ["1.0", "2.0", "3.0"],
        )

        # Borrar línea 1 ('2.0') -> pc retrocede a 0
        removed = p.delete_at_pc()
        self.assertEqual(removed, Instruction(Op.PUSH, "2.0"))
        self.assertEqual(p.pc, 0)
        self.assertEqual([i.arg for i in p._instructions], ["1.0", "3.0"])


class TestPrgmKeyboardEditing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow()

    def tearDown(self):
        self.w.close()

    def test_insert_in_middle_and_delete_with_backspace(self):
        self.w.press_key("teclaprgm")
        # 1 ENTER, 3 ENTER
        self.w.press_key("tecla72")
        self.w.press_key("tecla41")
        self.w.press_key("tecla74")
        self.w.press_key("tecla41")
        self.assertEqual(self.w.program.size, 2)

        # BST a línea 0, insertar PUSH 2.0
        self.w.press_key("tecla31")
        self.w.press_key("tecla35")
        self.assertEqual(self.w.program.pc, 0)
        self.w.press_key("tecla73")
        self.w.press_key("tecla41")
        self.assertEqual(
            [i.arg for i in self.w.program._instructions],
            ["1.0", "2.0", "3.0"],
        )

        # While typing: tecla44 borra solo el dígito, NO la instrucción
        self.w.press_key("tecla52")  # '7'
        self.assertTrue(self.w.typing)
        self.w.press_key("tecla44")  # backspace del entry
        self.assertFalse(self.w.typing)
        self.assertEqual(self.w.program.size, 3)

        # Sin typing: tecla44 borra la instrucción actual ('2.0')
        self.w.press_key("tecla44")
        self.assertEqual(
            [i.arg for i in self.w.program._instructions],
            ["1.0", "3.0"],
        )

    def test_record_test_trig_lastx_pr_rp_rtn_stop_end(self):
        self.w.press_key("teclaprgm")

        # cos, SHIFT+cos (acos), SHIFT+- (X=Y?), SHIFT+. (LASTX), SHIFT+5 (P_R), R/S (STOP), SHIFT+R/S (END)
        self.w.press_key("tecla24")                 # UNARY cos
        self.w.press_key("tecla31")
        self.w.press_key("tecla24")                 # UNARY acos
        self.w.press_key("tecla31")
        self.w.press_key("tecla51")                 # TEST X=Y
        self.w.press_key("tecla31")
        self.w.press_key("tecla83")                 # LASTX
        self.w.press_key("tecla31")
        self.w.press_key("tecla63")                 # P_R
        self.w.press_key("tecla31")
        self.w.press_key("tecla43")                 # RTN
        self.w.press_key("tecla84")                 # STOP
        self.w.press_key("tecla31")
        self.w.press_key("tecla84")                 # END

        expected = [
            Instruction(Op.UNARY, "cos"),
            Instruction(Op.UNARY, "acos"),
            Instruction(Op.TEST, "X=Y"),
            Instruction(Op.LASTX),
            Instruction(Op.P_R),
            Instruction(Op.RTN),
            Instruction(Op.STOP),
            Instruction(Op.END),
        ]
        self.assertEqual(self.w.program._instructions, expected)

    def test_record_ind_aview_and_tone_from_keyboard(self):
         self.w.press_key("teclaprgm")

         # STO IND 05 -> SHIFT + .? No: tecla33 (STO), tecla31 (SHIFT -> IND), 0, 5
         self.w.press_key("tecla33")   # STO
         self.w.press_key("tecla31")   # SHIFT -> STO IND
         self.assertEqual(self.w.pending, "STO IND")
         self.w.press_key("tecla82")   # 0
         self.w.press_key("tecla63")   # 5

         # XEQ IND 10
         self.w.press_key("tecla32")   # XEQ
         self.w.press_key("tecla31")   # SHIFT -> XEQ IND
         self.assertEqual(self.w.pending, "XEQ IND")
         self.w.press_key("tecla72")   # 1
         self.w.press_key("tecla82")   # 0

         # XEQ AVIEW -> Op.AVIEW
         self.w.entry = "AVIEW"
         self.w.execute_xeq()

         # XEQ TONE 7 -> Op.XEQ "TONE 07"
         self.w.xeq_tone()
         self.w.press_key("tecla52")   # 7

         expected = [
             Instruction(Op.STO_IND, "05"),
             Instruction(Op.XEQ_IND, "10"),
             Instruction(Op.AVIEW),
             Instruction(Op.XEQ, "TONE 07"),
         ]
         self.assertEqual(self.w.program._instructions, expected)


    def test_record_sf_cf_fs_beep_clx_pi_sigma_in_prgm(self):
        self.w.press_key("teclaprgm")
        self.w.press_key("tecla11")                 # Sigma+
        self.w.press_key("tecla31")
        self.w.press_key("tecla11")                 # Sigma-
        self.w.press_key("tecla31")
        self.w.press_key("tecla52")                 # SF 01
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.w.press_key("tecla31")
        self.w.press_key("tecla53")                 # CF 01
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.w.press_key("tecla31")
        self.w.press_key("tecla54")                 # FS? 01
        self.w.press_key("tecla82")
        self.w.press_key("tecla72")
        self.w.press_key("tecla31")
        self.w.press_key("tecla62")                 # BEEP
        self.w.press_key("tecla31")
        self.w.press_key("tecla44")                 # CLX
        self.w.press_key("tecla31")
        self.w.press_key("tecla82")                 # PI
        self.w.press_key("teclaprgm")

        assert self.w.program._instructions == [
            Instruction(Op.XEQ, "\u03a3+"),
            Instruction(Op.XEQ, "\u03a3-"),
            Instruction(Op.FLAG, "SF:01"),
            Instruction(Op.FLAG, "CF:01"),
            Instruction(Op.FLAG, "FS?:01"),
            Instruction(Op.XEQ, "BEEP"),
            Instruction(Op.XEQ, "CLX"),
            Instruction(Op.XEQ, "PI"),
        ]

    def test_save_load_and_export_import_roundtrip_with_ind_and_stack(self):
        import tempfile
        from pathlib import Path
        from core.hp41_translator import load_hp41, save_hp41
        from core.program import Program, load_program, save_program

        prog = Program()
        for ins in (
            Instruction(Op.LBL, "DEMO"),
            Instruction(Op.STO_IND, "01"),
            Instruction(Op.STO, "Z"),
            Instruction(Op.FIX_IND, "02"),
            Instruction(Op.FLAG_IND, "FS?C:01"),
            Instruction(Op.X_SWAP_IND, "03"),
            Instruction(Op.TONE_IND, "04"),
            Instruction(Op.ISG_IND, "01"),
            Instruction(Op.RTN),
            Instruction(Op.END),
        ):
            prog.append(ins)

        with tempfile.TemporaryDirectory() as tmp:
            prgm_path = Path(tmp) / "demo.prgm"
            hp41_path = Path(tmp) / "demo.hp41"
            save_program(prog, prgm_path)
            loaded_prgm = load_program(prgm_path)
            self.assertEqual(loaded_prgm._instructions, prog._instructions)

            save_hp41(prog, hp41_path)
            loaded_hp41 = load_hp41(hp41_path)
            self.assertEqual(loaded_hp41._instructions, prog._instructions)


    def test_xeq_native_and_pending_in_prgm_and_loop_run(self):
        self.w.press_key("teclaprgm")
        self.w._execute_xeq_label("PSE")
        self.w._execute_xeq_label("PROMPT")
        self.w._execute_xeq_label("CLA")
        self.w._execute_xeq_label("ISG")
        self.w.press_key("tecla82")  # 0
        self.w.press_key("tecla72")  # 1
        self.w._execute_xeq_label("ISG 02")
        self.w.press_key("teclaprgm")

        assert self.w.program._instructions == [
            Instruction(Op.PSE),
            Instruction(Op.PROMPT),
            Instruction(Op.CLA),
            Instruction(Op.ISG, "01"),
            Instruction(Op.ISG, "02"),
        ]


    def test_clear_x_aborts_pse_run_mode_and_refreshes_display(self):
        self.w.run_mode = True
        self.w.output_state = {"status": "pse", "values": [], "index": 0}
        self.w.stack.X = 42.0
        self.w.clear_x()
        self.assertFalse(self.w.run_mode)
        self.assertEqual(self.w.output_state["status"], "idle")
        self.assertEqual(self.w.stack.X, 0)


    def test_pse_schedules_qtimer_and_resume_respects_abort(self):
        from unittest.mock import patch
        from core.program import StepResult

        self.w.quiet = False
        try:
            with patch("PySide6.QtCore.QTimer.singleShot") as mock_timer:
                self.w.stack.X = 2.0
                self.w._show_program_result(StepResult("pse", message="[PSE]"))
                mock_timer.assert_called_once_with(1200, self.w._resume_from_pse)
        finally:
            self.w.quiet = True

        # Si clear_x aborta antes de que dispare el timer, _resume_from_pse no hace nada
        self.w.clear_x()
        with patch.object(self.w, "_handle_rs_program") as mock_rs:
            self.w._resume_from_pse()
            mock_rs.assert_not_called()


    def test_show_program_result_refreshes_annunciators(self):
        from unittest.mock import patch
        from core.program import StepResult

        with patch.object(self.w, "refresh_annunciators") as mock_ann:
            self.w._show_program_result(StepResult("pse", message="[PSE]"))
            mock_ann.assert_called_once()


    def test_halted_aview_message_displays_instead_of_stack_x(self):
        from core.program import StepResult

        self.w.stack.X = 3.01003
        self.w._show_program_result(StepResult("halted", message="FIN"))
        self.assertEqual(self.w.display.text(), "FIN")


    def test_on_ui_change_callback_fires_on_display_and_annunciators(self):
        calls = []
        self.w._on_ui_change = lambda: calls.append(True)
        try:
            self.w._set_display(" 2.0100")
            self.w.refresh_annunciators()
            self.assertEqual(len(calls), 2)
        finally:
            self.w._on_ui_change = None


    def test_on_key_and_clear_x_cancel_prompt_run_mode(self):
        self.w.run_mode = True
        self.w.output_state = {"status": "prompt", "prompt_message": "FIN", "values": [], "index": 0}
        self.w.clear_x()
        self.assertFalse(self.w.run_mode)
        self.assertEqual(self.w.output_state["status"], "idle")

        self.w.run_mode = True
        self.w.output_state = {"status": "prompt", "prompt_message": "FIN", "values": [], "index": 0}
        self.w.on_key()
        self.assertFalse(self.w.run_mode)
        self.assertEqual(self.w.output_state["status"], "idle")


    def test_toggle_prgm_creates_program_and_shows_empty_or_line(self):
        self.w.program = None
        self.w.flag_prgm = False
        self.w.toggle_prgm()
        self.assertTrue(self.w.flag_prgm)
        self.assertIsNotNone(self.w.program)
        self.assertEqual(self.w.display.text(), "(vac\u00edo)")
        self.w.toggle_prgm()
        self.assertFalse(self.w.flag_prgm)


if __name__ == "__main__":
    unittest.main()
