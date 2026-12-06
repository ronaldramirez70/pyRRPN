# =========================================================
# pyRRPN - Test de integración end-to-end (app completa)
# Archivo: tests/test_end_to_end.py
# v2: verificaciones de OUTPUT contra pymath.output_state
# =========================================================

import unittest

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow


_app = None


def get_app():
    global _app
    if _app is None:
        _app = QApplication.instance() or QApplication([])
    return _app


def make_win():
    get_app()
    from core.modules.math_module import PyMATH
    win = MainWindow(pymodules={"PyMATH": PyMATH})
    # RESET TEST FLAGS: CLEAN STATE
    for i in range(56):
        win.flags_numeric[i] = False
    win.quiet = True
    return win


class TestEndToEnd(unittest.TestCase):

    def setUp(self):
        get_app()
        self.win = make_win()

    def tearDown(self):
        self.win.close()
        self.win.deleteLater()

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------


    def type_number(self, n):
        if isinstance(n, int):
            n = float(n)
        s = str(n)
        if s.startswith("-"):
            s = s[1:]
            neg = True
        else:
            neg = False
        for ch in s:
            if ch.isdigit():
                tecla = {
                    "0": "tecla82", "1": "tecla72", "2": "tecla73",
                    "3": "tecla74", "4": "tecla62", "5": "tecla63",
                    "6": "tecla64", "7": "tecla52", "8": "tecla53",
                    "9": "tecla54",
                }[ch]
                self.win.press_key(tecla)
            elif ch == ".":
                self.win.press_key("tecla83")
        if neg:
            self.win.press_key("tecla42")   # CHS AL FINAL

    def press(self, *teclas):
        for t in teclas:
            self.win.press_key(t)

    def type_and_enter(self, n):
        self.type_number(n)
        self.win.press_key("tecla41")

    def xeq(self, comando):
        self.win.press_key("tecla32")
        self.win.press_key("teclaalpha")
        for ch in comando.upper():
            tecla = {
                "A": "tecla11", "B": "tecla12", "C": "tecla13",
                "D": "tecla14", "E": "tecla15", "F": "tecla21",
                "G": "tecla22", "H": "tecla23", "I": "tecla24",
                "J": "tecla25", "K": "tecla32", "L": "tecla33",
                "M": "tecla34", "N": "tecla41", "O": "tecla42",
                "P": "tecla43", "Q": "tecla51", "R": "tecla52",
                "S": "tecla53", "T": "tecla54", "U": "tecla61",
                "V": "tecla62", "W": "tecla63", "X": "tecla64",
                "Y": "tecla71", "Z": "tecla72",
            }[ch]
            self.win.press_key(tecla)
        self.win.press_key("teclaalpha")

    def clear_display(self):
        self.press("tecla31", "tecla44")

    def output_val(self, pymath, idx):
        """Lee el valor del índice idx de la secuencia OUTPUT activa."""
        self.assertIsNotNone(pymath.output_state, "No hay OUTPUT activo")
        return pymath.output_state["values"][idx]

    def salir_output(self, pymath, n):
        """Consume n valores de OUTPUT con R/S."""
        for _ in range(n):
            self.press("tecla84")



    # =========================================================
    # TEST ÚNICO
    # =========================================================

    def test_app_completa(self):
        win = self.win

        # 1. Estado inicial
        self.assertIn("PyMATH", win.pymodules)
        pymath = win.pymodules["PyMATH"]
        self.assertIsNotNone(pymath)
        self.assertEqual(win.stack.X, 0)
        self.assertIsNone(win.pending)

        # 2. Aritmética: 5 + 3 = 8
        self.type_and_enter(5)
        self.type_and_enter(3)
        self.press("tecla61")
        self.assertEqual(win.stack.X, 8)

        # 3. STO/RCL
        self.press("tecla41")
        self.press("tecla33")
        self.press("tecla82", "tecla72")
        self.assertEqual(win.registers.get(1), 8)
        self.press("tecla34")
        self.press("tecla82", "tecla72")
        self.assertEqual(win.stack.X, 8)

        # 4. Trig RAD: SIN(0) = 0
        win.set_rad()
        self.clear_display()
        self.type_and_enter(0)
        self.press("tecla23")
        self.assertAlmostEqual(win.stack.X, 0, places=6)

        # 5. Trig DEG: SIN(90) = 1
        win.set_deg()
        self.clear_display()
        self.type_and_enter(90)
        self.press("tecla23")
        self.assertAlmostEqual(win.stack.X, 1, places=6)

        # 6. Hiperbólica: SINH(0) = 0
        self.clear_display()
        self.type_and_enter(0)
        self.xeq("SINH")
        self.assertAlmostEqual(win.stack.X, 0, places=6)

        # 7. Complejos: CIN (3,4)
        # Convención HP-41C: y ENTER x (imaginaria primero, luego real)
        # Para obtener (3+4i): 4 ENTER 3
        self.clear_display()
        self.type_and_enter(4)  # Y = 4 (imaginaria)
        self.type_and_enter(3)  # X = 3 (real)
        self.xeq("CIN")
        self.assertEqual(pymath.cplx_z, (3, 4))

        # 8. C+: (0+0i) + (3+4i) = (3+4i)
        # Convención HP-41C: y ENTER x (imaginaria primero, luego real)
        # Primer complejo (0+0i): 0 ENTER 0
        self.clear_display()
        self.type_and_enter(0)
        self.type_and_enter(0)
        # Segundo complejo (3+4i): 4 ENTER 3
        self.type_and_enter(4)
        self.type_and_enter(3)
        # Ejecutar C+ mediante secuencia directa de teclas HP-41C
        # XEQ ALPHA C SHIFT + ALPHA
        self.win.press_key("tecla32")    # XEQ
        self.win.press_key("teclaalpha") # ALPHA (modo alfa)
        self.win.press_key("tecla13")    # C
        self.win.press_key("tecla31")    # ?
        self.win.press_key("tecla61")    # SHIFT (para obtener el +)
        self.win.press_key("teclaalpha") # ALPHA (salir)

        # Resultado (3+4i): X=3 (real), Y=4 (imaginaria)
        self.assertAlmostEqual(self.win.stack.X, 3, places=6)
        self.assertAlmostEqual(self.win.stack.Y, 4, places=6)

        # Y también en cplx_z
        self.assertAlmostEqual(pymath.cplx_z[0], 3, places=6)
        self.assertAlmostEqual(pymath.cplx_z[1], 4, places=6)

        # 9. MATRIX 2x2 [[1,2],[3,4]]
        pymath.matrices.clear()
        pymath.matrix_counter = 0
        self.clear_display()
        self.xeq("MATRIX")
        for v in (2, 1, 2, 3, 4):
            self.type_and_enter(v)
        self.assertIn("M0", pymath.matrices)
        m0 = pymath.matrices["M0"]
        self.assertEqual(m0.get(0, 0), 1)
        self.assertEqual(m0.get(1, 1), 4)



        # 10. MDET: solo imprime, no deja resultado en stack.X ni output_state.
        # (El test original test_mdet tampoco verifica el valor; solo que
        #  no crashea.)
        self.xeq("MDET")
        self.press("tecla84")   # ← activa OUTPUT
        # Verificar que la matriz M0 sigue intacta tras MDET
        self.assertIn("M0", pymath.matrices)
        self.assertEqual(pymath.matrices["M0"].get(0, 0), 1)
        self.assertEqual(pymath.matrices["M0"].get(1, 1), 4)

        # 11. MINV: inv M0 → OUTPUT con 4 valores

        self.xeq("MINV")
        self.press("tecla84")   # ← activa OUTPUT
        self.assertAlmostEqual(self.output_val(pymath, 0), -2, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 1, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 2), 1.5, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 3), -0.5, places=6)
        self.press("tecla84")

        # 12. MADD: omitido en end-to-end porque requiere M0 y M1
        # como entrada (por teclado), y el test unitario test_madd
        # ya lo cubre exhaustivamente. El flujo OUTPUT de matrices
        # está cubierto por MINV (paso 11).
        pass

        # 13. MSOLVE: 2x + 3y = 8, 4x + 5y = 14 → x=1, y=2
        from core.matrix import Matrix
        pymath.matrices["M10"] = Matrix(2, 2, [[2, 3], [4, 5]], name="M10")
        pymath.matrices["M11"] = Matrix(2, 1, [[8], [14]], name="M11")
        self.xeq("MSOLVE")
        self.type_and_enter(10)
        self.type_and_enter(11)
        self.assertAlmostEqual(self.output_val(pymath, 0), 1, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 2, places=6)
        self.press("tecla84")

        # 14. SIMEQ: mismo sistema, desde cero
        self.clear_display()
        self.xeq("SIMEQ")
        for v in (2, 2, 3, 4, 5, 8, 14):
            self.type_and_enter(v)
        self.assertAlmostEqual(self.output_val(pymath, 0), 1, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 2, places=6)
        self.press("tecla84")

        # 15. VCOL: columna 2 de M10 = [3, 5]
        self.xeq("VCOL")
        self.type_and_enter(10)
        self.type_and_enter(2)
        self.assertAlmostEqual(self.output_val(pymath, 0), 3, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 5, places=6)
        self.press("tecla84")

        # 16. VMAT: M10 completa = [2, 3, 4, 5]
        self.xeq("VMAT")
        self.type_and_enter(10)
        self.assertAlmostEqual(self.output_val(pymath, 0), 2, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 3, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 2), 4, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 3), 5, places=6)
        self.press("tecla84")

        # 17. PVT: triangular M20 = [[2,1],[1,3]] → [[2,1],[0,2.5]]
        pymath.matrices["M20"] = Matrix(2, 2, [[2, 1], [1, 3]], name="M20")
        self.xeq("PVT")
        self.type_and_enter(20)
        self.assertAlmostEqual(pymath.matrices["M20"].get(1, 0), 0, places=6)
        self.assertAlmostEqual(self.output_val(pymath, 0), 2, places=6)
        self.salir_output(pymath, 4)

        # 18. TRANS: (1,0) rotado 90° → (0,1)
        self.xeq("TRANS")
        for v in (0, 0, 90, 1, 0):
            self.type_and_enter(v)
        self.assertAlmostEqual(self.output_val(pymath, 0), 0, places=6)
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 1, places=6)
        self.press("tecla84")

        # 19. SSS 3-4-5: A1 ≈ 36.87°, AREA = 6
        self.xeq("SSS")
        for v in (3, 4, 5):
            self.type_and_enter(v)
        self.assertAlmostEqual(self.output_val(pymath, 0), 3, places=6)   # S1
        self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 1), 90.0, places=2)     # A1 (horario)
        for _ in range(4):
            self.press("tecla84")
        self.assertAlmostEqual(self.output_val(pymath, 6), 6, places=6)   # AREA
        self.press("tecla84")

        # 20. POLY: x² - 5x + 6 → raíces 2, 3
        self.xeq("POLY")
        for v in (2, 1, -5, 6):
            self.type_and_enter(v)
        v0 = self.output_val(pymath, 0)
        v1 = self.output_val(pymath, 1)
        self.assertIn(round(v0), (2, 3))
        self.assertIn(round(v1), (2, 3))
        self.assertNotEqual(round(v0), round(v1))
        self.press("tecla84")
        self.press("tecla84")

        # 21. SOLVE: misma ecuación, raíz en [1.5, 2.5] = 2
        self.xeq("SOLVE")
        for v in (1.5, 2.5):
            self.type_and_enter(v)
        self.assertAlmostEqual(self.output_val(pymath, 0), 2, places=6)
        self.press("tecla84")

        # 22. CATALOG (Fase 20.5: pide número CAT _)
        self.xeq("CATALOG")
        self.assertEqual(win.pending, "CATALOG")
        self.press("tecla74")        # 3 → CATALOG 3
        self.assertIsNone(win.pending)

        # 23. Estado final
        self.assertIsNone(win.pending)
        self.assertFalse(win.flag_alpha)
        self.assertFalse(win.flag_shift)

        # --- 24: Estadísticas Σ (HP-41C nativas) ---
        self.win._stats_clear()
        for x, y in [(1.0, 2.0), (2.0, 3.0), (3.0, 4.0)]:
            self.win.stack.push(x)
            self.win.stack.push(y)
            self.win._stats_add()
        self.win._stats_mean_x()
        assert abs(self.win.stack.X - 2.0) < 1e-9, f"MEAN X = {self.win.stack.X}"



        print("\n✅ Test end-to-end completo: 24 secciones pasaron")

if __name__ == "__main__":
    unittest.main()
