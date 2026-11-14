"""
pyRRPN — Estadísticas acumulativas HP-41C (Σ+, Σ−, MEAN, SDEV, SREG, LR).

Archivo: core/stats.py
version:1.0
Fase: 21

Implementa el bloque de 6 registros estadísticos de la HP-41C:
    R01 = n
    R02 = Σx
    R03 = Σx²
    R04 = Σy
    R05 = Σy²
    R06 = Σxy

Con SREG n se puede mover el bloque a Rn..Rn+5.

Operaciones:
    - add(x, y) / sub(x, y): Σ+ y Σ−.
    - reset(): CLΣ.
    - mean_x() / mean_y(): MEAN X / MEAN Y.
    - sdev_x() / sdev_y(): SDEV X / SDEV Y.
    - linear_regression() -> (m, b): LR.
    - correlation() -> r: coeficiente de correlación.

El dict de registers es compartido con MainWindow.registers para que
RCL 01 muestre el n real y STO 03 pise Σx² (comportamiento HP-41C).

No importa PySide6 ni nada de gui/.
"""

from __future__ import annotations
import math
from dataclasses import dataclass, field


DEFAULT_SREG = 1   # R01..R06


@dataclass
class StatsBlock:
    """Bloque de 6 registros estadísticos HP-41C."""
    base: int = DEFAULT_SREG             # R01 por defecto
    registers: dict[int, float] = field(default_factory=dict)

    @property
    def n_reg(self) -> int: return self.base + 0      # R01 = n
    @property
    def sx_reg(self) -> int: return self.base + 1     # R02 = Σx
    @property
    def sx2_reg(self) -> int: return self.base + 2    # R03 = Σx²
    @property
    def sy_reg(self) -> int: return self.base + 3     # R04 = Σy
    @property
    def sy2_reg(self) -> int: return self.base + 4    # R05 = Σy²
    @property
    def sxy_reg(self) -> int: return self.base + 5    # R06 = Σxy

    def _get(self, reg: int) -> float:
        return float(self.registers.get(reg, 0.0))

    def _set(self, reg: int, val: float) -> None:
        self.registers[reg] = float(val)

    def reset(self) -> None:
        for r in range(self.base, self.base + 6):
            self.registers[r] = 0.0

    def set_base(self, base: int) -> None:
        """SREG n: mueve el bloque y lo limpia."""
        self.reset()
        self.base = int(base)
        self.reset()

    # --- acumulación -------------------------------------------------
    def add(self, x: float, y: float) -> None:
        """Σ+: x en X, y en Y."""
        self._set(self.n_reg,   self._get(self.n_reg)   + 1)
        self._set(self.sx_reg,  self._get(self.sx_reg)  + x)
        self._set(self.sx2_reg, self._get(self.sx2_reg) + x * x)
        self._set(self.sy_reg,  self._get(self.sy_reg)  + y)
        self._set(self.sy2_reg, self._get(self.sy2_reg) + y * y)
        self._set(self.sxy_reg, self._get(self.sxy_reg) + x * y)

    def sub(self, x: float, y: float) -> None:
        """Σ−: desacumula (corrección)."""
        self._set(self.n_reg,   self._get(self.n_reg)   - 1)
        self._set(self.sx_reg,  self._get(self.sx_reg)  - x)
        self._set(self.sx2_reg, self._get(self.sx2_reg) - x * x)
        self._set(self.sy_reg,  self._get(self.sy_reg)  - y)
        self._set(self.sy2_reg, self._get(self.sy2_reg) - y * y)
        self._set(self.sxy_reg, self._get(self.sxy_reg) - x * y)

    # --- consultas ---------------------------------------------------
    @property
    def n(self) -> int:
        return int(round(self._get(self.n_reg)))

    def mean_x(self) -> float:
        n = self.n
        if n <= 0: return float("nan")
        return self._get(self.sx_reg) / n

    def mean_y(self) -> float:
        n = self.n
        if n <= 0: return float("nan")
        return self._get(self.sy_reg) / n

    def sdev_x(self) -> float:
        n = self.n
        if n < 2: return float("nan")
        sx  = self._get(self.sx_reg)
        sx2 = self._get(self.sx2_reg)
        var = (n * sx2 - sx * sx) / (n * (n - 1))
        return math.sqrt(max(var, 0.0))

    def sdev_y(self) -> float:
        n = self.n
        if n < 2: return float("nan")
        sy  = self._get(self.sy_reg)
        sy2 = self._get(self.sy2_reg)
        var = (n * sy2 - sy * sy) / (n * (n - 1))
        return math.sqrt(max(var, 0.0))

    def linear_regression(self) -> tuple[float, float]:
        """Devuelve (m, b) de la recta y = m·x + b."""
        n = self.n
        if n < 2: return (float("nan"), float("nan"))
        sx  = self._get(self.sx_reg)
        sy  = self._get(self.sy_reg)
        sx2 = self._get(self.sx2_reg)
        sxy = self._get(self.sxy_reg)
        den = n * sx2 - sx * sx
        if den == 0: return (float("nan"), float("nan"))
        m = (n * sxy - sx * sy) / den
        b = (sy - m * sx) / n
        return (m, b)

    def correlation(self) -> float:
        n = self.n
        if n < 2: return float("nan")
        sx  = self._get(self.sx_reg)
        sy  = self._get(self.sy_reg)
        sx2 = self._get(self.sx2_reg)
        sy2 = self._get(self.sy2_reg)
        sxy = self._get(self.sxy_reg)
        num = n * sxy - sx * sy
        den = math.sqrt((n * sx2 - sx * sx) * (n * sy2 - sy * sy))
        if den == 0: return float("nan")
        return num / den
