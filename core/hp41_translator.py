"""
core/hp41_translator.py — Traductor VM ↔ texto HP-41C
======================================================

Fase 18 — Import/Export de programas HP-41C en texto plano.

Convierte entre `Program` (VM) y texto HP-41C (el que se escribe en la
calculadora real). Sin PySide6.

Regla #13: no importa gui/ ni PySide6.
"""

from __future__ import annotations

import re
from pathlib import Path

from core.program import Instruction, Op, Program, MODULE_FUNCTIONS

# v1.4.5: mapeo inverso (VM → texto HP-41C) para BINARY
_BINARY_TO_HP41 = {
    "pow": "Y^X",
    "mod": "MOD",
}

# ---------------------------------------------------------------------------
# VM → texto HP-41C
# ---------------------------------------------------------------------------

def _format_number(arg: str) -> str:
    """Convierte "2.0" → "2", "2.5" → "2.5"."""
    try:
        v = float(arg)
        return str(int(v)) if v == int(v) else str(v)
    except (ValueError, TypeError):
        return str(arg)


def _looks_like_xrom_function(arg: str) -> bool:
    """True si arg es una función XROM (contiene letras/dígitos, no empieza con XEQ)."""
    if not arg:
        return False
    if arg.startswith("XEQ "):
        return False
    return _RE_XROM_FUNC.match(arg.upper()) is not None or arg.upper() in _HP41_MISC


def _looks_like_hp41_command(arg: str) -> bool:
    """True si arg es un comando HP-41C (FIX nn, SCI nn, ENG nn, SREG nn, TONE nn)."""
    if not arg:
        return False
    return any(arg.upper().startswith(p) for p in _HP41_CMD_PREFIXES)


