"""Bridge serial a VFD física (Dynapos 2×20, protocolo "l1|l2\\n").

Uso:
    from vfd.vfd import VFD
    vfd = VFD(port="COM3", baud=9600)
    if vfd.is_available():
        vfd.write("HOLA", "MUNDO")
    vfd.close()

El protocolo es: "linea1|linea2\\n" (máx 20 chars por línea).
Si no hay VFD conectada, todos los métodos son no-op silenciosos.
"""

from __future__ import annotations

import serial


class VFD:
    """Bridge a VFD física por serial (Dynapos 2×20, 9600 baud)."""

    MAX_LINE = 20

    def __init__(self, port: str = "COM3", baud: int = 9600, timeout: float = 1.0):
        self.port = port
        self.baud = baud
        self.timeout = timeout
        self.last = ""
        self.ser: serial.Serial | None = None

        try:
            self.ser = serial.Serial(port, baud, timeout=timeout)
        except (serial.SerialException, OSError):
            self.ser = None

    # ------------------------------------------------------------------
    # Probe (para el botón "Probar conexión" del diálogo de config)
    # ------------------------------------------------------------------
    @classmethod
    def probe(cls, port: str, baud: int, timeout: float = 0.5) -> tuple[bool, str]:
        """Intenta abrir el puerto y lo cierra enseguida.

        Devuelve (ok, mensaje). Si ok, mensaje es "OK"; si falla, el error.
        No deja el puerto abierto (a diferencia de __init__).
        """
        try:
            ser = serial.Serial(port, baud, timeout=timeout)
        except (serial.SerialException, OSError) as exc:
            return False, str(exc)
        try:
            ser.close()
        except Exception:
            pass
        return True, "OK"

    # ------------------------------------------------------------------
    # Estado
    # ------------------------------------------------------------------
    def is_available(self) -> bool:
        """True si el puerto está abierto y usable."""
        return self.ser is not None and self.ser.is_open

    # ------------------------------------------------------------------
    # Escritura
    # ------------------------------------------------------------------
    def write(self, l1: str = "", l2: str = "") -> None:
        """Manda dos líneas al VFD. Deduplica si es igual al último mensaje."""
        if not self.is_available():
            return

        l1 = str(l1)[: self.MAX_LINE]
        l2 = str(l2)[: self.MAX_LINE] or " "   # ← espacio si vacío
        msg = f"{l1}|{l2}\n"

        if msg == self.last:
            return

        try:
            self.ser.write(msg.encode("ascii", errors="replace"))
            self.ser.flush()
            self.last = msg
        except (serial.SerialException, OSError):
            self.close()

    def clear(self) -> None:
        """Limpia el VFD (manda dos líneas vacías)."""
        self.last = ""  # fuerza el envío aunque sea igual
        self.write("", "")

    # ------------------------------------------------------------------
    # Cierre
    # ------------------------------------------------------------------
    def close(self) -> None:
        """Cierra el puerto serial."""
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None
        self.last = ""

    def __del__(self):
        self.close()

    def __repr__(self) -> str:
        state = "open" if self.is_available() else "closed"
        return f"VFD(port={self.port!r}, baud={self.baud}, {state})"
