# scripts/raw_to_hp41.py
"""
Convierte un .raw (bytecode HP-41C) a .txt (texto HP-41C) usando hp41uc.

Uso:
    python scripts/raw_to_hp41.py C:/v41/raw/hexp67.raw C:/v41/txt/hexp67.txt
"""

import subprocess
import sys
from pathlib import Path

HP41UC = Path("C:/pyRRPN/Win32App_x86/hp41uc.exe")


def raw_to_hp41(raw_path: Path, out_path: Path) -> dict:
    """Convierte raw_path → out_path. Retorna dict con resultado."""
    result = {
        "raw": str(raw_path),
        "out": str(out_path),
        "ok": False,
        "stdout": "",
        "stderr": "",
        "error": None,
        "lines": 0,
    }
    if not raw_path.exists():
        result["error"] = f"no existe: {raw_path}"
        return result
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        # Sintaxis oficial: /r=in /t=out
        proc = subprocess.run(
            [str(HP41UC), f"/r={raw_path}", f"/t={out_path}"],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(raw_path.parent),  # hp41uc es DOS, mejor cwd en raw
        )
        result["stdout"] = proc.stdout
        result["stderr"] = proc.stderr
        result["ok"] = proc.returncode == 0 and out_path.exists()
        if not result["ok"]:
            result["error"] = f"returncode={proc.returncode}"
        elif out_path.exists():
            text = out_path.read_text(encoding="utf-8", errors="replace")
            result["lines"] = len(text.splitlines())
    except Exception as e:
        result["error"] = str(e)
    return result


def main():
    if len(sys.argv) != 3:
        print("Uso: python scripts/raw_to_hp41.py <input.raw> <output.txt>")
        sys.exit(1)
    raw = Path(sys.argv[1])
    out = Path(sys.argv[2])
    r = raw_to_hp41(raw, out)
    print(f"raw:      {r['raw']}")
    print(f"out:      {r['out']}")
    print(f"ok:       {r['ok']}")
    print(f"líneas:   {r['lines']}")
    if r["stdout"]:
        print(f"stdout:   {r['stdout'].strip()[:500]}")
    if r["stderr"]:
        print(f"stderr:   {r['stderr'].strip()[:500]}")
    if r["error"]:
        print(f"error:    {r['error']}")
    if r["ok"] and out.exists():
        lines = out.read_text(encoding="utf-8", errors="replace").splitlines()
        print("--- primeras 10 líneas ---")
        for line in lines[:10]:
            print(f"  {line}")


if __name__ == "__main__":
    main()