def _instruction_to_hp41(instr: Instruction) -> str:
    """Convierte una Instruction a texto HP-41C."""
    op, arg = instr.op, instr.arg
    if op is Op.LBL:
        return f"LBL {arg}"
    if op is Op.GTO:
        return f"GTO {arg}"
    if op is Op.XEQ:
        # v1.4.2: BEEP sigue siendo XEQ (es comando del registry, no nativo)
        if arg == "BEEP":
            return arg
        if arg == "PI":
            return "π"   # v1.4.3: π como tecla, no XEQ π
        if arg == "CLX":
            return "CLX"   # tecla dedicada
        # v1.4.3: funciones de módulos externos → texto original
        if arg in MODULE_FUNCTIONS:
            return arg
        # v1.4.16: funciones XROM genéricas → texto original (sin "XEQ ")
        if _looks_like_xrom_function(arg):
            return arg
        # v1.4.16: FIX/SCI/ENG/SREG/TONE → texto original
        if _looks_like_hp41_command(arg):
            return arg
        return f"XEQ {arg}"
    if op is Op.RTN:
        return "RTN"
    if op is Op.END:
        return "END"
    if op is Op.STOP:
        return "STOP"
    if op is Op.PSE:
        return "PSE"
    if op is Op.PROMPT:
        return "PROMPT"
    if op is Op.TEST:
        return f"{arg}?"   # "X=Y" → "X=Y?"
    if op is Op.PUSH:
        return _format_number(arg or "0")
    if op is Op.ENTER:
        return "ENTER"
    if op is Op.RPN:
        return arg or "+"
    if op is Op.STO:
        return f"STO {arg}"
    if op is Op.RCL:
        return f"RCL {arg}"
    if op is Op.STO_ADD:
        return f"ST+ {arg}"
    if op is Op.STO_SUB:
        return f"ST- {arg}"
    if op is Op.STO_SUB_IND:
        return f"ST- IND {arg}"
    if op is Op.STO_MUL:
        return f"ST* {arg}"
    if op is Op.STO_DIV:
        return f"ST/ {arg}"
    if op is Op.FLAG:
        kind, n = (arg or "").split(":", 1)
        return f"{kind} {n}"
    if op is Op.ALPHA:
        return f'"{arg or ""}"'
    if op is Op.ALPHA_APPEND:
        return f">{arg or ""}"
    if op is Op.CLA:
        return "CLA"
    if op is Op.ASTO:
        return f"ASTO {arg}"
    if op is Op.UNARY:
        return (arg or "").upper()
    if op is Op.BINARY:
        if arg in _BINARY_TO_HP41:
            return _BINARY_TO_HP41[arg]
        return (arg or "").upper()
    if op is Op.ROLL:
        return arg or "RDN"
    if op is Op.ISG:
        return f"ISG {arg}"
    if op is Op.DSE:
        return f"DSE {arg}"
    if op is Op.ISG_IND:
        return f"ISG IND {arg}"
    if op is Op.DSE_IND:
        return f"DSE IND {arg}"
    if op is Op.FIX_IND:
        return f"FIX IND {arg}"
    if op is Op.SCI_IND:
        return f"SCI IND {arg}"
    if op is Op.ENG_IND:
        return f"ENG IND {arg}"
    if op is Op.TONE_IND:
        return f"TONE IND {arg}"
    if op is Op.SREG_IND:
        return f"SREG IND {arg}"
    if op is Op.X_SWAP_IND:
        return f"X<> IND {arg}"
    if op is Op.RCL_IND:
        return f"RCL IND {arg}"
    if op is Op.STO_IND:
        return f"STO IND {arg}"
    if op is Op.ASTO_IND:
        return f"ASTO IND {arg}"
    if op is Op.VIEW:
        return f"VIEW {arg}"
    if op is Op.RCL_IND_X:
        return "RCL IND X"
    if op is Op.STO_IND_X:
        return "STO IND X"
    if op is Op.ARCL:
        return f"ARCL {arg}" if arg else "ARCL"
    if op is Op.ARCL_IND_X:
        return "ARCL IND X"
    if op is Op.ASTO_IND_X:
        return "ASTO IND X"
    if op is Op.ASTO_Y:
        return "ASTO Y"
    if op is Op.CLR:
        return "CLR"
    if op is Op.SWAP_REG:
        return f"X<> {arg}"
    if op is Op.E2:
        return "E2"
    if op is Op.ASHF:
        return "ASHF"
    if op is Op.EQ:
        return "="
    if op is Op.LASTX:
        return "LASTX"
    # v1.5.0: funciones HP-41C nativas
    if op is Op.AVIEW:
        return "AVIEW"
    if op is Op.CLRG:
        return "CLRG"
    if op is Op.CLST:
        return "CLST"
    if op is Op.DEG:
        return "DEG"
    if op is Op.RAD:
        return "RAD"
    if op is Op.GRAD:
        return "GRAD"
    if op is Op.P_R:
        return "P-R"
    if op is Op.R_P:
        return "R-P"
    if op is Op.D_R:
        return "D-R"
    if op is Op.PERCENT:
        return "%"
    if op is Op.PERCENT_CH:
        return "%CH"
    if op is Op.STO_ADD_IND:
         return f"ST+ IND {arg}"
    if op is Op.STO_MUL_IND:
        return f"ST* IND {arg}"
    if op is Op.STO_DIV_IND:
        return f"ST/ IND {arg}"
    if op is Op.GTO_IND:
        return f"GTO IND {arg}"
    if op is Op.XEQ_IND:
        return f"XEQ IND {arg}"
    if op is Op.FLAG_IND:
        kind, n = (arg or "").split(":", 1)
        return f"{kind} IND {n}"
    if op is Op.VIEW_IND:
        return f"VIEW IND {arg}"
    if op is Op.ARCL_IND:
         return f"ARCL IND {arg}"

    return f"{op.name} {arg or ''}".strip()


def to_hp41(program: Program) -> str:
    """Convierte un Program a texto HP-41C (una instrucción por línea)."""
    return "\n".join(_instruction_to_hp41(i) for i in program._instructions)


