import ast
import pathlib
import unittest

from core.hp48_eqw import (
    build_eqw_ascii_2d,
    eval_eqw_expr,
    expr_to_latex,
    normalize_eqw_expr,
    validate_eqw_expr,
)
from core.hp48_objects import HP48Algebraic


class TestHP48EqwCore(unittest.TestCase):
    def test_core_eqw_has_no_qt_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_eqw.py").read_text(encoding="utf-8"))
        mods = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.append(node.module)
        self.assertFalse(any(m.startswith(("PySide6", "gui")) for m in mods))

    def test_validate_and_normalize(self):
        ok, _ = validate_eqw_expr("SQRT(3^2+4^2)")
        self.assertTrue(ok)
        ok_eq, _ = validate_eqw_expr("X^2+1=5")
        self.assertTrue(ok_eq)
        bad, _ = validate_eqw_expr("2+*3")
        self.assertFalse(bad)
        self.assertEqual(normalize_eqw_expr("'a+b'"), HP48Algebraic("a+b"))

    def test_build_2d_fraction_and_calculus_symbols(self):
        out = build_eqw_ascii_2d("(a+b)/2")
        lines = out.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("\u2500", lines[1])
        self.assertIn("\u221A", build_eqw_ascii_2d("SQRT(x)"))
        self.assertIn("\u03C0", build_eqw_ascii_2d("2*PI"))

        intg_2d = build_eqw_ascii_2d("INTG(X^2, X, 0, 3)")
        self.assertIn("\u2320", intg_2d)
        self.assertIn("\u2321", intg_2d)

        deriv_2d = build_eqw_ascii_2d("DERIV(X^3, X, 2)")
        self.assertIn("\u2202", deriv_2d)

        sum_2d = build_eqw_ascii_2d("SUM(K, K, 1, 10)")
        self.assertIn("\u03A3", sum_2d)

        prod_2d = build_eqw_ascii_2d("PROD(K, K, 1, 5)")
        self.assertIn("\u03A0", prod_2d)

    def test_eval_calculus_functions(self):
        # Integral de x^2 de 0 a 3 = 9.0
        self.assertAlmostEqual(eval_eqw_expr("INTG(X^2, X, 0, 3)"), 9.0, places=5)
        # Derivada de x^3 en x=2 -> 12.0
        self.assertAlmostEqual(eval_eqw_expr("DERIV(X^3, X, 2)"), 12.0, places=4)
        # Sumatoria 1..10 = 55.0
        self.assertAlmostEqual(eval_eqw_expr("SUM(K, K, 1, 10)"), 55.0)
        # Productoria 1..5 = 120.0
        self.assertAlmostEqual(eval_eqw_expr("PROD(K, K, 1, 5)"), 120.0)
        # ABS y trig en DEG
        self.assertAlmostEqual(eval_eqw_expr("ABS(-7) + SIN(30)", angle_mode="DEG"), 7.5)



    def test_expr_to_latex_formatting(self):
        self.assertEqual(expr_to_latex("(a+b)/2"), r"\frac{a + b}{2}")
        self.assertIn(r"\int_{0}^{3}", expr_to_latex("INTG(X^2, X, 0, 3)"))
        self.assertIn(r"\sum_{K=1}^{10}", expr_to_latex("SUM(K, K, 1, 10)"))
        self.assertIn(r"\frac{\partial}{\partial X}", expr_to_latex("DERIV(X^3, X, 2)"))

if __name__ == "__main__":
    unittest.main()
