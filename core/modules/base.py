# =========================================================
# pyRRPN - PyModule base
# Archivo: core/modules/base.py
# =========================================================

class PyModule:

    
    """Clase base para módulos Python de pyRRPN.

    Un PyModule encapsula un conjunto de comandos que se registran
    en MainWindow.xeq_registry y se ejecutan con XEQ <NOMBRE>.

    Atributos:
        NAME:    nombre del módulo (ej. "PyMATH").
        VERSION: versión del módulo.
        w:       referencia a MainWindow.

    Métodos a sobrescribir:
        functions():         dict {nombre_comando: callable}
        key_assignments():   dict {tecla_id: nombre_comando}
        catalog():           lista de nombres de comandos

    Hooks opcionales (para input interactivo):
        is_pending():          True si el módulo espera input
        handle_pending_key():  consume una tecla si el módulo está pendiente
    """
   
    NAME = "BASE"
    VERSION = "1.0"

    def __init__(self, main_window):
        self.w = main_window

    def functions(self):
        """Devuelve {nombre: callable}."""
        return {}

    def key_assignments(self):
        """Devuelve {tecla: nombre_funcion} (opcional)."""
        return {}

    def catalog(self):
        return list(self.functions().keys())
    
    def categories(self):
        """Devuelve {categoría: [nombres de comandos]}.

        Si no se sobrescribe, devuelve {} (sin categorías).
        Los comandos no listados aparecerán como 'Otros' en el catálogo.
        """
        return {}

    def is_pending(self):
        """True si el módulo está esperando una entrada del usuario."""
        return False

    def handle_pending_key(self, key_id, entry, typing):
        """Devuelve True si consumió la tecla, False si no.

        key_id: id de la tecla ('tecla41' para ENTER)
        entry:  texto actual del buffer (str)
        typing: True si el usuario está escribiendo
        """
        return False