# ---------------------------------------------------------------------------
# Texto HP-41C → VM
# ---------------------------------------------------------------------------

_HP41_TO_TEST = {
    "X=Y?": "X=Y",
    "X!=Y?": "X!=Y",
    "X#Y?": "X!=Y",
    "X<Y?": "X<Y",
    "X<=Y?": "X<=Y",
    "X>Y?": "X>Y",
    "X>=Y?": "X>=Y",
    "X=0?": "X=0",
    "X#0?": "X!=0",
    "X!=0?": "X!=0",
    "X<0?": "X<0",
    "X>0?": "X>0",
    "X<=0?": "X<=0",
    "X>=0?": "X>=0",
}

_HP41_TO_RPN = {"+": "+", "-": "-", "*": "*", "/": "/"}

_HP41_TO_ROLL = {"RDN": "RDN", "RUP": "RUP", "R^": "R^", "X<>Y": "X<>Y"}

_HP41_TO_UNARY = {
    "SIN": "sin", "COS": "cos", "TAN": "tan",
    "ASIN": "asin", "ACOS": "acos", "ATAN": "atan",
    "ABS": "abs", "LN": "ln", "LOG": "log", "SQRT": "sqrt",
    "INT": "int", "FRC": "frc", "SIGN": "sign", "RND": "round",
    "CHS": "chs", "1/X": "inv", "EXP10": "exp10", "10^X": "exp10", "E^X": "exp",
    "X^2": "square",
    "FACT": "fact",   # v1.4.17
}

_HP41_TO_BINARY = {"Y^X": "pow", "MOD": "mod"}

### v1.4.2: "N E M" (notación científica, ej. "1 E2", "2.5 E-3")
##_RE_SCI = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s+[Ee]\s*(-?\d+)\s*$")

# v1.5.4: aceptar exponente con '+' explícito (ej. "1 E+2")
_RE_SCI = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s+[Ee]\s*([+-]?\d+)\s*$")

# v1.4.16: números con '-' al final (formato HP-41C: "40.4281-" → -40.4281)
_RE_NEG_TRAILING = re.compile(r"^(\d+(?:\.\d+)?)-$")

# v1.4.16: exponentes sueltos "E6-", "E-3", "E10"
_RE_EXP_ONLY = re.compile(r"^E([+-]?\d+)-?$")

# v1.4.16: funciones XROM genéricas "FUNC ;XROM mm,ff"
_RE_XROM_FUNC = re.compile(r"^([A-Z0-9<>?*+\-/]+)\s*;XROM\s+\d+,\d+")

# v1.4.18: punto inicial y '-' al final: ".9-" → -0.9
_RE_LEADING_DOT_NEG = re.compile(r"^(\.\d+)-$")

# v1.4.18: notación científica con '-' al final del exponente: "9.4805 E11-"
_RE_SCI_NEG_EXP = re.compile(r"^(\d+(?:\.\d+)?)\s+E(\d+)-$")

# v1.4.16: instrucciones HP-41C sueltas que no tienen Op propia
_HP41_MISC = {
    # Display / prompt
    "AON", "AOFF", "ADV", "CLD", "CLS",
    # Tiempo
    "HR", "HMS", "HMS+", "HMS-",
    # Ángulos
    "R-D",
    "OCT", "HEX", "DEC", "BIN",
    # Logaritmos
    "LN1+X", "XTOA", "ATOXX", "E^X-1",
    # Stats
    "S+", "S-", "SDEV", "SDEV X", "SDEV Y",
    "MEAN", "MEAN X", "MEAN Y",
    # HP-IL / módulos externos
    "TIME", "CREATE", "CRFLD", "FLSIZE", "GETR", "PSIZE",
    "READR", "READRX", "SAVERX", "SEEKPT", "SEEKR", "SELECT",
    "REMOTE", "WRTRX", "AUTOIO", "ATIME", "OUTA", "PRX",
    "PRBUF", "PRA", "ACCHR", "ACSPEC", "ACA", "SKPCHR", "SKPCOL",
    "MRG", "RDTA", "RDTAX", "WDTA", "WDTAX",
    # HP-IL Time module
    "DATE", "DATE+", "DDAYS", "ATIME24", "XYZALM", "DOW",
    "ADATE", "ALMNOW", "RCLSW", "RUNSW", "SETSW", "STOPSW",
    "SW", "T+X", "ANUM", "APPREC", "CRFLAS", "GETREC", "INSREC",
    "DELREC", "POSFL", "PRPLOTP", "PRREG", "ACX", "BLDSPEC",
}

