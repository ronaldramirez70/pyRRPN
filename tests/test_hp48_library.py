import ast
import pathlib
import unittest

from PySide6.QtWidgets import QApplication

from core.hp48_library import (
    HP48PortStore,
    archive_home,
    attach_library,
    attached_library_titles,
    detach_library,
    libs_list,
    parse_port_ref,
    purge_from_port,
    pvars,
    recall_from_port,
    restore_home,
    store_to_port,
)
from core.hp48_objects import HP48Algebraic, HP48Directory, HP48Library, HP48Program
from core.hp48_rpl import hp48_object_type
from gui.hp48_adapter import HP48Adapter
from gui.mainwindow import MainWindow


class TestHP48Library(unittest.TestCase):
    def test_core_has_no_qt_or_gui_imports(self):
        tree = ast.parse(pathlib.Path("core/hp48_library.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    self.assertFalse(n.name.startswith(("PySide6", "gui", "matplotlib")))
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertFalse(node.module.startswith(("PySide6", "gui", "matplotlib")))

    def test_ports_and_library_lifecycle(self):
        store = HP48PortStore()
        lib = HP48Library(700, "UTL", {"SQR": HP48Program("DUP *")})
        self.assertEqual(hp48_object_type(lib), 16.0)
        self.assertEqual(parse_port_ref(HP48Algebraic(":0:UTL")), (0, "UTL"))

        store_to_port(store, 0, "UTL", lib)
        store_to_port(store, 1, "DAT", 42.0)
        self.assertEqual(recall_from_port(store, 1, "DAT"), 42.0)
        names0, free0 = pvars(store, 0)
        self.assertEqual(names0, ["UTL"])
        self.assertLess(free0, 131072)

        self.assertEqual(libs_list(store), [("UTL", 700, 0)])
        attach_library(store, 700)
        self.assertEqual(attached_library_titles(store), ["UTL"])
        self.assertTrue(detach_library(store, 700))
        self.assertEqual(attached_library_titles(store), [])
        self.assertTrue(purge_from_port(store, 1, "DAT"))

        root = HP48Directory({"A": 123.0})
        bak = archive_home(root)
        root.entries.clear()
        restored = restore_home(bak)
        self.assertEqual(restored.entries["A"], 123.0)

    def test_adapter_library_ports_and_archive_restore(self):
        app = QApplication.instance() or QApplication([])
        _ = app
        mw = MainWindow(continuous_program=False)
        adp = HP48Adapter(mw)

        # Guardar libreria en puerto 0 via :0:MYLIB STO
        lib = HP48Library(800, "MYLIB", {"CUBE": HP48Program("DUP DUP * *")})
        adp._push_object(lib, lift=True)
        adp._push_object(HP48Algebraic(":0:MYLIB"), lift=True)
        adp._run_cmd("STO")

        # LIBS + ATTACH + navegar a ATTLIBS -> LIB_CMDS -> CUBE
        adp._run_cmd("LIBS")
        self.assertEqual(adp.obj_stack[0].items[1], 800.0)
        adp._push_object(800.0, lift=True)
        adp._run_cmd("ATTACH")
        adp._run_cmd("ATTLIBS")
        self.assertIn("MYLIB", adp._current_menu_commands())
        adp._run_cmd("MYLIB")
        self.assertEqual(adp.active_menu, "LIB_CMDS")
        adp._push_object(3.0, lift=True)
        adp._run_cmd("CUBE")
        self.assertEqual(adp.obj_stack[0], 27.0)

        # ARCHIVE y RESTORE
        adp._push_object(99.0, lift=True)
        adp._push_object(HP48Algebraic("SAVED"), lift=True)
        adp._run_cmd("STO")
        adp._run_cmd("ARCHIVE")
        adp.vars.clear()
        self.assertNotIn("SAVED", adp.vars)
        adp._run_cmd("RESTORE")
        self.assertEqual(adp.vars["SAVED"], 99.0)

        # PORT0 y DETACH
        adp._run_cmd("PORT0")
        self.assertIsInstance(adp.obj_stack[0], float)
        adp._push_object(800.0, lift=True)
        adp._run_cmd("DETACH")
        self.assertNotIn(800, adp.port_store.attached)
        mw.close()
