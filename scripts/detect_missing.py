# scripts/detect_missing.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.hp41_translator import from_hp41
from core.program import Op, MODULE_FUNCTIONS
from core.operators import OPERATORS


def analyze(txt_path: Path) -> dict:
    """Parsea txt_path y retorna funciones XEQ no resueltas."""
    text = txt_path.read_text(encoding="utf-8", errors="replace")
    program = from_hp41(text)

    # Implementadas en core/operators.py
    known = set(OPERATORS.keys())
    # Implementadas en gui/xeq_registry.py (casos especiales del parser)
    known |= {"PI", "CLX", "BEEP"}
    # Módulos externos: NO implementados (solo importados)
    external = set(MODULE_FUNCTIONS.keys())

    xeq_all = []
    missing_external = set()
    missing_unknown = set()

    for instr in program._instructions:
        if instr.op is Op.XEQ:
            label = (instr.arg or "").upper()
            xeq_all.append(label)
            if not label:
                continue
            if label in known:
                continue
            if label in external:
                missing_external.add(label)
            else:
                missing_unknown.add(label)

    return {
        "file": txt_path.name,
        "instructions": program.size,
        "xeq_total": len(xeq_all),
        "xeq_labels": sorted(set(xeq_all)),
        "missing_external": sorted(missing_external),
        "missing_unknown": sorted(missing_unknown),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python scripts/detect_missing.py <archivo.txt>")
        sys.exit(1)
    txt = Path(sys.argv[1])
    r = analyze(txt)
    print(f"Archivo:            {r['file']}")
    print(f"Instrucciones:      {r['instructions']}")
    print(f"XEQ totales:        {r['xeq_total']}")
    print(f"XEQ únicos:         {r['xeq_labels']}")
    print(f"Módulos externos:   {r['missing_external']}  (no implementados)")
    print(f"XEQ desconocidos:   {r['missing_unknown']}  (faltan en pyRRPN)")
