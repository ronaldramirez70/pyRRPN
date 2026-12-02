# tests/test_pymath_complex_full.py
"""
Test completo de las funciones complejas de PyMATH.

Cubre:
- Operaciones con Flag 9 OFF (teclado): U/V, pila, registers.
- Operaciones con Flag 9 ON: sin U/V, solo pila.
- Operaciones en modo programa (vm_context.executing=True): sin U/V, solo pila.
- Redirección de teclado en MainWindow.op/unary con Flag 9 ON.
- CIN / CVIEW: sin U/V.
- MAGZ: solo U, sin V.
- Casos de error: Z ARG, división por cero, log(0), base inválida.
"""

import cmath
import math
import os
import unittest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication

from gui.mainwindow import MainWindow
from core.modules.math_module import PyMATH

TOL = 1e-9

class _FakeLabel:
    def __init__(self):
        self._text = ""

    def setText(self, t):
        self._text = t

    def text(self):
        return self._text

class PyMATHComplexBase(unittest.TestCase):
    _app = None

    @classmethod
    def setUpClass(cls):
        if PyMATHComplexBase._app is None:
            PyMATHComplexBase._app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.w = MainWindow(pymodules={"PyMATH": PyMATH})
        for i in range(56):
            self.w.flags_numeric[i] = False
        self.w.quiet = True
        self.w.display = _FakeLabel()
        self.w.annunciators = _FakeLabel()
        self.m = self.w.pymodules["PyMATH"]
        self.m.output_state = None
        self.m._pending = None
        self.m.cplx_z = (0.0, 0.0)

    # ---- helpers de pila ----

    def set_stack(self, t=0.0, z=0.0, y=0.0, x=0.0):
        self.w.stack.T, self.w.stack.Z = t, z
        self.w.stack.Y, self.w.stack.X = y, x

    def set_unary(self, real, imag):
        """Unario: X=real, Y=imag."""
        self.set_stack(x=real, y=imag)

    def set_binary(self, r1, i1, r2, i2):
        """Binario: (Z,T)=(r1,i1), (X,Y)=(r2,i2)."""
        self.set_stack(t=i1, z=r1, y=i2, x=r2)

    # ---- helpers de asserts ----

    def assert_uv(self, labels, values, tol=TOL):
        st = self.m.output_state
        self.assertIsNotNone(st, "output_state es None (no hubo U/V)")
        self.assertEqual(st["labels"], labels)
        self.assertEqual(len(st["values"]), len(values))
        for got, exp in zip(st["values"], values):
            self.assertAlmostEqual(got, exp, delta=tol)
        self.assertEqual(self.m._pending, "OUTPUT")

    def assert_no_uv(self):
        self.assertIsNone(self.m.output_state,
                          f"output_state inesperado: {self.m.output_state}")

    def assert_stack(self, x=None, y=None, z=None, t=None, tol=TOL):
        if x is not None:
            self.assertAlmostEqual(self.w.stack.X, x, delta=tol)
        if y is not None:
            self.assertAlmostEqual(self.w.stack.Y, y, delta=tol)
        if z is not None:
            self.assertAlmostEqual(self.w.stack.Z, z, delta=tol)
        if t is not None:
            self.assertAlmostEqual(self.w.stack.T, t, delta=tol)

    def assert_regs(self, r0=None, r1=None, tol=TOL):
        if r0 is not None:
            self.assertAlmostEqual(self.w.registers.get(0, 0.0), r0, delta=tol)
        if r1 is not None:
            self.assertAlmostEqual(self.w.registers.get(1, 0.0), r1, delta=tol)


# =========================================================
# 1. Flag 9 OFF (teclado): U/V presente
# =========================================================

