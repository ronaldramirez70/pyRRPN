import ast
import os
import pathlib
import threading
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from core.hp48_const import get_constant
from core.hp48_eqw import build_eqw_ascii_2d
from core.hp48_io import default_iopar
from core.hp48_io_api import HP48IOService, MemoryLoopbackTransport
from core.hp48_lcd_forms import HP48ModesForm, HP48MultilineEditForm, HP48TriangForm
from core.hp48_mes import get_eqlib_system, list_eqlib_categories, mes_solve_system
from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Library,
    HP48List,
    HP48Program,
    HP48String,
)
from core.hp48_plot import sample_function, sample_surface_grid, zoom_range
from core.hp48_units import HP48UnitValue
from gui.hp48_adapter import HP48Adapter
from gui.hp48_conlib_dialog import HP48ConlibDialog
from gui.hp48_io_dialog import HP48IODialog
from gui.hp48_mes_dialog import HP48MesDialog
from gui.hp48_plot_dialog import HP48PlotDialog
from gui.mainwindow import MainWindow


class TestHP48EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.mw = MainWindow(continuous_program=False)
        self.adp = HP48Adapter(self.mw)

    def tearDown(self):
        self.mw.close()

    def test_01_all_core_modules_have_no_gui_imports(self):
        core_files = sorted(pathlib.Path("core").glob("hp48_*.py"))
        self.assertGreaterEqual(len(core_files), 24)
        for p in core_files:
            tree = ast.parse(p.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for n in node.names:
                        self.assertFalse(
                            n.name.startswith(("PySide6", "gui", "matplotlib")),
                            f"{p}: import prohibido {n.name}",
                        )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertFalse(
                        node.module.startswith(("PySide6", "gui", "matplotlib")),
                        f"{p}: import prohibido {node.module}",
                    )

    def test_02_rpl_modes_algebraic_prg_base_complex_matrix_lists(self):
        # RPN directo en linea de comandos
        self.adp.cmd_line = "1 3 / 4 +"
        self.adp.cmd_active = True
        self.adp._commit_command_line()
        self.assertAlmostEqual(self.adp.obj_stack[0], 13.0 / 3.0)

        # Modo Algebraico ('1/3+4') -> EVAL
        for k in ["TICK", "1", "/", "3", "+", "4", "ENTER"]:
            self.adp.press_key(k)
        self.assertEqual(self.adp.obj_stack[0], HP48Algebraic("1/3+4"))
        self.adp.press_key("EVAL")
        self.assertAlmostEqual(self.adp.obj_stack[0], 13.0 / 3.0)

        # Modo PRG + AUR local algebraica + IFERR
        self.adp._push_object(5.0, lift=True)
        self.adp._push_object(HP48Program("→ x 'x^2 + 1'"), lift=True)
        self.adp.press_key("EVAL")
        self.assertAlmostEqual(self.adp.obj_stack[0], 26.0)

        self.adp._push_object(HP48Program("IFERR 77 DOERR THEN ERRN END"), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 77.0)

        # Base / Binarios
        self.adp._run_cmd("HEX")
        self.adp._push_object(HP48Binary(0x0F), lift=True)
        self.adp._push_object(HP48Binary(0xF0), lift=True)
        self.adp._run_cmd("OR")
        self.assertEqual(self.adp.obj_stack[0], HP48Binary(0xFF))

        # Complejos, Matrices y FFT
        self.adp._push_object(HP48Complex(3.0, 4.0), lift=True)
        self.adp._run_cmd("ABS")
        self.assertAlmostEqual(self.adp.obj_stack[0], 5.0)

        self.adp._push_object(HP48Array([[1.0, 2.0], [3.0, 4.0]]), lift=True)
        self.adp._run_cmd("DET")
        self.assertAlmostEqual(self.adp.obj_stack[0], -2.0)

        # Listas
        self.adp._push_object(HP48List([30.0, 10.0, 20.0]), lift=True)
        self.adp._run_cmd("SORT")
        self.assertEqual(self.adp.obj_stack[0], HP48List([10.0, 20.0, 30.0]))

    def test_03_symbolic_eqw_fractions_units_const_prob_stat(self):
        # Simbolico, Fracciones, EQW
        self.adp._push_object(HP48Algebraic("X^2"), lift=True)
        self.adp._push_object(HP48Algebraic("X"), lift=True)
        self.adp._run_cmd("DERIV")
        self.assertIn("2", str(self.adp.obj_stack[0]))

        self.adp._push_object(0.5, lift=True)
        self.adp._run_cmd("→Q")
        self.assertEqual(self.adp.obj_stack[0], HP48Algebraic("1/2"))
        self.assertIn("\u2500", build_eqw_ascii_2d("1/2"))

        # Unidades y CONLIB
        self.adp._push_object(HP48UnitValue(2.0, "m"), lift=True)
        self.adp._push_object(HP48UnitValue(1.0, "cm"), lift=True)
        self.adp._run_cmd("CONVERT")
        self.assertAlmostEqual(self.adp.obj_stack[0].value, 200.0)

        c_const = get_constant("c", system="SI")
        self.assertAlmostEqual(c_const.value, 299792458.0)
        dlg_c = HP48ConlibDialog()
        dlg_c.close()

        # Probabilidad y Estadistica
        self.adp._push_object(5.0, lift=True)
        self.adp._push_object(2.0, lift=True)
        self.adp._run_cmd("COMB")
        self.assertAlmostEqual(self.adp.obj_stack[0], 10.0)

        self.adp._push_object(HP48Array([10.0, 20.0, 30.0]), lift=True)
        self.adp._run_cmd("MEAN")
        self.assertAlmostEqual(self.adp.obj_stack[0], 20.0)

    def test_04_modes_mes_time_triang_plot_mem_library_io(self):
        # MODES + LCD Forms + Triang
        form_t = HP48TriangForm(angle_mode="DEG")
        form_t.input_char("3")
        form_t.move("DOWN"); form_t.move("DOWN")
        form_t.input_char("4")
        form_t.move("DOWN"); form_t.move("DOWN")
        form_t.input_char("5")
        self.assertTrue(form_t.solve())

        form_m = HP48ModesForm(angle_mode="DEG", disp_mode="FIX", digits=4, cmplx=False, coord_mode="CYLIN")
        self.assertEqual(form_m.coord_mode, "CYLIN")
        self.adp._run_cmd("CYLIN")
        self.assertEqual(self.adp.coord_mode, "CYLIN")

        # EQ LIB / MES
        cats = list_eqlib_categories()
        self.assertGreaterEqual(len(cats), 6)
        self.assertTrue(get_eqlib_system(cats[0]))
        eqs = get_eqlib_system("Electricidad y Circuitos")
        sol = mes_solve_system(eqs, {"V": 12.0, "R": 4.0})
        self.assertAlmostEqual(sol["solved"]["I"], 3.0)
        self.assertAlmostEqual(sol["solved"]["P"], 36.0)
        dlg_m = HP48MesDialog()
        dlg_m.close()

        # TIME
        self.adp._run_cmd("TICKS")
        self.assertIsInstance(self.adp.obj_stack[0], float)
        self.assertGreater(self.adp.obj_stack[0], 0.0)

        # PLOT 2D/3D
        xs, ys = sample_function("X^2 - 1", -2.0, 2.0)
        self.assertEqual(len(xs), len(ys))
        X, Y, Z = sample_surface_grid("X^2 + Y^2", -1.0, 1.0, -1.0, 1.0, nx=5, ny=5)
        self.assertEqual(len(Z), 5)
        z_in = zoom_range(-4.0, 4.0, 0.5)
        self.assertEqual(z_in, (-2.0, 2.0))
        dlg_p = HP48PlotDialog("SIN(X)", angle_mode="RAD")
        dlg_p.close()

        # MEM / VARS jerarquico
        self.adp._push_object(42.0, lift=True)
        self.adp._push_object(HP48Algebraic("K"), lift=True)
        self.adp._run_cmd("STO")
        self.adp._push_object(HP48Algebraic("LAB"), lift=True)
        self.adp._run_cmd("CRDIR")
        self.adp.active_menu = "VAR"
        self.adp._run_cmd("LAB")
        self.assertEqual(self.adp.dir_path, ["HOME", "LAB"])
        self.assertIn("{ HOME LAB }", self.adp.get_display_state()["header"])
        self.adp._push_object(HP48Algebraic("K"), lift=True)
        self.adp._run_cmd("RCL")
        self.assertEqual(self.adp.obj_stack[0], 42.0)
        self.adp._run_cmd("HOME")

        # LIBRARY + Puertos + ARCHIVE/RESTORE
        lib = HP48Library(901, "E2ELIB", {"INC": HP48Program("1 +")})
        self.adp._push_object(lib, lift=True)
        self.adp._push_object(HP48Algebraic(":0:E2ELIB"), lift=True)
        self.adp._run_cmd("STO")
        self.adp._push_object(901.0, lift=True)
        self.adp._run_cmd("ATTACH")
        self.adp._run_cmd("ATTLIBS")
        self.adp._run_cmd("E2ELIB")
        self.adp._push_object(9.0, lift=True)
        self.adp._run_cmd("INC")
        self.assertEqual(self.adp.obj_stack[0], 10.0)
        self.adp._run_cmd("ARCHIVE")
        self.adp.vars.clear()
        self.adp._run_cmd("RESTORE")
        self.assertEqual(self.adp.vars["K"], 42.0)

        # I/O + API Kermit SERVER/KGET
        self.adp._run_cmd("OPENIO")
        self.adp._push_object(HP48String("E2E_IO"), lift=True)
        self.adp._run_cmd("XMIT")
        self.adp._run_cmd("BUFLEN")
        self.assertEqual(self.adp.obj_stack[0], 1.0)
        self.adp._push_object(6.0, lift=True)
        self.adp._run_cmd("SRECV")
        self.assertEqual(self.adp.obj_stack[1], HP48String("E2E_IO"))
        self.adp._run_cmd("CLOSEIO")

        t_a, t_b = MemoryLoopbackTransport.pair()
        srv_a = HP48IOService(default_iopar(), transport=t_a)
        srv_b = HP48IOService(default_iopar(), transport=t_b)
        env_b = {"P": HP48Program("2 3 *")}
        th = threading.Thread(target=lambda: srv_b.server_handle_once(env_b, "DEG"))
        th.start()
        obj_got, _, res = srv_a.kget("P")
        th.join(timeout=3.0)
        self.assertTrue(res.ok)
        self.assertEqual(obj_got, HP48Program("2 3 *"))

        dlg_io = HP48IODialog(self.adp.iopar)
        dlg_io.close()

        # Verificar HP-41C (MainWindow) intacta
        self.mw.stack.X = 7.0
        self.mw.stack.Y = 3.0
        self.mw.press_key("tecla61")  # +
        self.assertAlmostEqual(self.mw.stack.X, 10.0)

    def test_05_full_user_rpl_programming_e2e(self):
        # 1. Edicion multilinea y almacenamiento en HOME + subdirectorio con alcance jerarquico
        ed = HP48MultilineEditForm("? DUP * ?")
        self.assertIn("DUP", ed.get_text())
        self.adp._push_object(HP48Program("DUP *"), lift=True)
        self.adp._push_object(HP48Algebraic("SQR"), lift=True)
        self.adp._run_cmd("STO")

        self.adp._push_object(HP48Algebraic("PROGDIR"), lift=True)
        self.adp._run_cmd("CRDIR")
        self.adp.active_menu = "VAR"
        self.adp._run_cmd("PROGDIR")
        self.assertEqual(self.adp.dir_path, ["HOME", "PROGDIR"])

        # Subrutina HYP en PROGDIR usa locales (a, b) y llama a SQR en HOME
        self.adp._push_object(HP48Program("→ a b « a SQR b SQR + SQRT »"), lift=True)
        self.adp._push_object(HP48Algebraic("HYP"), lift=True)
        self.adp._run_cmd("STO")

        self.adp.obj_stack.clear()
        self.adp._push_object(3.0, lift=True)
        self.adp._push_object(4.0, lift=True)
        self.adp._run_cmd("HYP")
        self.assertAlmostEqual(self.adp.obj_stack[0], 5.0)
        self.adp._run_cmd("HOME")

        # 2. Estructuras de control: IF / THEN / ELSE / END
        prog_if = HP48Program("→ n « IF n 0 > THEN 1 ELSE -1 END »")
        self.adp._push_object(5.0, lift=True)
        self.adp._push_object(prog_if, lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 1.0)
        self.adp._push_object(-2.0, lift=True)
        self.adp._push_object(prog_if, lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], -1.0)

        # 3. CASE / THEN / END
        prog_case = HP48Program("CASE DUP 1 == THEN DROP 10 END DUP 2 == THEN DROP 20 END DROP 99 END")
        self.adp._push_object(2.0, lift=True)
        self.adp._push_object(prog_case, lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 20.0)
        self.adp._push_object(7.0, lift=True)
        self.adp._push_object(prog_case, lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 99.0)

        # 4. Bucles: FOR/NEXT, START/STEP, DO/UNTIL/END, WHILE/REPEAT/END
        self.adp._push_object(HP48Program("0 1 5 FOR i i + NEXT"), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 15.0)

        self.adp._push_object(HP48Program("0 1 5 START 2 + 2 STEP"), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 6.0)

        self.adp._push_object(HP48Program("1 DO 2 * DUP 16 >= UNTIL END"), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 16.0)

        self.adp._push_object(HP48Program("1 WHILE DUP 10 < REPEAT 3 * END"), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 27.0)

        # 5. Local con cuerpo algebraico y manipulacion de listas en RPL
        self.adp._push_object(3.0, lift=True)
        self.adp._push_object(HP48Program("→ x 'x^3 - x'"), lift=True)
        self.adp.press_key("EVAL")
        self.assertAlmostEqual(self.adp.obj_stack[0], 24.0)

        self.adp._push_object(HP48Program("{ 10 20 30 } DUP SIZE SWAP HEAD +"), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], 13.0)

        # 6. Errores AUR (IFERR, DOERR, ERRM, ERR0, KILL) y TYPE / SAME / ->STR / STR->
        self.adp._push_object(HP48Program('IFERR "Fallo" DOERR THEN ERRM END'), lift=True)
        self.adp.press_key("EVAL")
        self.assertEqual(self.adp.obj_stack[0], HP48String("Fallo"))
        self.adp._run_cmd("ERR0")
        self.adp._run_cmd("ERRN")
        self.assertEqual(self.adp.obj_stack[0], 0.0)

        self.adp.obj_stack = [123.0]
        self.adp._push_object(HP48Program("IFERR KILL THEN 999 END 456"), lift=True)
        self.adp.press_key("EVAL")
        self.assertNotIn(999.0, self.adp.obj_stack)
        self.assertNotIn(456.0, self.adp.obj_stack)

        self.adp._push_object(HP48Program("1 2 +"), lift=True)
        self.adp._run_cmd("TYPE")
        self.assertEqual(self.adp.obj_stack[0], 8.0)

        self.adp.obj_stack = [HP48List([1.0, 2.0]), HP48List([1.0, 2.0])]
        self.adp._run_cmd("SAME")
        self.assertEqual(self.adp.obj_stack[0], 1.0)

        self.adp.obj_stack = [42.0]
        self.adp._run_cmd("→STR")
        self.assertEqual(self.adp.obj_stack[0], HP48String("42"))
        self.adp._run_cmd("STR→")
        self.assertEqual(self.adp.obj_stack[0], 42.0)
