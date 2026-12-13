from __future__ import annotations

import json
import re
import zlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from core.hp48_objects import (
    HP48Algebraic,
    HP48Array,
    HP48Binary,
    HP48Complex,
    HP48Directory,
    HP48Library,
    HP48List,
    HP48Program,
    HP48String,
    format_hp48_object,
    parse_hp48_object,
)

_HP_HEADER_RE = re.compile(r"^%%HP:\s*([^;]*);\s*", re.IGNORECASE)
_MODE_MAP = {"D": "DEG", "R": "RAD", "G": "GRAD"}
_REV_MODE_MAP = {"DEG": "D", "RAD": "R", "GRAD": "G"}
_BINARY_MAGIC = b"HPHP48-R"


def _full_num_fmt(v: float) -> str:
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return repr(float(v))


def serialize_hp48_file(obj: Any, angle_mode: str = "DEG") -> str:
    """Serializa un objeto o programa HP-48GX a formato texto .hp48."""
    mode_code = _REV_MODE_MAP.get((angle_mode or "DEG").upper(), "D")
    header = f"%%HP: T(3)A({mode_code})F(.);"
    body = format_hp48_object(obj, _full_num_fmt)
    return f"{header}\n{body}\n"


def deserialize_hp48_file(text: str) -> Tuple[Any, Optional[str]]:
    """Lee texto .hp48 y retorna (objeto_hp48, angle_mode_o_None)."""
    raw = (text or "").lstrip("\ufeff").strip()
    if not raw:
        raise ValueError("Archivo HP-48 vacio")
    detected_mode: Optional[str] = None
    m = _HP_HEADER_RE.match(raw)
    if m:
        hdr = m.group(1)
        am = re.search(r"A\(([DRG])\)", hdr, re.IGNORECASE)
        if am:
            detected_mode = _MODE_MAP.get(am.group(1).upper())
        raw = raw[m.end():].strip()
    if not raw:
        raise ValueError("Archivo HP-48 sin contenido tras cabecera")
    obj = parse_hp48_object(raw)
    if isinstance(obj, str):
        raise ValueError(f"Objeto HP-48 no reconocido: {raw[:60]}")
    return obj, detected_mode


def save_hp48_file(
    obj: Any,
    path: Path | str,
    angle_mode: str = "DEG",
    binary: bool = False,
) -> Path:
    p = Path(path)
    if binary:
        p.write_bytes(encode_hp48_binary(obj, angle_mode=angle_mode))
    else:
        p.write_text(serialize_hp48_file(obj, angle_mode=angle_mode), encoding="utf-8")
    return p


def load_hp48_file(path: Path | str) -> Tuple[Any, Optional[str]]:
    p = Path(path)
    raw_bytes = p.read_bytes()
    if is_hp48_binary(raw_bytes):
        return decode_hp48_binary(raw_bytes)
    return deserialize_hp48_file(raw_bytes.decode("utf-8"))


# --- Formato binario HP-48GX (HPHP48-R) ---


def is_hp48_binary(data: bytes) -> bool:
    return isinstance(data, (bytes, bytearray)) and bytes(data).startswith(b"HPHP48-")


def encode_hp48_binary(obj: Any, angle_mode: str = "DEG") -> bytes:
    """Codifica un objeto HP-48GX con cabecera HPHP48-R y checksum CRC32."""
    text_repr = serialize_hp48_file(obj, angle_mode=angle_mode)
    payload = json.dumps({"angle_mode": angle_mode, "text": text_repr}, ensure_ascii=True).encode("utf-8")
    crc = zlib.crc32(payload) & 0xFFFFFFFF
    return _BINARY_MAGIC + crc.to_bytes(4, "big") + payload


def decode_hp48_binary(data: bytes) -> Tuple[Any, Optional[str]]:
    raw = bytes(data)
    if not raw.startswith(_BINARY_MAGIC) or len(raw) < len(_BINARY_MAGIC) + 4:
        raise ValueError("Cabecera binaria HPHP48-R invalida")
    expected_crc = int.from_bytes(raw[len(_BINARY_MAGIC):len(_BINARY_MAGIC) + 4], "big")
    payload = raw[len(_BINARY_MAGIC) + 4:]
    actual_crc = zlib.crc32(payload) & 0xFFFFFFFF
    if actual_crc != expected_crc:
        raise ValueError("Checksum CRC32 binario invalido")
    info = json.loads(payload.decode("utf-8"))
    obj, det = deserialize_hp48_file(info["text"])
    return obj, det or info.get("angle_mode")


# --- IOPAR (parametros de comunicaciones HP-48GX) ---


def default_iopar() -> Dict[str, Any]:
    return {
        "baud": 9600,
        "parity": 0,          # 0: None, 1: Odd, 2: Even
        "receive_pace": 0,    # XON/XOFF
        "transmit_pace": 0,
        "protocol": "KERMIT", # KERMIT | XMODEM
        "checksum": 3,        # 1..3
        "translate": 3,       # 0..3
        "transfer_mode": "ASCII",  # ASCII | BIN
    }


