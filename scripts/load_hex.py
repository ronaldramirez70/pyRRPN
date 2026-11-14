"""Carga el programa HEX en config/programs/hex.prgm."""

import sys
from pathlib import Path

# Agregar el directorio raíz del proyecto al path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.program import Instruction, Op, Program, save_program

p = Program()

# LBL HEX
p.append(Instruction(Op.LBL, "HEX"))

# ^A ... ^F, ASTO 10 ... ASTO 15
for letter, reg in [("A", "10"), ("B", "11"), ("C", "12"),
                     ("D", "13"), ("E", "14"), ("F", "15")]:
    p.append(Instruction(Op.ALPHA_APPEND, letter))
    p.append(Instruction(Op.ASTO, reg))

# 0 STO 00
p.append(Instruction(Op.PUSH, "0"))
p.append(Instruction(Op.STO, "00"))

# LBL 01
p.append(Instruction(Op.LBL, "01"))

# 1 ST+ 00
p.append(Instruction(Op.PUSH, "1"))
p.append(Instruction(Op.STO_ADD, "00"))

# CF 22, CF 23
p.append(Instruction(Op.FLAG, "CF:22"))
p.append(Instruction(Op.FLAG, "CF:23"))

# "INPUT?" PROMPT (reemplazo, no append)
p.append(Instruction(Op.ALPHA, "INPUT?"))
p.append(Instruction(Op.PROMPT))

# FS? 22 GTO 02
p.append(Instruction(Op.FLAG, "FS?:22"))
p.append(Instruction(Op.GTO, "02"))

# FS? 23 GTO 04
p.append(Instruction(Op.FLAG, "FS?:23"))
p.append(Instruction(Op.GTO, "04"))

# GTO 01
p.append(Instruction(Op.GTO, "01"))

# LBL 04
p.append(Instruction(Op.LBL, "04"))

# ASTO X
p.append(Instruction(Op.ASTO, "X"))

# 10.01501 STO 02
p.append(Instruction(Op.PUSH, "10.01501"))
p.append(Instruction(Op.STO, "02"))

# LBL 05
p.append(Instruction(Op.LBL, "05"))

# RDN
p.append(Instruction(Op.ROLL, "RDN"))

# RCL IND 02
p.append(Instruction(Op.RCL_IND, "02"))

# X=Y? GTO 06
p.append(Instruction(Op.TEST, "X=Y"))
p.append(Instruction(Op.GTO, "06"))

# ISG 02 GTO 05
p.append(Instruction(Op.ISG, "02"))
p.append(Instruction(Op.GTO, "05"))

# RTN
p.append(Instruction(Op.RTN))

# LBL 06
p.append(Instruction(Op.LBL, "06"))

# RCL 02 INT
p.append(Instruction(Op.RCL, "02"))
p.append(Instruction(Op.UNARY, "int"))

# LBL 02
p.append(Instruction(Op.LBL, "02"))

# 1 RCL 00 X>Y? GTO 03
p.append(Instruction(Op.PUSH, "1"))
p.append(Instruction(Op.RCL, "00"))
p.append(Instruction(Op.TEST, "X>Y"))
p.append(Instruction(Op.GTO, "03"))

# RDN RDN 16 * STO 03 GTO 01
p.append(Instruction(Op.ROLL, "RDN"))
p.append(Instruction(Op.ROLL, "RDN"))
p.append(Instruction(Op.PUSH, "16"))
p.append(Instruction(Op.RPN, "*"))
p.append(Instruction(Op.STO, "03"))
p.append(Instruction(Op.GTO, "01"))

# LBL 03
p.append(Instruction(Op.LBL, "03"))

# RDN RDN ST+ 03 RCL 03 END
p.append(Instruction(Op.ROLL, "RDN"))
p.append(Instruction(Op.ROLL, "RDN"))
p.append(Instruction(Op.STO_ADD, "03"))
p.append(Instruction(Op.RCL, "03"))
p.append(Instruction(Op.END))

# Guardar
path = Path(__file__).resolve().parent.parent / "config" / "programs" / "hex.prgm"
save_program(p, path)
print(f"Guardado {path} ({p.size} instrucciones)")
