# =========================================================
# pyRRPN - Clase Matrix
# Archivo: core/matrix.py
# =========================================================

class Matrix:

    def __init__(self, rows, cols, data=None, name="M0"):

        self.rows = rows
        self.cols = cols
        self.name = name

        if data is None:
            self.data = [[0.0] * cols for _ in range(rows)]
        else:
            self.data = data

    # =====================================================
    # GET / SET
    # =====================================================

    def get(self, i, j):
        return self.data[i][j]

    def set(self, i, j, value):
        self.data[i][j] = value

    # =====================================================
    # TO LIST
    # =====================================================

    def to_list(self):
        return [row[:] for row in self.data]

    # =====================================================
    # DEBUG
    # =====================================================

    def __repr__(self):
        return f"Matrix({self.name}, {self.rows}x{self.cols}, {self.data})"
