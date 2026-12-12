import ast
import pathlib
import tempfile
import unittest

from core.hp48_io import (
    deserialize_hp48_file,
    load_hp48_file,
    serialize_hp48_file,
    save_hp48_file,
)
from core.hp48_objects import HP48Algebraic, HP48Array, HP48Complex, HP48List, HP48Program
from core.hp48_units import HP48UnitValue


class TestHP48IO(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_io.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_roundtrip_program_list_array_unit_algebraic(self):
        objs = [
            HP48Program("0 1 5 FOR i i + NEXT"),
            HP48List([1.25, 2.5, 3.75]),
            HP48Array([[1.0, 2.0], [3.0, 4.0]]),
            HP48Algebraic("SIN(X) + X^2"),
            HP48Complex(3.0, -4.0),
            HP48UnitValue(12.5, "km"),
        ]
        for obj in objs:
            txt = serialize_hp48_file(obj, angle_mode="RAD")
            self.assertTrue(txt.startswith("%%HP: T(3)A(R)F(.);"))
            loaded, mode = deserialize_hp48_file(txt)
            self.assertEqual(mode, "RAD")
            self.assertEqual(loaded, obj)

    def test_save_and_load_file_roundtrip(self):
        prog = HP48Program("\u2192 a b \u00ab a a * b b * + \u00bb")
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "hipotenusa.hp48"
            save_hp48_file(prog, p, angle_mode="DEG")
            loaded, mode = load_hp48_file(p)
            self.assertEqual(mode, "DEG")
            self.assertEqual(loaded, prog)


if __name__ == "__main__":
    unittest.main()
