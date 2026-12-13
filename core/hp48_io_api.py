"""API completo de comunicaciones I/O HP-48GX (capa CORE pura)."""

from __future__ import annotations

import io
import socket
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Protocol, Tuple

from core.hp48_io import (
    decode_hp48_binary,
    default_iopar,
    deserialize_hp48_file,
    encode_hp48_binary,
    is_hp48_binary,
    kermit_build_packet,
    kermit_parse_packet,
    pack_transfer,
    serialize_hp48_file,
    unpack_transfer,
    xmodem_build_block,
    xmodem_parse_block,
)


@dataclass
class TransferResult:
    ok: bool
    protocol: str
    bytes_transferred: int = 0
    packets: int = 0
    retries: int = 0
    error: str = ""
    remote_name: str = ""


class IOTransport(Protocol):
    @property
    def is_open(self) -> bool: ...
    def open(self) -> None: ...
    def close(self) -> None: ...
    def write(self, data: bytes) -> int: ...
    def read(self, size: int = 1, timeout: float = 1.0) -> bytes: ...
    def in_waiting(self) -> int: ...
    def flush(self) -> None: ...


class MemoryLoopbackTransport:
    """Transporte en memoria: loopback local o par bidireccional via pair()."""

    def __init__(self, peer: Optional["MemoryLoopbackTransport"] = None) -> None:
        self._rx: deque[int] = deque()
        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._peer: Optional[MemoryLoopbackTransport] = peer
        self._open: bool = True

    @classmethod
    def pair(cls) -> Tuple["MemoryLoopbackTransport", "MemoryLoopbackTransport"]:
        a = cls()
        b = cls()
        a._peer = b
        b._peer = a
        return a, b

    @property
    def is_single_loopback(self) -> bool:
        return self._peer is None

    @property
    def is_open(self) -> bool:
        return self._open

    def open(self) -> None:
        self._open = True

    def close(self) -> None:
        self._open = False
        with self._cond:
            self._cond.notify_all()

    def _push_rx(self, data: bytes) -> None:
        with self._cond:
            self._rx.extend(data)
            self._cond.notify_all()

    def write(self, data: bytes) -> int:
        if not self._open:
            raise IOError("Transporte cerrado")
        raw = bytes(data)
        target = self._peer if self._peer is not None else self
        target._push_rx(raw)
        return len(raw)

    def read(self, size: int = 1, timeout: float = 1.0) -> bytes:
        if size <= 0:
            return b""
        deadline = time.monotonic() + max(0.0, timeout)
        out = bytearray()
        with self._cond:
            while len(out) < size:
                while self._rx and len(out) < size:
                    out.append(self._rx.popleft())
                if len(out) >= size or not self._open:
                    break
                rem = deadline - time.monotonic()
                if rem <= 0:
                    break
                self._cond.wait(timeout=rem)
        return bytes(out)

    def read_until(self, marker: bytes, timeout: float = 1.0, max_bytes: int = 4096) -> bytes:
        out = bytearray()
        deadline = time.monotonic() + max(0.0, timeout)
        while len(out) < max_bytes:
            rem = max(0.01, deadline - time.monotonic())
            b = self.read(1, timeout=rem)
            if not b:
                break
            out.extend(b)
            if out.endswith(marker):
                break
            if time.monotonic() >= deadline:
                break
        return bytes(out)

    def in_waiting(self) -> int:
        with self._lock:
            return len(self._rx)

    def flush(self) -> None:
        with self._lock:
            self._rx.clear()


