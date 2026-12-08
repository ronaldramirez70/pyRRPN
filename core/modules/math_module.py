# =========================================================
# pyRRPN - PyModule PyMATH
# Archivo: core/modules/math_module.py
# =========================================================

import cmath
import math


from core.modules.base import PyModule



class ComplexArgError(Exception):
    """Falta un argumento para operar en modo complejo (ERROR Z ARG)."""
    pass

class PyMATH(PyModule):

    """Módulo de matemáticas de pyRRPN.

    Comandos:
        Aritmética:  MATRIZ, INVERSA, DET, STAT, TRIANG, COMPLEX,
                     INTEGRAL, DERIVADA
        Matrices:    MATRIX, MLIST, MVIEW, MDEL, MEDIT,
                     MDET, MINV, MADD, MSUB, MMUL, MTRN,
                     MSOLVE, SIMEQ, MSTO, MRCL

    Estado interno:
        matrices:       {nombre: Matrix}       — matrices creadas
        matrix_counter: int                    — contador para M{n}
        matrix_state:   dict                   — estado del _pending actual
        _pending:       str | None             — comando interactivo activo
        matrix_regs:    {reg: nombre}          — referencias HP-48
    """

    NAME = "PyMATH"
    VERSION = "2.1"

    # v1.11.0: Operaciones XROM Math Pac (presentación U/V desde teclado)
    MATH_PAC_FUNCTIONS = {
        # Carga/visualización
        "CIN", "CVIEW",
        # Binarias
        "C+", "C-", "C*", "C/",
        # Unarias básicas
        "CINV", "MAGZ",
        # Trigonométricas
        "SINZ", "COSZ", "TANZ",
        # Exponenciales y logaritmos
        "EZ", "LNZ",
        # Potencias y raíces
        "ZN", "Z1/N", "AZ", "LOGZ", "ZW", "Z1/W",
    }

    def __init__(self, main_window):
        super().__init__(main_window)
        self.matrices = {}
        self.matrix_counter = 0
        self.matrix_state = {}
        self._pending = None
        self.matrix_regs = {}
        self.cmatrices = {}
        self.cmatrix_counter = 0
        self.cmatrix_state = {}
        self.cplx_z = (0.0, 0.0)
        self.cplx_t = (0.0, 0.0)
        self.output_state = None
        self.poly_coeffs = None   # coeficientes del último POLY (para ROOTS)

    # =====================================================
    # v1.10.0: MODO COMPLEJO (flag 9) + ERROR Z ARG
    # =====================================================

    def _complex_mode(self) -> bool:
        """True si el flag 9 (modo complejo) está activo."""
        try:
            return bool(self.w.flags_numeric[9])
        except (AttributeError, KeyError, IndexError):
            return False

    def _is_program_mode(self) -> bool:
        """v1.11.0: Detecta si la operación se ejecuta desde un programa (XROM).

        Retorna True si vm_context.executing es True, False si es desde teclado.
        """
        vm_ctx = getattr(self.w, 'vm_context', None)
        return vm_ctx is not None and getattr(vm_ctx, 'executing', False)

    def _reject_if_program_mode(self, cmd: str) -> None:
         """Evita abrir prompts interactivos (_pending) cuando corre un programa."""
         if self._is_program_mode():
             raise RuntimeError(f"{cmd}: interactive prompt not supported inside program")

    _INTERACTIVE_COMMANDS = {
     "MATRIX", "MTRW", "CMATIN", "MMENU", "CMATRIX", "CMVEC", "MVIEW", "CMVIEW", "MDEL", "CMDEL",
     "MEDIT", "MDET", "CMDET", "MINV", "CMINV", "MADD", "CMADD", "CM+",
     "MSUB", "CMSUB", "CM-", "MMUL", "CMMUL", "CM*", "MTRN", "CMTRN",
     "CMH", "CMCONJ", "MSOLVE", "CMSOLVE", "SIMEQ", "MSTO", "MRCL",
     "VCOL", "VMAT", "PVT", "TRANS", "POLY", "ROOTS", "SOLVE",
     "SSS", "SAA", "ASA", "SAS", "SSA",
     }

    def _wrap_interactive(self, name: str, fn):
        def guarded():
            self._reject_if_program_mode(name)
            return fn()
        return guarded

    def _is_number(self, v) -> bool:
        """True si v es un número real finito (no None, no nan, no '')."""
        try:
            f = float(v)
        except (TypeError, ValueError):
            return False
        return not math.isnan(f)

    def _require_z_args(self):
        """Valida Y=imag, X=real para una operación unaria compleja (convención HP-41C).
        Secuencia de entrada: y ENTER x
        Retorna: (real, imag)
        """
        x = self.w.stack.X  # real
        y = self.w.stack.Y  # imaginaria
        if not self._is_number(y) or not self._is_number(x):
            raise ComplexArgError("Z ARG")
        return float(x), float(y)



    def _require_two_complex(self):
        """Lee dos complejos de la pila RPN siguiendo convención HP-41C.
        Entrada: y1 ENTER x1 ENTER y2 ENTER x2
        Pila resultante: T=y1, Z=x1, Y=y2, X=x2
        Retorna: ((real1, imag1), (real2, imag2))
        """
        stack = self.w.stack
        values = (stack.T, stack.Z, stack.Y, stack.X)
        if not all(self._is_number(value) for value in values):
            raise ComplexArgError("Z ARG")
        return (
            (float(stack.Z), float(stack.T)), # 1er complejo: Z es Real, T es Imag
            (float(stack.X), float(stack.Y)), # 2do complejo: X es Real, Y es Imag
        )



    def _emit_complex_to_stack(self, z):
        """Escribe un resultado unario en X=real, Y=imag (consistente con entrada HP-41C)."""
        re, im = z
        self.cplx_z = (re, im)
        self.w.stack.lastx = self.w.stack.X
        self.w.stack.X = re  # X = real
        self.w.stack.Y = im  # Y = imag
        self.w.entry = ""
        self.w.typing = False
        self.w.refresh()

    def _emit_binary_complex_to_stack(self, z):
        """Escribe el resultado binario y consume los dos complejos de la pila."""
        re, im = z
        stack = self.w.stack
        stack.lastx = stack.X
        stack.T = 0.0
        stack.Z = 0.0
        stack.X = re  # X = real
        stack.Y = im  # Y = imag
        self.cplx_z = (re, im)
        self.w.entry = ""
        self.w.typing = False
        self.w.refresh()



    def _error_z_arg(self):
        """Muestra ERROR Z ARG en display y consola. NO toca la pila."""
        self.w._set_display("ERROR Z ARG")
        print("ERROR Z ARG: faltan argumentos (Y=real, X=imag)")
        # NO llamar refresh(): pisaría el display con el valor nan

    def dispatch_complex(self, name, fn):
        """Operaciones complejas unarias (flag 9).

        Presentación:
        - SIEMPRE actualiza la pila (I1)
        - ADEMÁS, si es teclado + flag 9 OFF: muestra U/V (Math Pac)
        """
        try:
            re, im = self._require_z_args()
            z = complex(re, im)
            result = fn(z)
            if not isinstance(result, complex):
                result = complex(result)

            # I1: SIEMPRE a la pila
            self._emit_complex_to_stack((result.real, result.imag))
            # I4: presentación adicional si procede (último en tocar display)
            self._present_uv(name, (result.real, result.imag))

        except ComplexArgError:
            self._error_z_arg()
        except (ValueError, ZeroDivisionError) as e:
            print(f"{name}: {e} → nan")
            nan = (float("nan"), float("nan"))
            self._emit_complex_to_stack(nan)
            self._present_uv(name, nan)

    def dispatch_binary_complex(self, name, fn):
        """Operaciones binarias: A=T+Zi, B=Y+Xi.

        Presentación:
        - SIEMPRE actualiza la pila (I1)
        - ADEMÁS, si es teclado + flag 9 OFF: muestra U/V (Math Pac)
        """
        try:
            z, t = self._require_two_complex()
            zc = complex(z[0], z[1])
            tc = complex(t[0], t[1])
            result = fn(zc, tc)
            if not isinstance(result, complex):
                result = complex(result)

            # I1: SIEMPRE a la pila
            self._emit_binary_complex_to_stack((result.real, result.imag))
            print(f"{name}: ({z[0]}+{z[1]}i) op ({t[0]}+{t[1]}i) = {result.real}+{result.imag}i")
            # I4: presentación adicional si procede (último en tocar display)
            self._present_uv(name, (result.real, result.imag))

        except ComplexArgError:
            self._error_z_arg()
        except (ValueError, ZeroDivisionError) as e:
            print(f"{name}: {e} → nan")
            nan = (float("nan"), float("nan"))
            self._emit_binary_complex_to_stack(nan)
            self._present_uv(name, nan)

    def functions(self):
        raw = {
            "MATRIZ":   self.matriz,
            "INVERSA":  self.inversa,
            "DET":      self.det,
            "STAT":     self.stat,
            "TRIANG":   self.triang,
            "COMPLEX":  self.complex,
            "INTEGRAL": self.integral,
            "DERIVADA": self.derivada,
            "MATRIX":   self.start_matrix,
            "MLIST":    self.mlist,
            "MVIEW":    self.mview,
            "MDEL":     self.mdel,
            "MEDIT":    self.medit,
            "MDET":     self.mdet,
            "MINV":     self.minv,
            "MADD":     self.madd,
            "MSUB":     self.msub,
            "MMUL":     self.mmul,
            "MTRN":     self.mtrn,
            "MSOLVE":   self.msolve,
            "SIMEQ":    self.simeq,
            "MSTO":     self.msto,
            "MRCL":     self.mrcl,
            "SINH":     self.sinh,
            "COSH":     self.cosh,
            "TANH":     self.tanh,
            "ASINH":    self.asinh,
            "ACOSH":    self.acosh,
            "ATANH":    self.atanh,
            "CIN":      self.cin,
            "CVIEW":    self.cview,
            "C+":       self.cadd,
            "C-":       self.csub,
            "C*":       self.cmul,
            "C/":       self.cdiv,
            "CINV":     self.cinv,
            "MAGZ":     self.magz,
            "ZN":       self.zn,
            "Z^N":      self.zn,
            "Z1/N":     self.z1n,
            "Z^1/N":    self.z1n,
            "EZ":       self.ez,
            "E^Z":      self.ez,
            "LNZ":      self.lnz,
            "AZ":       self.az,
            "A^Z":      self.az,
            "LOGZ":     self.logz,
            "ZW":       self.zw,
            "Z^W":      self.zw,
            "Z1/W":     self.z1w,
            "Z^1/W":    self.z1w,
            "SINZ":     self.sinz,
            "COSZ":     self.cosz,
            "TANZ":     self.tanz,
            "SSS": self.sss,
            "SAA": self.saa,
            "ASA": self.asa,
            "SAS": self.sas,
            "SSA": self.ssa,
            "VCOL":  self.vcol,
            "VMAT":  self.vmat,
            "PVT":   self.pvt,
            "TRANS": self.trans,
            "POLY":  self.poly,
            "ROOTS": self.roots,
            "SOLVE": self.solve,
            "MMENU":    self.mmenu,
            "MTRW":     self.mtrw,
            "CMATIN":   self.cmatin,
            "CMATRIX":  self.cmatrix,
            "CMVEC":    self.cmvec,
            "CMLIST":   self.cmlist,
            "CMVIEW":   self.cmview,
            "CMDEL":    self.cmdel,
            "CMADD":    self.cmadd,
            "CM+":      self.cmadd,
            "CMSUB":    self.cmsub,
            "CM-":      self.cmsub,
            "CMMUL":    self.cmmul,
            "CM*":      self.cmmul,
            "CMDET":    self.cmdet,
            "CMINV":    self.cminv,
            "CMSOLVE":  self.cmsolve,
            "CMTRN":    self.cmtrn,
            "CMH":      self.cmh,
            "CMCONJ":   self.cmconj,
        }
        return {
         k: (self._wrap_interactive(k, v) if k in self._INTERACTIVE_COMMANDS else v)
         for k, v in raw.items()
         }

    def categories(self):
        return {
            "Aritmética":          ["MATRIZ", "INVERSA", "DET", "STAT", "TRIANG",
                                    "COMPLEX", "INTEGRAL", "DERIVADA"],
            "Matrices":            ["MATRIX", "MLIST", "MVIEW", "MDEL", "MEDIT",
                                    "MDET", "MINV", "MADD", "MSUB", "MMUL", "MTRN",
                                    "MSOLVE", "SIMEQ", "MSTO", "MRCL",
                                    "VCOL", "VMAT", "PVT", "TRANS", "MTRW", "MMENU"],
            "Hiperbólicas":        ["SINH", "COSH", "TANH", "ASINH", "ACOSH", "ATANH"],
            "Complejos":           ["CIN", "CVIEW", "C+", "C-", "C*", "C/", "CINV", "MAGZ"],
            "Complejos avanzados": ["ZN", "Z1/N", "EZ", "LNZ", "AZ", "LOGZ",
                                    "ZW", "Z1/W", "SINZ", "COSZ", "TANZ"],
            "Matrices complejas": ["MMENU", "MTRW", "CMATIN", "CMATRIX", "CMVEC", "CMLIST", "CMVIEW", "CMDEL",
                                "CMADD", "CMSUB", "CMMUL", "CMDET", "CMINV",
                                "CMSOLVE", "CMTRN", "CMH", "CMCONJ"],
            "Triángulos":          ["SSS", "SAA", "ASA", "SAS", "SSA"],
            "Ecuaciones":          ["POLY", "ROOTS", "SOLVE"],
        }

    def key_assignments(self):
        return {
            "tecla35": "MATRIZ",
            "tecla43": "INVERSA",
        }

    # =====================================================
    # MATRICES (delegadas en MathBridge)
    # =====================================================

    def math_bridge(self):
        return self.w.bridges.get("PyMATH")

    def matriz(self):
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("PyMATH.matriz: MathBridge no disponible")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        import numpy as np
        n = int(self.w.stack.X)
        if n <= 0:
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        self.w.stack.X = bridge.det(bridge.numpy_to_matrix(np.eye(n)))
        self.w.refresh()

    def inversa(self):
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        from core.matrix import Matrix

        if "M0" in self.matrices and self.matrices["M0"].rows == 2 and self.matrices["M0"].cols == 2:
            A = self.matrices["M0"]
            inv = bridge.inv(A, name=f"M{self.matrix_counter}")
            if inv is None:
                self.w.stack.X = float("nan")
                self.w.refresh()
                return
            self.matrix_counter += 1
            self.matrices[inv.name] = inv
            self.w.stack.X = float(inv.get(0, 0))
            self.w.stack.Y = float(inv.get(0, 1))
            self.w.stack.Z = float(inv.get(1, 0))
            self.w.stack.T = float(inv.get(1, 1))
            print(f"INVERSA: M0 → {inv.name}")
            self.w.refresh()
            return

        if "M0" in self.matrices:
            A = self.matrices["M0"]
            inv = bridge.inv(A, name=f"M{self.matrix_counter}")
            if inv is None:
                self.w.stack.X = float("nan")
                self.w.refresh()
                return
            self.matrix_counter += 1
            self.matrices[inv.name] = inv
            print(f"INVERSA: M0 ({A.rows}x{A.cols}) → {inv.name}")
            self.w.refresh()
            return

        A = Matrix(2, 2, [
            [self.w.stack.T, self.w.stack.Z],
            [self.w.stack.Y, self.w.stack.X],
        ])
        inv = bridge.inv(A, name=f"M{self.matrix_counter}")
        if inv is None:
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        self.matrix_counter += 1
        self.matrices[inv.name] = inv
        self.w.stack.X = float(inv.get(0, 0))
        self.w.stack.Y = float(inv.get(0, 1))
        self.w.stack.Z = float(inv.get(1, 0))
        self.w.stack.T = float(inv.get(1, 1))
        self.w.refresh()

    def det(self):
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("PyMATH.det: MathBridge no disponible")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        from core.matrix import Matrix

        if "M0" in self.matrices:
            A = self.matrices["M0"]
            self.w.stack.X = bridge.det(A)
            print(f"DET: M0 ({A.rows}x{A.cols}) = {self.w.stack.X}")
            self.w.refresh()
            return

        A = Matrix(2, 2, [
            [self.w.stack.T, self.w.stack.Z],
            [self.w.stack.Y, self.w.stack.X],
        ])
        self.w.stack.X = bridge.det(A)
        self.w.refresh()

    # =====================================================
    # ESTADÍSTICA
    # =====================================================

    def stat(self):
        import statistics
        vals = [self.w.registers.get(i, 0) for i in range(10) if self.w.registers.get(i, 0) != 0]
        self.w.stack.lastx = self.w.stack.X
        if not vals:
            self.w.stack.X = float("nan")
        else:
            self.w.stack.X = statistics.mean(vals)
        self.w.refresh()

    # =====================================================
    # TRIÁNGULOS
    # =====================================================

    def triang(self):
        a = self.w.stack.Y
        b = self.w.stack.X
        self.w.stack.lastx = self.w.stack.X
        self.w.stack.X = math.sqrt(a*a + b*b)
        self.w.refresh()

    # =====================================================
    # COMPLEJOS (magnitud)
    # =====================================================

    def complex(self):
        re = self.w.stack.Y
        im = self.w.stack.X
        z = complex(re, im)
        self.w.stack.lastx = self.w.stack.X
        self.w.stack.X = abs(z)
        self.w.refresh()

    # =====================================================
    # INTEGRAL / DERIVADA
    # =====================================================

    def integral(self):
        try:
            from scipy import integrate
        except ImportError:
            print("scipy no instalado")
            self.w.stack.lastx = self.w.stack.X
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        result, _ = integrate.quad(lambda x: x*x, 0, 1)
        self.w.stack.X = float(result)
        self.w.refresh()

    def derivada(self):
        try:
            import sympy as sp
        except ImportError:
            print("sympy no instalado")
            self.w.stack.lastx = self.w.stack.X
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        x = sp.Symbol("x")
        expr = x**2
        self.w.stack.X = float(sp.diff(expr, x).subs(x, 1))
        self.w.refresh()

    # =====================================================
    # HOOKS PARA MainWindow
    # =====================================================

    def is_pending(self):
        return self._pending is not None

    def handle_pending_key(self, key_id, entry, typing):
        if not self.is_pending():
            return False

        if self._pending == "OUTPUT":
            if key_id in ("tecla41", "tecla84"):
                self._next_output()
                return True
            return False
        
        if self._pending in ("CMATRIX", "CMVEC") and self.cmatrix_state.get("rows") is not None:
             if key_id == "tecla84":  # R/S confirma z = (X=real, Y=imag)
                 if typing and entry not in ("", "-"):
                     real = float(entry)
                     imag = float(self.w.stack.X)
                 else:
                     real = float(self.w.stack.X)
                     imag = float(self.w.stack.Y)
                 self._cm_pending_input(complex(real, imag))
                 return True
             return False  # deja pasar ENTER y dígitos al stack normal

        if key_id in ("tecla41", "tecla84"):
            if typing and entry not in ("", "-"):
                value = float(entry)
            elif self._pending in ("SSS", "SAS", "ASA", "SAA", "SSA"):
                value = float(self.w.stack.X)
            else:
                value = 0.0
            self._pending_input(value)
            return True
        return False

    def _pending_input(self, value):
        if self._pending == "MATRIX":
            self.matrix_input(value)
        elif self._pending == "MVIEW":
            self._mview_input(value)
        elif self._pending == "MDEL":
            self._mdel_input(value)
        elif self._pending == "MEDIT":
            self._medit_input(value)
        elif self._pending == "MDET":
            self._mdet_input(value)
        elif self._pending == "MINV":
            self._minv_input(value)
        elif self._pending == "MADD_A":
            self._madd_a_input(value)
        elif self._pending == "MADD_B":
            self._madd_b_input(value)
        elif self._pending == "MSUB_A":
            self._msub_a_input(value)
        elif self._pending == "MSUB_B":
            self._msub_b_input(value)
        elif self._pending == "MMUL_A":
            self._mmul_a_input(value)
        elif self._pending == "MMUL_B":
            self._mmul_b_input(value)
        elif self._pending == "MTRN":
            self._mtrn_input(value)
        elif self._pending == "MSOLVE_A":
            self._msolve_a_input(value)
        elif self._pending == "MSOLVE_B":
            self._msolve_b_input(value)
        elif self._pending == "SIMEQ":
            self._simeq_input(value)
        elif self._pending == "MSTO_M":
            self._msto_m_input(value)
        elif self._pending == "MSTO_R":
            self._msto_r_input(value)
        elif self._pending == "MRCL":
            self._mrcl_input(value)
        elif self._pending == "SSS":
            self._sss_input(value)
        elif self._pending == "SAA":
            self._saa_input(value)
        elif self._pending == "ASA":
            self._asa_input(value)
        elif self._pending == "SAS":
            self._sas_input(value)
        elif self._pending == "SSA":
            self._ssa_input(value)
        elif self._pending == "VCOL_M":
            self._vcol_m_input(value)
        elif self._pending == "VCOL_C":
            self._vcol_c_input(value)
        elif self._pending == "VMAT":
            self._vmat_input(value)
        elif self._pending == "PVT":
            self._pvt_input(value)
        elif self._pending == "TRANS_X0":
            self._trans_input(value)
        elif self._pending == "TRANS_Y0":
            self._trans_input(value)
        elif self._pending == "TRANS_A":
            self._trans_input(value)
        elif self._pending == "TRANS_X":
            self._trans_input(value)
        elif self._pending == "TRANS_Y":
            self._trans_input(value)
        elif self._pending in ("POLY_N", "POLY_A"):
            self._poly_input(value)
        elif self._pending in ("ROOTS_A", "ROOTS_B"):
            self._roots_input(value)
        elif self._pending in ("SOLVE_A", "SOLVE_B"):
            self._solve_input(value)
        elif self._pending.startswith("CM"):
            self._cm_pending_input(value)

    # =====================================================
    # MATRIX
    # =====================================================

    def start_matrix(self):
        self.matrix_state = {"n": None, "step": 0, "values": []}
        self._pending = "MATRIX"
        self.w._set_display("N?")

    def matrix_next(self):
        st = self.matrix_state
        n = st["n"]
        step = st["step"]
        if step >= n * n:
            self.matrix_finish()
            return
        i = step // n + 1
        j = step % n + 1
        self.w._set_display(f"a{i}{j}?")

    def matrix_input(self, value):
        st = self.matrix_state
        if st["n"] is None:
            n = int(value)
            if n < 1 or n > 14:
                print("MATRIX: N debe estar entre 1 y 14")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
            st["n"] = n
            st["step"] = 0
            self.matrix_next()
            return
        st["values"].append(value)
        st["step"] += 1
        if st["step"] >= st["n"] * st["n"]:
            self.matrix_finish()
            return
        self.matrix_next()

    def matrix_finish(self):
        from core.matrix import Matrix
        st = self.matrix_state
        n = st["n"]
        values = st["values"]
        data = []
        idx = 0
        for i in range(n):
            row = []
            for j in range(n):
                row.append(values[idx])
                idx += 1
            data.append(row)
        name = f"M{self.matrix_counter}"
        self.matrix_counter += 1
        m = Matrix(n, n, data, name=name)
        self.matrices[name] = m
        print(f"MATRIX: creada {name} ({n}x{n})")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    # =====================================================
    # FASE 4: MLIST, MVIEW, MDEL, MEDIT
    # =====================================================

    def mlist(self):
        if not self.matrices and not self.matrix_regs:
            print("MLIST: no hay matrices")
            return
        print("MLIST:")
        for name, m in self.matrices.items():
            print(f"  {name} ({m.rows}x{m.cols}) = {m.to_list()}")
        if self.matrix_regs:
            for reg in sorted(self.matrix_regs.keys()):
                name = self.matrix_regs[reg]
                if name in self.matrices:
                    print(f"  reg {reg:02d} → {name}")
                else:
                    print(f"  reg {reg:02d} → {name} (borrada)")

    def mview(self):
        self._pending = "MVIEW"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _mview_input(self, value):
        n = int(value)
        name = f"M{n}"
        if name not in self.matrices:
            print(f"MVIEW: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        m = self.matrices[name]
        if m.rows != 2 or m.cols != 2:
            print(f"MVIEW: {name} es {m.rows}x{m.cols}, solo 2x2 soportado")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.w.stack.X = m.get(0, 0)
        self.w.stack.Y = m.get(0, 1)
        self.w.stack.Z = m.get(1, 0)
        self.w.stack.T = m.get(1, 1)
        print(f"MVIEW: {name} cargada en stack")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    def mdel(self):
        self._pending = "MDEL"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _mdel_input(self, value):
        n = int(value)
        name = f"M{n}"
        if name not in self.matrices:
            print(f"MDEL: {name} no existe")
        else:
            del self.matrices[name]
            print(f"MDEL: {name} borrada")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    def medit(self):
        self._pending = "MEDIT"
        self.matrix_state = {"m": None, "i": None, "j": None}
        self.w._set_display("M?")

    def _medit_input(self, value):
        st = self.matrix_state
        if st["m"] is None:
            n = int(value)
            name = f"M{n}"
            if name not in self.matrices:
                print(f"MEDIT: {name} no existe")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
            st["m"] = name
            self.w._set_display("i?")
            return
        if st["i"] is None:
            st["i"] = int(value)
            self.w._set_display("j?")
            return
        if st["j"] is None:
            st["j"] = int(value)
            self.w._set_display("v?")
            return
        m = self.matrices[st["m"]]
        i, j = st["i"], st["j"]
        if i < 0 or i >= m.rows or j < 0 or j >= m.cols:
            print(f"MEDIT: ({i},{j}) fuera de rango para {st['m']}")
        else:
            m.set(i, j, value)
            print(f"MEDIT: {st['m']}[{i},{j}] = {value}")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    # =====================================================
    # FASE 6: MDET, MINV, MADD, MSUB, MMUL, MTRN
    # =====================================================

    def _next_matrix_name(self):
        while f"M{self.matrix_counter}" in self.matrices:
            self.matrix_counter += 1
        name = f"M{self.matrix_counter}"
        self.matrix_counter += 1
        return name

    def mdet(self):
        self._pending = "MDET"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _mdet_input(self, value):
        n = int(value)
        name = f"M{n}"
        if name not in self.matrices:
            print(f"MDET: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("MDET: MathBridge no disponible")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        A = self.matrices[name]
        self.w.stack.X = bridge.det(A)
        print(f"MDET: {name} ({A.rows}x{A.cols}) = {self.w.stack.X}")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    # -------- MINV --------

    def minv(self):
        self._pending = "MINV"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _minv_input(self, value):
        n = int(value)
        name = f"M{n}"
        if name not in self.matrices:
            print(f"MINV: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("MINV: MathBridge no disponible")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        A = self.matrices[name]
        inv_name = self._next_matrix_name()
        inv = bridge.inv(A, name=inv_name)
        if inv is None:
            self.matrix_counter -= 1
            print(f"MINV: {name} singular")
            if A.rows == 2 and A.cols == 2:
                self.w.stack.X = float("nan")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        if A.rows == 2 and A.cols == 2:
            self.matrix_counter -= 1
            self.w.stack.X = float(inv.get(0, 0))
            self.w.stack.Y = float(inv.get(0, 1))
            self.w.stack.Z = float(inv.get(1, 0))
            self.w.stack.T = float(inv.get(1, 1))
            # FIX bug #3: NO poner _pending = None después de _start_output.
            self._start_output(
                labels=["a11", "a12", "a21", "a22"],
                values=[float(inv.get(0, 0)), float(inv.get(0, 1)),
                        float(inv.get(1, 0)), float(inv.get(1, 1))],
            )
            self.matrix_state = {}
            self.w.refresh()
            return
        else:
            self.matrices[inv_name] = inv
            print(f"MINV: {name} ({A.rows}x{A.cols}) → {inv_name}")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    # -------- MADD / MSUB / MMUL --------

    def madd(self):
        self._pending = "MADD_A"
        self.matrix_state = {"a": None}
        self.w._set_display("A?")

    def _madd_a_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"MADD: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrix_state["a"] = name
        self._pending = "MADD_B"
        self.w._set_display("B?")

    def msub(self):
        self._pending = "MSUB_A"
        self.matrix_state = {"a": None}
        self.w._set_display("A?")

    def _msub_a_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"MSUB: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrix_state["a"] = name
        self._pending = "MSUB_B"
        self.w._set_display("B?")

    def mmul(self):
        self._pending = "MMUL_A"
        self.matrix_state = {"a": None}
        self.w._set_display("A?")

    def _mmul_a_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"MMUL: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrix_state["a"] = name
        self._pending = "MMUL_B"
        self.w._set_display("B?")

    def _binary_matrix_op(self, op_name, value, fn):
        a_name = self.matrix_state.get("a")
        b_name = f"M{int(value)}"
        if b_name not in self.matrices:
            print(f"{op_name}: {b_name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        A = self.matrices[a_name]
        B = self.matrices[b_name]
        if op_name in ("MADD", "MSUB"):
            if A.rows != B.rows or A.cols != B.cols:
                print(f"{op_name}: dimensiones incompatibles {A.rows}x{A.cols} vs {B.rows}x{B.cols}")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
        elif op_name == "MMUL":
            if A.cols != B.rows:
                print(f"{op_name}: {A.rows}x{A.cols} × {B.rows}x{B.cols} incompatible")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
        out_name = self._next_matrix_name()
        result = fn(A, B, out_name)
        if result is None:
            self.matrix_counter -= 1
            print(f"{op_name}: operación falló")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrices[out_name] = result
        print(f"{op_name}: {a_name} y {b_name} → {out_name}")
        labels = []
        values = []
        for i in range(result.rows):
            for j in range(result.cols):
                labels.append(f"a{i+1}{j+1}")
                values.append(float(result.get(i, j)))
        # FIX bug #3: _start_output deja _pending="OUTPUT". No pisarlo.
        self._start_output(labels=labels, values=values)
        self.matrix_state = {}
        self.w.refresh()

    # -------- MTRN --------

    def mtrn(self):
        self._pending = "MTRN"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _mtrn_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"MTRN: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("MTRN: MathBridge no disponible")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        A = self.matrices[name]
        out_name = self._next_matrix_name()
        result = bridge.transpose(A, name=out_name)
        if result is None:
            self.matrix_counter -= 1
            print(f"MTRN: operación falló")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrices[out_name] = result
        print(f"MTRN: {name} ({A.rows}x{A.cols}) → {out_name}")
        labels = []
        values = []
        for i in range(result.rows):
            for j in range(result.cols):
                labels.append(f"a{i+1}{j+1}")
                values.append(float(result.get(i, j)))
        # FIX bug #3
        self._start_output(labels=labels, values=values)
        self.matrix_state = {}
        self.w.refresh()

    # -------- Helpers bridge (únicas definiciones) --------

    def _madd_b_input(self, value):
        self._binary_matrix_op("MADD", value, lambda A, B, name: self._bridge_add(A, B, name=name))

    def _msub_b_input(self, value):
        self._binary_matrix_op("MSUB", value, lambda A, B, name: self._bridge_sub(A, B, name=name))

    def _mmul_b_input(self, value):
        self._binary_matrix_op("MMUL", value, lambda A, B, name: self._bridge_mul(A, B, name=name))

    def _bridge_add(self, A, B, name="M0"):
        bridge = self.math_bridge()
        return bridge.add(A, B, name=name) if bridge else None

    def _bridge_sub(self, A, B, name="M0"):
        bridge = self.math_bridge()
        return bridge.sub(A, B, name=name) if bridge else None

    def _bridge_mul(self, A, B, name="M0"):
        bridge = self.math_bridge()
        return bridge.mul(A, B, name=name) if bridge else None

    # =====================================================
    # FASE 7: MSOLVE, SIMEQ
    # =====================================================

    def msolve(self):
        self._pending = "MSOLVE_A"
        self.matrix_state = {"a": None}
        self.w._set_display("A?")

    def _msolve_a_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"MSOLVE: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrix_state["a"] = name
        self._pending = "MSOLVE_B"
        self.w._set_display("b?")

    def _msolve_b_input(self, value):
        a_name = self.matrix_state.get("a")
        b_name = f"M{int(value)}"
        if b_name not in self.matrices:
            print(f"MSOLVE: {b_name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        A = self.matrices[a_name]
        b = self.matrices[b_name]
        if A.rows != b.rows:
            print(f"MSOLVE: A es {A.rows}x{A.cols}, b es {b.rows}x{b.cols}, incompatible")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("MSOLVE: MathBridge no disponible")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        import numpy as np
        try:
            A_np = bridge.matrix_to_numpy(A)
            b_np = bridge.matrix_to_numpy(b).flatten()
            x = np.linalg.solve(A_np, b_np)
        except np.linalg.LinAlgError:
            print(f"MSOLVE: {a_name} singular, NO SOLUTION")
            self.w.stack.X = float("nan")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        except Exception as e:
            print(f"MSOLVE: {e}")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        n = len(x)
        if n <= 4:
            self.w.stack.X = float(x[0]) if n >= 1 else 0.0
            self.w.stack.Y = float(x[1]) if n >= 2 else 0.0
            self.w.stack.Z = float(x[2]) if n >= 3 else 0.0
            self.w.stack.T = float(x[3]) if n >= 4 else 0.0
            labels = [f"X{i+1}" for i in range(n)]
            values = [float(x[i]) for i in range(n)]
            # FIX bug #3
            self._start_output(labels=labels, values=values)
            self.matrix_state = {}
            self.w.refresh()
            return
        else:
            from core.matrix import Matrix
            data = [[float(v)] for v in x]
            out_name = self._next_matrix_name()
            self.matrices[out_name] = Matrix(n, 1, data, name=out_name)
            print(f"MSOLVE: {a_name} × x = {b_name} → x = {out_name} (N={n})")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    # -------- SIMEQ --------

    def simeq(self):
        self._pending = "SIMEQ"
        self.matrix_state = {
            "n": None,
            "step": 0,
            "a_values": [],
            "b_values": [],
        }
        self.w._set_display("N?")

    def _simeq_input(self, value):
        st = self.matrix_state
        n = st["n"]

        if n is None:
            n_int = int(value)
            if n_int < 1 or n_int > 14:
                print(f"SIMEQ: N={n_int} fuera de rango (1..14)")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
            st["n"] = n_int
            st["step"] = 0
            self.w._set_display("a11?")
            return

        if st["step"] < n * n:
            st["a_values"].append(value)
            st["step"] += 1
            if st["step"] < n * n:
                i = st["step"] // n + 1
                j = st["step"] % n + 1
                self.w._set_display(f"a{i}{j}?")
            else:
                self.w._set_display("b1?")
            return

        b_index = st["step"] - n * n + 1
        st["b_values"].append(value)
        st["step"] += 1
        if st["step"] < n * n + n:
            self.w._set_display(f"b{b_index + 1}?")
            return

        self._solve_simeq()

    def _solve_simeq(self):
        st = self.matrix_state
        n = st["n"]
        a_vals = st["a_values"]
        b_vals = st["b_values"]

        from core.matrix import Matrix
        a_data = []
        idx = 0
        for i in range(n):
            row = []
            for j in range(n):
                row.append(a_vals[idx])
                idx += 1
            a_data.append(row)
        A = Matrix(n, n, a_data, name="M0")
        b_data = [[v] for v in b_vals]
        b = Matrix(n, 1, b_data, name="M1")
        self.matrices["M0"] = A
        self.matrices["M1"] = b
        while f"M{self.matrix_counter}" in self.matrices:
            self.matrix_counter += 1

        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            print("SIMEQ: MathBridge no disponible")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        import numpy as np
        try:
            A_np = bridge.matrix_to_numpy(A)
            b_np = bridge.matrix_to_numpy(b).flatten()
            x = np.linalg.solve(A_np, b_np)
        except np.linalg.LinAlgError:
            print("SIMEQ: NO SOLUTION (matriz singular)")
            self.w.stack.X = float("nan")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        except Exception as e:
            print(f"SIMEQ: {e}")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return

        if n <= 4:
            self.w.stack.X = float(x[0]) if n >= 1 else 0.0
            self.w.stack.Y = float(x[1]) if n >= 2 else 0.0
            self.w.stack.Z = float(x[2]) if n >= 3 else 0.0
            self.w.stack.T = float(x[3]) if n >= 4 else 0.0
            labels = [f"X{i+1}" for i in range(n)]
            values = [float(x[i]) for i in range(n)]
            # FIX bug #3
            self._start_output(labels=labels, values=values)
            self.matrix_state = {}
            self.w.refresh()
            return
        else:
            data = [[float(v)] for v in x]
            out_name = self._next_matrix_name()
            self.matrices[out_name] = Matrix(n, 1, data, name=out_name)
            print(f"SIMEQ: x = {out_name} (N={n})")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    # =====================================================
    # FASE 5: MSTO, MRCL
    # =====================================================

    def msto(self):
        self._pending = "MSTO_M"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _msto_m_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"MSTO: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrix_state["m"] = name
        self._pending = "MSTO_R"
        self.w._set_display("r?")

    def _msto_r_input(self, value):
        name = self.matrix_state.get("m")
        reg = int(value)
        self.matrix_regs[reg] = name
        print(f"MSTO: reg {reg:02d} → {name}")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    def mrcl(self):
        self._pending = "MRCL"
        self.matrix_state = {"r": None}
        self.w._set_display("r?")

    def _mrcl_input(self, value):
        reg = int(value)
        if reg not in self.matrix_regs:
            print(f"MRCL: reg {reg:02d} vacío")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        name = self.matrix_regs[reg]
        if name not in self.matrices:
            print(f"MRCL: reg {reg:02d} → {name}, pero {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        m = self.matrices[name]
        if m.rows != 2 or m.cols != 2:
            print(f"MRCL: reg {reg:02d} → {name} ({m.rows}x{m.cols}), solo 2x2 soportado")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.w.stack.X = float(m.get(0, 0))
        self.w.stack.Y = float(m.get(0, 1))
        self.w.stack.Z = float(m.get(1, 0))
        self.w.stack.T = float(m.get(1, 1))
        print(f"MRCL: reg {reg:02d} → {name} cargada en stack")
        # FIX bug #3
        self._start_output(
            labels=["a11", "a12", "a21", "a22"],
            values=[float(m.get(0, 0)), float(m.get(0, 1)),
                    float(m.get(1, 0)), float(m.get(1, 1))],
        )
        self.matrix_state = {}
        self.w.refresh()

    # =====================================================
    # FASE 10a: HIPERBÓLICAS
    # =====================================================

    def _read_x(self):
        if self.w.typing and self.w.entry not in ("", "-"):
            try:
                return float(self.w.entry)
            except ValueError:
                return 0.0
        return self.w.stack.X

    def _write_x(self, value):
        self.w.stack.lastx = self.w.stack.X
        self.w.stack.X = value
        self.w.entry = ""
        self.w.typing = False
        self.w.refresh()

    def sinh(self):
        x = self._read_x()
        self._write_x(math.sinh(x))

    def cosh(self):
        x = self._read_x()
        self._write_x(math.cosh(x))

    def tanh(self):
        x = self._read_x()
        self._write_x(math.tanh(x))

    def asinh(self):
        x = self._read_x()
        self._write_x(math.asinh(x))

    def acosh(self):
        x = self._read_x()
        if x < 1:
            self._write_x(float("nan"))
            return
        self._write_x(math.acosh(x))

    def atanh(self):
        x = self._read_x()
        if abs(x) >= 1:
            self._write_x(float("nan"))
            return
        self._write_x(math.atanh(x))

    # =====================================================
    # FASE 10b: COMPLEJOS
    # =====================================================

    def _read_x_y(self):
        if self.w.typing and self.w.entry not in ("", "-"):
            try:
                im = float(self.w.entry)
            except ValueError:
                im = 0.0
        else:
            im = self.w.stack.X
        re = self.w.stack.Y
        return re, im

    def cin(self):
        """Carga complejo desde la pila al registro interno.
        Convención HP-41C: Y=imag, X=real.
        """
        re = float(self.w.stack.X)  # X es la parte real
        im = float(self.w.stack.Y)  # Y es la parte imaginaria
        self.cplx_z = (re, im)
        self.w.entry = ""
        self.w.typing = False
        self.w.refresh()

    def cview(self):
        """Muestra el complejo interno en la pila.
        Convención HP-41C: X=real, Y=imag.
        """
        re, im = self.cplx_z
        self.w.stack.X = re  # X es la parte real
        self.w.stack.Y = im  # Y es la parte imaginaria
        print(f"CVIEW: X = {re}, Y = {im}")
        self.w.refresh()


    def cadd(self):
        """Suma dos complejos de la pila RPN: (T+Zi) + (Y+Xi)."""
        self.dispatch_binary_complex("C+", lambda z, t: z + t)

    def csub(self):
        """Resta dos complejos de la pila RPN: (T+Zi) - (Y+Xi)."""
        self.dispatch_binary_complex("C-", lambda z, t: z - t)

    def cmul(self):
        """Multiplica dos complejos de la pila RPN: (T+Zi) * (Y+Xi)."""
        self.dispatch_binary_complex("C*", lambda z, t: z * t)

    def cdiv(self):
        """Divide dos complejos de la pila RPN: (T+Zi) / (Y+Xi)."""
        self.dispatch_binary_complex("C/", lambda z, t: z / t)

    def cinv(self):
        """Inverso multiplicativo: 1/z. Lee complejo de Y=imag, X=real."""
        self.dispatch_complex("CINV", lambda z: 1 / z)

    def magz(self):
        """Magnitud (módulo): |z|. Devuelve real en X.

        Presentación U/V: solo U (es un real, no un complejo).
        """
        try:
            re, im = self._require_z_args()
            z = complex(re, im)
            result = abs(z)
            # I1: SIEMPRE a la pila
            self.w.stack.lastx = self.w.stack.X
            self.w.stack.X = result
            self.w.entry = ""
            self.w.typing = False
            self.w.refresh()
            # Presentación U/V: solo U (I4: después del refresh)
            if self._uv_mode():
                self.w.registers[0] = result
                self._print_complex("MAGZ", (result, 0.0))
                self._start_output(labels=["U"], values=[result])
        except ComplexArgError:
            self._error_z_arg()

    # =====================================================
    # HELPERS COMPLEJOS
    # =====================================================

    def _complex(self, z):
        return complex(z[0], z[1])

    def _from_complex(self, c):
        return (c.real, c.imag)

    def _print_complex(self, name, z):
        re, im = z
        if math.isnan(re) or math.isnan(im):
            print(f"{name}: z = nan")
            return
        sign = "+" if im >= 0 else "-"
        print(f"{name}: z = {re} {sign} {abs(im)}i")

    def _emit_complex(self, name, z):
        """Log a consola + inicio de secuencia R/S con RE/IM."""
        self._print_complex(name, z)
        self._start_output(
            labels=["RE", "IM"],
            values=[z[0], z[1]],
        )

    def _read_complex_from_uv(self):
        """Lee un número complejo desde los registros R00 (U=Real) y R01 (V=Imag).

        Returns:
            tuple: (real, imag)
        """
        re = float(self.w.registers.get(0, 0.0))
        im = float(self.w.registers.get(1, 0.0))
        return (re, im)

    def _uv_mode(self) -> bool:
        """Contrato Math Pac: True ⇔ teclado (XEQ directo) y flag 9 OFF."""
        return not self._is_program_mode() and not self._complex_mode()

    def _emit_complex_to_uv(self, z):
        """Escribe R00 (U=real) y R01 (V=imag). Devuelve (re, im)."""
        if isinstance(z, complex):
            re, im = z.real, z.imag
        else:
            re, im = float(z[0]), float(z[1])
        self.w.registers[0] = re
        self.w.registers[1] = im
        return re, im

    # Alias semántico (binarias). Misma mecánica.
    def _emit_binary_complex_to_uv(self, z):
        return self._emit_complex_to_uv(z)

    def _present_uv(self, name, z):
        """Presentación U/V estilo Math Pac.
        Contrato:
        - Solo se activa en teclado + flag 9 OFF (I2/I3)
        - Debe llamarse DESPUÉS de emitir a la pila (I4)
        - Es lo último que toca el display (I4)
        """
        if not self._uv_mode():
            return
        re, im = self._emit_complex_to_uv(z)
        self.cplx_z = (re, im)
        self._print_complex(name, (re, im))
        self._start_output(labels=["U", "V"], values=[re, im])

    # =====================================================
    # FASE 10c: COMPLEJOS AVANZADOS
    # =====================================================

    def zn(self):
        """Potencia compleja: z^n. Lee complejo de Z=imag, Y=real y n de X."""
        n = int(self.w.stack.X)
        # Leer complejo de la pila: Z=imag, Y=real
        y = self.w.stack.Y  # real
        z_imag = self.w.stack.Z  # imaginaria
        if not self._is_number(y) or not self._is_number(z_imag):
            self._error_z_arg()
            return
        z = complex(float(y), float(z_imag))

        if z == 0:
            if n > 0:
                result = (0.0, 0.0)
            elif n == 0:
                result = (1.0, 0.0)
            else:
                result = (float("nan"), float("nan"))
        else:
            try:
                result_complex = cmath.exp(n * cmath.log(z))
                result = (result_complex.real, result_complex.imag)
            except Exception as e:
                print(f"ZN: {e}")
                result = (float("nan"), float("nan"))

        self._emit_complex_to_stack(result)
        self._present_uv("ZN", result)

    def z1n(self):
        """Raíz n-ésima: z^(1/n). Lee complejo de Z=imag, Y=real y n de X."""
        n = int(self.w.stack.X)
        if n <= 0:
            print("Z1/N: n debe ser positivo")
            self._emit_complex_to_stack((float("nan"), float("nan")))
            return
        # Leer complejo de la pila: Z=imag, Y=real
        y = self.w.stack.Y  # real
        z_imag = self.w.stack.Z  # imaginaria
        if not self._is_number(y) or not self._is_number(z_imag):
            self._error_z_arg()
            return
        z = complex(float(y), float(z_imag))

        r = abs(z)
        theta = cmath.phase(z)
        roots = []
        for k in range(n):
            root = r ** (1.0 / n) * cmath.exp(1j * (theta + 2 * math.pi * k) / n)
            roots.append(root)
        result = roots[0]
        self._emit_complex_to_stack((result.real, result.imag))
        if self._uv_mode():
            labels = []
            values = []
            for i, root in enumerate(roots, start=1):
                re, im = self._emit_complex_to_uv((root.real, root.imag))
                self._print_complex(f"Z1/N (raíz {i})", (re, im))
                labels.extend(["U", "V"])
                values.extend([re, im])
            self.cplx_z = (values[0], values[1])
            self._start_output(labels=labels, values=values)
        else:
            self._print_complex("Z1/N (raíz 1)", (result.real, result.imag))
            for i, root in enumerate(roots[1:], start=2):
                sign = "+" if root.imag >= 0 else "-"
                print(f"  raíz {i}: {root.real} {sign} {abs(root.imag)}i")

    def ez(self):
        """Exponencial compleja: e^z. Lee complejo de Y=imag, X=real."""
        self.dispatch_complex("EZ", cmath.exp)

    def lnz(self):
        """Logaritmo natural complejo: ln(z). Lee complejo de Y=imag, X=real."""
        def safe_log(z):
            if z == 0:
                raise ValueError("log(0) indefinido")
            return cmath.log(z)
        self.dispatch_complex("LNZ", safe_log)

    def az(self):
        """Potencia con base real: a^z. Lee complejo de Z=imag, Y=real y base a de X."""
        a = self.w.stack.X  # base real
        if a <= 0:
            print(f"AZ: base {a} <= 0, no permitida → nan")
            self._emit_complex_to_stack((float("nan"), float("nan")))
            return
        # Leer complejo de la pila: Z=imag, Y=real
        y = self.w.stack.Y  # real
        z_imag = self.w.stack.Z  # imaginaria
        if not self._is_number(y) or not self._is_number(z_imag):
            self._error_z_arg()
            return
        z = complex(float(y), float(z_imag))

        try:
            result = cmath.exp(z * cmath.log(a))
            self._emit_complex_to_stack((result.real, result.imag))
            self._present_uv("AZ", (result.real, result.imag))
        except Exception as e:
            print(f"AZ: {e}")
            self._emit_complex_to_stack((float("nan"), float("nan")))

    def logz(self):
        """Logaritmo en base a: log_a(z). Lee complejo de Z=imag, Y=real y base a de X."""
        a = self.w.stack.X  # base real
        if a <= 0 or a == 1:
            print(f"LOGZ: base {a} inválida (a > 0, a ≠ 1) → nan")
            self._emit_complex_to_stack((float("nan"), float("nan")))
            return
        # Leer complejo de la pila: Z=imag, Y=real
        y = self.w.stack.Y  # real
        z_imag = self.w.stack.Z  # imaginaria
        if not self._is_number(y) or not self._is_number(z_imag):
            self._error_z_arg()
            return
        z = complex(float(y), float(z_imag))

        if z == 0:
            print("LOGZ: z = 0 → nan")
            self._emit_complex_to_stack((float("nan"), float("nan")))
            return

        try:
            result = cmath.log(z) / cmath.log(a)
            self._emit_complex_to_stack((result.real, result.imag))
            self._present_uv("LOGZ", (result.real, result.imag))
        except Exception as e:
            print(f"LOGZ: {e}")
            self._emit_complex_to_stack((float("nan"), float("nan")))

    def zw(self):
        """Potencia compleja: z^w. Usa pila RPN pura."""
        def safe_zw(z, w):
            if z == 0:
                if w.imag == 0 and w.real > 0:
                    return complex(0, 0)
                else:
                    return complex(float("nan"), float("nan"))
            return cmath.exp(w * cmath.log(z))
        self.dispatch_binary_complex("ZW", safe_zw)

    def z1w(self):
        """Raíz compleja: z^(1/w). Usa pila RPN pura."""
        def safe_z1w(z, w):
            if z == 0 or w == 0:
                raise ValueError("z = 0 o w = 0")
            return cmath.exp(cmath.log(z) / w)
        self.dispatch_binary_complex("Z1/W", safe_z1w)

    def sinz(self):
        """Seno complejo: sin(z). Lee complejo de Y=imag, X=real."""
        self.dispatch_complex("SINZ", cmath.sin)

    def cosz(self):
        """Coseno complejo: cos(z). Lee complejo de Y=imag, X=real."""
        self.dispatch_complex("COSZ", cmath.cos)

    def tanz(self):
        """Tangente compleja: tan(z). Lee complejo de Y=imag, X=real."""
        self.dispatch_complex("TANZ", cmath.tan)

    # =====================================================
    # FASE 10d: TRIÁNGULOS
    # =====================================================

    def _tri_to_rad(self, ang: float) -> float:
        mode = getattr(self.w, "angle_mode", "DEG")
        if mode == "RAD":
            return float(ang)
        if mode == "GRAD":
            return float(ang) * math.pi / 200.0
        return math.radians(ang)

    def _tri_from_rad(self, rad: float) -> float:
        mode = getattr(self.w, "angle_mode", "DEG")
        if mode == "RAD":
            return float(rad)
        if mode == "GRAD":
            return float(rad) * 200.0 / math.pi
        return math.degrees(rad)

    def _tri_pi(self) -> float:
        mode = getattr(self.w, "angle_mode", "DEG")
        if mode == "RAD":
            return math.pi
        if mode == "GRAD":
            return 200.0
        return 180.0

    def _tri_finish(self, s1, a1, s2, a2, s3, a3, area):
        self.w.stack.X = s1
        self.w.stack.Y = a1
        self.w.stack.Z = s2
        self.w.stack.T = area
        self._start_output(
            labels=["S1", "A1", "S2", "A2", "S3", "A3", "AREA"],
            values=[s1, a1, s2, a2, s3, a3, area],
        )
        self.matrix_state = {}

    def _tri_fail(self, msg: str):
        print(msg)
        self.w.stack.X = float("nan")
        self._pending = None
        self.matrix_state = {}
        self.w.refresh()

    def sss(self):
        self._pending = "SSS"
        self.matrix_state = {"step": 0, "s1": None, "s2": None, "s3": None}
        self.w._set_display("S1?")

    def _sss_input(self, value):
        st = self.matrix_state
        if st["step"] == 0:
            st["s1"] = value
            st["step"] = 1
            self.w._set_display("S2?")
            return
        if st["step"] == 1:
            st["s2"] = value
            st["step"] = 2
            self.w._set_display("S3?")
            return
        st["s3"] = value
        self._sss_solve()

    def _sss_solve(self):
        st = self.matrix_state
        s1, s2, s3 = st["s1"], st["s2"], st["s3"]
        if s1 <= 0 or s2 <= 0 or s3 <= 0 or s1 + s2 <= s3 or s1 + s3 <= s2 or s2 + s3 <= s1:
            self._tri_fail("SSS: lados no forman tri?ngulo -> nan")
            return
        c1 = max(-1.0, min(1.0, (s1*s1 + s2*s2 - s3*s3) / (2*s1*s2)))
        c2 = max(-1.0, min(1.0, (s2*s2 + s3*s3 - s1*s1) / (2*s2*s3)))
        a1 = self._tri_from_rad(math.acos(c1))
        a2 = self._tri_from_rad(math.acos(c2))
        a3 = self._tri_pi() - a1 - a2
        p = (s1 + s2 + s3) / 2.0
        area = math.sqrt(max(0.0, p * (p - s1) * (p - s2) * (p - s3)))
        self._tri_finish(s1, a1, s2, a2, s3, a3, area)

    def saa(self):
        self._pending = "SAA"
        self.matrix_state = {"step": 0, "a1": None, "a2": None, "s3": None}
        self.w._set_display("A1?")

    def _saa_input(self, value):
        st = self.matrix_state
        if st["step"] == 0:
            st["a1"] = value
            st["step"] = 1
            self.w._set_display("A2?")
            return
        if st["step"] == 1:
            st["a2"] = value
            st["step"] = 2
            self.w._set_display("S3?")
            return
        st["s3"] = value
        self._saa_solve()

    def _saa_solve(self):
        st = self.matrix_state
        a1, a2, s3 = st["a1"], st["a2"], st["s3"]
        a3 = self._tri_pi() - a1 - a2
        if a1 <= 0 or a2 <= 0 or a3 <= 0 or s3 <= 0:
            self._tri_fail("SAA: ?ngulos o lado inv?lidos -> nan")
            return
        a1r, a2r, a3r = self._tri_to_rad(a1), self._tri_to_rad(a2), self._tri_to_rad(a3)
        s1 = s3 * math.sin(a2r) / math.sin(a1r)
        s2 = s3 * math.sin(a3r) / math.sin(a1r)
        area = 0.5 * s1 * s2 * math.sin(a1r)
        self._tri_finish(s1, a1, s2, a2, s3, a3, area)

    def asa(self):
        self._pending = "ASA"
        self.matrix_state = {"step": 0, "a1": None, "s2": None, "a2": None}
        self.w._set_display("A1?")

    def _asa_input(self, value):
        st = self.matrix_state
        if st["step"] == 0:
            st["a1"] = value
            st["step"] = 1
            self.w._set_display("S2?")
            return
        if st["step"] == 1:
            st["s2"] = value
            st["step"] = 2
            self.w._set_display("A2?")
            return
        st["a2"] = value
        self._asa_solve()

    def _asa_solve(self):
        st = self.matrix_state
        a1, s2, a2 = st["a1"], st["s2"], st["a2"]
        a3 = self._tri_pi() - a1 - a2
        if a1 <= 0 or a2 <= 0 or a3 <= 0 or s2 <= 0:
            self._tri_fail("ASA: ?ngulos o lado inv?lidos -> nan")
            return
        a1r, a2r, a3r = self._tri_to_rad(a1), self._tri_to_rad(a2), self._tri_to_rad(a3)
        s1 = s2 * math.sin(a2r) / math.sin(a3r)
        s3 = s2 * math.sin(a1r) / math.sin(a3r)
        area = 0.5 * s1 * s2 * math.sin(a1r)
        self._tri_finish(s1, a1, s2, a2, s3, a3, area)

    def sas(self):
        self._pending = "SAS"
        self.matrix_state = {"step": 0, "s1": None, "a1": None, "s2": None}
        self.w._set_display("S1?")

    def _sas_input(self, value):
        st = self.matrix_state
        if st["step"] == 0:
            st["s1"] = value
            st["step"] = 1
            self.w._set_display("A1?")
            return
        if st["step"] == 1:
            st["a1"] = value
            st["step"] = 2
            self.w._set_display("S2?")
            return
        st["s2"] = value
        self._sas_solve()

    def _sas_solve(self):
        st = self.matrix_state
        s1, a1, s2 = st["s1"], st["a1"], st["s2"]
        if s1 <= 0 or s2 <= 0 or a1 <= 0 or a1 >= self._tri_pi():
            self._tri_fail("SAS: datos inv?lidos -> nan")
            return
        a1r = self._tri_to_rad(a1)
        s3 = math.sqrt(s1*s1 + s2*s2 - 2*s1*s2*math.cos(a1r))
        c2 = max(-1.0, min(1.0, (s2*s2 + s3*s3 - s1*s1) / (2*s2*s3)))
        a2 = self._tri_from_rad(math.acos(c2))
        a3 = self._tri_pi() - a1 - a2
        area = 0.5 * s1 * s2 * math.sin(a1r)
        self._tri_finish(s1, a1, s2, a2, s3, a3, area)

    def ssa(self):
        self._pending = "SSA"
        self.matrix_state = {"step": 0, "s1": None, "s2": None, "a2": None}
        self.w._set_display("S1?")

    def _ssa_input(self, value):
        st = self.matrix_state
        if st["step"] == 0:
            st["s1"] = value
            st["step"] = 1
            self.w._set_display("S2?")
            return
        if st["step"] == 1:
            st["s2"] = value
            st["step"] = 2
            self.w._set_display("A2?")
            return
        st["a2"] = value
        self._ssa_solve()

    def _ssa_solve(self):
        st = self.matrix_state
        s1, s2, a2 = st["s1"], st["s2"], st["a2"]
        if s1 <= 0 or s2 <= 0 or a2 <= 0 or a2 >= self._tri_pi():
            self._tri_fail("SSA: datos inv?lidos -> nan")
            return
        a2r = self._tri_to_rad(a2)
        sin_a3 = s2 * math.sin(a2r) / s1
        if abs(sin_a3) > 1.0:
            self._tri_fail("SSA: sin(A3) > 1, sin soluci?n -> nan")
            return
        a3 = self._tri_from_rad(math.asin(sin_a3))
        a1 = self._tri_pi() - a2 - a3
        if a1 <= 0:
            self._tri_fail("SSA: tri?ngulo inv?lido -> nan")
            return
        a1r = self._tri_to_rad(a1)
        s3 = s1 * math.sin(a1r) / math.sin(a2r)
        area = 0.5 * s1 * s2 * math.sin(a1r)
        self._tri_finish(s1, a1, s2, a2, s3, a3, area)

    # =====================================================
    # SALIDA ESTILO HP-41C
    # =====================================================

    def _start_output(self, labels, values):
        """Inicia una secuencia de salida estilo HP-41C.

        El usuario avanza con R/S (o ENTER) por los valores.
        El último R/S restaura el stack y sale de OUTPUT.
        """
        if len(labels) != len(values):
            print(f"⚠️ _start_output: len(labels)={len(labels)} != len(values)={len(values)}")
            return
        self.output_state = {
            "labels": list(labels),
            "values": list(values),
            "index": 0,
        }
        self._pending = "OUTPUT"
        self._show_output()

    def _show_output(self):
        st = self.output_state
        label = st["labels"][st["index"]]
        value = st["values"][st["index"]]
        self.w._set_display(f"{label}={value:.4f}")
        print(f"{label}={value:.4f}")

    def _next_output(self):
        st = self.output_state
        st["index"] += 1
        if st["index"] >= len(st["values"]):
            self.output_state = None
            self._pending = None
            self.w.refresh()
            return
        self._show_output()

    # =====================================================
    # FASE 10e.1: VCOL, VMAT, PVT
    # =====================================================

    def _emit_matrix_output(self, matrix):
        """Emite OUTPUT con labels a11, a12, ... aNN para una matriz."""
        labels = []
        values = []
        for i in range(matrix.rows):
            for j in range(matrix.cols):
                labels.append(f"a{i+1}{j+1}")
                values.append(float(matrix.get(i, j)))
        self._start_output(labels=labels, values=values)

    # -------- VCOL: ver columna --------

    def vcol(self):
        self._pending = "VCOL_M"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _vcol_m_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"VCOL: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        self.matrix_state["m"] = name
        self._pending = "VCOL_C"
        self.w._set_display("C?")

    def _vcol_c_input(self, value):
        col = int(value) - 1   # 1-based a 0-based
        name = self.matrix_state.get("m")
        m = self.matrices[name]
        if col < 0 or col >= m.cols:
            print(f"VCOL: columna {col+1} fuera de rango (matriz {m.rows}x{m.cols})")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        labels = [f"a{i+1}{col+1}" for i in range(m.rows)]
        values = [float(m.get(i, col)) for i in range(m.rows)]
        print(f"VCOL: {name} columna {col+1} ({m.rows} elementos)")
        self._start_output(labels=labels, values=values)
        self.matrix_state = {}
        self.w.refresh()

    # -------- VMAT: ver matriz completa --------

    def vmat(self):
        self._pending = "VMAT"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _vmat_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"VMAT: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        m = self.matrices[name]
        print(f"VMAT: {name} ({m.rows}x{m.cols})")
        self._emit_matrix_output(m)
        self.matrix_state = {}
        self.w.refresh()

    # -------- PVT: pivotar (triangular superior in-place) --------

    def pvt(self):
        self._pending = "PVT"
        self.matrix_state = {"m": None}
        self.w._set_display("M?")

    def _pvt_input(self, value):
        name = f"M{int(value)}"
        if name not in self.matrices:
            print(f"PVT: {name} no existe")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        m = self.matrices[name]
        n = m.rows
        for k in range(n - 1):
            pivot_row = k
            max_abs = abs(m.get(k, k))
            for i in range(k + 1, n):
                if abs(m.get(i, k)) > max_abs:
                    max_abs = abs(m.get(i, k))
                    pivot_row = i
            if max_abs < 1e-12:
                print(f"PVT: {name} singular en columna {k+1}")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
            if pivot_row != k:
                for j in range(m.cols):
                    v1 = m.get(k, j)
                    v2 = m.get(pivot_row, j)
                    m.set(k, j, v2)
                    m.set(pivot_row, j, v1)
                print(f"PVT: {name} intercambio fila {k+1} ↔ {pivot_row+1}")
            piv = m.get(k, k)
            for i in range(k + 1, n):
                factor = m.get(i, k) / piv
                if abs(factor) < 1e-15:
                    continue
                for j in range(k, m.cols):
                    new_val = m.get(i, j) - factor * m.get(k, j)
                    m.set(i, j, new_val)
        # Verificar todos los pivotes (singularidad residual, cubre n>2)
        for i in range(n):
            if abs(m.get(i, i)) < 1e-12:
                print(f"PVT: {name} singular (pivote {i+1} ≈ 0)")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
        print(f"PVT: {name} triangularizada in-place")
        self._emit_matrix_output(m)
        self.matrix_state = {}
        self.w.refresh()

    # =====================================================
    # FASE 10e.2: TRANS (transformación de coordenadas 2D)
    # =====================================================

    def trans(self):
        """TRANS: transformación rígida 2D (traslación + rotación)."""
        self._pending = "TRANS_X0"
        self.matrix_state = {"x0": None, "y0": None, "a": None, "x": None}
        self.w._set_display("X0?")

    def _trans_input(self, value):
        st = self.matrix_state
        step = self._pending

        if step == "TRANS_X0":
            st["x0"] = value
            self._pending = "TRANS_Y0"
            self.w._set_display("Y0?")
            return

        if step == "TRANS_Y0":
            st["y0"] = value
            self._pending = "TRANS_A"
            self.w._set_display("A?")
            return

        if step == "TRANS_A":
            st["a"] = value
            self._pending = "TRANS_X"
            self.w._set_display("X?")
            return

        if step == "TRANS_X":
            st["x"] = value
            self._pending = "TRANS_Y"
            self.w._set_display("Y?")
            return

        if step == "TRANS_Y":
            st["y"] = value
            self._trans_solve()
            return

    def _trans_solve(self):
        st = self.matrix_state
        x0 = st["x0"]
        y0 = st["y0"]
        a_deg = st["a"]
        x = st["x"]
        y = st["y"]

        theta = math.radians(a_deg)
        c = math.cos(theta)
        s = math.sin(theta)

        xp = x0 + x * c - y * s
        yp = y0 + x * s + y * c

        print(f"TRANS: ({x},{y}) rot {a_deg}° trasl ({x0},{y0}) → ({xp:.4f},{yp:.4f})")
        self._start_output(
            labels=["X'", "Y'"],
            values=[xp, yp],
        )
        self.matrix_state = {}
        self.w.refresh()

    # =====================================================
    # FASE 11.1: POLY, ROOTS
    # =====================================================

    # -------- POLY: raíces de polinomio --------

    def poly(self):
        """POLY: raíces de un polinomio vía numpy.roots."""
        try:
            import numpy as np
        except ImportError:
            print("POLY: numpy no instalado")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        self._pending = "POLY_N"
        self.matrix_state = {"n": None, "coeffs": []}
        self.w._set_display("N?")

    def _poly_input(self, value):
        st = self.matrix_state
        if self._pending == "POLY_N":
            n = int(value)
            if n < 1 or n > 8:
                print(f"POLY: grado {n} fuera de rango (1..8)")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
            st["n"] = n
            self._pending = "POLY_A"
            self.w._set_display(f"a{n}?")
            return

        # POLY_A: colectar n+1 coeficientes
        n = st["n"]
        st["coeffs"].append(value)
        idx = len(st["coeffs"])
        if idx <= n:
            self.w._set_display(f"a{n - idx}?")
            return

        # Todos los coeficientes → resolver
        self._poly_solve()

    def _poly_solve(self):
        st = self.matrix_state
        coeffs = st["coeffs"]
        try:
            import numpy as np
        except ImportError:
            print("POLY: numpy no instalado")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        try:
            roots = np.roots(coeffs)
        except Exception as e:
            print(f"POLY: {e}")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return

        # Guardar para ROOTS
        self.poly_coeffs = list(coeffs)

        # Preparar salida
        labels = []
        values = []
        for i, r in enumerate(roots):
            labels.append(f"r{i+1}")
            # Si es complejo, mostramos nan en la parte imaginaria (simplificación)
            if abs(complex(r).imag) < 1e-9:
                values.append(float(complex(r).real))
            else:
                values.append(float("nan"))

        print(f"POLY: grado {len(coeffs)-1}, {len(roots)} raíces")
        self._start_output(labels=labels, values=values)
        self.matrix_state = {}
        self.w.refresh()

    # -------- ROOTS: raíces reales en un intervalo --------

    def roots(self):
        """ROOTS: raíces reales del último polinomio en [a, b]."""
        if self.poly_coeffs is None:
            print("ROOTS: no hay polinomio cargado (usar POLY primero)")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        self._pending = "ROOTS_A"
        self.matrix_state = {"a": None, "b": None}
        self.w._set_display("A?")

    def _roots_input(self, value):
        st = self.matrix_state
        if self._pending == "ROOTS_A":
            st["a"] = value
            self._pending = "ROOTS_B"
            self.w._set_display("B?")
            return
        if self._pending == "ROOTS_B":
            st["b"] = value
            self._roots_solve()
            return

    def _roots_solve(self):
        st = self.matrix_state
        a = st["a"]
        b = st["b"]
        if a >= b:
            print(f"ROOTS: intervalo inválido [{a}, {b}]")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        try:
            import numpy as np
        except ImportError:
            print("ROOTS: numpy no instalado")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return
        try:
            all_roots = np.roots(self.poly_coeffs)
        except Exception as e:
            print(f"ROOTS: {e}")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return

        # Filtrar raíces reales en [a, b]
        real_in_range = []
        for r in all_roots:
            c = complex(r)
            if abs(c.imag) < 1e-9:
                re = float(c.real)
                if a - 1e-9 <= re <= b + 1e-9:
                    real_in_range.append(re)

        if not real_in_range:
            print(f"ROOTS: sin raíces reales en [{a}, {b}]")
            self.w.stack.X = float("nan")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return

        real_in_range.sort()
        labels = [f"r{i+1}" for i in range(len(real_in_range))]
        values = list(real_in_range)
        print(f"ROOTS: {len(real_in_range)} raíces en [{a}, {b}]")
        self._start_output(labels=labels, values=values)
        self.matrix_state = {}
        self.w.refresh()

    # -------- SOLVE: raíz por brentq en intervalo --------

    def solve(self):
        """SOLVE: raíz real del polinomio cargado en [a, b] vía brentq."""
        if self.poly_coeffs is None:
            print("SOLVE: no hay polinomio cargado (usar POLY primero)")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        self._pending = "SOLVE_A"
        self.matrix_state = {"a": None, "b": None}
        self.w._set_display("A?")

    def _solve_input(self, value):
        st = self.matrix_state
        if self._pending == "SOLVE_A":
            st["a"] = value
            self._pending = "SOLVE_B"
            self.w._set_display("B?")
            return
        if self._pending == "SOLVE_B":
            st["b"] = value
            self._solve_solve()
            return

    def _solve_solve(self):
        st = self.matrix_state
        a = st["a"]
        b = st["b"]
        if a >= b:
            print(f"SOLVE: intervalo inválido [{a}, {b}]")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return

        # Definir la función polinómica
        coeffs = self.poly_coeffs

        def f(x):
            # Horner: coeffs[0]*x^n + coeffs[1]*x^(n-1) + ... + coeffs[n]
            result = 0.0
            for c in coeffs:
                result = result * x + c
            return result

        # Intentar brentq (scipy) primero
        try:
            from scipy.optimize import brentq
            fa = f(a)
            fb = f(b)
            if fa * fb > 0:
                print(f"SOLVE: f(a)={fa:.4f} y f(b)={fb:.4f} tienen el mismo signo")
                print("SOLVE: brentq requiere cambio de signo en [a,b]")
                # Fallback: numpy.roots + filtro
                root = self._solve_fallback(a, b, coeffs)
                if root is None:
                    self.w.stack.X = float("nan")
                    self._pending = None
                    self.matrix_state = {}
                    self.w.refresh()
                    return
            else:
                root = brentq(f, a, b, xtol=1e-10, maxiter=200)
        except ImportError:
            print("SOLVE: scipy no instalado, usando numpy.roots")
            root = self._solve_fallback(a, b, coeffs)
            if root is None:
                self.w.stack.X = float("nan")
                self._pending = None
                self.matrix_state = {}
                self.w.refresh()
                return
        except Exception as e:
            print(f"SOLVE: {e}")
            self.w.stack.X = float("nan")
            self._pending = None
            self.matrix_state = {}
            self.w.refresh()
            return

        print(f"SOLVE: raíz en [{a},{b}] → x={root:.6f}")
        self._start_output(
            labels=["x"],
            values=[float(root)],
        )
        self.matrix_state = {}
        self.w.refresh()

    def _solve_fallback(self, a, b, coeffs):
        """Fallback: numpy.roots + filtro de intervalo. Devuelve la raíz más cercana al centro."""
        try:
            import numpy as np
            all_roots = np.roots(coeffs)
        except Exception:
            return None
        real_in_range = []
        for r in all_roots:
            c = complex(r)
            if abs(c.imag) < 1e-9:
                re = float(c.real)
                if a - 1e-9 <= re <= b + 1e-9:
                    real_in_range.append(re)
        if not real_in_range:
            print(f"SOLVE: sin raíces reales en [{a}, {b}]")
            return None
        center = (a + b) / 2.0
        return min(real_in_range, key=lambda r: abs(r - center))

    # =====================================================
    # MATRICES COMPLEJAS (NumPy via core/complex_matrix.py)
    # =====================================================

    def _next_cmatrix_name(self) -> str:
        while f"CM{self.cmatrix_counter}" in self.cmatrices:
            self.cmatrix_counter += 1
        name = f"CM{self.cmatrix_counter}"
        self.cmatrix_counter += 1
        return name

    def _cm_show_output(self, m):
        labels = []
        values = []
        for i in range(m.rows):
            for j in range(m.cols):
                z = complex(m.get(i, j))
                labels.extend([f"a{i+1}{j+1}.r", f"a{i+1}{j+1}.i"])
                values.extend([float(z.real), float(z.imag)])
        self._start_output(labels=labels, values=values)

    def _cm_reset_pending(self):
        self._pending = None
        self.cmatrix_state = {}
        self.w.refresh()

    def cmatrix(self):
        self.cmatrix_state = {"rows": None, "cols": None, "step": 0, "values": []}
        self._pending = "CMATRIX"
        self.w._set_display("N?")

    def cmvec(self):
        self.cmatrix_state = {"rows": None, "cols": 1, "step": 0, "values": []}
        self._pending = "CMVEC"
        self.w._set_display("N?")

    def _is_decimal_comma(self) -> bool:
        flags = getattr(getattr(self, "w", None), "flags_numeric", None)
        if flags is None:
            return False
        try:
            return bool(flags[28])
        except (KeyError, IndexError, TypeError):
            return False

    def create_cmatrix_from_hp48(self, text: str, decimal_comma=None) -> str:
        from core.complex_matrix import parse_hp48_complex_matrix
        from core.matrix import Matrix

        dc = self._is_decimal_comma() if decimal_comma is None else bool(decimal_comma)
        data = parse_hp48_complex_matrix(text, decimal_comma=dc)
        rows, cols = len(data), len(data[0])
        name = self._next_cmatrix_name()
        self.cmatrices[name] = Matrix(rows, cols, data, name=name)
        print(f"CMATIN: creada {name} ({rows}x{cols})")
        return name

    def create_matrix_from_hp48(self, text: str, decimal_comma=None) -> str:
        from core.complex_matrix import parse_hp48_matrix
        from core.matrix import Matrix

        dc = self._is_decimal_comma() if decimal_comma is None else bool(decimal_comma)
        data, is_complex = parse_hp48_matrix(text, decimal_comma=dc)
        rows, cols = len(data), len(data[0])
        if is_complex:
            name = self._next_cmatrix_name()
            self.cmatrices[name] = Matrix(rows, cols, data, name=name)
        else:
            name = self._next_matrix_name()
            self.matrices[name] = Matrix(rows, cols, data, name=name)
        print(f"MTRW: creada {name} ({rows}x{cols})")
        return name

    def export_matrix_hp48(self, name: str, multiline: bool = False, fix_digits=None, decimal_comma=None) -> str:
        from core.complex_matrix import format_hp48_matrix

        dc = self._is_decimal_comma() if decimal_comma is None else bool(decimal_comma)
        key = name.strip().upper()
        if key in self.cmatrices:
            return format_hp48_matrix(
                self.cmatrices[key],
                is_complex=True,
                multiline=multiline,
                fix_digits=fix_digits,
                decimal_comma=dc,
            )
        if key in self.matrices:
            return format_hp48_matrix(
                self.matrices[key],
                is_complex=False,
                multiline=multiline,
                fix_digits=fix_digits,
                decimal_comma=dc,
            )
        raise KeyError(f"Matriz {key} no encontrada")

    def _open_matrixwriter(self, initial_tab: int = 0, force_complex: bool = False):
        opener = getattr(self.w, "open_matrixwriter", None)
        if callable(opener):
            opener(self, initial_tab=initial_tab, force_complex=force_complex)
        else:
            print("MTRW: interfaz grafica no disponible")

    def mtrw(self):
        self._open_matrixwriter(initial_tab=0, force_complex=False)

    def cmatin(self):
        self._open_matrixwriter(initial_tab=1, force_complex=True)

    def mmenu(self):
        opener = getattr(self.w, "open_matrix_menu", None)
        if callable(opener):
            opener()
        else:
            print("MMENU: interfaz grafica no disponible")

    def cmlist(self):
        if not self.cmatrices:
            print("CMLIST: no hay matrices complejas")
            return
        print("CMLIST:")
        for name, m in self.cmatrices.items():
            print(f"  {name} ({m.rows}x{m.cols}) = {m.to_list()}")

    def cmview(self):
        self._pending = "CMVIEW"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def cmdel(self):
        self._pending = "CMDEL"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def cmadd(self):
        self._pending = "CMADD_A"
        self.cmatrix_state = {}
        self.w._set_display("CA?")

    def cmsub(self):
        self._pending = "CMSUB_A"
        self.cmatrix_state = {}
        self.w._set_display("CA?")

    def cmmul(self):
        self._pending = "CMMUL_A"
        self.cmatrix_state = {}
        self.w._set_display("CA?")

    def cmdet(self):
        self._pending = "CMDET"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def cminv(self):
        self._pending = "CMINV"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def cmsolve(self):
        self._pending = "CMSOLVE_A"
        self.cmatrix_state = {}
        self.w._set_display("CA?")

    def cmtrn(self):
        self._pending = "CMTRN"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def cmh(self):
        self._pending = "CMH"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def cmconj(self):
        self._pending = "CMCONJ"
        self.cmatrix_state = {}
        self.w._set_display("CM?")

    def _cm_pending_input(self, value):
        from core.complex_matrix import (
            cmatrix_add,
            cmatrix_conjugate,
            cmatrix_det,
            cmatrix_hermitian,
            cmatrix_inv,
            cmatrix_mul,
            cmatrix_solve,
            cmatrix_sub,
            cmatrix_transpose,
        )
        from core.matrix import Matrix

        st = self.cmatrix_state
        p = self._pending

        if p in ("CMATRIX", "CMVEC"):
               if st["rows"] is None:
                   n = int(value)
                   if n < 1 or n > 14:
                       print(f"{p}: N debe estar entre 1 y 14")
                       self._cm_reset_pending()
                       return
                   st["rows"] = n
                   if st["cols"] is None:
                       st["cols"] = n
                   self.w._set_display("z11?")
                   return
               z = complex(value)
               st["values"].append(z)
               st["step"] += 1
               total = st["rows"] * st["cols"]
               if st["step"] < total:
                   i = st["step"] // st["cols"] + 1
                   j = st["step"] % st["cols"] + 1
                   self.w._set_display(f"z{i}{j}?")
                   return
               rows, cols = st["rows"], st["cols"]
               data = [st["values"][r * cols:(r + 1) * cols] for r in range(rows)]
               name = self._next_cmatrix_name()
               self.cmatrices[name] = Matrix(rows, cols, data, name=name)
               print(f"{p}: creada {name} ({rows}x{cols})")
               self._cm_reset_pending()
               return

        if p in ("CMVIEW", "CMDEL", "CMDET", "CMINV", "CMTRN", "CMH", "CMCONJ"):
            name = f"CM{int(value)}"
            if name not in self.cmatrices:
                print(f"{p}: {name} no existe")
                self._cm_reset_pending()
                return
            A = self.cmatrices[name]
            if p == "CMDEL":
                del self.cmatrices[name]
                print(f"CMDEL: {name} borrada")
                self._cm_reset_pending()
                return
            if p == "CMVIEW":
                self._cm_show_output(A)
                self.cmatrix_state = {}
                self.w.refresh()
                return
            if p == "CMDET":
                try:
                    det = cmatrix_det(A)
                except ValueError as exc:
                    print(f"CMDET: {exc}")
                    self._cm_reset_pending()
                    return
                self._pending = None
                self.cmatrix_state = {}
                self._emit_complex_to_stack((det.real, det.imag))
                self._present_uv("CMDET", (det.real, det.imag))
                return
            out_name = self._next_cmatrix_name()
            try:
                if p == "CMINV":
                    res = cmatrix_inv(A, out_name)
                elif p == "CMTRN":
                    res = cmatrix_transpose(A, out_name)
                elif p == "CMH":
                    res = cmatrix_hermitian(A, out_name)
                else:
                    res = cmatrix_conjugate(A, out_name)
            except ValueError as exc:
                self.cmatrix_counter -= 1
                print(f"{p}: {exc}")
                self._cm_reset_pending()
                return
            if res is None:
                self.cmatrix_counter -= 1
                print(f"{p}: {name} singular")
                self._cm_reset_pending()
                return
            self.cmatrices[out_name] = res
            print(f"{p}: {name} → {out_name}")
            self._cm_show_output(res)
            self.cmatrix_state = {}
            self.w.refresh()
            return

        if p in ("CMADD_A", "CMSUB_A", "CMMUL_A", "CMSOLVE_A"):
            a_name = f"CM{int(value)}"
            if a_name not in self.cmatrices:
                print(f"{p}: {a_name} no existe")
                self._cm_reset_pending()
                return
            st["a"] = a_name
            self._pending = p[:-2] + "_B"
            self.w._set_display("CB?")
            return

        if p in ("CMADD_B", "CMSUB_B", "CMMUL_B", "CMSOLVE_B"):
            a_name = st["a"]
            b_name = f"CM{int(value)}"
            if b_name not in self.cmatrices:
                print(f"{p}: {b_name} no existe")
                self._cm_reset_pending()
                return
            A = self.cmatrices[a_name]
            B = self.cmatrices[b_name]
            out_name = self._next_cmatrix_name()
            try:
                if p == "CMADD_B":
                    res = cmatrix_add(A, B, out_name)
                elif p == "CMSUB_B":
                    res = cmatrix_sub(A, B, out_name)
                elif p == "CMMUL_B":
                    res = cmatrix_mul(A, B, out_name)
                else:
                    res = cmatrix_solve(A, B, out_name)
            except ValueError as exc:
                self.cmatrix_counter -= 1
                print(f"{p}: {exc}")
                self._cm_reset_pending()
                return
            if res is None:
                self.cmatrix_counter -= 1
                print(f"{p}: sistema singular")
                self._cm_reset_pending()
                return
            self.cmatrices[out_name] = res
            print(f"{p[:-2]}: {a_name}, {b_name} → {out_name}")
            self._cm_show_output(res)
            self.cmatrix_state = {}
            self.w.refresh()


