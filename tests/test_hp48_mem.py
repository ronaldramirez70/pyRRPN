import ast
import pathlib
import unittest

from PySide6.QtWidgets import QApplication

from core.hp48_mem import (
    build_visible_env,
    crdir,
    enter_dir,
    eval_path_list,
    get_current_dir,
    home_path,
    mem_free_bytes,
    object_bytes,
    order_vars,
    pgdir,
    resolve_var,
    tvars_list,
    updir,
    vars_list,
)
from core.hp48_objects import HP48Algebraic, HP48Binary, HP48Directory, HP48List, HP48Program
from core.hp48_rpl import hp48_object_type
from gui.hp48_adapter import HP48Adapter
from gui.mainwindow import MainWindow


class TestHP48Mem(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_mem.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_directory_hierarchy_and_commands(self):
        root = HP48Directory()
        path = home_path()
        root.entries["G"] = 9.81
        crdir(root, path, "FIS")
        self.assertEqual(hp48_object_type(root.entries["FIS"]), 15.0)

        path = enter_dir(root, path, "FIS")
        self.assertEqual(path, ["HOME", "FIS"])
        cur = get_current_dir(root, path)
        cur.entries["M"] = 2.0
        cur.entries["A"] = 5.0
        cur.entries["F"] = HP48Program("M A *")

        # Resolucion jerarquica desde hijo hacia HOME
        found_g, val_g = resolve_var(root, path, "G")
        self.assertTrue(found_g)
        self.assertAlmostEqual(val_g, 9.81)
        env = build_visible_env(root, path)
        self.assertIn("G", env)
        self.assertIn("M", env)

        # VARS / TVARS / ORDER
        self.assertEqual(vars_list(root, path), ["M", "A", "F"])
        self.assertEqual(tvars_list(root, path, 8), ["F"])
        order_vars(cur, ["F", "A"])
        self.assertEqual(vars_list(root, path), ["F", "A", "M"])

        # BYTES / MEM / UPDIR / eval_path_list / PGDIR
        self.assertGreater(object_bytes(root), 10)
        self.assertLess(mem_free_bytes(root), 131072)
        self.assertEqual(eval_path_list(root, ["HOME", "FIS"]), ["HOME", "FIS"])
        path = updir(path)
        self.assertEqual(path, ["HOME"])
        pgdir(root, path, "FIS")
        self.assertNotIn("FIS", root.entries)

    def test_adapter_mem_vars_navigation_and_lcd(self):
        app = QApplication.instance() or QApplication([])
        _ = app
        mw = MainWindow(continuous_program=False)
        adp = HP48Adapter(mw)

        adp._push_object(10.0, lift=True)
        adp._push_object(HP48Algebraic("BASE"), lift=True)
        adp._run_cmd("STO")

        adp._push_object(HP48Algebraic("SUB"), lift=True)
        adp._run_cmd("CRDIR")
        self.assertIn("SUB", adp._var_menu_commands())

        # Entrar al subdirectorio desde VAR
        adp.active_menu = "VAR"
        adp._run_cmd("SUB")
        self.assertEqual(adp.dir_path, ["HOME", "SUB"])
        self.assertIn("{ HOME SUB }", adp.get_display_state()["header"])

        # RCL desde el subdirectorio encuentra variable en HOME
        adp._push_object(HP48Algebraic("BASE"), lift=True)
        adp._run_cmd("RCL")
        self.assertEqual(adp.obj_stack[0], 10.0)

        # PATH y BYTES y MEM
        adp._run_cmd("PATH")
        self.assertEqual([x.expr for x in adp.obj_stack[0].items], ["HOME", "SUB"])
        adp._run_cmd("MEM")
        self.assertIsInstance(adp.obj_stack[0], float)
        self.assertGreater(adp.obj_stack[0], 100000.0)

        adp._push_object(HP48Algebraic("X"), lift=True)
        adp._run_cmd("BYTES")
        self.assertIsInstance(adp.obj_stack[0], float)
        self.assertIsInstance(adp.obj_stack[1], HP48Binary)

        # HOME y PGDIR
        adp._run_cmd("HOME")
        self.assertEqual(adp.dir_path, ["HOME"])
        adp._push_object(HP48Algebraic("SUB"), lift=True)
        adp._run_cmd("PGDIR")
        self.assertNotIn("SUB", adp.vars)
        mw.close()
