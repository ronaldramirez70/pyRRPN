"""Imprime las instrucciones del programa HEX (o de cualquier .prgm)."""

import sys
from pathlib import Path

# Agregar el directorio raíz del proyecto al path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.program import load_program


def dump(path: Path) -> None:
    p = load_program(path)
    print(f"{p.size} instrucciones en {path.name}:")
    for i in range(p.size):
        instr = p.instruction_at(i)
        if instr.arg:
            print(f"  {i:02d}: {instr.op.name} {instr.arg}")
        else:
            print(f"  {i:02d}: {instr.op.name}")


##if __name__ == "__main__":
##    if len(sys.argv) > 1:
##        path = Path(sys.argv[1])
##    else:
##        path = Path(__file__).resolve().parent.parent / "config" / "programs" / "hex.prgm"
##    if not path.exists():
##        print(f"No existe: {path}")
##        sys.exit(1)
##    dump(path)

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
    else:
        path = Path(__file__).resolve().parent.parent / "config" / "programs" / "hex.prgm"
    if not path.exists():
        print(f"No existe: {path}")
        sys.exit(1)
    dump(path)
