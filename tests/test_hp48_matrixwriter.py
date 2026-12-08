import sys
import unittest
from types import SimpleNamespace

from PySide6.QtWidgets import QApplication

from core.complex_matrix import (
    cmatrix_det,
    cmatrix_inv,
    format_hp48_matrix,
    parse_hp48_complex_matrix,
    parse_hp48_element,
    parse_hp48_matrix,
)
from core.matrix import Matrix
from core.modules.math_module import PyMATH
from gui.hp48_matrix_dialog import HP48MatrixWriterDialog


class _DummyStack:
    X = 0.0
    Y = 0.0
    Z = 0.0
    T = 0.0
    lastx = 0.0


class _DummyWindow:
    def __init__(self):
        self.stack = _DummyStack()
        self.displays = []
        self.refreshed = 0
        self.vm_context = None

    def _set_display(self, text):
        self.displays.append(text)

    def refresh(self):
        self.refreshed += 1


class TestHP48MatrixParser(unittest.TestCase):
    def test_parse_complex_2x2(self):
        data, is_c = parse_hp48_matrix("[[ (1,2) (3,-1) ] [ (0,4) (5,0) ]]")
        self.assertTrue(is_c)
        self.assertEqual(data, [[1 + 2j, 3 - 1j], [4j, 5 + 0j]])

    def test_parse_real_2x2(self):
        data, is_c = parse_hp48_matrix("[[ 1 2 ] [ 3 4 ]]")
        self.assertFalse(is_c)
        self.assertEqual(data, [[1.0, 2.0], [3.0, 4.0]])

    def test_parse_mixed_real_and_complex_scientific(self):
        raw = """
        [
          [ (1.5e-2, -2.5),  3 ],
          [ -4.0,            (0, 1E+2) ]
        ]
        """
        data, is_c = parse_hp48_matrix(raw)
        self.assertTrue(is_c)
        self.assertAlmostEqual(data[0][0].real, 0.015)
        self.assertAlmostEqual(data[0][0].imag, -2.5)
        self.assertEqual(data[0][1], 3 + 0j)
        self.assertEqual(data[1][0], -4 + 0j)
        self.assertEqual(data[1][1], 100j)

    def test_parse_1d_vector_to_row_matrix(self):
        data, is_c = parse_hp48_matrix("[ (1,2) (3,-1) ]")
        self.assertTrue(is_c)
        self.assertEqual(data, [[1 + 2j, 3 - 1j]])

    def test_parse_element_variants(self):
        self.assertEqual(parse_hp48_element("(1,-2)"), 1 - 2j)
        self.assertEqual(parse_hp48_element("3+4i"), 3 + 4j)
        self.assertEqual(parse_hp48_element("5", force_complex=True), 5 + 0j)
        self.assertEqual(parse_hp48_element("5", force_complex=False), 5.0)

    def test_invalid_inputs_raise(self):
        bad_cases = [
            "",
            "   ",
            "[[ ]]",
            "[[ (1,2) ] [ (3,4) (5,6) ]]",
            "[[ (1,2,3) ]]",
            "[[ (1) ]]",
            "[[ (1,2) ]",
            "[[ (1,2) ]] extra",
            "[[ (1,abc) ]]",
        ]
        for raw in bad_cases:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    parse_hp48_matrix(raw)

    def test_format_roundtrip(self):
        m_c = Matrix(2, 2, [[1 + 2j, 3 - 1j], [4j, 5 + 0j]], name="CM0")
        txt_c = format_hp48_matrix(m_c)
        d_c, is_c = parse_hp48_matrix(txt_c)
        self.assertTrue(is_c)
        self.assertEqual(d_c, m_c.to_list())

        m_r = Matrix(2, 2, [[1.0, -2.5], [3.0, 4.0]], name="M0")
        txt_r = format_hp48_matrix(m_r)
        d_r, is_r = parse_hp48_matrix(txt_r)
        self.assertFalse(is_r)
        self.assertEqual(d_r, m_r.to_list())


