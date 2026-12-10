import unittest

from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Complex,
    HP48List,
    HP48Program,
    HP48String,
    format_hp48_object,
    parse_hp48_object,
)


def _fmt(x: float) -> str:
    return f"{x:.2f}"


class TestHP48Objects(unittest.TestCase):
    def test_parse_and_format_all_object_types(self):
        self.assertEqual(parse_hp48_object("42.5"), 42.5)
        self.assertEqual(parse_hp48_object("(3, -4)"), HP48Complex(3.0, -4.0))
        self.assertEqual(format_hp48_object(HP48Complex(3.0, -4.0), _fmt), "(3.00, -4.00)")

        self.assertEqual(parse_hp48_object('"HOLA"'), HP48String("HOLA"))
        self.assertEqual(format_hp48_object(HP48String("HOLA"), _fmt), '"HOLA"')

        self.assertEqual(parse_hp48_object("'2+3*X'"), HP48Algebraic("2+3*X"))
        self.assertEqual(format_hp48_object(HP48Algebraic("2+3*X"), _fmt), "'2+3*X'")

        lst = parse_hp48_object('{ 1 "A" (2,3) }')
        self.assertIsInstance(lst, HP48List)
        self.assertEqual(len(lst.items), 3)
        self.assertEqual(format_hp48_object(lst, _fmt), '{ 1.00 "A" (2.00, 3.00) }')

        prg = parse_hp48_object("\u00AB 5 3 + \u00BB")
        self.assertEqual(prg, HP48Program("5 3 +"))

        arr = parse_hp48_object("[[1 2][3 4]]")
        self.assertIsInstance(arr, HP48Array)
        self.assertEqual(format_hp48_object(arr, _fmt), "[ [ 1.00 2.00 ] [ 3.00 4.00 ] ]")


if __name__ == "__main__":
    unittest.main()