class VirtualFileTransport:
    """Transporte sobre archivo en disco o buffer BytesIO."""

    def __init__(self, target: Path | str | io.BytesIO) -> None:
        self._target = target
        self._buf: io.BytesIO = target if isinstance(target, io.BytesIO) else io.BytesIO()
        self._open = False

    @property
    def is_open(self) -> bool:
        return self._open

    def open(self) -> None:
        if not isinstance(self._target, io.BytesIO):
            p = Path(self._target)
            if p.exists():
                self._buf = io.BytesIO(p.read_bytes())
            else:
                self._buf = io.BytesIO()
        self._open = True

    def close(self) -> None:
        if self._open and not isinstance(self._target, io.BytesIO):
            Path(self._target).write_bytes(self._buf.getvalue())
        self._open = False

    def write(self, data: bytes) -> int:
        if not self._open:
            raise IOError("VirtualFileTransport cerrado")
        pos = self._buf.tell()
        self._buf.seek(0, io.SEEK_END)
        n = self._buf.write(data)
        self._buf.seek(pos)
        return n

    def read(self, size: int = 1, timeout: float = 1.0) -> bytes:
        if not self._open:
            raise IOError("VirtualFileTransport cerrado")
        return self._buf.read(size)

    def in_waiting(self) -> int:
        cur = self._buf.tell()
        self._buf.seek(0, io.SEEK_END)
        end = self._buf.tell()
        self._buf.seek(cur)
        return max(0, end - cur)

    def flush(self) -> None:
        self._buf = io.BytesIO()


class SocketTransport:
    """Transporte TCP opcional para puente con emuladores o herramientas externas."""

    def __init__(self, host: str = "127.0.0.1", port: int = 9000, timeout: float = 2.0) -> None:
        self.host = host
        self.port = int(port)
        self.timeout = float(timeout)
        self._sock: Optional[socket.socket] = None

    @property
    def is_open(self) -> bool:
        return self._sock is not None

    def open(self) -> None:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(self.timeout)
        s.connect((self.host, self.port))
        self._sock = s

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            finally:
                self._sock = None

    def write(self, data: bytes) -> int:
        if self._sock is None:
            raise IOError("SocketTransport cerrado")
        self._sock.sendall(data)
        return len(data)

    def read(self, size: int = 1, timeout: float = 1.0) -> bytes:
        if self._sock is None:
            raise IOError("SocketTransport cerrado")
        self._sock.settimeout(max(0.05, timeout))
        try:
            return self._sock.recv(size)
        except socket.timeout:
            return b""

    def in_waiting(self) -> int:
        return 0

    def flush(self) -> None:
        pass


class SerialTransport:
    """Adaptador serial COM/USB opcional con carga perezosa de pyserial."""

    def __init__(self, port: str = "COM1", iopar: Optional[Dict[str, Any]] = None) -> None:
        self.port = port
        self.iopar = dict(iopar or default_iopar())
        self._ser: Any = None

    @property
    def is_open(self) -> bool:
        return self._ser is not None and bool(getattr(self._ser, "is_open", True))

    def open(self) -> None:
        try:
            import serial  # type: ignore
        except ImportError as exc:
            raise RuntimeError("pyserial no esta instalado en el entorno") from exc
        parity_map = {0: "N", 1: "O", 2: "E"}
        self._ser = serial.Serial(
            port=self.port,
            baudrate=int(self.iopar.get("baud", 9600)),
            parity=parity_map.get(int(self.iopar.get("parity", 0)), "N"),
            xonxoff=bool(self.iopar.get("receive_pace", 0) or self.iopar.get("transmit_pace", 0)),
            timeout=1.0,
        )

    def close(self) -> None:
        if self._ser is not None:
            try:
                self._ser.close()
            finally:
                self._ser = None

    def write(self, data: bytes) -> int:
        if self._ser is None:
            raise IOError("SerialTransport cerrado")
        return int(self._ser.write(data))

    def read(self, size: int = 1, timeout: float = 1.0) -> bytes:
        if self._ser is None:
            raise IOError("SerialTransport cerrado")
        self._ser.timeout = max(0.05, timeout)
        return bytes(self._ser.read(size))

    def in_waiting(self) -> int:
        if self._ser is None:
            return 0
        return int(getattr(self._ser, "in_waiting", 0))

    def flush(self) -> None:
        if self._ser is not None:
            self._ser.reset_input_buffer()


