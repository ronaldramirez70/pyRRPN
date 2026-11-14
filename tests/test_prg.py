from core.program import Program, Instruction, Op, VMContext
from core.stack import Stack

# Crear programa: STO 02, LBL 03, RCL IND 02, X=Y?, GTO 04, ISG 02, GTO 03, RTN
p = Program()
p.append(Instruction(Op.PUSH, "10.01501"))
p.append(Instruction(Op.STO, "02"))
p.append(Instruction(Op.PUSH, "F"))     # simula el 'F' tecleado
p.append(Instruction(Op.LBL, "03"))
p.append(Instruction(Op.RCL_IND, "02"))
p.append(Instruction(Op.TEST, "X=Y"))
p.append(Instruction(Op.PUSH, "MATCH")) # si matchea, pushea "MATCH"
p.append(Instruction(Op.GTO, "05"))     # salta el resto
p.append(Instruction(Op.ISG, "02"))
p.append(Instruction(Op.GTO, "03"))
p.append(Instruction(Op.RTN))
p.append(Instruction(Op.LBL, "05"))
p.append(Instruction(Op.END))

# Inicializar R10-R15 con 'A'-'F'
regs = {10: "A", 11: "B", 12: "C", 13: "D", 14: "E", 15: "F"}
ctx = VMContext(
    stack=Stack(),
    registers=regs,
    flags={},
    alpha_buffer="",
    dispatch=lambda label, _ctx: None,
)

result = p.run(ctx, max_steps=1000)
print(f"status={result.status}")
print(f"stack.X={ctx.stack.X!r}")
print(f"R02={ctx.registers.get(2)!r}")
