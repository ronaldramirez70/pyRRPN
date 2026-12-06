# =========================================================
# pyRRPN - Tests puros de core/math_engine.py (sin Qt)
# Archivo: tests/test_math_engine.py
# =========================================================

import math
import unittest

from core.math_engine import (
    COMPLEX_KEY_OPS,
    COMPLEX_UNARY_OPS,
    eval_unary,
    to_radians,
)


class TestMathEngine(unittest.TestCase):
    def test_to_radians(self):
        self.assertAlmostEqual(to_radians(180.0, "DEG"), math.pi)
        self.assertAlmostEqual(to_radians(200.0, "GRAD"), math.pi)
        self.assertAlmostEqual(to_radians(1.5, "RAD"), 1.5)

    def test_trig_respects_angle_mode(self):
        self.assertAlmostEqual(eval_unary("sin", 30.0, "DEG"), 0.5)
        self.assertAlmostEqual(eval_unary("cos", 200.0, "GRAD"), -1.0)
        self.assertAlmostEqual(eval_unary("tan", math.pi / 4, "RAD"), 1.0)

    def test_inv_and_domain_edge_cases(self):
        self.assertEqual(eval_unary("inv", 4.0), 0.25)
        self.assertTrue(math.isinf(eval_unary("inv", 0.0)))
        self.assertTrue(math.isnan(eval_unary("log", 0.0)))
        self.assertTrue(math.isnan(eval_unary("ln", -2.0)))
        self.assertTrue(math.isnan(eval_unary("sqrt", -1.0)))
        self.assertTrue(math.isnan(eval_unary("asin", 1.5)))
        self.assertTrue(math.isnan(eval_unary("acos", -1.5)))

    def test_algebraic_and_rounding_ops(self):
        self.assertEqual(eval_unary("square", -5.0), 25.0)
        self.assertEqual(eval_unary("exp10", 3.0), 1000.0)
        self.assertAlmostEqual(eval_unary("exp", 1.0), math.e)
        self.assertAlmostEqual(eval_unary("log", 100.0), 2.0)
        self.assertAlmostEqual(eval_unary("ln", math.e), 1.0)
        self.assertEqual(eval_unary("sqrt", 81.0), 9.0)
        self.assertEqual(eval_unary("abs", -7.5), 7.5)
        self.assertEqual(eval_unary("int", -3.9), -3.0)
        self.assertAlmostEqual(eval_unary("frc", 3.25), 0.25)
        self.assertEqual(eval_unary("sign", -4.0), -1)
        self.assertEqual(eval_unary("sign", 0.0), 0)
        self.assertEqual(eval_unary("sign", 9.0), 1)
        self.assertEqual(eval_unary("round", 3.6), 4)
        self.assertAlmostEqual(eval_unary("asin", 1.0), math.pi / 2)
        self.assertAlmostEqual(eval_unary("acos", 1.0), 0.0)
        self.assertAlmostEqual(eval_unary("atan", 1.0), math.pi / 4)

    def test_factorial_valid_and_invalid(self):
        self.assertEqual(eval_unary("fact", 0.0), 1.0)
        self.assertEqual(eval_unary("fact", 5.0), 120.0)
        self.assertTrue(math.isnan(eval_unary("fact", -1.0)))
        self.assertTrue(math.isnan(eval_unary("fact", 2.5)))

    def test_unknown_op_raises_key_error(self):
        with self.assertRaises(KeyError):
            eval_unary("no_existe", 1.0)

    def test_complex_op_mappings(self):
        self.assertEqual(COMPLEX_KEY_OPS["+"], "C+")
        self.assertEqual(COMPLEX_UNARY_OPS["inv"], "CINV")


    def test_hr_hms_and_hms_arithmetic(self):
        from core.math_engine import eval_unary, hms_add, hms_sub

        self.assertAlmostEqual(eval_unary("hr", 12.3045), 12.5125, places=6)
        self.assertAlmostEqual(eval_unary("hms", 12.5125), 12.3045, places=6)
        self.assertAlmostEqual(eval_unary("hr", -1.30), -1.5, places=6)
        self.assertAlmostEqual(eval_unary("hms", -1.5), -1.3, places=6)
        self.assertAlmostEqual(hms_add(1.45, 0.30), 2.15, places=6)
        self.assertAlmostEqual(hms_sub(2.15, 0.30), 1.45, places=6)


if __name__ == "__main__":
    unittest.main()