class TestPyMathHP48Integration(unittest.TestCase):
    def setUp(self):
        self.win = _DummyWindow()
        self.mod = PyMATH(self.win)

    def test_commands_registered(self):
        cmds = self.mod.functions()
        self.assertIn("MTRW", cmds)
        self.assertIn("CMATIN", cmds)
        self.assertIn("MTRW", self.mod._INTERACTIVE_COMMANDS)
        self.assertIn("CMATIN", self.mod._INTERACTIVE_COMMANDS)
        cats = self.mod.categories()
        self.assertIn("MTRW", cats["Matrices"])
        self.assertIn("CMATIN", cats["Matrices complejas"])

    def test_core_layer_has_no_gui_imports_and_delegates(self):
        from pathlib import Path
        mm_src = Path("core/modules/math_module.py").read_text(encoding="utf-8")
        self.assertNotIn("PySide6", mm_src)
        self.assertNotIn("from gui", mm_src)
        calls = []
        self.win.open_matrixwriter = lambda mod, initial_tab=0, force_complex=False: calls.append(
            (mod is self.mod, initial_tab, force_complex)
        )
        self.mod.mtrw()
        self.mod.cmatin()
        self.assertEqual(calls, [(True, 0, False), (True, 1, True)])

    def test_create_cmatrix_and_ops(self):
        name = self.mod.create_cmatrix_from_hp48("[[ (1,2) (3,-1) ] [ (0,4) (5,0) ]]")
        self.assertEqual(name, "CM0")
        m = self.mod.cmatrices["CM0"]
        self.assertEqual((m.rows, m.cols), (2, 2))
        det = cmatrix_det(m)
        # (1+2j)*5 - (3-1j)*(4j) = 5+10j - (12j + 4) = 1 - 2j
        self.assertAlmostEqual(det.real, 1.0)
        self.assertAlmostEqual(det.imag, -2.0)
        inv = cmatrix_inv(m, name="CM1")
        self.assertIsNotNone(inv)

    def test_create_matrix_auto_routes_real_and_complex(self):
        n_real = self.mod.create_matrix_from_hp48("[[ 2 0 ] [ 0 3 ]]")
        n_comp = self.mod.create_matrix_from_hp48("[[ (1,1) 0 ] [ 0 (2,-1) ]]")
        self.assertEqual(n_real, "M0")
        self.assertEqual(n_comp, "CM0")
        self.assertEqual(self.mod.export_matrix_hp48("M0"), "[ [ 2 0 ] [ 0 3 ] ]")


