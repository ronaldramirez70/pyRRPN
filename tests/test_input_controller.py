# =========================================================
# pyRRPN - Tests puros de InputController (sin Qt)
# Archivo: tests/test_input_controller.py
# =========================================================

import unittest

from core.program import Instruction, Op
from core.input_controller import (
    ClearShift,
    ClearX,
    DispatchNormalKey,
    DispatchShiftKey,
    ExecutePendingOp,
    ExecuteXeq,
    InputController,
    RecordInstruction,
    RefreshAnnunciators,
    RefreshDisplay,
    SetDisplay,
    SetLastX,
    SetNumericFlag,
    SetPending,
    SetProgramPc,
    ShowProgramLine,
    ShowStackX,
    ToggleAlpha,
    TogglePrgm,
)


class TestInputControllerPure(unittest.TestCase):
    def setUp(self):
        self.ctrl = InputController()

    def test_catalog_navigation_and_exit(self):
        actions = self.ctrl.start_catalog("PRGM", ["00 LBL A", "01 RTN"])
        self.assertTrue(self.ctrl.state.catalog_active)
        self.assertEqual(actions, [SetDisplay("00 LBL A"), RefreshAnnunciators()])

        self.assertEqual(self.ctrl.handle_key("tecla35"), [SetDisplay("01 RTN")])
        self.assertEqual(self.ctrl.state.catalog_index, 1)

        self.ctrl.state.flag_shift = True
        self.assertEqual(self.ctrl.handle_key("tecla35"), [SetDisplay("00 LBL A")])
        self.assertFalse(self.ctrl.state.flag_shift)

        self.ctrl.state.flag_shift = True
        self.assertEqual(self.ctrl.handle_key("tecla44"), [ShowStackX()])
        self.assertFalse(self.ctrl.state.catalog_active)

    def test_prgm_wraparound_sst_and_bst(self):
        self.ctrl.state.flag_prgm = True

        actions = self.ctrl.handle_key("tecla35", has_program=True, program_size=3, program_pc=2)
        self.assertEqual(actions, [SetProgramPc(0), ShowProgramLine()])

        self.ctrl.state.flag_shift = True
        actions = self.ctrl.handle_key("tecla35", has_program=True, program_size=3, program_pc=0)
        self.assertFalse(self.ctrl.state.flag_shift)
        self.assertEqual(actions, [SetProgramPc(2), ShowProgramLine(), RefreshAnnunciators()])

    def test_prgm_record_lbl_alpha_and_enter(self):
        self.ctrl.state.flag_prgm = True
        self.ctrl.state.flag_shift = True
        self.assertEqual(self.ctrl.handle_key("tecla33", has_program=True), [SetPending("LBL")])

        # Simula lo que hace set_pending("LBL")
        self.ctrl.state.pending = "LBL"
        self.assertEqual(
            self.ctrl.handle_key("teclaalpha", has_program=True),
            [SetDisplay("LBL _"), RefreshAnnunciators()],
        )
        self.ctrl.handle_key("tecla11", has_program=True)  # A
        self.ctrl.handle_key("tecla12", has_program=True)  # B
        actions = self.ctrl.handle_key("tecla41", has_program=True)
        self.assertEqual(
            actions,
            [RecordInstruction(Instruction(Op.LBL, "AB")), RefreshDisplay()],
        )
        self.assertFalse(self.ctrl.state.flag_alpha)

        # ENTER con typing vs sin typing
        self.ctrl.input_digit("4")
        self.ctrl.input_digit("2")
        actions = self.ctrl.handle_key("tecla41", has_program=True)
        self.assertEqual(
            actions,
            [RecordInstruction(Instruction(Op.PUSH, "42.0")), RefreshDisplay()],
        )
        self.assertFalse(self.ctrl.state.typing)

        actions = self.ctrl.handle_key("tecla41", has_program=True)
        self.assertEqual(
            actions,
            [RecordInstruction(Instruction(Op.ENTER)), RefreshDisplay()],
        )

    def test_pending_digits_and_xeq_alpha(self):
        self.ctrl.state.pending = "STO"
        self.ctrl.state.pending_required = 2

        self.assertEqual(self.ctrl.handle_key("tecla82"), [SetDisplay("STO 0 _ ")])
        self.assertEqual(
            self.ctrl.handle_key("tecla72"),
            [ExecutePendingOp("STO", 1), RefreshDisplay()],
        )
        self.assertIsNone(self.ctrl.state.pending)

        self.ctrl.state.pending = "XEQ"
        self.assertEqual(self.ctrl.handle_key("teclaalpha"), [ToggleAlpha()])
        self.ctrl.state.flag_alpha = True
        self.assertEqual(self.ctrl.handle_key("tecla11"), [SetDisplay("XEQ A_")])
        self.assertEqual(self.ctrl.handle_key("tecla82"), [SetDisplay("XEQ A _")])
        self.assertEqual(self.ctrl.handle_key("tecla44"), [SetDisplay("XEQ A_")])
        self.assertEqual(self.ctrl.handle_key("teclaalpha"), [ExecuteXeq()])

    def test_numeric_entry_eex_chs_and_backspace(self):
        self.assertEqual(
            self.ctrl.input_digit("5"),
            [SetNumericFlag(22, True), SetNumericFlag(23, False), SetDisplay("5")],
        )
        self.assertEqual(self.ctrl.eex(), [SetDisplay("5   --")])
        self.ctrl.input_digit("2")
        actions = self.ctrl.chs()
        self.assertEqual(actions, [SetLastX(500.0), SetDisplay("5e-2")])

        # Backspace hasta vaciar entry sale de typing
        self.ctrl.clear_entry()
        self.ctrl.input_digit("7")
        self.assertEqual(self.ctrl.backspace(), [RefreshDisplay()])
        self.assertFalse(self.ctrl.state.typing)
        self.assertEqual(self.ctrl.backspace(), [ClearX()])

    def test_shift_and_normal_dispatch_precedence(self):
        self.ctrl.state.flag_shift = True
        self.assertEqual(
            self.ctrl.handle_key("tecla13"),
            [DispatchShiftKey("tecla13"), ClearShift(), RefreshDisplay()],
        )
        self.ctrl.state.flag_shift = False
        self.assertEqual(self.ctrl.handle_key("tecla72"), [DispatchNormalKey("tecla72")])


if __name__ == "__main__":
    unittest.main()
