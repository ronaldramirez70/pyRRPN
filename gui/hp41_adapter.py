"""Adaptador entre HP41Window y MainWindow (v1.9.0).

Permite que la GUI HP-41 comparta el motor de la GUI actual
(MainWindow) sin duplicar Stack, VMContext, Program ni VFD.
"""

class HP41Adapter:
    """Envuelve MainWindow para que HP41Window lo use como motor.

    - press_key(key_id): delega a MainWindow.press_key().
    - get_display(): lee el texto actual del display de MainWindow.
    - get_annunciators(): lee los annunciators actuales de MainWindow.
    """

    def __init__(self, main_window):
        self.mw = main_window

    def press_key(self, key_id):
        self.mw.press_key(key_id)

    def get_display(self):
        return self.mw.display.text()

    def get_annunciators(self):
        return self.mw.annunciators.text()