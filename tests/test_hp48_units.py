import ast
import pathlib
import unittest

from core.hp48_units import HP48UnitValue, convert_unit, ubase, uval, unit_category


class TestHP48Units(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_units.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui")))
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                self.assertFalse(mod.startswith(("PySide6", "gui")))

    def test_linear_conversions(self):
        self.assertAlmostEqual(convert_unit(1.0, "km", "m"), 1000.0, places=6)
        self.assertAlmostEqual(convert_unit(1.0, "ft", "cm"), 30.48, places=6)
        self.assertAlmostEqual(convert_unit(1.0, "atm", "kPa"), 101.325, places=6)
        self.assertAlmostEqual(convert_unit(1.0, "kWh", "kJ"), 3600.0, places=6)
        self.assertAlmostEqual(convert_unit(1.0, "hp", "W"), 745.69987158, places=4)
        self.assertAlmostEqual(convert_unit(180.0, "deg", "rad"), 3.14159265, places=6)

    def test_temperature_affine_conversions(self):
        self.assertAlmostEqual(convert_unit(0.0, "C", "F"), 32.0, places=6)
        self.assertAlmostEqual(convert_unit(100.0, "C", "F"), 212.0, places=6)
        self.assertAlmostEqual(convert_unit(273.15, "K", "C"), 0.0, places=6)
        self.assertAlmostEqual(convert_unit(32.0, "F", "K"), 273.15, places=6)

    def test_incompatible_units_raise(self):
        with self.assertRaises(ValueError):
            convert_unit(10.0, "m", "kg")
        with self.assertRaises(ValueError):
            convert_unit(10.0, "xyz", "m")

    def test_ubase_uval_and_format(self):
        v = HP48UnitValue(2.5, "km")
        self.assertEqual(unit_category("km"), "LENG")
        b = ubase(v)
        self.assertEqual(b.unit, "m")
        self.assertAlmostEqual(b.value, 2500.0, places=6)
        self.assertAlmostEqual(uval(v), 2.5, places=6)
        self.assertEqual(v.format(lambda x: f"{x:.2f}"), "2.50_km")



    def test_unit_arithmetic_and_ufact(self):
        from core.hp48_units import (
            HP48UnitValue,
            convert_unit,
            unit_add,
            unit_div,
            unit_factor,
            unit_mul,
            unit_sub,
        )
        s = unit_add(HP48UnitValue(2.0, "km"), HP48UnitValue(500.0, "m"))
        self.assertAlmostEqual(s.value, 2.5)
        self.assertEqual(s.unit, "km")

        d = unit_sub(HP48UnitValue(2.0, "km"), HP48UnitValue(500.0, "m"))
        self.assertAlmostEqual(d.value, 1.5)

        area = unit_mul(HP48UnitValue(3.0, "m"), HP48UnitValue(4.0, "m"))
        self.assertAlmostEqual(area.value, 12.0)
        self.assertEqual(area.unit, "m^2")

        spd = unit_div(HP48UnitValue(10.0, "m"), HP48UnitValue(2.0, "s"))
        self.assertAlmostEqual(spd.value, 5.0)
        self.assertEqual(spd.unit, "m/s")

        ratio = unit_div(HP48UnitValue(1.0, "km"), HP48UnitValue(250.0, "m"))
        self.assertAlmostEqual(ratio, 4.0)

        f = unit_factor(HP48UnitValue(1000.0, "W"), HP48UnitValue(1.0, "kW"))
        self.assertAlmostEqual(f.value, 1.0)
        self.assertEqual(f.unit, "kW")

        self.assertAlmostEqual(convert_unit(100.0, "\u00b0C", "\u00b0F"), 212.0)


if __name__ == "__main__":
    unittest.main()
