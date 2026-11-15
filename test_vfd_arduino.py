"""Test completo del VFD con Arduino.

Manda strings con letras y números al VFD físico.
Verifica visualmente que el VFD los muestra.

Uso:
    python test_vfd_arduino.py
"""

import time
from vfd.vfd import VFD


def main():
    print("=" * 60)
    print("TEST COMPLETO DEL VFD CON ARDUINO")
    print("=" * 60)
    print()

    vfd = VFD(port="COM3", baud=9600)
    if not vfd.is_available():
        print("❌ VFD no disponible (COM3 no abierto)")
        print("   Verificá:")
        print("   1. Arduino conectado a COM3")
        print("   2. Sketch cargado (con Serial.begin(9600))")
        print("   3. Monitor Serie cerrado")
        return

    print("✅ VFD conectada")
    print()

    # --- Test 1: strings con letras ---
    print("Test 1: strings con letras")
    tests = [
        ("DONE", ""),
        ("HALT", ""),
        ("LISTO", ""),
        ("ERROR", ""),
        ("[PROMPT]", ""),
        ("HOLA", "MUNDO"),
        ("HP41", "VFD"),
    ]
    for l1, l2 in tests:
        print(f"  → enviando {l1!r} | {l2!r}")
        vfd.write(l1, l2)
        time.sleep(1.0)

    # --- Test 2: strings con números ---
    print()
    print("Test 2: strings con números")
    tests = [
        (" 0.0000", ""),
        (" 1.7321", ""),
        (" 25.0000", ""),
        ("-2.5000", ""),
        (" 123.4567", ""),
    ]
    for l1, l2 in tests:
        print(f"  → enviando {l1!r} | {l2!r}")
        vfd.write(l1, l2)
        time.sleep(1.0)

    # --- Test 3: dos líneas ---
    print()
    print("Test 3: dos líneas")
    tests = [
        ("LINEA 1", "LINEA 2"),
        ("HP-41C", "PYRRPN"),
        ("X=25.0", "Y=3.14"),
    ]
    for l1, l2 in tests:
        print(f"  → enviando {l1!r} | {l2!r}")
        vfd.write(l1, l2)
        time.sleep(1.5)

    # --- Test 4: limpiar ---
    print()
    print("Test 4: limpiar VFD")
    vfd.clear()
    time.sleep(0.5)

    vfd.close()
    print()
    print("=" * 60)
    print("FIN DEL TEST")
    print("=" * 60)
    print()
    print("¿Qué mostró el VFD en cada test?")
    print("  - Si mostró DONE, HALT, LISTO, ERROR, [PROMPT], HOLA, MUNDO:")
    print("    ✅ El VFD funciona con letras.")
    print("  - Si mostró solo números (0.0000, 1.7321, etc.):")
    print("    ❌ El VFD no muestra letras. Problema: sketch o VFD.")
    print("  - Si no mostró nada:")
    print("    ❌ El VFD no recibe datos. Problema: cableado o baud rate.")


if __name__ == "__main__":
    main()
