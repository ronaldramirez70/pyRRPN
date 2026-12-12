import ast
import pathlib
import unittest

from core.hp48_edit import check_delimiters_balanced, detect_object_kind


class TestHP48EditCore(unittest.TestCase):
    def test_core_edit_has_no_qt_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_edit.py").read_text(encoding="utf-8"))
        mods = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.append(node.module)
        self.assertFalse(any(m.startswith(("PySide6", "gui")) for m in mods))

    def test_detect_object_kind_and_delimiters(self):
        self.assertEqual(detect_object_kind("\u00AB 5 3 + \u00BB"), "Programa \u00AB \u00BB")
        self.assertEqual(detect_object_kind("{ 1 2 }"), "Lista { }")
        self.assertEqual(detect_object_kind("(1,2)"), "Complejo ( , )")
        self.assertEqual(detect_object_kind('"HOLA"'), 'Cadena " "')
        self.assertEqual(detect_object_kind("'a+b'"), "Algebraico ' '")

        ok, _ = check_delimiters_balanced("\u00AB { 1 2 } \u00BB")
        self.assertTrue(ok)
        bad, _ = check_delimiters_balanced("\u00AB 5 3 +")
        self.assertFalse(bad)


if __name__ == "__main__":
    unittest.main()
