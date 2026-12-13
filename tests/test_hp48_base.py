import unittest

from core.hp48_base import (
    base_add,
    base_and,
    base_asr,
    base_div,
    base_mul,
    base_not,
    base_or,
    base_rl,
    base_rr,
    base_sl,
    base_slb,
    base_sr,
    base_srb,
    base_sub,
    base_xor,
    binary_to_real,
    format_binary_int,
    parse_binary_literal,
    real_to_binary,
)
from core.hp48_objects import HP48Binary, format_hp48_object, parse_hp48_object


class TestHP48Base(unittest.TestCase):
    def test_parse_and_format_literals(self):
        self.assertEqual(parse_binary_literal("#FFh"), 255)
        self.assertEqual(parse_binary_literal("#1010b"), 10)
        self.assertEqual(parse_binary_literal("#77o"), 63)
        self.assertEqual(parse_binary_literal("#255d"), 255)
        self.assertEqual(parse_binary_literal("#1A", default_base="HEX"), 26)
        self.assertIsNone(parse_binary_literal("#ZZh"))

        obj = parse_hp48_object("#FFh")
        self.assertIsInstance(obj, HP48Binary)
        self.assertEqual(obj.value, 255)
        self.assertEqual(format_hp48_object(obj, str, base="HEX"), "# FFh")
        self.assertEqual(format_hp48_object(obj, str, base="BIN"), "# 11111111b")
        self.assertEqual(format_hp48_object(obj, str, base="OCT"), "# 377o")
        self.assertEqual(format_hp48_object(obj, str, base="DEC"), "# 255d")

    def test_word_size_masking_and_conversions(self):
        self.assertEqual(real_to_binary(-1.0, 8), 255)
        self.assertEqual(binary_to_real(255, 8), 255.0)
        self.assertEqual(format_binary_int(0x1FF, "HEX", word_size=8), "# FFh")

    def test_arithmetic_and_bitwise_ops(self):
        self.assertEqual(base_add(0xFF, 2, 8), 1)
        self.assertEqual(base_sub(1, 2, 8), 255)
        self.assertEqual(base_mul(16, 16, 8), 0)
        self.assertEqual(base_div(15, 4, 8), 3)
        with self.assertRaises(ZeroDivisionError):
            base_div(10, 0, 8)

        self.assertEqual(base_and(0b1100, 0b1010, 8), 0b1000)
        self.assertEqual(base_or(0b1100, 0b1010, 8), 0b1110)
        self.assertEqual(base_xor(0b1100, 0b1010, 8), 0b0110)
        self.assertEqual(base_not(0b00001111, 8), 0b11110000)

    def test_shifts_and_rotates(self):
        self.assertEqual(base_sl(0b10000001, 8), 0b00000010)
        self.assertEqual(base_sr(0b10000001, 8), 0b01000000)
        self.assertEqual(base_rl(0b10000001, 8), 0b00000011)
        self.assertEqual(base_rr(0b10000001, 8), 0b11000000)
        self.assertEqual(base_asr(0b10000010, 8), 0b11000001)
        self.assertEqual(base_slb(0x12, 16), 0x1200)
        self.assertEqual(base_srb(0x1234, 16), 0x0012)


if __name__ == "__main__":
    unittest.main()