def _read_kermit_packet(transport: Any, timeout: float = 2.0) -> Tuple[int, str, bytes]:
    if hasattr(transport, "read_until"):
        raw = transport.read_until(b"\x0d", timeout=timeout)
    else:
        buf = bytearray()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ch = transport.read(1, timeout=0.05)
            if not ch:
                continue
            buf.extend(ch)
            if ch == b"\x0d":
                break
        raw = bytes(buf)
    if not raw:
        raise TimeoutError("Timeout esperando paquete Kermit")
    return kermit_parse_packet(raw)


class KermitSession:
    """Maquina de estados Kermit multi-paquete con reintentos y modo SERVER."""

    def __init__(self, max_packet_len: int = 80, max_retries: int = 5, timeout: float = 2.0) -> None:
        self.max_packet_len = max(16, int(max_packet_len))
        self.max_retries = max(1, int(max_retries))
        self.timeout = float(timeout)

    def _send_and_ack(self, transport: Any, seq: int, ptype: str, data: bytes) -> Tuple[bool, int]:
        pkt = kermit_build_packet(seq, ptype, data)
        retries = 0
        for attempt in range(self.max_retries):
            transport.write(pkt)
            try:
                rseq, rtype, _ = _read_kermit_packet(transport, timeout=self.timeout)
                if rtype == "Y" and rseq == (seq % 64):
                    return True, retries
                if rtype == "E":
                    return False, retries
            except (TimeoutError, ValueError):
                pass
            retries += 1
        return False, retries

    def send_bytes(
        self,
        transport: Any,
        remote_name: str,
        payload: bytes,
        on_progress: Optional[Callable[[int, int, int, str], None]] = None,
    ) -> TransferResult:
        seq = 0
        total_retries = 0
        packets = 0
        init_data = bytes([32 + min(94, self.max_packet_len), 32 + 5, 32, 32 + 13, ord("#"), ord("1")])
        ok, r = self._send_and_ack(transport, seq, "S", init_data)
        total_retries += r
        packets += 1
        if not ok:
            return TransferResult(False, "KERMIT", 0, packets, total_retries, "Fallo Send-Init (S)", remote_name)

        seq = (seq + 1) % 64
        ok, r = self._send_and_ack(transport, seq, "F", remote_name.encode("ascii", errors="replace"))
        total_retries += r
        packets += 1
        if not ok:
            return TransferResult(False, "KERMIT", 0, packets, total_retries, "Fallo File-Header (F)", remote_name)

        sent = 0
        total = len(payload)
        for idx in range(0, max(1, total), self.max_packet_len):
            chunk = payload[idx:idx + self.max_packet_len]
            if not chunk and total == 0:
                break
            seq = (seq + 1) % 64
            ok, r = self._send_and_ack(transport, seq, "D", chunk)
            total_retries += r
            packets += 1
            if not ok:
                return TransferResult(False, "KERMIT", sent, packets, total_retries, "Fallo paquete Data (D)", remote_name)
            sent += len(chunk)
            if on_progress:
                on_progress(sent, total, seq, "D")

        seq = (seq + 1) % 64
        ok, r = self._send_and_ack(transport, seq, "Z", b"")
        total_retries += r
        packets += 1
        if not ok:
            return TransferResult(False, "KERMIT", sent, packets, total_retries, "Fallo EOF (Z)", remote_name)

        seq = (seq + 1) % 64
        ok, r = self._send_and_ack(transport, seq, "B", b"")
        total_retries += r
        packets += 1
        if not ok:
            return TransferResult(False, "KERMIT", sent, packets, total_retries, "Fallo Break (B)", remote_name)

        return TransferResult(True, "KERMIT", sent, packets, total_retries, "", remote_name)

    def receive_bytes(
        self,
        transport: Any,
        on_progress: Optional[Callable[[int, int, int, str], None]] = None,
        initial_packet: Optional[Tuple[int, str, bytes]] = None,
    ) -> Tuple[str, bytes, TransferResult]:
        remote_name = ""
        buf = bytearray()
        packets = 0
        retries = 0

        if initial_packet is not None:
            seq, ptype, data = initial_packet
            packets += 1
            transport.write(kermit_build_packet(seq, "Y", b""))
            if ptype == "F":
                remote_name = data.decode("ascii", errors="replace")

        while True:
            try:
                seq, ptype, data = _read_kermit_packet(transport, timeout=self.timeout)
            except ValueError:
                retries += 1
                transport.write(kermit_build_packet(0, "N", b""))
                if retries > self.max_retries:
                    return remote_name, bytes(buf), TransferResult(False, "KERMIT", len(buf), packets, retries, "Demasiados errores CRC", remote_name)
                continue
            except TimeoutError as exc:
                return remote_name, bytes(buf), TransferResult(False, "KERMIT", len(buf), packets, retries, str(exc), remote_name)

            packets += 1
            transport.write(kermit_build_packet(seq, "Y", b""))
            if ptype == "F":
                remote_name = data.decode("ascii", errors="replace")
            elif ptype == "D":
                buf.extend(data)
                if on_progress:
                    on_progress(len(buf), len(buf), seq, "D")
            elif ptype == "B":
                break
            elif ptype == "E":
                return remote_name, bytes(buf), TransferResult(False, "KERMIT", len(buf), packets, retries, "Error remoto Kermit", remote_name)

        return remote_name, bytes(buf), TransferResult(True, "KERMIT", len(buf), packets, retries, "", remote_name)

    def request_kget(self, transport: Any, remote_name: str) -> Tuple[str, bytes, TransferResult]:
        transport.write(kermit_build_packet(0, "R", remote_name.encode("ascii", errors="replace")))
        return self.receive_bytes(transport)

    def send_finish(self, transport: Any) -> bool:
        ok, _ = self._send_and_ack(transport, 0, "G", b"F")
        return ok

    def serve_once(
        self,
        transport: Any,
        fetch_fn: Callable[[str], bytes],
        store_fn: Callable[[str, bytes], None],
    ) -> str:
        seq, ptype, data = _read_kermit_packet(transport, timeout=self.timeout)
        if ptype == "G" and data == b"F":
            transport.write(kermit_build_packet(seq, "Y", b""))
            return "FINISH"
        if ptype == "R":
            name = data.decode("ascii", errors="replace")
            payload = fetch_fn(name)
            res = self.send_bytes(transport, name, payload)
            return "SENT" if res.ok else f"ERR:{res.error}"
        if ptype == "S":
            name, payload, res = self.receive_bytes(transport, initial_packet=(seq, ptype, data))
            if res.ok and name:
                store_fn(name, payload)
                return "RECEIVED"
            return f"ERR:{res.error}"
        transport.write(kermit_build_packet(seq, "E", b"Unsupported"))
        return "UNKNOWN"


