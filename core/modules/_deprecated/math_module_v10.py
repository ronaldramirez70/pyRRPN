# =========================================================
# pyRRPN - PyModule PyMATH
# Archivo: core/modules/math_module.py
# =========================================================

import math

from core.modules.base import PyModule


class PyMATH(PyModule):

    NAME = "PyMATH"
    VERSION = "1.0"

    def __init__(self, main_window):
        super().__init__(main_window)
        self.matrices = {}
        self.matrix_counter = 0
        self.matrix_state = {}
        self._pending = None

    def functions(self):
        return {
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
        }

    def key_assignments(self):
        return {
            "tecla35": "MATRIZ",   # SHIFT + tecla35 → MATRIZ
            "tecla43": "INVERSA",  # SHIFT + tecla43 → INVERSA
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
        A = Matrix(2, 2, [
            [self.w.stack.T, self.w.stack.Z],
            [self.w.stack.Y, self.w.stack.X],
        ])
        inv = bridge.inv(A, name=f"M{self.w.matrix_counter}")
        if inv is None:
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        self.w.matrix_counter += 1
        self.w.matrices[inv.name] = inv
        self.w.stack.X = float(inv.get(0, 0))
        self.w.stack.Y = float(inv.get(0, 1))
        self.w.stack.Z = float(inv.get(1, 0))
        self.w.stack.T = float(inv.get(1, 1))
        self.w.refresh()

    def det(self):
        bridge = self.math_bridge()
        if bridge is None or not bridge.available():
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        from core.matrix import Matrix
        A = Matrix(2, 2, [
            [self.w.stack.T, self.w.stack.Z],
            [self.w.stack.Y, self.w.stack.X],
        ])
        self.w.stack.X = bridge.det(A)
        self.w.refresh()

    
    # =====================================================
    # ESTADÍSTICA (statistics)
    # =====================================================

    def stat(self):
        import statistics
        vals = [self.w.registers.get(i, 0) for i in range(10) if self.w.registers.get(i, 0) != 0]
        if not vals:
            self.w.stack.X = float("nan")
        else:
            self.w.stack.X = statistics.mean(vals)
        self.w.refresh()

    # =====================================================
    # TRIÁNGULOS (math)
    # =====================================================

    def triang(self):
        a = self.w.stack.Y
        b = self.w.stack.X
        self.w.stack.X = math.sqrt(a*a + b*b)
        self.w.refresh()

    # =====================================================
    # COMPLEJOS (cmath)
    # =====================================================

    def complex(self):
        re = self.w.stack.Y
        im = self.w.stack.X
        z = complex(re, im)
        self.w.stack.X = abs(z)
        self.w.refresh()

    # =====================================================
    # INTEGRAL (scipy)
    # =====================================================

    def integral(self):
        try:
            from scipy import integrate
        except ImportError:
            print("scipy no instalado")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        result, _ = integrate.quad(lambda x: x*x, 0, 1)
        self.w.stack.X = float(result)
        self.w.refresh()

    # =====================================================
    # DERIVADA (sympy)
    # =====================================================

    def derivada(self):
        try:
            import sympy as sp
        except ImportError:
            print("sympy no instalado")
            self.w.stack.X = float("nan")
            self.w.refresh()
            return
        x = sp.Symbol("x")
        expr = x**2
        self.w.stack.X = float(sp.diff(expr, x).subs(x, 1))
        self.w.refresh()

    # =====================================================
    # HOOKS PARA MainWindow (input interactivo)
    # =====================================================

    def is_pending(self):
        return self._pending is not None

##    def handle_pending_key(self, key_id, entry, typing):
##        if not self.is_pending():
##            return False
##        if key_id == "tecla41":  # ENTER
##            value = float(entry) if typing and entry not in ("", "-") else 0.0
##            self._pending_input(value)
##            return True
##        return False
    def handle_pending_key(self, key_id, entry, typing):
        if not self.is_pending():
            return False
        if key_id in ("tecla41", "tecla84"):  # ENTER o R/S
            value = float(entry) if typing and entry not in ("", "-") else 0.0
            self._pending_input(value)
            return True
        return False

    def _pending_input(self, value):
        if self._pending == "MATRIX":
            self.matrix_input(value)

    # =====================================================
    # MATRIX (creación interactiva)
    # =====================================================

    def start_matrix(self):
        self.matrix_state = {"n": None, "step": 0, "values": []}
        self._pending = "MATRIX"
        self.w.display.setText("N?")

    def matrix_next(self):
        st = self.matrix_state
        n = st["n"]
        step = st["step"]
        if step >= n * n:
            self.matrix_finish()
            return
        i = step // n + 1
        j = step % n + 1
        self.w.display.setText(f"a{i}{j}?")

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

    
