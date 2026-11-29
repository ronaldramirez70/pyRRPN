# =========================================================
# pyRRPN - Tests puros de flags_store y catalog_builder (sin Qt)
# Archivo: tests/test_flags_and_catalogs.py
# =========================================================

import tempfile
import unittest
from pathlib import Path

from core.catalog_builder import (
    build_extensions_catalog,
    build_flags_catalog,
    build_programs_catalog,
    build_registers_catalog,
    build_standard_functions_catalog,
)
from core.flags_store import load_numeric_flags, save_numeric_flags


class TestFlagsStore(unittest.TestCase):
    def test_save_and_load_numeric_flags_00_to_10(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config" / "flags.json"
            flags = {i: False for i in range(56)}
            flags[3] = True
            flags[9] = True
            flags[15] = True  # fuera de 00-10, no debe persistirse

            err = save_numeric_flags(path, flags)
            self.assertIsNone(err)
            self.assertTrue(path.exists())

            loaded = {i: False for i in range(56)}
            load_numeric_flags(path, loaded)
            self.assertTrue(loaded[3])
            self.assertTrue(loaded[9])
            self.assertFalse(loaded[15])

    def test_load_missing_or_corrupt_file_is_noop(self):
        with tempfile.TemporaryDirectory() as tmp:
            flags = {i: False for i in range(56)}
            load_numeric_flags(Path(tmp) / "no_existe.json", flags)
            self.assertFalse(any(flags.values()))

            bad = Path(tmp) / "bad.json"
            bad.write_text("{json invalido", encoding="utf-8")
            load_numeric_flags(bad, flags)
            self.assertFalse(any(flags.values()))


class TestCatalogBuilder(unittest.TestCase):
    def test_build_programs_catalog_counts_ops(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "beta.prgm").write_text('{"op": "PUSH"}\n{"op": "RTN"}', encoding="utf-8")
            (d / "alfa.prgm").write_text('{"op": "LBL"}', encoding="utf-8")
            (d / "ignorar.txt").write_text('{"op": "NO"}', encoding="utf-8")

            self.assertEqual(
                build_programs_catalog(d),
                ["alfa.prgm (1)", "beta.prgm (2)"],
            )

    def test_build_extensions_and_standard_functions_catalog(self):
        self.assertEqual(
            build_extensions_catalog({"PyMATH": object()}, {"PyMATH": ["C+", "C-"]}),
            ["PyMATH (2)"],
        )
        items = build_standard_functions_catalog({
            "CATALOG": None,
            "CATALOG 1": None,
            "ABS": None,
            "SIN": None,
        })
        self.assertEqual(items, ["ABS", "SIN"])

    def test_build_registers_and_flags_catalog(self):
        self.assertEqual(
            build_registers_catalog({2: 10.0, 1: 5, "A": "hi"}),
            [" 1 = 5", " 2 = 10.0", " A = 'hi'"],
        )
        flags = {i: (i in (0, 9, 55)) for i in range(56)}
        self.assertEqual(build_flags_catalog(flags), ["00", "09", "55"])


if __name__ == "__main__":
    unittest.main()
