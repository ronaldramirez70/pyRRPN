# =========================================================
# pyRRPN - Tests puros de core/display_formatter.py (sin Qt)
# Archivo: tests/test_display_formatter.py
# =========================================================

import unittest

from core.display_formatter import (
    apply_radix_mark,
    format_exp,
    format_hp41_number,
)


class TestDisplayFormatter(unittest.TestCase):
    def test_format_exp(self):
        self.assertEqual(format_exp(0), " 00")
        self.assertEqual(format_exp(5), " 05")
        self.assertEqual(format_exp(-85), "-85")

    def test_fix_standard_and_exp(self):
        self.assertEqual(format_hp41_number(3.14159, "FIX", 4), " 3.1416")
        self.assertEqual(format_hp41_number(-42.0, "FIX", 2), "-42.00")
        self.assertEqual(format_hp41_number(1e12, "FIX", 4), " 1.0000 12")
        self.assertEqual(format_hp41_number(1e120, "FIX", 4), " 9.99999 99")
        self.assertEqual(format_hp41_number(-1e-120, "FIX", 4), "-0.0000-99")

    def test_sci_and_eng_modes(self):
        self.assertEqual(format_hp41_number(0.0, "SCI", 4), " 0.000 00")
        self.assertEqual(format_hp41_number(1234.0, "SCI", 4), " 1.234 03")
        self.assertEqual(format_hp41_number(0.0, "ENG", 3), " 0.000 00")
        self.assertEqual(format_hp41_number(8.8888888e-85, "ENG", 3), " 888.889-87")

    def test_special_values_and_radix_mark(self):
        self.assertEqual(format_hp41_number("HELLO"), "HELLO")
        self.assertEqual(format_hp41_number(float("nan")), "ERROR")
        self.assertEqual(format_hp41_number(float("inf")), "INF")
        self.assertEqual(apply_radix_mark(" 1.25", comma_radix=False), " 1.25")
        self.assertEqual(apply_radix_mark(" 1.25", comma_radix=True), " 1,25")
        self.assertEqual(format_hp41_number(1.25, "FIX", 2, comma_radix=True), " 1,25")

    def test_digit_grouping_flag29(self):
        self.assertEqual(
            format_hp41_number(1234.56, "FIX", 2, comma_radix=False, digit_grouping=True),
            " 1,234.56",
        )
        self.assertEqual(
            format_hp41_number(-123456.78, "FIX", 2, comma_radix=True, digit_grouping=True),
            "-123.456,78",
        )


if __name__ == "__main__":
    unittest.main()
