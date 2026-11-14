# scripts/batch_analyze.py
"""
Analiza todos los .txt en C:/v41/txt y agrupa funciones XEQ faltantes.
Filtra falsos positivos:
- Archivos que empiezan con "_" (logs).
- Labels numéricos (00, 01, ...) y alfabéticos (A, B, ...).
- Strings entre comillas ("BOOM", "SIZE?", ...).
"""

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.hp41_translator import from_hp41
from core.program import Op, MODULE_FUNCTIONS
from core.operators import OPERATORS

TXT_DIR = Path("C:/v41/txt")
REPORT = Path("C:/v41/REPORT_MISSING.md")


def _is_label_or_string(label: str) -> bool:
    """True si label es un label numérico/alfabético o un string (no una función)."""
    if not label:
        return True
    # String entre comillas
    if label.startswith('"') and label.endswith('"'):
        return True
    # Label numérico (00, 01, ..., 99) o con 3 dígitos
    if label.isdigit():
        return True
    # Label alfabético (A, B, ..., Z)
    if len(label) == 1 and label.isalpha():
        return True
    return False


def analyze_file(txt_path: Path) -> dict:
    """Retorna dict con XEQ únicos, externos, desconocidos, o error."""
    result = {
        "file": txt_path.name,
        "ok": False,
        "error": None,
        "instructions": 0,
        "xeq_labels": set(),
        "external": set(),
        "unknown": set(),
    }
    try:
        text = txt_path.read_text(encoding="utf-8", errors="replace")
        program = from_hp41(text)
        result["instructions"] = program.size
        known = set(OPERATORS.keys()) | {"PI", "CLX", "BEEP"}
        external = set(MODULE_FUNCTIONS.keys())
        for instr in program._instructions:
            if instr.op is Op.XEQ:
                label = (instr.arg or "").upper()
                if not label:
                    continue
                result["xeq_labels"].add(label)
                if label in known:
                    continue
                if _is_label_or_string(label):
                    continue
                if label in external:
                    result["external"].add(label)
                else:
                    result["unknown"].add(label)
        result["ok"] = True
    except Exception as e:
        result["error"] = str(e)
    return result


def main():
    
    # v1.4.18: excluir archivos que empiezan con "_" (logs, no programas)
    txt_files = [
        f for f in sorted(TXT_DIR.glob("*.txt"))
        if not f.name.startswith("_")
    ]
    print(f"Analizando {len(txt_files)} archivos .txt\n")

    external_map = defaultdict(set)
    unknown_map = defaultdict(set)
    parse_failures = []
    ok_count = 0

    for i, txt in enumerate(txt_files, 1):
        r = analyze_file(txt)
        if not r["ok"]:
            parse_failures.append(r)
            print(f"[{i:3d}/{len(txt_files)}] {txt.name:20s} FAIL: {r['error']}")
            continue
        ok_count += 1
        for func in r["external"]:
            external_map[func].add(txt.name)
        for func in r["unknown"]:
            unknown_map[func].add(txt.name)
        if r["external"] or r["unknown"]:
            status = f"ext={sorted(r['external'])} unk={sorted(r['unknown'])}"
        else:
            status = "OK"
        print(f"[{i:3d}/{len(txt_files)}] {txt.name:20s} {status}")

    lines = []
    lines.append("# Reporte de funciones XEQ faltantes en pyRRPN\n\n")
    lines.append(f"**Archivos analizados**: {len(txt_files)}\n\n")
    lines.append(f"**OK**: {ok_count}\n\n")
    lines.append(f"**Fallos de parseo**: {len(parse_failures)}\n\n")

    lines.append("\n## 1. Funciones de módulos externos (no implementadas)\n\n")
    lines.append(f"**Total**: {len(external_map)}\n\n")
    lines.append("| Función | Módulo | Archivos | N° |\n")
    lines.append("|---|---|---|---|\n")
    for func in sorted(external_map):
        module = MODULE_FUNCTIONS.get(func, "desconocido")
        files = sorted(external_map[func])
        sample = ", ".join(files[:3])
        if len(files) > 3:
            sample += f", ... (+{len(files) - 3})"
        lines.append(f"| `{func}` | {module} | {sample} | {len(files)} |\n")

    lines.append("\n## 2. Funciones XEQ desconocidas (faltan en pyRRPN)\n\n")
    lines.append(f"**Total**: {len(unknown_map)}\n\n")
    lines.append("| Función | Archivos | N° |\n")
    lines.append("|---|---|---|\n")
    for func in sorted(unknown_map):
        files = sorted(unknown_map[func])
        sample = ", ".join(files[:3])
        if len(files) > 3:
            sample += f", ... (+{len(files) - 3})"
        lines.append(f"| `{func}` | {sample} | {len(files)} |\n")

    if parse_failures:
        lines.append("\n## 3. Fallos de parseo\n\n")
        lines.append(f"**Total**: {len(parse_failures)}\n\n")
        lines.append("| Archivo | Error |\n")
        lines.append("|---|---|\n")
        for f in parse_failures:
            err = (f["error"] or "")[:100]
            lines.append(f"| `{f['file']}` | {err} |\n")

    REPORT.write_text("".join(lines), encoding="utf-8")
    print(f"\n=== Resumen ===")
    print(f"OK:                {ok_count}/{len(txt_files)}")
    print(f"Fallos:            {len(parse_failures)}")
    print(f"Módulos externos:  {len(external_map)} funciones")
    print(f"XEQ desconocidos:  {len(unknown_map)} funciones")
    print(f"\nReporte: {REPORT}")


if __name__ == "__main__":
    main()