class TestHP48MatrixWriterDialog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(sys.argv)

    def test_dialog_cmatin_and_grid_sync(self):
        win = _DummyWindow()
        mod = PyMATH(win)

        dlg = HP48MatrixWriterDialog(mod, initial_tab=1, force_complex=True)
        dlg.text_edit.setPlainText("[[ (1,2) (3,-1) ] [ (0,4) (5,0) ]]")
        dlg.tabs.setCurrentIndex(0)  # sincroniza Texto -> Grilla
        self.assertEqual(dlg.table.rowCount(), 2)
        self.assertEqual(dlg.table.columnCount(), 2)
        self.assertEqual(dlg.table.item(0, 1).text(), "(3,-1)")
        dlg._save_as_new()
        self.assertEqual(dlg.saved_name, "CM0")
        self.assertEqual(mod.cmatrices["CM0"].get(1, 0), 4j)
        dlg.close()

        # Reabrir en modo MTRW para inspeccionar CM0 y crear identidad 3x3 real
        dlg2 = HP48MatrixWriterDialog(mod, initial_tab=0, force_complex=False)
        self.assertGreaterEqual(dlg2.combo_matrix.count(), 2)
        dlg2.combo_matrix.setCurrentIndex(0)  # (Nueva matriz)
        dlg2.combo_type.setCurrentIndex(1)    # Real (M*)
        dlg2.spin_rows.setValue(3)
        dlg2.spin_cols.setValue(3)
        dlg2._on_resize_clicked()
        dlg2._fill_identity()
        dlg2._save_as_new()
        self.assertEqual(dlg2.saved_name, "M0")
        self.assertEqual(mod.matrices["M0"].get(2, 2), 1.0)
        dlg2.close()

    def test_fix4_formatting_and_precision_preservation(self):
        win = _DummyWindow()
        win.display_mode = "FIX"
        win.fix_digits = 4
        win.flags_numeric = {9: True}
        mod = PyMATH(win)
        mod.create_cmatrix_from_hp48("[[ (1.123456,-2e-9) (3,4) ] [ (0,0.5) (5,0) ]]")
        self.assertEqual(
            mod.export_matrix_hp48("CM0", fix_digits=4),
            "[ [ (1.1235,0.0000) (3.0000,4.0000) ] [ (0.0000,0.5000) (5.0000,0.0000) ] ]",
        )

        dlg = HP48MatrixWriterDialog(mod, initial_tab=0, force_complex=False)
        self.assertEqual(dlg.combo_fmt.currentData(), 4)
        self.assertEqual(dlg.table.item(0, 0).text(), "(1.1235,0.0000)")
        self.assertEqual(dlg.table.item(0, 1).text(), "(3.0000,4.0000)")
        # Cambiar entre FIX 4 -> Auto -> FIX 4 no debe truncar el valor interno
        dlg.combo_fmt.setCurrentIndex(0)  # Auto
        self.assertIn("1.123456", dlg.table.item(0, 0).text())
        dlg._save_as_new()
        self.assertAlmostEqual(mod.cmatrices["CM1"].get(0, 0).real, 1.123456, places=6)
        dlg.close()

    def test_mtrw_respects_flag9_real_vs_complex(self):
        win = _DummyWindow()
        win.flags_numeric = {9: False}
        mod = PyMATH(win)
        mod.create_cmatrix_from_hp48("[[ (1,2) (3,4) ] [ (5,6) (7,8) ]]")
        mod.create_matrix_from_hp48("[[ 9 8 ] [ 7 6 ]]")

        # Flag 9 OFF -> abre Real (M0)
        dlg_r = HP48MatrixWriterDialog(mod, initial_tab=0, force_complex=False)
        self.assertEqual(dlg_r.combo_matrix.currentData(), ("R", "M0"))
        self.assertFalse(bool(dlg_r.combo_type.currentData()))
        dlg_r.close()

        # Flag 9 ON -> abre Compleja (CM0)
        win.flags_numeric[9] = True
        dlg_c = HP48MatrixWriterDialog(mod, initial_tab=0, force_complex=False)
        self.assertEqual(dlg_c.combo_matrix.currentData(), ("C", "CM0"))
        self.assertTrue(bool(dlg_c.combo_type.currentData()))
        dlg_c.close()

    def test_decimal_comma_flag28_uses_semicolon_arg_separator(self):
        data, is_c = parse_hp48_matrix(
            "[[ (1,5;2,25) (3;-1) ] [ (0;4) (5,5;0) ]]",
            decimal_comma=True,
        )
        self.assertTrue(is_c)
        self.assertEqual(data, [[1.5 + 2.25j, 3 - 1j], [4j, 5.5 + 0j]])

        win = _DummyWindow()
        win.flags_numeric = {9: True, 28: True}
        win.display_mode = "FIX"
        win.fix_digits = 2
        mod = PyMATH(win)
        name = mod.create_cmatrix_from_hp48("[[ (1,5;2,25) (3;-1) ] [ (0;4) (5,5;0) ]]")
        self.assertEqual(name, "CM0")
        self.assertEqual(
            mod.export_matrix_hp48("CM0", fix_digits=2),
            "[ [ (1,50;2,25) (3,00;-1,00) ] [ (0,00;4,00) (5,50;0,00) ] ]",
        )

        dlg = HP48MatrixWriterDialog(mod, initial_tab=0, force_complex=False)
        self.assertEqual(dlg.table.item(0, 0).text(), "(1,50;2,25)")
        dlg.close()


if __name__ == "__main__":
    unittest.main()
