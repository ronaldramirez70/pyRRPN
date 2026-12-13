"""Pruebas unitarias para core/hp48_matrix_writer.py."""

import unittest

from core.hp48_matrix_writer import (
    HP48MatrixWriterForm,
    format_cell_value,
    matrix_add,
    matrix_det,
    matrix_div,
    matrix_inv,
    matrix_mul,
    matrix_neg,
    matrix_solve,
    matrix_sub,
    matrix_cnorm,
    matrix_conj,
    matrix_eigenvalues,
    matrix_eigenvectors,
    matrix_hermitian,
    matrix_identity,
    matrix_rank,
    matrix_rnorm,
    matrix_rref,
    matrix_trace,
    matrix_transpose,
    parse_cell_value,
)
from core.hp48_objects import HP48Array, HP48Complex


class TestHP48MatrixWriter(unittest.TestCase):
    def test_grid_input_row_and_col_advance(self):
        f = HP48MatrixWriterForm()
        for ch in "10":
            f.input_char(ch)
        self.assertTrue(f.enter_step())
        self.assertEqual((f.cur_row, f.cur_col), (0, 1))
        for ch in "20":
            f.input_char(ch)
        self.assertTrue(f.enter_step())
        self.assertEqual((f.cur_row, f.cur_col), (1, 0))
        self.assertFalse(f.enter_step())  # edit_buf vacio -> listo para apilar
        arr = f.to_array()
        self.assertEqual(arr.rows, [[10.0, 20.0], [0.0, 0.0]])

    def test_auto_expand_and_complex_cell(self):
        f = HP48MatrixWriterForm.from_array(HP48Array([1.0, 2.0]))
        self.assertEqual((f.nrows, f.ncols), (1, 2))
        f.move("RIGHT")
        f.move("RIGHT")  # expande a 3ra columna
        self.assertEqual(f.ncols, 3)
        for ch in "(3,4)":
            f.input_char(ch)
        f.commit_edit()
        arr = f.to_array()
        self.assertIsInstance(arr.rows[2], HP48Complex)
        self.assertEqual((arr.rows[2].re, arr.rows[2].im), (3.0, 4.0))
        self.assertEqual(format_cell_value(arr.rows[2]), "(3,4)")
        self.assertIsInstance(parse_cell_value("(3,4)"), HP48Complex)

    def test_matrix_operations_real_and_complex(self):
        a = HP48Array([[1.0, 2.0], [3.0, 4.0]])
        b = HP48Array([[5.0, 6.0], [7.0, 8.0]])
        self.assertEqual(matrix_add(a, b).rows, [[6.0, 8.0], [10.0, 12.0]])
        self.assertEqual(matrix_sub(b, a).rows, [[4.0, 4.0], [4.0, 4.0]])
        self.assertEqual(matrix_mul(a, b).rows, [[19.0, 22.0], [43.0, 50.0]])
        self.assertEqual(matrix_neg(a).rows, [[-1.0, -2.0], [-3.0, -4.0]])
        self.assertEqual(matrix_transpose(a).rows, [[1.0, 3.0], [2.0, 4.0]])
        self.assertAlmostEqual(matrix_det(a), -2.0, places=6)
        inv_a = matrix_inv(a)
        self.assertAlmostEqual(inv_a.rows[0][0], -2.0, places=6)
        self.assertAlmostEqual(inv_a.rows[0][1], 1.0, places=6)
        self.assertAlmostEqual(inv_a.rows[1][0], 1.5, places=6)
        self.assertAlmostEqual(inv_a.rows[1][1], -0.5, places=6)

        sol = matrix_solve(a, HP48Array([5.0, 11.0]))
        self.assertAlmostEqual(sol.rows[0][0], 1.0, places=6)
        self.assertAlmostEqual(sol.rows[1][0], 2.0, places=6)
        self.assertEqual(matrix_div(a, 2.0).rows, [[0.5, 1.0], [1.5, 2.0]])

        ca = HP48Array([[HP48Complex(1.0, 1.0), 0.0], [0.0, 2.0]])
        cdet = matrix_det(ca)
        self.assertIsInstance(cdet, HP48Complex)
        self.assertAlmostEqual(cdet.re, 2.0, places=6)
        self.assertAlmostEqual(cdet.im, 2.0, places=6)


    def test_chs_on_imaginary_part_and_semicolon_mode(self):
        f = HP48MatrixWriterForm()
        f.toggle_parens()
        f.input_char("3")
        f.insert_complex_sep()
        f.input_char("1")
        f.input_char("+/-")
        self.assertEqual(f.edit_buf, "(3,-1")
        f.toggle_parens()
        self.assertEqual(f.edit_buf, "(3,-1)")
        f.commit_edit()
        self.assertEqual((f.cells[0][0].re, f.cells[0][0].im), (3.0, -1.0))

        # Modo coma decimal -> separador ';'
        fc = HP48MatrixWriterForm(decimal_comma=True)
        self.assertEqual(fc.softkeys()[2], ";")
        for ch in "(1,5;2,5)":
            fc.edit_buf += ch
        fc.commit_edit()
        self.assertAlmostEqual(fc.cells[0][0].re, 1.5, places=6)
        self.assertAlmostEqual(fc.cells[0][0].im, 2.5, places=6)

    def test_unclosed_paren_enter_commits_cleanly(self):
        f = HP48MatrixWriterForm()
        f.input_char("1")
        f.insert_complex_sep()
        f.input_char("1")
        self.assertEqual(f.edit_buf, "(1,1")
        self.assertTrue(f.enter_step())
        self.assertEqual(f.edit_buf, "")
        self.assertEqual((f.cur_row, f.cur_col), (0, 1))
        self.assertEqual((f.cells[0][0].re, f.cells[0][0].im), (1.0, 1.0))

    def test_linear_algebra_extras(self):
        self.assertEqual(matrix_identity(2).rows, [[1.0, 0.0], [0.0, 1.0]])
        a = HP48Array([[1.0, 2.0], [3.0, 4.0]])
        self.assertEqual(matrix_trace(a), 5.0)
        self.assertEqual(matrix_rnorm(a), 7.0)
        self.assertEqual(matrix_cnorm(a), 6.0)
        self.assertEqual(matrix_rank(HP48Array([[1.0, 2.0], [2.0, 4.0]])), 1.0)
        self.assertEqual(matrix_rref(a).rows, [[1.0, 0.0], [0.0, 1.0]])

        ca = HP48Array([[HP48Complex(1.0, 1.0), 2.0], [0.0, 3.0]])
        self.assertEqual(matrix_hermitian(ca).rows[0][0], HP48Complex(1.0, -1.0))
        self.assertEqual(matrix_conj(ca).rows[0][0], HP48Complex(1.0, -1.0))

        diag = HP48Array([[2.0, 0.0], [0.0, 5.0]])
        evs = sorted(float(x) for x in matrix_eigenvalues(diag).rows)
        self.assertEqual(evs, [2.0, 5.0])
        vecs, vals = matrix_eigenvectors(diag)
        self.assertEqual(len(vecs.rows), 2)
        self.assertEqual(len(vals.rows), 2)

if __name__ == "__main__":
    unittest.main()
