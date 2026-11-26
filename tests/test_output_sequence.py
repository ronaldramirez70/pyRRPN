# =========================================================
# pyRRPN - Tests de regresión: secuencia OUTPUT con R/S
# Archivo: tests/test_output_sequence.py
# =========================================================

import unittest
import math

import cmath  # ← AÑADE ESTA LÍNEAimport cmath  # ← AÑADE ESTA LÍNEA

from core.modules.math_module import PyMATH


class FakeStack:
    def __init__(self):
        self.X = 0.0
        self.Y = 0.0
        self.Z = 0.0
        self.T = 0.0
        self.lastx = 0.0


class FakeDisplay:
    def __init__(self):
        self.text = ""

    def setText(self, s):
        self.text = s


class FakeMainWindow:
    """Mismo contrato que MainWindow real: refresh() respeta output_state."""

    def __init__(self):
        self.stack = FakeStack()
        self.display = FakeDisplay()
        self.registers = {}
        self.entry = ""
        self.typing = False
        self.pymodules = {}
        self.bridges = {"PyMATH": None}

    def refresh(self):
        # Igual que MainWindow.refresh(): no pisar el display si hay
        # algún módulo con secuencia OUTPUT activa.
        output_active = any(
            getattr(mod, "output_state", None) is not None
            for mod in self.pymodules.values()
        )
        if not output_active:
            if self.typing:
                text = self.entry
            else:
                text = str(self.stack.X)
            self.display.setText(text)

    def _set_display(self, text):
        self.display.setText(text)


def make_math():
    m = PyMATH(FakeMainWindow())
    # Registrar el módulo en el fake para que refresh() lo vea
    m.w.pymodules["PyMATH"] = m
    return m


class StubBridge:
    """MathBridge mínimo: solo lo necesario para MADD/MTRN/MSOLVE/SIMEQ."""

    def __init__(self):
        self._available = True

    def available(self):
        return self._available

    def matrix_to_numpy(self, m):
        import numpy as np
        return np.array(m.to_list(), dtype=float)

    def add(self, A, B, name="M0"):
        from core.matrix import Matrix
        data = [[A.get(i, j) + B.get(i, j) for j in range(A.cols)] for i in range(A.rows)]
        return Matrix(A.rows, A.cols, data, name=name)

    def transpose(self, A, name="M0"):
        from core.matrix import Matrix
        data = [[A.get(j, i) for j in range(A.rows)] for i in range(A.cols)]
        return Matrix(A.cols, A.rows, data, name=name)

    def inv(self, A, name="M0"):
        import numpy as np
        from core.matrix import Matrix
        inv_data = np.linalg.inv(np.array(A.to_list(), dtype=float)).tolist()
        return Matrix(A.rows, A.cols, inv_data, name=name)


def make_math_with_bridge():
    m = make_math()
    m.w.bridges["PyMATH"] = StubBridge()
    return m


# =========================================================
# BUG #3: la secuencia OUTPUT avanza con R/S
# =========================================================

class TestSimeqOutput(unittest.TestCase):

    def test_simeq_avanza_con_rs(self):
        m = make_math_with_bridge()
        m.simeq()
        for v in (2, 2, 3, 4, 5, 8, 14):
            m._pending_input(float(v))
        self.assertEqual(m._pending, "OUTPUT")
        self.assertIsNotNone(m.output_state)
        self.assertEqual(m.output_state["labels"], ["X1", "X2"])
        self.assertEqual(m.output_state["index"], 0)
        self.assertAlmostEqual(m.output_state["values"][0], 1.0)
        self.assertAlmostEqual(m.output_state["values"][1], 2.0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)
        m._next_output()
        self.assertIsNone(m._pending)
        self.assertIsNone(m.output_state)


class TestMsolveOutput(unittest.TestCase):

    def test_msolve_avanza_con_rs(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[2, 3], [4, 5]], name="M0")
        m.matrices["M1"] = Matrix(2, 1, [[8], [14]], name="M1")
        m.msolve()
        m._pending_input(0.0)
        m._pending_input(1.0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["X1", "X2"])
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)