# v1.4.16: prefijos de comandos HP-41C con argumento (FIX nn, SCI nn, ENG nn, SREG nn, TONE nn)
_HP41_CMD_PREFIXES = ("FIX ", "SCI ", "ENG ", "SREG ", "TONE ")

# v1.4.17: prefijos de comandos XROM del Card Reader (7XXX)
_HP41_XROM_PREFIXES = (
    "7CLREG", "7DSP", "7ENG", "7FIX", "7GSBI", "7GTOI",
    "7ISZ", "7P<>S", "7PRSTK", "7PRTX", "7SCI",
    "7DSZ", "7DSZI", "7RCLS",
)


def _line_to_instruction(line: str) -> Instruction | None:
    """Convierte una línea HP-41C a Instruction. None para ignorar."""
    s = line.strip()
    if not s or s.startswith(";"):
        return None

    # v1.4.18: comandos HP-41C sueltos PRIMERO (antes de RPN, TEST, etc.)
    # Esto captura R-D, HMS+, S-, E^X-1, etc. que contienen "+" o "-"
    # y podrían confundirse con RPN.
    # v1.4.19: normalizar (quitar \xa0, espacios non-breaking)
    s_upper = s.upper().strip().replace("\xa0", " ").strip()
    if s_upper in _HP41_MISC:
        return Instruction(Op.XEQ, s_upper)
    s_upper = s.upper()
    if s_upper in _HP41_MISC:
        return Instruction(Op.XEQ, s_upper)

    # v1.4.17: comandos XROM con prefijo 7XXX (Card Reader) — normalizar arg
    for xrom_cmd in _HP41_XROM_PREFIXES:
        if s_upper.startswith(xrom_cmd):
            m = _RE_XROM_FUNC.match(s_upper)
            func = m.group(1) if m else s_upper.split()[0]
            return Instruction(Op.XEQ, func)

    # v1.4.17: IND nn / IND X/Y/T (indirecto genérico)
    if s_upper.startswith("IND "):
        return Instruction(Op.XEQ, s_upper)

    if s_upper.startswith("GTO IND "):
        return Instruction(Op.GTO_IND, s[8:].strip())
    if s_upper.startswith("XEQ IND "):
        return Instruction(Op.XEQ_IND, s[8:].strip())
    if s_upper.startswith("VIEW IND "):
        return Instruction(Op.VIEW_IND, s[9:].strip())
    if s_upper.startswith("ARCL IND "):
         return Instruction(Op.ARCL_IND, s[9:].strip())

    # LBL / GTO / XEQ <nombre> (quitar comillas de "NAME" → NAME)
    if s_upper.startswith("LBL "):
        label = s[4:].strip()
        if label.startswith('"') and label.endswith('"') and len(label) >= 2:
            label = label[1:-1]
        return Instruction(Op.LBL, label)

    if s_upper.startswith("GTO "):
        label = s[4:].strip()
        if label.startswith('"') and label.endswith('"') and len(label) >= 2:
            label = label[1:-1]
        return Instruction(Op.GTO, label)

    if s_upper.startswith("XEQ "):
        label = s[4:].strip()
        if label.startswith('"') and label.endswith('"') and len(label) >= 2:
            label = label[1:-1]
        return Instruction(Op.XEQ, label)

    # TEST
    if s in _HP41_TO_TEST:
        return Instruction(Op.TEST, _HP41_TO_TEST[s])

    # RPN
    if s in _HP41_TO_RPN:
        return Instruction(Op.RPN, _HP41_TO_RPN[s])

    # ROLL
    if s in _HP41_TO_ROLL:
        return Instruction(Op.ROLL, _HP41_TO_ROLL[s])

    # UNARY
    if s in _HP41_TO_UNARY:
        return Instruction(Op.UNARY, _HP41_TO_UNARY[s])

    # BINARY
    if s in _HP41_TO_BINARY:
        return Instruction(Op.BINARY, _HP41_TO_BINARY[s])

    # Sin arg (v1.4.17: incluye ENTER)
    if s_upper in ("RTN", "END", "STOP", "PSE", "PROMPT", "CLA", "ENTER"):
        return Instruction(Op[s_upper])

    # v1.4.2: LASTX nativo (no es XEQ)
    if s_upper == "LASTX":
        return Instruction(Op.LASTX)

    # v1.4.2: ASTO/ARCL con registros de pila (X, Y) e indirectos
    if s_upper == "ASTO Y":
        return Instruction(Op.ASTO_Y)
    if s_upper == "ASTO IND X":
        return Instruction(Op.ASTO_IND_X)
    if s_upper == "ARCL IND X":
        return Instruction(Op.ARCL_IND_X)
