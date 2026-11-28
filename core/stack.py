class Stack:

    def __init__(self):
            self.X = 0.0
            self.Y = 0.0
            self.Z = 0.0
            self.T = 0.0
            self.lastx = 0.0
            self.lift_enabled = True


    @property
    def items(self):
        """Vista de la pila: [X, Y, Z, T]."""
        return [self.X, self.Y, self.Z, self.T]
    
    # =====================================================
    # PUSH (STACK LIFT)
    # =====================================================

    def push(self, value):
        if callable(value):
            value = value()
        if isinstance(value, str):
            # string: no convertir a float
            pass
        else:
            try:
                value = float(value)
            except (ValueError, TypeError):
                return
        if self.lift_enabled:
            self.T = self.Z
            self.Z = self.Y
            self.Y = self.X
        self.X = value
        self.lift_enabled = True

    # =====================================================
    # ENTER
    # =====================================================

    def enter(self):
        """ENTER: duplica X en Y y desactiva el stack lift para el siguiente push."""
        self.T = self.Z
        self.Z = self.Y
        self.Y = self.X
        self.lift_enabled = False

    # =====================================================
    # BINARIO
    # =====================================================

    def binary_op(self, op):
        if isinstance(self.X, str) or isinstance(self.Y, str):
            raise ValueError("binary_op: cannot operate on strings")
        self.lastx = self.X
        x = self.X
        y = self.Y
        try:
            self.X = op(y, x)
        except Exception as e:
            raise ValueError(f"binary_op failed: {e}") from e
        self.Y = self.Z
        self.Z = self.T

    # =====================================================
    # UNARIO
    # =====================================================

    def unary_op(self, op, angle_mode="RAD"):
        if isinstance(self.X, str):
            raise ValueError("unary_op: cannot operate on string")
        self.lastx = self.X
        try:
            self.X = op(self.X, angle_mode)
        except TypeError:
            # Compatibilidad: operadores que no aceptan angle_mode (ln, sqrt, etc.)
            self.X = op(self.X)
        except Exception as e:
            raise ValueError(f"unary_op failed: {e}") from e

    # =====================================================
    # X<>Y
    # =====================================================

    def swap(self):
        self.X, self.Y = self.Y, self.X

    # =====================================================
    # R↓ (ROTATE DOWN)
    # =====================================================

    def roll_down(self):
        x, y, z, t = self.X, self.Y, self.Z, self.T
        self.X = y
        self.Y = z
        self.Z = t
        self.T = x

    # =====================================================
    # R^ (ROTATE UP)
    # =====================================================

    def roll_up(self):
        x, y, z, t = self.X, self.Y, self.Z, self.T
        self.X = t
        self.Y = x
        self.Z = y
        self.T = z

    # =====================================================
    # DROP
    # =====================================================

    def drop(self):
        self.X = self.Y
        self.Y = self.Z
        self.Z = self.T
        self.T = 0.0

    # =====================================================
    # DUP
    # =====================================================

    def dup(self):
        self.push(self.X)

    # =====================================================
    # LASTX
    # =====================================================

    def last_x(self):
        self.push(self.lastx)

    # =====================================================
    # DEBUG
    # =====================================================

    def dump(self):
        print(f"T={self.T} Z={self.Z} Y={self.Y} X={self.X}")

    # =====================================================
    # HELPER
    # =====================================================

    def is_str(self, reg="X"):
        """Devuelve True si el registro contiene un string."""
        return isinstance(getattr(self, reg), str)