class TestMaddOutput(unittest.TestCase):

    def test_madd_avanza_con_rs(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.matrices["M1"] = Matrix(2, 2, [[5, 6], [7, 8]], name="M1")
        m.madd()
        m._pending_input(0.0)
        m._pending_input(1.0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["a11", "a12", "a21", "a22"])
        self.assertAlmostEqual(m.output_state["values"][0], 6.0)
        self.assertAlmostEqual(m.output_state["values"][1], 8.0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)


class TestMtrnOutput(unittest.TestCase):

    def test_mtrn_avanza_con_rs(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.mtrn()
        m._pending_input(0.0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["a11", "a12", "a21", "a22"])
        self.assertAlmostEqual(m.output_state["values"][0], 1.0)
        self.assertAlmostEqual(m.output_state["values"][1], 3.0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)


class TestMinvOutput(unittest.TestCase):

    def test_minv_avanza_con_rs(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.minv()
        m._pending_input(0.0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["a11", "a12", "a21", "a22"])
        self.assertAlmostEqual(m.output_state["values"][0], -2.0)
        self.assertAlmostEqual(m.output_state["values"][1], 1.0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)


class TestMrclOutput(unittest.TestCase):

    def test_mrcl_avanza_con_rs(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.matrix_regs[1] = "M0"
        m.mrcl()
        m._pending_input(1.0)
        self.assertEqual(m._pending, "OUTPUT")
        self.assertEqual(m.output_state["labels"], ["a11", "a12", "a21", "a22"])
        self.assertAlmostEqual(m.output_state["values"][0], 1.0)
        self.assertAlmostEqual(m.output_state["values"][1], 2.0)
        m._next_output()
        self.assertEqual(m.output_state["index"], 1)


# =========================================================
# BUG #4: el display NO se pisa con refresh() tras _start_output
# =========================================================

class TestSimeqDisplay(unittest.TestCase):

    def test_simeq_display_muestra_x1_tras_enter(self):
        """El display debe mostrar 'X1=1.0000' tras el ENTER final,
        no pisarse por refresh() con el valor del stack."""
        m = make_math_with_bridge()
        m.simeq()
        for v in (2, 2, 3, 4, 5, 8):
            m._pending_input(float(v))
        m._pending_input(14.0)   # dispara _solve_simeq + refresh()
        self.assertEqual(m.w.display.text, "X1=1.0000")


class TestMsolveDisplay(unittest.TestCase):

    def test_msolve_display_muestra_x1_tras_enter(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[2, 3], [4, 5]], name="M0")
        m.matrices["M1"] = Matrix(2, 1, [[8], [14]], name="M1")
        m.msolve()
        m._pending_input(0.0)
        m._pending_input(1.0)
        self.assertEqual(m.w.display.text, "X1=1.0000")


class TestMaddDisplay(unittest.TestCase):

    def test_madd_display_muestra_a11_tras_enter(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.matrices["M1"] = Matrix(2, 2, [[5, 6], [7, 8]], name="M1")
        m.madd()
        m._pending_input(0.0)
        m._pending_input(1.0)
        self.assertEqual(m.w.display.text, "a11=6.0000")


class TestMtrnDisplay(unittest.TestCase):

    def test_mtrn_display_muestra_a11_tras_enter(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.mtrn()
        m._pending_input(0.0)
        self.assertEqual(m.w.display.text, "a11=1.0000")


class TestMinvDisplay(unittest.TestCase):

    def test_minv_display_muestra_a11_tras_enter(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.minv()
        m._pending_input(0.0)
        self.assertEqual(m.w.display.text, "a11=-2.0000")


class TestMrclDisplay(unittest.TestCase):

    def test_mrcl_display_muestra_a11_tras_enter(self):
        m = make_math_with_bridge()
        from core.matrix import Matrix
        m.matrices["M0"] = Matrix(2, 2, [[1, 2], [3, 4]], name="M0")
        m.matrix_regs[1] = "M0"
        m.mrcl()
        m._pending_input(1.0)
        self.assertEqual(m.w.display.text, "a11=1.0000")


# =========================================================
# Complejos avanzados: emiten OUTPUT con labels ["RE","IM"]
# =========================================================

class TestComplejosAvanzadosOutput(unittest.TestCase):
    """Los 11 comandos complejos avanzados deben iniciar secuencia OUTPUT."""

    def _assert_output_re_im(self, m):
        self.assertEqual(m._pending, "OUTPUT")
        self.assertIsNotNone(m.output_state)
        self.assertEqual(m.output_state["labels"], ["RE", "IM"])

    def test_ez_emite_output(self):
        m = make_math()
        # e^0 = 1
        # Convención HP-41C: Y=imag=0.0, X=real=0.0
        m.w.stack.Y = 0.0
        m.w.stack.X = 0.0
        m.ez()
        # Resultado en pila: Y=real=1.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 1.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_lnz_emite_output(self):
        m = make_math()
        # ln(1) = 0
        # Convención HP-41C: Y=imag=0.0, X=real=1.0
        m.w.stack.Y = 0.0
        m.w.stack.X = 1.0
        m.lnz()
        # Resultado en pila: Y=real=0.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 0.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_sinz_emite_output(self):
        m = make_math()
        # sin(0) = 0
        # Convención HP-41C: Y=imag=0.0, X=real=0.0
        m.w.stack.Y = 0.0
        m.w.stack.X = 0.0
        m.sinz()
        # Resultado en pila: Y=real=0.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 0.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_cosz_emite_output(self):
        m = make_math()
        # cos(0) = 1
        # Convención HP-41C: Y=imag=0.0, X=real=0.0
        m.w.stack.Y = 0.0
        m.w.stack.X = 0.0
        m.cosz()
        # Resultado en pila: Y=real=1.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 1.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_tanz_emite_output(self):
        m = make_math()
        # tan(0) = 0
        # Convención HP-41C: Y=imag=0.0, X=real=0.0
        m.w.stack.Y = 0.0
        m.w.stack.X = 0.0
        m.tanz()
        # Resultado en pila: Y=real=0.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 0.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_z1n_emite_output(self):
        m = make_math()
        # ∛8 = 2
        # Convención HP-41C: Z=imag=0.0, Y=real=8.0, X=n=3.0
        m.w.stack.Z = 0.0
        m.w.stack.Y = 8.0
        m.w.stack.X = 3.0
        m.z1n()
        # Resultado en pila: Y=real=2.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 2.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_zn_emite_output(self):
        m = make_math()
        # 2^3 = 8
        # Convención HP-41C: Z=imag=0.0, Y=real=2.0, X=n=3.0
        m.w.stack.Z = 0.0
        m.w.stack.Y = 2.0
        m.w.stack.X = 3.0
        m.zn()
        # Resultado en pila: Y=real=8.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 8.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_az_emite_output(self):
        m = make_math()
        # 2^3 = 8
        # Convención HP-41C: Z=imag=0.0, Y=real=3.0, X=base=2.0
        m.w.stack.Z = 0.0
        m.w.stack.Y = 3.0
        m.w.stack.X = 2.0
        m.az()
        # Resultado en pila: Y=real=8.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 8.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_logz_emite_output(self):
        m = make_math()
        # log_10(100) = 2
        # Convención HP-41C: Z=imag=0.0, Y=real=100.0, X=base=10.0
        m.w.stack.Z = 0.0
        m.w.stack.Y = 100.0
        m.w.stack.X = 10.0
        m.logz()
        # Resultado en pila: Y=real=2.0, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, 2.0, places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)

    def test_zw_emite_output(self):
        m = make_math()
        # (1+1i)^(1+1i)
        # Convención HP-41C para binaria: T=imag1=1.0, Z=real1=1.0, Y=imag2=1.0, X=real2=1.0
        m.w.stack.T = 1.0
        m.w.stack.Z = 1.0
        m.w.stack.Y = 1.0
        m.w.stack.X = 1.0
        m.zw()
        expected = cmath.exp(complex(1, 1) * cmath.log(complex(1, 1)))
        # Resultado en pila: Y=real, X=imag
        self.assertAlmostEqual(m.w.stack.Y, expected.real, places=6)
        self.assertAlmostEqual(m.w.stack.X, expected.imag, places=6)

    def test_z1w_emite_output(self):
        m = make_math()
        # 2^(1/2) = √2
        # Convención HP-41C para binaria: T=imag1=0.0, Z=real1=2.0, Y=imag2=0.0, X=real2=2.0
        m.w.stack.T = 0.0
        m.w.stack.Z = 2.0
        m.w.stack.Y = 0.0
        m.w.stack.X = 2.0
        m.z1w()
        # Resultado en pila: Y=real=√2, X=imag=0.0
        self.assertAlmostEqual(m.w.stack.Y, math.sqrt(2.0), places=6)
        self.assertAlmostEqual(m.w.stack.X, 0.0, places=6)


if __name__ == "__main__":
    unittest.main()
