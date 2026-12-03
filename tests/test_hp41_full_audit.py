"""Auditor?a completa de est?ndares HP-41C para pyRRPN."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from core.hp41_translator import from_hp41, load_hp41, save_hp41, to_hp41
from core.program import Instruction, Op, Program, VMContext, load_program, save_program, step_isg_dse
from gui.mainwindow import MainWindow

_APP = QApplication.instance() or QApplication([])


class TestHP41FullAudit(unittest.TestCase):
    def setUp(self):
        self.w = MainWindow(continuous_program=False)
        self.w.quiet = True

    def tearDown(self):
        self.w.close()

    # ------------------------------------------------------------------
    # 1. Pila RPN, LASTX y errores HP-41C en pantalla
    # ------------------------------------------------------------------
    def test_01_rpn_stack_lastx_and_error_messages(self):
        # 5 ENTER 3 + -> X=8, LASTX=3
        self.w.press_key("tecla63")  # 5
        self.w.press_key("tecla41")  # ENTER
        self.w.press_key("tecla74")  # 3
        self.w.press_key("tecla61")  # +
        self.assertAlmostEqual(self.w.stack.X, 8.0)
        self.assertAlmostEqual(self.w.stack.lastx, 3.0)

        # CLX limpia X sin levantar pila y guarda 8.0 en LASTX
        self.w.press_key("tecla44")
        self.assertEqual(self.w.stack.X, 0.0)
        self.assertAlmostEqual(self.w.stack.lastx, 8.0)

        # ALPHA DATA en operaci?n binaria sobre string
        self.w.stack.X = "TEXTO"
        self.w.stack.Y = 2.0
        self.w.op("+")
        self.assertEqual(self.w.display.text(), "ALPHA DATA")

        # NONEXISTENT en XEQ inexistente
        self.w._execute_xeq_label("SINE")
        self.assertEqual(self.w.display.text(), "NONEXISTENT")

    # ------------------------------------------------------------------
    # 2. Modos angulares y formato (DEG/RAD, FIX/SCI/ENG)
    # ------------------------------------------------------------------
    def test_02_angle_and_display_modes(self):
        self.w._execute_xeq_label("DEG")
        self.w.stack.X = 30.0
        self.w.unary("sin")
        self.assertAlmostEqual(self.w.stack.X, 0.5, places=6)

        self.w._execute_xeq_label("RAD")
        self.w.stack.X = 1.5707963267948966
        self.w.unary("sin")
        self.assertAlmostEqual(self.w.stack.X, 1.0, places=6)

        self.w.execute_pending("FIX", 2)
        self.assertEqual(self.w.format_number(3.14159), " 3.14")
        self.w.execute_pending("SCI", 2)
        self.assertIn(" 02", self.w.format_number(314.159))
        self.w.execute_pending("ENG", 2)
        self.assertEqual(self.w.display_mode, "ENG")

    # ------------------------------------------------------------------
    # 3. Registros directos, aritm?tica STO, pila (. X..L) e indirectos
    # ------------------------------------------------------------------
    def test_03_registers_stack_and_indirect(self):
        p = Program()
        for ins in [
            Instruction(Op.PUSH, "10"),
            Instruction(Op.STO, "01"),
            Instruction(Op.PUSH, "5"),
            Instruction(Op.STO_ADD, "01"),
            Instruction(Op.STO_SUB, "01"),
            Instruction(Op.PUSH, "2"),
            Instruction(Op.STO_MUL, "01"),
            Instruction(Op.STO_DIV, "01"),
            Instruction(Op.PUSH, "3"),
            Instruction(Op.STO, "02"),
            Instruction(Op.PUSH, "99"),
            Instruction(Op.STO_IND, "02"),   # R[R02] = R03 = 99
            Instruction(Op.RCL_IND, "02"),   # X = 99
            Instruction(Op.END),
        ]:
            p.append(ins)
        ctx = VMContext(stack=self.w.stack, registers=self.w.registers, flags=self.w.flags_numeric, alpha_buffer="", dispatch=lambda *_: None)
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(ctx.registers[1], 10.0)
        self.assertAlmostEqual(ctx.registers[3], 99.0)
        self.assertAlmostEqual(ctx.stack.X, 99.0)

        # STO . Z desde teclado en PRGM
        self.w.program = Program()
        self.w.flag_prgm = True
        self.w.press_key("tecla33")  # STO
        self.w.press_key("tecla83")  # .
        self.w.press_key("tecla72")  # Z
        self.assertEqual(self.w.program.instruction_at(0), Instruction(Op.STO, "Z"))
        self.assertEqual(self.w.display.text(), "00 STO Z")

    # ------------------------------------------------------------------
    # 4. Flags (SF/CF/FS?/FS?C/FC?/FC?C y Flag 25 Ignore Error)
    # ------------------------------------------------------------------
    def test_04_flags_do_if_true_and_flag25(self):
        p = Program()
        for ins in [
            Instruction(Op.FLAG, "SF:01"),
            Instruction(Op.FLAG, "FS?C:01"),   # True -> ejecuta siguiente y limpia F01
            Instruction(Op.PUSH, "11"),
            Instruction(Op.FLAG, "FS?:01"),    # False -> salta siguiente
            Instruction(Op.PUSH, "99"),
            Instruction(Op.FLAG, "SF:25"),     # Ignora error en GTO 99
            Instruction(Op.GTO, "99"),
            Instruction(Op.PUSH, "42"),
            Instruction(Op.END),
        ]:
            p.append(ins)
        ctx = VMContext(stack=self.w.stack, registers=self.w.registers, flags=self.w.flags_numeric, alpha_buffer="", dispatch=lambda *_: None)
        res = p.run(ctx)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(ctx.stack.X, 42.0)
        self.assertFalse(ctx.flags.get(1, False))
        self.assertFalse(ctx.flags.get(25, False))

    # ------------------------------------------------------------------
    # 5. Control de flujo: subrutinas, ISG y DSE en formato HP-41 cccccc.fffii
    # ------------------------------------------------------------------
    def test_05_subroutines_isg_and_dse_hp41_standard(self):
        # DSE 3.00000 -> 3, 2, 1 (3 pasadas; salta al llegar a 0 <= 0)
        v, skip1 = step_isg_dse(3.0, is_isg=False)
        self.assertEqual((v, skip1), (2.0, False))
        v, skip2 = step_isg_dse(2.0, is_isg=False)
        self.assertEqual((v, skip2), (1.0, False))
        v, skip3 = step_isg_dse(1.0, is_isg=False)
        self.assertEqual((v, skip3), (0.0, True))

        # ISG 1.00301 -> 2, 3, 4 (salta en 4 > 3)
        p = Program()
        for ins in [
            Instruction(Op.PUSH, "1.00301"),
            Instruction(Op.STO, "01"),
            Instruction(Op.PUSH, "0"),
            Instruction(Op.STO, "02"),
            Instruction(Op.LBL, "01"),
            Instruction(Op.RCL, "01"),
            Instruction(Op.UNARY, "int"),
            Instruction(Op.XEQ, "SUM"),
            Instruction(Op.ISG, "01"),
            Instruction(Op.GTO, "01"),
            Instruction(Op.RCL, "02"),
            Instruction(Op.END),
            Instruction(Op.LBL, "SUM"),
            Instruction(Op.STO_ADD, "02"),
            Instruction(Op.RTN),
        ]:
            p.append(ins)
        self.w._sync_vm_context_in()
        res = p.run(self.w.vm_context)
        self.assertEqual(res.status, "completed")
        self.assertAlmostEqual(self.w.stack.X, 6.0)  # 1 + 2 + 3

    # ------------------------------------------------------------------
    # 6. Edici?n PRGM: FIX directo, 0x60 ALPHA, PI, R/S->STOP, cancel XEQ
    # ------------------------------------------------------------------
    def test_06_prgm_editing_and_display_glyphs(self):
        self.w.program = Program()
        self.w.flag_prgm = True

        # FIX 02 directo en PRGM
        self.w.press_key("tecla31")  # SHIFT
        self.w.press_key("tecla72")  # FIX
        self.w.press_key("tecla73")  # 2
        self.assertEqual(self.w.display.text(), "00 FIX 02")

        # PI en PRGM muestra '01 PI'
        self.w.press_key("tecla31")  # SHIFT
        self.w.press_key("tecla82")  # pi
        self.assertIn(self.w.display.text(), ("01 PI", "01 \u03c0"))

        # XEQ + <- cancela pending sin borrar '01 PI'
        self.w.press_key("tecla32")  # XEQ
        self.w.press_key("tecla44")  # <-
        self.assertIsNone(self.w.pending)
        self.assertEqual(self.w.program.size, 2)

        # ALPHA N ? ALPHA muestra prefijo 0x60 (`N?)
        self.w.press_key("teclaalpha")
        self.w.press_key("tecla41")  # N
        self.w.press_key("tecla74")  # ?
        self.w.press_key("teclaalpha")
        self.assertEqual(self.w.display.text(), "02 `N?")

        # R/S en PRGM graba STOP y <- lo borra
        self.w.press_key("tecla84")
        self.assertEqual(self.w.display.text(), "03 STOP")
        self.w.press_key("tecla44")
        self.assertEqual(self.w.program.size, 3)

    # ------------------------------------------------------------------
    # 7. PROMPT, CLD, CLP, PSE y parada fiel sin DONE/HALT
    # ------------------------------------------------------------------
    def test_07_prompt_cld_clp_pse_and_halt_display(self):
        self.w.program = from_hp41('>N?\nPROMPT\n2\n*\nEND\n')

        # Arranque -> PROMPT muestra 'N?'
        self.w.press_key("tecla84")  # R/S
        self.assertTrue(self.w.run_mode)
        self.assertEqual(self.w.display.text(), "N?")

        # Ingresar 5 y R/S -> termina mostrando ' 10.0000' (no DONE/HALT)
        self.w.press_key("tecla63")  # 5
        self.w.press_key("tecla84")  # R/S
        self.assertFalse(self.w.run_mode)
        self.assertEqual(self.w.display.text(), " 10.0000")

        # CLD limpia mensaje y restaura X
        self.w._set_display("AVISO")
        self.w.xeq_registry["CLD"]()
        self.assertEqual(self.w.display.text(), " 10.0000")

        # CLP vac?a programa con entrada vac?a
        with patch("gui.mainwindow.QInputDialog.getText", return_value=("", True)):
            self.w.xeq_registry["CLP"]()
        self.assertEqual(self.w.program.size, 0)

    # ------------------------------------------------------------------
    # 8. Traductor HP-41C y EXPORT/IMPORT en rutas externas temporales
    # ------------------------------------------------------------------
    def test_08_translator_and_external_import_export(self):
        src = (
            'LBL "AUDIT"\n'
            'FIX 02\n'
            '1.00301\n'
            'STO 01\n'
            'ISG 01\n'
            'GTO 01\n'
            '>OK\n'
            'STOP\n'
            'END\n'
        )
        prog = from_hp41(src)
        txt = to_hp41(prog)
        self.assertIn("FIX 02", txt)
        self.assertIn(">OK", txt)

        with tempfile.TemporaryDirectory() as tmp:
            hp41_path = Path(tmp) / "audit_ext.hp41"
            prgm_path = Path(tmp) / "audit_ext.prgm"
            save_hp41(prog, hp41_path)
            save_program(prog, prgm_path)

            self.assertEqual(load_hp41(hp41_path).size, prog.size)
            self.assertEqual(load_program(prgm_path).size, prog.size)

            with patch("gui.mainwindow.QFileDialog.getOpenFileName", return_value=(str(hp41_path), "")):
                self.w.xeq_registry["IMPORT"]()
            self.assertEqual(self.w.program.size, prog.size)

    # ------------------------------------------------------------------
    # 9. Cat?logos secuenciales (CATALOG)
    # ------------------------------------------------------------------
    def test_09_catalog_navigation(self):
        self.w._start_catalog("TestCat", ["ITEM1", "ITEM2", "ITEM3"])
        self.assertEqual(self.w.display.text(), "ITEM1")
        self.w.press_key("tecla35")  # SST -> siguiente
        self.assertEqual(self.w.display.text(), "ITEM2")
        self.w.press_key("tecla31")  # SHIFT
        self.w.press_key("tecla35")  # BST -> anterior
        self.assertEqual(self.w.display.text(), "ITEM1")
        self.w.press_key("tecla31")  # SHIFT
        self.w.press_key("tecla44")  # <- salir
        self.assertFalse(self.w.catalog_active)

    # ------------------------------------------------------------------
    # 10. M?dulo PyMATH (complejos)
    # ------------------------------------------------------------------
    def test_10_pymath_complex_smoke(self):
        self.assertIn("PyMATH", self.w.pymodules)
        self.w.stack.T = 3.0
        self.w.stack.Z = 4.0
        self.w.stack.Y = 1.0
        self.w.stack.X = 2.0
        self.w._execute_xeq_label("C+")
        self.assertIn("6.0000", self.w.display.text())


if __name__ == "__main__":
    unittest.main()