class TestFlag9Off_UV(PyMATHComplexBase):

    def test_cadd(self):
        self.set_binary(1, 2, 3, 4)   # (1+2i) + (3+4i) = 4+6i
        self.m.cadd()
        self.assert_uv(["U", "V"], [4.0, 6.0])
        self.assert_stack(x=4.0, y=6.0)
        self.assert_regs(r0=4.0, r1=6.0)

    def test_csub(self):
        self.set_binary(1, 2, 3, 4)   # (1+2i) - (3+4i) = -2-2i
        self.m.csub()
        self.assert_uv(["U", "V"], [-2.0, -2.0])
        self.assert_stack(x=-2.0, y=-2.0)
        self.assert_regs(r0=-2.0, r1=-2.0)

    def test_cmul(self):
        self.set_binary(1, 2, 3, 4)   # (1+2i)*(3+4i) = -5+10i
        self.m.cmul()
        self.assert_uv(["U", "V"], [-5.0, 10.0])
        self.assert_stack(x=-5.0, y=10.0)

    def test_cdiv(self):
        self.set_binary(1, 2, 3, 4)   # (1+2i)/(3+4i) = 0.44+0.08i
        self.m.cdiv()
        self.assert_uv(["U", "V"], [0.44, 0.08])
        self.assert_stack(x=0.44, y=0.08)

    def test_cdiv_zero(self):
        self.set_binary(1, 2, 0, 0)
        self.m.cdiv()
        # nan en pila y U/V con nan
        st = self.m.output_state
        self.assertIsNotNone(st)
        self.assertTrue(math.isnan(st["values"][0]))
        self.assertTrue(math.isnan(st["values"][1]))

    def test_cinv(self):
        self.set_unary(2.0, 1.0)   # X=2, Y=1 → z=2+1i → 1/z = 0.4-0.2i
        self.m.cinv()
        self.assert_uv(["U", "V"], [0.4, -0.2])
        self.assert_stack(x=0.4, y=-0.2)

    def test_cinv_z1_2i(self):
        self.set_unary(1.0, 2.0)   # z=1+2i → 0.2-0.4i
        self.m.cinv()
        self.assert_uv(["U", "V"], [0.2, -0.4])

    def test_sinz(self):
        self.set_unary(1.0, 2.0)
        self.m.sinz()
        r = cmath.sin(complex(1, 2))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_cosz(self):
        self.set_unary(1.0, 2.0)
        self.m.cosz()
        r = cmath.cos(complex(1, 2))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_tanz(self):
        self.set_unary(1.0, 2.0)
        self.m.tanz()
        r = cmath.tan(complex(1, 2))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_ez(self):
        self.set_unary(1.0, 2.0)
        self.m.ez()
        r = cmath.exp(complex(1, 2))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_lnz(self):
        self.set_unary(1.0, 2.0)
        self.m.lnz()
        r = cmath.log(complex(1, 2))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_lnz_zero(self):
        self.set_unary(0.0, 0.0)
        self.m.lnz()
        st = self.m.output_state
        self.assertIsNotNone(st)
        self.assertTrue(math.isnan(st["values"][0]))

    def test_zn(self):
        # n=X=2, complejo (Y=real, Z=imag) = (1, 2) → (1+2i)^2 = -3+4i
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.zn()
        self.assert_uv(["U", "V"], [-3.0, 4.0])
        self.assert_stack(x=-3.0, y=4.0)

    def test_z1n(self):
        # n=X=2, z=1+2i (Y=1, Z=2) → 2 raíces cuadradas en U/V
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.z1n()
        r = cmath.exp(cmath.log(complex(1, 2)) / 2)
        self.assert_uv(["U", "V", "U", "V"], [r.real, r.imag, -r.real, -r.imag])

    def test_z1n_invalid_n(self):
        self.set_stack(x=0.0, y=1.0, z=2.0)
        self.m.z1n()
        st = self.m.output_state
        # z1n con n<=0 emite nan a pila sin _present_uv (no U/V)
        self.assertIsNone(st)

    def test_az(self):
        # a=X=2, z=Y+Zi = 1+2i → 2^(1+2i)
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.az()
        r = cmath.exp(complex(1, 2) * cmath.log(2))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_az_invalid_base(self):
        self.set_stack(x=-1.0, y=1.0, z=2.0)
        self.m.az()
        # base <= 0 → nan a pila, sin _present_uv
        self.assertIsNone(self.m.output_state)

    def test_logz(self):
        # a=X=2, z=1+2i → log_2(z)
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.logz()
        r = cmath.log(complex(1, 2)) / cmath.log(2)
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_logz_invalid_base(self):
        self.set_stack(x=1.0, y=1.0, z=2.0)   # a=1 inválida
        self.m.logz()
        self.assertIsNone(self.m.output_state)

    def test_zw(self):
        self.set_binary(1, 2, 3, 4)   # (1+2i)^(3+4i)
        self.m.zw()
        r = cmath.exp(complex(3, 4) * cmath.log(complex(1, 2)))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_z1w(self):
        self.set_binary(1, 2, 3, 4)   # (1+2i)^(1/(3+4i))
        self.m.z1w()
        r = cmath.exp(cmath.log(complex(1, 2)) / complex(3, 4))
        self.assert_uv(["U", "V"], [r.real, r.imag])

    def test_magz_only_u(self):
        self.set_unary(3.0, 4.0)   # |3+4i| = 5
        self.m.magz()
        self.assert_uv(["U"], [5.0])
        self.assert_stack(x=5.0)
        # R00 = 5, R01 no se toca (queda 0 por setUp)
        self.assertEqual(self.w.registers.get(0), 5.0)
        self.assertEqual(self.w.registers.get(1, 0.0), 0.0)

    def test_pymath_41chrset_aliases(self):
            funcs = self.m.functions()
            pairs = [
                ("ZN",   "Z^N"),
                ("Z1/N", "Z^1/N"),
                ("EZ",   "E^Z"),
                ("AZ",   "A^Z"),
                ("ZW",   "Z^W"),
                ("Z1/W", "Z^1/W"),
            ]
            for base, alias in pairs:
                self.assertEqual(funcs[alias], funcs[base], msg=alias)

    def test_lastx_preserved_in_complex_ops_and_z1n_uv(self):
        # Unaria (CINV): lastx guarda X previo (real=2.0)
        self.set_stack(x=2.0, y=1.0)
        self.m.cinv()
        self.assertEqual(self.w.stack.lastx, 2.0)

        # Binaria (C+): lastx guarda X previo (3.0)
        self.set_stack(x=3.0, y=4.0, z=1.0, t=2.0)
        self.m.cadd()
        self.assertEqual(self.w.stack.lastx, 3.0)

        # Z1/N en modo U/V: lastx guarda n (2.0)
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.z1n()
        self.assertEqual(self.w.stack.lastx, 2.0)

        # MAGZ y COMPLEX: lastx guarda X previo (4.0)
        self.set_stack(x=4.0, y=3.0)
        self.m.magz()
        self.assertEqual(self.w.stack.lastx, 4.0)

        self.set_stack(x=4.0, y=3.0)
        self.m.complex()
        self.assertEqual(self.w.stack.lastx, 4.0)
        self.assertAlmostEqual(self.w.stack.X, 5.0)