class XModemSession:
    """Maquina de estados XMODEM (SOH 128 B, CRC-16/checksum, EOT, CAN)."""

    ACK = 0x06
    NAK = 0x15
    EOT = 0x04
    CAN = 0x18

    def __init__(self, use_crc16: bool = True, max_retries: int = 5, timeout: float = 2.0) -> None:
        self.use_crc16 = bool(use_crc16)
        self.max_retries = max(1, int(max_retries))
        self.timeout = float(timeout)

    def send_bytes(
        self,
        transport: Any,
        payload: bytes,
        on_progress: Optional[Callable[[int, int, int, str], None]] = None,
    ) -> TransferResult:
        hs = transport.read(1, timeout=self.timeout)
        if not hs:
            return TransferResult(False, "XMODEM", 0, 0, 0, "Timeout esperando handshake XMODEM")
        crc_mode = hs == b"C"
        if hs not in (b"C", bytes([self.NAK])):
            return TransferResult(False, "XMODEM", 0, 0, 0, f"Handshake XMODEM inesperado: {hs!r}")

        total = len(payload)
        sent = 0
        packets = 0
        retries = 0
        blk_num = 1
        for idx in range(0, max(1, total), 128):
            chunk = payload[idx:idx + 128]
            blk = xmodem_build_block(blk_num, chunk, use_crc16=crc_mode)
            acked = False
            for _ in range(self.max_retries):
                transport.write(blk)
                packets += 1
                resp = transport.read(1, timeout=self.timeout)
                if resp == bytes([self.ACK]):
                    acked = True
                    break
                if resp == bytes([self.CAN]):
                    return TransferResult(False, "XMODEM", sent, packets, retries, "Cancelado por receptor (CAN)")
                retries += 1
            if not acked:
                return TransferResult(False, "XMODEM", sent, packets, retries, f"Fallo bloque {blk_num}")
            sent += len(chunk)
            if on_progress:
                on_progress(sent, total, blk_num, "XMODEM")
            blk_num = (blk_num + 1) % 256 or 1

        transport.write(bytes([self.EOT]))
        eot_ack = transport.read(1, timeout=self.timeout)
        if eot_ack != bytes([self.ACK]):
            return TransferResult(False, "XMODEM", sent, packets, retries, "Fallo ACK de EOT")
        return TransferResult(True, "XMODEM", sent, packets, retries, "")

    def receive_bytes(
        self,
        transport: Any,
        on_progress: Optional[Callable[[int, int, int, str], None]] = None,
    ) -> Tuple[bytes, TransferResult]:
        transport.write(b"C" if self.use_crc16 else bytes([self.NAK]))
        buf = bytearray()
        packets = 0
        retries = 0
        blk_len = 3 + 128 + (2 if self.use_crc16 else 1)

        while True:
            head = transport.read(1, timeout=self.timeout)
            if not head:
                return bytes(buf), TransferResult(False, "XMODEM", len(buf), packets, retries, "Timeout XMODEM")
            if head[0] == self.EOT:
                transport.write(bytes([self.ACK]))
                return bytes(buf), TransferResult(True, "XMODEM", len(buf), packets, retries, "")
            if head[0] == self.CAN:
                return bytes(buf), TransferResult(False, "XMODEM", len(buf), packets, retries, "Cancelado (CAN)")
            rest = transport.read(blk_len - 1, timeout=self.timeout)
            pkt = head + rest
            packets += 1
            try:
                bnum, data = xmodem_parse_block(pkt, use_crc16=self.use_crc16)
                buf.extend(data)
                transport.write(bytes([self.ACK]))
                if on_progress:
                    on_progress(len(buf), len(buf), bnum, "XMODEM")
            except ValueError:
                retries += 1
                transport.write(bytes([self.NAK]))
                if retries > self.max_retries:
                    return bytes(buf), TransferResult(False, "XMODEM", len(buf), packets, retries, "Demasiados errores XMODEM")


