import ast
import pathlib
import unittest

from core.hp48_symbolic import (
    sym_deriv,
    sym_expand,
    sym_factor,
    sym_intg,
    sym_limit,
    sym_simplify,
    sym_solve,
    sym_subst,
    sym_taylor,
)


class TestHP48Symbolic(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_symbolic.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_deriv_intg_simplify_expand_factor(self):
        self.assertEqual(sym_deriv("X^3 + 2*X", "X"), "3*X^2 + 2")
        self.assertEqual(sym_intg("3*X^2 + 2", "X"), "X^3 + 2*X")
        self.assertEqual(sym_expand("(X + 1)^2"), "X^2 + 2*X + 1")
        self.assertEqual(sym_factor("X^2 - 1"), "(X - 1)*(X + 1)")
        self.assertEqual(sym_simplify("(X^2 - 1)/(X - 1)"), "X + 1")

    def test_solve_taylor_limit_subst(self):
        self.assertEqual(sym_solve("X^2 - 4", "X"), ["-2", "2"])
        self.assertEqual(sym_limit("SIN(X)/X", "X", "0"), "1")
        self.assertIn("X^3/6", sym_taylor("SIN(X)", "X", "0", 5))
        self.assertEqual(sym_subst("X^2 + Y", "X", "3"), "Y + 9")


if __name__ == "__main__":
    unittest.main()