# =========================================================
# 2. CIN / CVIEW: sin U/V
# =========================================================

class TestCinCviewNoUV(PyMATHComplexBase):

    def test_cin_no_uv(self):
        self.set_stack(x=4.0, y=3.0)
        self.m.cin()
        self.assert_no_uv()
        self.assertEqual(self.m.cplx_z, (4.0, 3.0))

    def test_cview_no_uv(self):
        self.m.cplx_z = (4.0, 3.0)
        self.set_stack(x=0.0, y=0.0)
        self.m.cview()
        self.assert_no_uv()
        self.assert_stack(x=4.0, y=3.0)

    def test_cin_then_cview(self):
        self.set_stack(x=4.0, y=3.0)
        self.m.cin()
        self.assert_no_uv()
        self.set_stack(x=0.0, y=0.0)
        self.m.cview()
        self.assert_no_uv()
        self.assert_stack(x=4.0, y=3.0)


# =========================================================
# 3. Flag 9 ON: sin U/V, solo pila
# =========================================================

class TestFlag9On(PyMATHComplexBase):

    def setUp(self):
        super().setUp()
        self.w.flags_numeric[9] = True
        self.assertTrue(self.m._complex_mode())

    def _assert_no_uv_but_stack(self, fn, x, y):
        fn()
        self.assert_no_uv()
        self.assert_stack(x=x, y=y)

    def test_cadd_flag_on(self):
        self.set_binary(1, 2, 3, 4)
        self._assert_no_uv_but_stack(self.m.cadd, 4.0, 6.0)

    def test_csub_flag_on(self):
        self.set_binary(1, 2, 3, 4)
        self._assert_no_uv_but_stack(self.m.csub, -2.0, -2.0)

    def test_cmul_flag_on(self):
        self.set_binary(1, 2, 3, 4)
        self._assert_no_uv_but_stack(self.m.cmul, -5.0, 10.0)

    def test_cdiv_flag_on(self):
        self.set_binary(1, 2, 3, 4)
        self._assert_no_uv_but_stack(self.m.cdiv, 0.44, 0.08)

    def test_cinv_flag_on(self):
        self.set_unary(1.0, 2.0)
        self._assert_no_uv_but_stack(self.m.cinv, 0.2, -0.4)

    def test_sinz_flag_on(self):
        self.set_unary(1.0, 2.0)
        self.m.sinz()
        self.assert_no_uv()
        r = cmath.sin(complex(1, 2))
        self.assert_stack(x=r.real, y=r.imag)

    def test_magz_flag_on(self):
        self.set_unary(3.0, 4.0)
        self.m.magz()
        self.assert_no_uv()
        self.assert_stack(x=5.0)
        # R00 no se escribe con flag 9 ON
        self.assertEqual(self.w.registers.get(0, 0.0), 0.0)

    def test_zn_flag_on(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.zn()
        self.assert_no_uv()
        self.assert_stack(x=-3.0, y=4.0)

    def test_z1n_flag_on(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.z1n()
        self.assert_no_uv()

    def test_az_flag_on(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.az()
        self.assert_no_uv()

    def test_logz_flag_on(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.logz()
        self.assert_no_uv()


# =========================================================
# 4. Modo programa: sin U/V, solo pila
# =========================================================

class _FakeVMContext:
    executing = True
    angle_mode = "RAD"


class TestProgramMode(PyMATHComplexBase):

    def setUp(self):
        super().setUp()
        self.w.vm_context = _FakeVMContext()
        self.assertTrue(self.m._is_program_mode())

    def test_cadd_program(self):
        self.set_binary(1, 2, 3, 4)
        self.m.cadd()
        self.assert_no_uv()
        self.assert_stack(x=4.0, y=6.0)

    def test_cinv_program(self):
        self.set_unary(1.0, 2.0)
        self.m.cinv()
        self.assert_no_uv()
        self.assert_stack(x=0.2, y=-0.4)

    def test_sinz_program(self):
        self.set_unary(1.0, 2.0)
        self.m.sinz()
        self.assert_no_uv()

    def test_magz_program(self):
        self.set_unary(3.0, 4.0)
        self.m.magz()
        self.assert_no_uv()
        self.assert_stack(x=5.0)

    def test_zn_program(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.zn()
        self.assert_no_uv()

    def test_az_program(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.az()
        self.assert_no_uv()

    def test_logz_program(self):
        self.set_stack(x=2.0, y=1.0, z=2.0)
        self.m.logz()
        self.assert_no_uv()


# =========================================================
# 5. Errores: Z ARG
# =========================================================

class TestErrors(PyMATHComplexBase):

    def test_cinv_z_arg(self):
        self.set_stack(x=float("nan"), y=1.0)
        self.m.cinv()
        self.assert_no_uv()
        self.assertIn("ERROR Z ARG", self.w.display.text())

    def test_cadd_z_arg(self):
        self.set_stack(t=float("nan"), z=1.0, y=2.0, x=3.0)
        self.m.cadd()
        self.assert_no_uv()

    def test_magz_z_arg(self):
        self.set_stack(x=float("nan"), y=1.0)
        self.m.magz()
        self.assert_no_uv()


# =========================================================
# 6. Redirección de teclado en MainWindow (Flag 9 ON)
# =========================================================

class TestKeyboardRedirect(PyMATHComplexBase):

    def test_op_plus_redirects_to_cadd(self):
        self.w.flags_numeric[9] = True
        self.set_binary(1, 2, 3, 4)
        self.w.op("+")
        # C+ ejecutado: pila X=4, Y=6; sin U/V (flag 9 ON)
        self.assert_no_uv()
        self.assert_stack(x=4.0, y=6.0)

    def test_op_minus_redirects_to_csub(self):
        self.w.flags_numeric[9] = True
        self.set_binary(1, 2, 3, 4)
        self.w.op("-")
        self.assert_no_uv()
        self.assert_stack(x=-2.0, y=-2.0)

    def test_op_mul_redirects_to_cmul(self):
        self.w.flags_numeric[9] = True
        self.set_binary(1, 2, 3, 4)
        self.w.op("*")
        self.assert_no_uv()
        self.assert_stack(x=-5.0, y=10.0)

    def test_op_div_redirects_to_cdiv(self):
        self.w.flags_numeric[9] = True
        self.set_binary(1, 2, 3, 4)
        self.w.op("/")
        self.assert_no_uv()
        self.assert_stack(x=0.44, y=0.08)

    def test_unary_inv_redirects_to_cinv(self):
        self.w.flags_numeric[9] = True
        self.set_unary(1.0, 2.0)
        self.w.unary("inv")
        self.assert_no_uv()
        self.assert_stack(x=0.2, y=-0.4)

    def test_op_plus_no_redirect_flag_off(self):
        # Flag 9 OFF: op("+") es suma real, no C+
        self.set_stack(x=3.0, y=5.0)
        self.w.op("+")
        self.assert_no_uv()
        self.assertAlmostEqual(self.w.stack.X, 8.0, delta=TOL)

    def test_unary_sin_redirects_to_sinz(self):
        self.w.flags_numeric[9] = True
        self.set_unary(0.0, 2.0)
        self.w.unary("sin")
        self.assert_no_uv()
        self.assert_stack(x=0.0, y=math.sinh(2.0))

    def test_unary_cos_redirects_to_cosz(self):
        self.w.flags_numeric[9] = True
        self.set_unary(0.0, 2.0)
        self.w.unary("cos")
        self.assert_no_uv()
        self.assert_stack(x=math.cosh(2.0), y=0.0)

    def test_unary_tan_redirects_to_tanz(self):
        self.w.flags_numeric[9] = True
        self.set_unary(0.0, 2.0)
        self.w.unary("tan")
        self.assert_no_uv()
        self.assert_stack(x=0.0, y=math.tanh(2.0))

    def test_unary_exp_redirects_to_ez(self):
        self.w.flags_numeric[9] = True
        self.set_unary(0.0, 2.0)
        self.w.unary("exp")
        self.assert_no_uv()
        self.assert_stack(x=math.cos(2.0), y=math.sin(2.0))

    def test_unary_ln_redirects_to_lnz(self):
        self.w.flags_numeric[9] = True
        self.set_unary(1.0, 1.0)
        self.w.unary("ln")
        self.assert_no_uv()
        self.assert_stack(x=0.5 * math.log(2.0), y=math.pi / 4.0)

    def test_unary_log_redirects_to_logz(self):
        self.w.flags_numeric[9] = True
        self.set_stack(x=2.0, y=8.0, z=0.0)
        self.w.unary("log")
        self.assert_no_uv()
        self.assert_stack(x=3.0, y=0.0)

    def test_power_redirects_to_zw(self):
        self.w.flags_numeric[9] = True
        self.set_binary(1.0, 1.0, 1.0, 1.0)
        self.w.power()
        self.assert_no_uv()
        self.assert_stack(x=0.2739572538301211, y=0.5837007587586147)

    def test_unary_sin_no_redirect_flag_off(self):
        # Flag 9 OFF: sin(0) real deja X=0.0 sin tocar Y=2.0
        self.set_stack(x=0.0, y=2.0)
        self.w.unary("sin")
        self.assert_no_uv()
        self.assertAlmostEqual(self.w.stack.X, 0.0, delta=TOL)
        self.assertAlmostEqual(self.w.stack.Y, 2.0, delta=TOL)

    def test_power_no_redirect_flag_off(self):
        # Flag 9 OFF: power() es potencia real (2^3 = 8)
        self.set_stack(x=3.0, y=2.0)
        self.w.power()
        self.assert_no_uv()
        self.assertAlmostEqual(self.w.stack.X, 8.0, delta=TOL)


# =========================================================
# 7. Smoke: todas las funciones complejas de functions() existen
# =========================================================

class TestFunctionsRegistry(PyMATHComplexBase):

    COMPLEX_FUNCS = [
        "CIN", "CVIEW", "C+", "C-", "C*", "C/", "CINV", "MAGZ",
        "ZN", "Z1/N", "EZ", "LNZ", "AZ", "LOGZ", "ZW", "Z1/W",
        "SINZ", "COSZ", "TANZ",
    ]

    def test_all_complex_funcs_registered(self):
        funcs = self.m.functions()
        for name in self.COMPLEX_FUNCS:
            self.assertIn(name, funcs, f"{name} no registrada en functions()")
            self.assertTrue(callable(funcs[name]))

    def test_math_pac_functions_set(self):
        for name in self.COMPLEX_FUNCS:
            self.assertIn(name, PyMATH.MATH_PAC_FUNCTIONS)


if __name__ == "__main__":
    unittest.main()
