# =========================================================
# pyRRPN - Tests puros de core/keytables.py (sin Qt)
# Archivo: tests/test_keytables.py
# =========================================================

import subprocess
import sys
import unittest

from core.keytables import ALPHA_KEYMAP, PRGM_KEYMAP


class TestKeytables(unittest.TestCase):
    def test_core_keytables_has_no_qt_or_gui_imports(self):
        """Importar core.keytables aislado no arrastra PySide6 ni gui."""
        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import sys, core.keytables; "
                "bad = [m for m in sys.modules if m.startswith(('PySide6', 'gui'))]; "
                "assert not bad, f'Imports inesperados: {bad}'",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)

    def test_alpha_keymap_structure(self):
        self.assertIn("tecla11", ALPHA_KEYMAP)
        for key_id, entry in ALPHA_KEYMAP.items():
            self.assertTrue(set(entry.keys()).issubset({"alpha", "alpha_shift"}), key_id)
            for val in entry.values():
                self.assertIsInstance(val, str, key_id)
                self.assertTrue(len(val) >= 1, key_id)

    def test_prgm_keymap_structure_and_sst_bst(self):
        self.assertEqual(PRGM_KEYMAP["tecla35"]["prgm"], ("sst",))
        self.assertEqual(PRGM_KEYMAP["tecla35"]["prgm_shift"], ("bst",))
        for key_id, entry in PRGM_KEYMAP.items():
            self.assertTrue(set(entry.keys()).issubset({"prgm", "prgm_shift"}), key_id)
            for spec in entry.values():
                self.assertIsInstance(spec, tuple, key_id)
                self.assertGreaterEqual(len(spec), 1, key_id)
                self.assertIsInstance(spec[0], str, key_id)


if __name__ == "__main__":
    unittest.main()