class HP48IOService:
    """Fachada de alto nivel para operaciones I/O HP-48GX."""

    def __init__(
        self,
        iopar: Optional[Dict[str, Any]] = None,
        transport: Optional[IOTransport] = None,
    ) -> None:
        self.iopar: Dict[str, Any] = iopar if iopar is not None else default_iopar()
        self.transport: IOTransport = transport if transport is not None else MemoryLoopbackTransport()
        self.last_frame: bytes = b""
        self.on_progress: Optional[Callable[[int, int, int, str], None]] = None

    def set_transport(self, transport: IOTransport) -> None:
        self.transport = transport

    def open_io(self) -> None:
        self.transport.open()

    def close_io(self) -> None:
        self.transport.close()

    def is_open(self) -> bool:
        return self.transport.is_open

    def buflen(self) -> int:
        return self.transport.in_waiting()

    def xmit(self, text: str) -> bool:
        if not self.transport.is_open:
            self.transport.open()
        raw = text.encode("utf-8")
        return self.transport.write(raw) == len(raw)

    def srecv(self, n_bytes: int) -> str:
        if not self.transport.is_open:
            self.transport.open()
        data = self.transport.read(max(0, int(n_bytes)), timeout=0.5)
        return data.decode("utf-8", errors="replace")

    def _encode_obj(self, obj: Any, angle_mode: str = "DEG") -> bytes:
        mode = str(self.iopar.get("transfer_mode", "ASCII")).upper()
        if mode == "BIN":
            return encode_hp48_binary(obj, angle_mode=angle_mode)
        return serialize_hp48_file(obj, angle_mode=angle_mode).encode("utf-8")

    def _decode_obj(self, payload: bytes) -> Tuple[Any, Optional[str]]:
        if is_hp48_binary(payload):
            return decode_hp48_binary(payload)
        return deserialize_hp48_file(payload.decode("utf-8"))

    def send_object(self, name: str, obj: Any, angle_mode: str = "DEG") -> TransferResult:
        if not self.transport.is_open:
            self.transport.open()
        if isinstance(self.transport, MemoryLoopbackTransport) and self.transport.is_single_loopback:
            frame = pack_transfer(obj, iopar=self.iopar, angle_mode=angle_mode)
            self.last_frame = frame
            self.transport.flush()
            self.transport.write(frame)
            return TransferResult(True, str(self.iopar.get("protocol", "KERMIT")), len(frame), 1, 0, "", name)

        payload = self._encode_obj(obj, angle_mode=angle_mode)
        proto = str(self.iopar.get("protocol", "KERMIT")).upper()
        if proto == "XMODEM":
            return XModemSession().send_bytes(self.transport, payload, on_progress=self.on_progress)
        return KermitSession().send_bytes(self.transport, name, payload, on_progress=self.on_progress)

    def receive_object(self) -> Tuple[str, Any, Optional[str], TransferResult]:
        if not self.transport.is_open:
            self.transport.open()
        if isinstance(self.transport, MemoryLoopbackTransport) and self.transport.is_single_loopback:
            raw = self.transport.read(self.transport.in_waiting(), timeout=0.2) or self.last_frame
            obj, mode = unpack_transfer(raw, iopar=self.iopar)
            return "", obj, mode, TransferResult(True, str(self.iopar.get("protocol", "KERMIT")), len(raw), 1, 0, "")

        proto = str(self.iopar.get("protocol", "KERMIT")).upper()
        if proto == "XMODEM":
            payload, res = XModemSession().receive_bytes(self.transport, on_progress=self.on_progress)
            name = ""
        else:
            name, payload, res = KermitSession().receive_bytes(self.transport, on_progress=self.on_progress)
        if not res.ok:
            raise IOError(res.error)
        obj, mode = self._decode_obj(payload)
        return name, obj, mode, res

    def kget(self, remote_name: str) -> Tuple[Any, Optional[str], TransferResult]:
        if not self.transport.is_open:
            self.transport.open()
        if isinstance(self.transport, MemoryLoopbackTransport) and self.transport.is_single_loopback:
            _, obj, mode, res = self.receive_object()
            return obj, mode, res
        _, payload, res = KermitSession().request_kget(self.transport, remote_name)
        if not res.ok:
            raise IOError(res.error)
        obj, mode = self._decode_obj(payload)
        return obj, mode, res

    def send_finish(self) -> bool:
        if isinstance(self.transport, MemoryLoopbackTransport) and self.transport.is_single_loopback:
            return True
        return KermitSession().send_finish(self.transport)

    def server_handle_once(self, vars_dict: Dict[str, Any], angle_mode: str = "DEG") -> str:
        if not self.transport.is_open:
            self.transport.open()

        def _fetch(name: str) -> bytes:
            if name not in vars_dict:
                raise KeyError(f"Variable no encontrada: {name}")
            return self._encode_obj(vars_dict[name], angle_mode=angle_mode)

        def _store(name: str, payload: bytes) -> None:
            obj, _ = self._decode_obj(payload)
            vars_dict[name] = obj

        return KermitSession().serve_once(self.transport, _fetch, _store)
