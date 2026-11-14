"""
tests/__init__.py — Fuerza UTF-8 en stdout/stderr para tests.
Evita UnicodeEncodeError con '→' (cp1252) en consolas Windows.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