def iopar_to_list(iopar: Dict[str, Any]) -> List[Any]:
    return [
        float(iopar.get("baud", 9600)),
        float(iopar.get("parity", 0)),
        float(iopar.get("receive_pace", 0)),
        float(iopar.get("transmit_pace", 0)),
        HP48String(str(iopar.get("protocol", "KERMIT"))),
        float(iopar.get("checksum", 3)),
        float(iopar.get("translate", 3)),
        HP48String(str(iopar.get("transfer_mode", "ASCII"))),
    ]


# --- Protocolo Kermit (framing basico 1-byte checksum) ---


def _tochar(val: int) -> int:
    return (val & 0x7F) + 32


def _unchar(ch: int) -> int:
    return (ch - 32) & 0x7F


def kermit_build_packet(seq: int, ptype: str, data: bytes = b"") -> bytes:
    if len(ptype) != 1:
        raise ValueError("Tipo de paquete Kermit debe ser 1 caracter")
    seq_c = _tochar(seq % 64)
    type_c = ord(ptype[0])
    length = len(data) + 3
    len_c = _tochar(length)
    core = bytes([len_c, seq_c, type_c]) + data
    s = sum(core)
    chk = _tochar(((s + ((s & 0xC0) >> 6)) & 0x3F))
    return bytes([0x01]) + core + bytes([chk, 0x0D])


def kermit_parse_packet(pkt: bytes) -> Tuple[int, str, bytes]:
    raw = bytes(pkt).rstrip(b"\r\n")
    if len(raw) < 5 or raw[0] != 0x01:
        raise ValueError("Paquete Kermit invalido")
    length = _unchar(raw[1])
    if len(raw) < length + 2:
        raise ValueError("Longitud Kermit inconsistente")
    core = raw[1:1 + length]
    chk_recv = raw[1 + length]
    s = sum(core)
    chk_exp = _tochar(((s + ((s & 0xC0) >> 6)) & 0x3F))
    if chk_recv != chk_exp:
        raise ValueError("Checksum Kermit invalido")
    seq = _unchar(core[1])
    ptype = chr(core[2])
    data = core[3:]
    return seq, ptype, data


# --- Protocolo XMODEM (bloques de 128 bytes, CRC-16/XMODEM o checksum) ---


def _crc16_xmodem(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def xmodem_build_block(block_num: int, data: bytes, use_crc16: bool = True) -> bytes:
    padded = (data[:128]).ljust(128, b"\x1a")
    bnum = block_num & 0xFF
    header = bytes([0x01, bnum, 0xFF - bnum])
    if use_crc16:
        crc = _crc16_xmodem(padded)
        return header + padded + crc.to_bytes(2, "big")
    chk = sum(padded) & 0xFF
    return header + padded + bytes([chk])


def xmodem_parse_block(block: bytes, use_crc16: bool = True) -> Tuple[int, bytes]:
    expected_len = 3 + 128 + (2 if use_crc16 else 1)
    if len(block) != expected_len or block[0] != 0x01:
        raise ValueError("Bloque XMODEM invalido")
    bnum = block[1]
    if (bnum + block[2]) != 0xFF:
        raise ValueError("Complemento de bloque XMODEM invalido")
    payload = block[3:131]
    if use_crc16:
        crc_recv = int.from_bytes(block[131:133], "big")
        if crc_recv != _crc16_xmodem(payload):
            raise ValueError("CRC16 XMODEM invalido")
    else:
        if block[131] != (sum(payload) & 0xFF):
            raise ValueError("Checksum XMODEM invalido")
    return bnum, payload.rstrip(b"\x1a")


# --- Empaquetado unificado de transferencia (base para API serial/USB futuro) ---


def pack_transfer(
    obj: Any,
    iopar: Optional[Dict[str, Any]] = None,
    angle_mode: str = "DEG",
) -> bytes:
    cfg = iopar or default_iopar()
    mode = str(cfg.get("transfer_mode", "ASCII")).upper()
    proto = str(cfg.get("protocol", "KERMIT")).upper()
    if mode == "BIN":
        payload = encode_hp48_binary(obj, angle_mode=angle_mode)
    else:
        payload = serialize_hp48_file(obj, angle_mode=angle_mode).encode("utf-8")
    if proto == "XMODEM":
        return xmodem_build_block(1, payload, use_crc16=True)
    return kermit_build_packet(0, "D", payload)


def unpack_transfer(
    frame: bytes,
    iopar: Optional[Dict[str, Any]] = None,
) -> Tuple[Any, Optional[str]]:
    cfg = iopar or default_iopar()
    proto = str(cfg.get("protocol", "KERMIT")).upper()
    if proto == "XMODEM" or (len(frame) in (132, 133) and frame[0] == 0x01 and (frame[1] + frame[2]) == 0xFF):
        _, payload = xmodem_parse_block(frame, use_crc16=(len(frame) == 133))
    else:
        _, _, payload = kermit_parse_packet(frame)
    if is_hp48_binary(payload):
        return decode_hp48_binary(payload)
    return deserialize_hp48_file(payload.decode("utf-8"))