##    # v1.4.3: ST- IND nn (resta indirecta)
##    if s_upper.startswith("ST- IND "):
##        return Instruction(Op.STO_SUB_IND, s[8:].strip())

    for prefix, op in (
        ("FIX IND ", Op.FIX_IND),
        ("SCI IND ", Op.SCI_IND),
        ("ENG IND ", Op.ENG_IND),
        ("ISG IND ", Op.ISG_IND),
        ("DSE IND ", Op.DSE_IND),
        ("TONE IND ", Op.TONE_IND),
        ("SREG IND ", Op.SREG_IND),
        ("X<> IND ", Op.X_SWAP_IND),
    ):
        if s_upper.startswith(prefix):
            arg = s_upper[len(prefix):].strip()
            if arg.isdigit():
                arg = f"{int(arg):02d}"
            return Instruction(op, arg)

    # STO/RCL/ASTO/ISG/DSE/ST+/ST-/ST*/ST/
    for prefix, op in [
        ("ST+ IND ", Op.STO_ADD_IND),
        ("ST- IND ", Op.STO_SUB_IND),
        ("ST* IND ", Op.STO_MUL_IND),
        ("ST/ IND ", Op.STO_DIV_IND),
        ("STO IND ", Op.STO_IND), ("RCL IND ", Op.RCL_IND),
        ("ASTO IND ", Op.ASTO_IND), ("ASTO ", Op.ASTO),
        ("STO ", Op.STO), ("RCL ", Op.RCL),
        ("ST+ ", Op.STO_ADD), ("ST- ", Op.STO_SUB),
        ("ST* ", Op.STO_MUL), ("ST/ ", Op.STO_DIV),
        ("ISG ", Op.ISG), ("DSE ", Op.DSE),
    ]:
        if s_upper.startswith(prefix):
            return Instruction(op, s[len(prefix):].strip())
    # SF/CF/FS?/FC?
    for prefix, kind in [
     ("FS?C IND ", "FS?C"), ("FC?C IND ", "FC?C"),
     ("SF IND ", "SF"), ("CF IND ", "CF"),
     ("FS? IND ", "FS?"), ("FC? IND ", "FC?"),
     ]:
         if s_upper.startswith(prefix):
             return Instruction(Op.FLAG_IND, f"{kind}:{s[len(prefix):].strip()}")

    if s_upper.startswith("FS?C "):
         return Instruction(Op.FLAG, f"FS?C:{s[5:].strip()}")
    if s_upper.startswith("FC?C "):
         return Instruction(Op.FLAG, f"FC?C:{s[5:].strip()}")

    for prefix, kind in [
         ("SF ", "SF"), ("CF ", "CF"),
         ("FS? ", "FS?"), ("FC? ", "FC?"),
     ]:
        if s_upper.startswith(prefix):
             n = s[len(prefix):].strip()
             return Instruction(Op.FLAG, f"{kind}:{n}")
   

    # Alpha "texto"
    if s.startswith('"') and s.endswith('"'):
        return Instruction(Op.ALPHA, s[1:-1])
    # Alpha append >texto o ^texto
    if s.startswith(">") or s.startswith("^"):
        return Instruction(Op.ALPHA_APPEND, s[1:])

    # Número
    try:
        float(s)
        return Instruction(Op.PUSH, s)
    except ValueError:
        pass

    # v1.4.17: números con punto inicial ".171312 E-08"
    m = re.match(r"^(\.\d+)\s+E([+-]?\d+)$", s)
    if m:
        value = float("0" + m.group(1)) * (10 ** int(m.group(2)))
        return Instruction(Op.PUSH, str(value))

    # v1.4.2: HP-41C "N E M" (notación científica, ej. "1 E2", "2.5 E-3")
    m = _RE_SCI.match(s)
    if m:
        mantissa = float(m.group(1))
        exponent = int(m.group(2))
        if mantissa == 1.0 and exponent == 2:
            return Instruction(Op.E2)   # "1 E2" → E2 (fiel al original)
        value = mantissa * (10 ** exponent)
        return Instruction(Op.PUSH, str(value))

    # Fase 18.2
    if s_upper == "VIEW":
        return Instruction(Op.VIEW)
    if s_upper.startswith("VIEW "):
        return Instruction(Op.VIEW, s[5:].strip())
    if s_upper == "RCL IND X":
        return Instruction(Op.RCL_IND_X)
    if s_upper == "STO IND X":
        return Instruction(Op.STO_IND_X)
    if s_upper == "ASTO IND X":
        return Instruction(Op.ASTO_IND_X)
    if s_upper == "ARCL":
        return Instruction(Op.ARCL)
    if s_upper.startswith("ARCL "):
        return Instruction(Op.ARCL, s[5:].strip())
    if s_upper == "CLR":
        return Instruction(Op.CLR)
    if s_upper.startswith("X<> "):
        return Instruction(Op.SWAP_REG, s[4:].strip())
    if s_upper == "E2":
        return Instruction(Op.E2)
    if s_upper == "ASHF":
        return Instruction(Op.ASHF)
    if s == "=":
        return Instruction(Op.EQ)
    # BEEP (instrucción de PyMATH)
    if s_upper == "BEEP":
        return Instruction(Op.XEQ, "BEEP")
    # STO X (indirecto por registro X, sin IND)
    if s_upper == "STO X":
        return Instruction(Op.STO_IND_X)
    # ASTO V (Alpha Store en registro V)
    if s_upper == "ASTO V":
        return Instruction(Op.ASTO, "V")
    # V (VIEW sin arg, muestra X)
    if s_upper == "V":
        return Instruction(Op.VIEW)
    # v1.4.3: π es tecla dedicada en HP-41C, pero internamente XEQ PI
    if s in ("π", "PI", "Pi", "pi"):
        return Instruction(Op.XEQ, "PI")
    if s_upper == "CLX":
        return Instruction(Op.XEQ, "CLX")
    # v1.4.3: funciones de módulos externos → XEQ con warning
    s_no_comment = s.split(";")[0].strip()
    for mod_func, module in MODULE_FUNCTIONS.items():
        if s_no_comment.upper().startswith(mod_func):
            print(f"⚠️ {s.strip()}: módulo externo ({module}), "
                  f"importado como XEQ (fallará en ejecución)")
            return Instruction(Op.XEQ, s_no_comment)

    # v1.4.16: FIX nn / SCI nn / ENG nn
    for mode in ("FIX", "SCI", "ENG"):
        if s_upper.startswith(f"{mode} "):
            return Instruction(Op.XEQ, s_upper)

    # v1.4.16: SREG nn
    if s_upper.startswith("SREG "):
        return Instruction(Op.XEQ, s_upper)

    # v1.4.16: TONE nn
    if s_upper.startswith("TONE "):
        return Instruction(Op.XEQ, s_upper)

    # v1.4.16: números con '-' al final (formato HP-41C)
    m = _RE_NEG_TRAILING.match(s)
    if m:
        return Instruction(Op.PUSH, "-" + m.group(1))

    # v1.4.16: exponentes sueltos "E6-", "E-3"
    m = _RE_EXP_ONLY.match(s)
    if m:
        exp = m.group(1)
        if exp.startswith("-"):
            return Instruction(Op.PUSH, f"1e{exp}")
        if exp.endswith("-"):
            return Instruction(Op.PUSH, f"1e-{exp[:-1]}")
        return Instruction(Op.PUSH, f"1e{exp}")

    # v1.4.18: números con punto inicial y '-' al final: ".9-" → -0.9
    m = _RE_LEADING_DOT_NEG.match(s)
    if m:
        return Instruction(Op.PUSH, "-0" + m.group(1))

    # v1.4.18: notación científica con '-' al final del exponente: "9.4805 E11-"
    m = _RE_SCI_NEG_EXP.match(s)
    if m:
        value = float(m.group(1)) * (10 ** (-int(m.group(2))))
        return Instruction(Op.PUSH, str(value))

    # v1.4.18: punto solo "." → 0
    if s == ".":
        return Instruction(Op.PUSH, "0")

    # v1.4.16: funciones XROM genéricas (módulos externos)
    m = _RE_XROM_FUNC.match(s_upper)
    if m:
        func = m.group(1)
        print(f"⚠️ {s.strip()}: módulo externo XROM, importado como XEQ")
        return Instruction(Op.XEQ, func)

    # v1.4.19: "3.3058- E9-" → -3.3058e-9
    m = re.match(r"^(\d+(?:\.\d+)?)-\s+E(\d+)-$", s)
    if m:
        mantissa = -float(m.group(1))
        exponent = -int(m.group(2))
        value = mantissa * (10 ** exponent)
        return Instruction(Op.PUSH, str(value))
        # v1.5.0: funciones HP-41C nativas → Op específica
    if s_upper == "AVIEW":
        return Instruction(Op.AVIEW)
    if s_upper == "CLRG":
        return Instruction(Op.CLRG)
    if s_upper == "CLST":
        return Instruction(Op.CLST)
    if s_upper == "DEG":
        return Instruction(Op.DEG)
    if s_upper == "RAD":
        return Instruction(Op.RAD)
    if s_upper == "GRAD":
        return Instruction(Op.GRAD)
    if s_upper == "P-R":
        return Instruction(Op.P_R)
    if s_upper == "R-P":
        return Instruction(Op.R_P)
    if s_upper == "D-R":
        return Instruction(Op.D_R)
    if s == "%":
        return Instruction(Op.PERCENT)
    if s_upper == "%CH":
        return Instruction(Op.PERCENT_CH)
    

    raise ValueError(f"unknown instruction: {s}")


def from_hp41(text: str) -> Program:
    """Convierte texto HP-41C a Program."""
    if text.startswith("\ufeff"):
        text = text[1:]
    p = Program()
    for line in text.splitlines():
        if line.startswith("\ufeff"):
            line = line[1:]
        instr = _line_to_instruction(line)
        if instr is not None:
            p.append(instr)
    return p


# ---------------------------------------------------------------------------
# Persistencia en texto HP-41C (.hp41)
# ---------------------------------------------------------------------------

def save_hp41(program: Program, path: "str | Path") -> None:
    """Escribe program a path en texto HP-41C."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(to_hp41(program), encoding="utf-8")


def load_hp41(path: "str | Path") -> Program:
    """Lee program desde path (texto HP-41C)."""
    path = Path(path)
    return from_hp41(path.read_text(encoding="utf-8"))
