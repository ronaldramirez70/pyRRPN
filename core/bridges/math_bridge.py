# =========================================================
# pyRRPN - MathBridge (puente de PyMATH)
# Archivo: core/bridges/math_bridge.py
# =========================================================

from core.bridges.base_bridge import BaseBridge


class MathBridge(BaseBridge):

   
    """Puente entre PyMATH y numpy.

    Responsabilidad: traducir entre Matrix (HP-41C) y numpy.ndarray,
    y exponer operaciones matriciales (det, inv, solve, add, sub,
    mul, transpose).

    Dependencias:
        requires(): ["numpy"]

    Métodos:
        available():           True si numpy está instalado
        matrix_to_numpy(M):    Matrix → np.ndarray
        numpy_to_matrix(A):    np.ndarray → Matrix
        det(M), inv(M):        determinante, inversa
        solve(A, b):           resuelve A·x = b
        add(A,B), sub(A,B), mul(A,B), transpose(A)
    """
    
    NAME = "PyMATH"
    VERSION = "1.0"


    def requires(self):
        return ["numpy"]

    # =====================================================
    # CONVERSIÓN MATRIX ↔ NUMPY
    # =====================================================

    def matrix_to_numpy(self, matrix):
        import numpy as np
        return np.array(matrix.to_list(), dtype=float)

    def numpy_to_matrix(self, A, name="M0"):
        from core.matrix import Matrix
        rows, cols = A.shape
        return Matrix(rows, cols, A.tolist(), name=name)

    # =====================================================
    # OPERACIONES MATRICIALES
    # =====================================================

    def det(self, matrix):
        import numpy as np
        try:
            return float(np.linalg.det(self.matrix_to_numpy(matrix)))
        except Exception as e:
            print(f"MathBridge.det: {e}")
            return float("nan")

    def inv(self, matrix, name="M0"):
        import numpy as np
        try:
            return self.numpy_to_matrix(
                np.linalg.inv(self.matrix_to_numpy(matrix)), name=name
            )
        except np.linalg.LinAlgError:
            print("MathBridge.inv: matriz singular")
            return None
        except Exception as e:
            print(f"MathBridge.inv: {e}")
            return None

    def solve(self, A, b):
        import numpy as np
        try:
            return np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            print("MathBridge.solve: matriz singular")
            return None
        except Exception as e:
            print(f"MathBridge.solve: {e}")
            return None

    def add(self, A, B, name="M0"):
        import numpy as np
        try:
            return self.numpy_to_matrix(
                np.add(self.matrix_to_numpy(A), self.matrix_to_numpy(B)), name=name
            )
        except Exception as e:
            print(f"MathBridge.add: {e}")
            return None

    def sub(self, A, B, name="M0"):
        import numpy as np
        try:
            return self.numpy_to_matrix(
                np.subtract(self.matrix_to_numpy(A), self.matrix_to_numpy(B)), name=name
            )
        except Exception as e:
            print(f"MathBridge.sub: {e}")
            return None

    def mul(self, A, B, name="M0"):
        import numpy as np
        try:
            return self.numpy_to_matrix(
                np.matmul(self.matrix_to_numpy(A), self.matrix_to_numpy(B)), name=name
            )
        except Exception as e:
            print(f"MathBridge.mul: {e}")
            return None

    def transpose(self, A, name="M0"):
        import numpy as np
        try:
            return self.numpy_to_matrix(
                np.transpose(self.matrix_to_numpy(A)), name=name
            )
        except Exception as e:
            print(f"MathBridge.transpose: {e}")
            return None
