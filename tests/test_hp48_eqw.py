import ast
import pathlib
import unittest

from core.hp48_eqw import build_eqw_ascii_2d, normalize_eqw_expr, validate_eqw_expr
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

    def test_build_2d_fraction_and_symbols(self):
        out = build_eqw_ascii_2d("(a+b)/2")
        lines = out.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("\u2500", lines[1])
        self.assertIn("\u221A", build_eqw_ascii_2d("SQRT(x)"))
        self.assertIn("\u03C0", build_eqw_ascii_2d("2*PI"))


if __name__ == "__main__":
    unittest.main()
