"""
pyRRPN — Tests de integración GUI para Fase 21 (estadísticas Σ).

Archivo: tests/test_stats_gui.py
version: 1.0
Fase: 21

Verifica que los handlers _stats_* de MainWindow integren correctamente
StatsBlock con el stack y los registros de la calculadora.

No duplica los tests puros de core/stats.py (tests/test_stats.py); acá
solo se prueba la integración: stack.drop() en Σ+, push() en MEAN,
SREG pendiente, etc.

Usa MainWindow(pymodules={"PyMATH": PyMATH}) directo (patrón de
tests/test_complex.py, test_hyperbolic.py, etc.).
"""

import math
import unittest

from PySide6.QtWidgets import QApplication
from core.modules.math_module import PyMATH
from gui.mainwindow import MainWindow


_app = QApplication.instance() or QApplication([])


class TestStatsGui(unittest.TestCase):
    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        self.w.stats.registers = self.w.registers
        self.w.stats.reset()

    def tearDown(self):
        self.w.close()

    # --- Σ+ --------------------------------------------------------

    def test_stats_add_un_par(self):
        self.w.stack.push(3.0)   # Y = 3
        self.w.stack.push(4.0)   # X = 4
        self.w._stats_add()
        self.assertEqual(self.w.stats.n, 1)
        self.assertEqual(self.w.registers[2], 3.0)   # Σx = Y
        self.assertEqual(self.w.registers[4], 4.0)   # Σy = X

    def test_stats_add_consume_xy(self):
        self.w.stack.push(1.0)
        self.w.stack.push(2.0)
        self.w.stack.push(3.0)
        self.w._stats_add()
        self.assertAlmostEqual(self.w.stack.X, 1.0)

    def test_stats_sub(self):
        self.w.stack.push(2.0)
        self.w.stack.push(3.0)
        self.w._stats_add()
        self.assertEqual(self.w.stats.n, 1)
        self.w.stack.push(2.0)
        self.w.stack.push(3.0)
        self.w._stats_sub()
        self.assertEqual(self.w.stats.n, 0)

    # --- CLΣ -------------------------------------------------------

    def test_stats_clear(self):
        self.w.stack.push(1.0)
        self.w.stack.push(2.0)
        self.w._stats_add()
        self.w._stats_clear()
        self.assertEqual(self.w.stats.n, 0)
        for r in range(1, 7):
            self.assertEqual(self.w.registers[r], 0.0)

    # --- MEAN ------------------------------------------------------

    def test_stats_mean_x(self):
        for x, y in [(1.0, 2.0), (2.0, 3.0), (3.0, 5.0)]:
            self.w.stack.push(x)
            self.w.stack.push(y)
            self.w._stats_add()
        self.w._stats_mean_x()
        self.assertAlmostEqual(self.w.stack.X, 2.0)

    def test_stats_mean_y(self):
        for x, y in [(1.0, 2.0), (2.0, 3.0), (3.0, 5.0)]:
            self.w.stack.push(x)
            self.w.stack.push(y)
            self.w._stats_add()
        self.w._stats_mean_y()
        self.assertAlmostEqual(self.w.stack.X, 10.0 / 3.0)

    # --- SDEV ------------------------------------------------------

    def test_stats_sdev_x(self):
        for x in [2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]:
            self.w.stack.push(x)
            self.w.stack.push(0.0)
            self.w._stats_add()
        self.w._stats_sdev_x()
        self.assertAlmostEqual(self.w.stack.X, 2.13809, places=4)

    # --- LR --------------------------------------------------------

    def test_stats_lr(self):
        for x in [1.0, 2.0, 3.0, 4.0, 5.0]:
            self.w.stack.push(x)
            self.w.stack.push(2.0 * x + 1.0)
            self.w._stats_add()
        self.w._stats_lr()
        self.assertAlmostEqual(self.w.stack.X, 1.0, places=6)
        self.assertAlmostEqual(self.w.stack.Y, 2.0, places=6)

    def test_stats_corr(self):
        for x in [1.0, 2.0, 3.0, 4.0, 5.0]:
            self.w.stack.push(x)
            self.w.stack.push(2.0 * x + 1.0)
            self.w._stats_add()
        self.w._stats_corr()
        self.assertAlmostEqual(self.w.stack.X, 1.0, places=6)

    # --- SREG ------------------------------------------------------

    def test_stats_sreg_pending(self):
        self.w._stats_sreg()
        self.assertEqual(self.w.pending, "SREG")
        self.w.execute_pending("SREG", 10)
        self.assertEqual(self.w.stats.base, 10)
        self.w.stack.push(2.0)
        self.w.stack.push(3.0)
        self.w._stats_add()
        self.assertEqual(self.w.registers[10], 1.0)
        self.assertEqual(self.w.registers[11], 2.0)

    # --- STR en X o Y → STATS ERROR --------------------------------

    def test_stats_add_con_str(self):
        self.w.stack.push(3.0)
        self.w.stack.push("ALFA")
        self.w._stats_add()
        self.assertEqual(self.w.stats.n, 0)
        self.assertIn("STATS", self.w.display.text())

    def test_tecla11_normal_es_sigma_add(self):
        """Fase 21: tecla 1 en modo normal = Σ+."""
        self.w.stack.push(3.0)   # Y
        self.w.stack.push(4.0)   # X
        self.w.press_key("tecla11")
        self.assertEqual(self.w.stats.n, 1)
        self.assertEqual(self.w.registers[2], 3.0)   # Σx
        self.assertEqual(self.w.registers[4], 4.0)   # Σy

    def test_tecla11_shift_es_sigma_sub(self):
        """Fase 21: SHIFT + tecla 1 = Σ−."""
        self.w.stack.push(3.0)
        self.w.stack.push(4.0)
        self.w._stats_add()
        self.w.stack.push(3.0)
        self.w.stack.push(4.0)
        self.w.press_key("tecla31")       # SHIFT
        self.w.press_key("tecla11")
        self.assertEqual(self.w.stats.n, 0)

    def test_tecla21_shift_es_cl_sigma(self):
        """Fase 21: SHIFT + X<>Y = CLΣ."""
        self.w.stack.push(1.0)
        self.w.stack.push(2.0)
        self.w._stats_add()
        self.assertEqual(self.w.stats.n, 1)
        self.w.press_key("tecla31")       # SHIFT
        self.w.press_key("tecla21")       # X<>Y
        self.assertEqual(self.w.stats.n, 0)

    def test_tecla11_normal_es_sigma_add(self):
        """Fase 21: tecla 1 en modo normal = Σ+."""
        self.w.stack.push(3.0)   # Y
        self.w.stack.push(4.0)   # X
        self.w.press_key("tecla11")
        self.assertEqual(self.w.stats.n, 1)
        self.assertEqual(self.w.registers[2], 3.0)   # Σx
        self.assertEqual(self.w.registers[4], 4.0)   # Σy

    def test_tecla11_shift_es_sigma_sub(self):
        """Fase 21: SHIFT + tecla 1 = Σ−."""
        self.w.stack.push(3.0)
        self.w.stack.push(4.0)
        self.w._stats_add()
        self.w.stack.push(3.0)
        self.w.stack.push(4.0)
        self.w.press_key("tecla31")       # SHIFT
        self.w.press_key("tecla11")
        self.assertEqual(self.w.stats.n, 0)

    def test_tecla21_shift_es_cl_sigma(self):
        """Fase 21: SHIFT + X<>Y = CLΣ."""
        self.w.stack.push(1.0)
        self.w.stack.push(2.0)
        self.w._stats_add()
        self.assertEqual(self.w.stats.n, 1)
        self.w.press_key("tecla31")       # SHIFT
        self.w.press_key("tecla21")       # X<>Y
        self.assertEqual(self.w.stats.n, 0)

    def test_isg_fuera_de_programa(self):
        self.w.registers[5] = 10.0
        self.w.set_pending("ISG")
        self.w.execute_pending("ISG", 5)
        self.assertEqual(self.w.registers[5], 11.0)

    def test_dse_fuera_de_programa(self):
        self.w.registers[5] = 10.0
        self.w.set_pending("DSE")
        self.w.execute_pending("DSE", 5)
        self.assertEqual(self.w.registers[5], 9.0)

    def test_tecla42_shift_isg(self):
        self.w.press_key("tecla31")
        self.w.press_key("tecla42")
        self.assertEqual(self.w.pending, "ISG")

    def test_isg_en_prgm_graba(self):
        self.w._handle_prgm_toggle()
        self.w.program.clear()
        self.w.set_pending("ISG")
        self.w.execute_pending("ISG", 5)
        self.assertEqual(self.w.program.size, 1)


if __name__ == "__main__":
    unittest.main()
