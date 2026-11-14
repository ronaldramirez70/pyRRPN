# =========================================================
# pyRRPN - Assets (rutas a BMPs)
# Archivo: gui/assets.py
# =========================================================

import os


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.abspath(os.path.join(BASE_DIR, "..", "assets"))


def bmp(name):
    """Devuelve la ruta absoluta a un BMP en assets/.

    Imprime un aviso si el archivo no existe (útil para debug).
    """
    path = os.path.join(ASSETS, name)
    if not os.path.exists(path):
        print("❌ BMP NO ENCONTRADO:", path)
    return path
