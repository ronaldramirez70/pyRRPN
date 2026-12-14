import ast
import os
import pathlib
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Directory,
    HP48Library,
    HP48List,
    HP48Program,
    HP48String,
)
from core.hp48_state import (
    decode_hp48_value,
    encode_hp48_value,
    load_hp48_state,
    save_hp48_state,
)
from core.hp48_units import HP48UnitValue
from gui.hp48_adapter import HP48Adapter
from gui.mainwindow import MainWindow


class TestHP48StatePersistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._app = QApplication.instance() or QApplication([])

    def test_core_state_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_state.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertFalse(alias.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_lossless_roundtrip_all_hp48_types(self):
        sample = {
            "prog": HP48Program("\u00ab DUP * \u00bb"),
            "alg": HP48Algebraic("X^2+1"),
            "str": HP48String("Hola HP48"),
            "bin": HP48Binary(0xCAFE),
            "cmplx": HP48Complex(1.5, -2.25),
            "unit": HP48UnitValue(9.81, "m/s^2"),
            "lst": HP48List([1.0, HP48String("a"), HP48UnitValue(5.0, "km")]),
            "arr": HP48Array([[1.0, 2.0], [3.0, 4.0]]),
            "dir": HP48Directory({"K": 42.0, "SUB": HP48Directory({"P": HP48Program("1 +")})}),
            "lib": HP48Library(900, "MYLIB", {"HELLO": HP48Program('"OK"')}, version="2.0"),
        }
        restored = decode_hp48_value(encode_hp48_value(sample))
        self.assertEqual(restored["prog"], sample["prog"])
        self.assertEqual(restored["alg"], sample["alg"])
        self.assertEqual(restored["str"], sample["str"])
        self.assertEqual(restored["bin"], sample["bin"])
        self.assertEqual(restored["cmplx"], sample["cmplx"])
        self.assertEqual(restored["unit"], sample["unit"])
        self.assertEqual(restored["lst"], sample["lst"])
        self.assertEqual(restored["arr"], sample["arr"])
        self.assertEqual(restored["dir"].entries["K"], 42.0)
        self.assertEqual(restored["dir"].entries["SUB"].entries["P"], HP48Program("1 +"))
        self.assertEqual(restored["lib"].lib_id, 900)
        self.assertEqual(restored["lib"].commands["HELLO"], HP48Program('"OK"'))

    def test_adapter_restart_restores_stack_programs_flags_modes_and_ports(self):
        with tempfile.TemporaryDirectory() as tmp:
            state_file = pathlib.Path(tmp) / "hp48_state.json"

            mw1 = MainWindow()
            adp1 = HP48Adapter(mw1, state_path=state_file, auto_load=False)
            # Guardar programa en HOME y subrutina en subdirectorio MATH
            adp1._push_object(HP48Program("DUP *"), lift=True)
            adp1._push_object(HP48Algebraic("SQR"), lift=True)
            adp1._run_cmd("STO")
            adp1._push_object(HP48Algebraic("MATH"), lift=True)
            adp1._run_cmd("CRDIR")
            adp1.active_menu = "VAR"
            adp1._run_cmd("MATH")
            adp1._push_object(HP48Program("\u2192 a b \u00ab a SQR b SQR + SQRT \u00bb"), lift=True)
            adp1._push_object(HP48Algebraic("HYP"), lift=True)
            adp1._run_cmd("STO")

            # Flags y configuracion
            adp1._run_cmd("RAD")
            mw1.flags_numeric[51] = True
            mw1.flags_numeric[42] = True
            adp1._run_cmd("BIN")
            adp1.word_size = 16
            adp1._run_cmd("CYLIN")
            adp1.alarms = [{"msg": "Test", "time": 1200}]
            # Pila completa con varios tipos HP-48
            adp1.obj_stack = [
                HP48UnitValue(100.0, "km/h"),
                HP48List([1.0, 2.0, 3.0]),
                HP48Binary(0xFF),
                HP48Program("1 2 +"),
                42.5,
            ]

            # Libreria en puerto 0 y adjunta
            lib = HP48Library(810, "TESTLIB", {"PING": HP48Program("99")})
            adp1.port_store.ports[0]["TESTLIB"] = lib
            adp1.port_store.attached[810] = lib

            adp1.save_state()
            self.assertTrue(state_file.exists())
            mw1.close()

            # Reinicio en una nueva instancia de MainWindow + HP48Adapter
            mw2 = MainWindow()
            adp2 = HP48Adapter(mw2, state_path=state_file, auto_load=True)

            self.assertEqual(adp2.dir_path, ["HOME", "MATH"])
            self.assertEqual(len(adp2.obj_stack), 5)
            self.assertEqual(adp2.obj_stack[0], HP48UnitValue(100.0, "km/h"))
            self.assertEqual(adp2.obj_stack[1], HP48List([1.0, 2.0, 3.0]))
            self.assertEqual(adp2.obj_stack[2], HP48Binary(0xFF))
            self.assertEqual(adp2.obj_stack[3], HP48Program("1 2 +"))
            self.assertEqual(adp2.obj_stack[4], 42.5)

            self.assertTrue(mw2.flags_numeric.get(51))
            self.assertTrue(mw2.flags_numeric.get(42))
            self.assertEqual(getattr(mw2, "angle_mode", None), "RAD")
            self.assertEqual(adp2.base_mode, "BIN")
            self.assertEqual(adp2.word_size, 16)
            self.assertEqual(adp2.coord_mode, "CYLIN")
            self.assertEqual(adp2.alarms, [{"msg": "Test", "time": 1200}])
            self.assertIn(810, adp2.port_store.attached)

            # Ejecutar programa restaurado tras el reinicio
            adp2.obj_stack.clear()
            adp2._push_object(3.0, lift=True)
            adp2._push_object(4.0, lift=True)
            adp2._run_cmd("HYP")
            self.assertAlmostEqual(adp2.obj_stack[0], 5.0)
            mw2.close()


if __name__ == "__main__":
    unittest.main()
