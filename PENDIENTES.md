# PENDIENTES — pyRRPN

Estado: verificación de presentación U/V cerrada (8/8). Commit `ebe4a7b`.
Los puntos siguientes son mejoras/correcciones para etapas posteriores.

## 1. Tests

- [ ] Extraer helper `reset_flags(win, n=56)` para evitar duplicación en
      `tests/test_calculator.py`, `tests/test_integration.py`,
      `tests/test_end_to_end.py` (4 sitios).
- [ ] Renombrar el test de `tests/test_complex_mode.py` que ahora verifica
      presentación U/V (el nombre antiguo ya no describe el comportamiento).
- [ ] Añadir test complementario: Flag 9 ON → `C+` **no** toca U/V
      (protege la redirección de `mainwindow.py`).
- [ ] Opcional: reemplazar el bucle `for i in range(56): flags_numeric[i] = False`
      por `self.w.flags_numeric = [False] * 56`.

## 2. Código — `core/modules/math_module.py`

- [ ] `magz()`: decidir si debe escribir `R01 = 0.0` para dejar V consistente
      (ahora solo escribe `R00`; `R01` conserva el valor previo).
- [ ] `magz()`: líneas en blanco excesivas antes de "HELPERS COMPLEJOS".
- [ ] `magz()`: valorar usar `_present_uv()` en lugar de lógica inline
      (o un helper `_present_uv_single_u()` si se quiere mantener solo U).
- [ ] `z1n()`: doble `_print_complex` (uno en `_present_uv`, otro explícito
      "Z1/N (raíz 1)"). Decidir si eliminar el segundo o unificar.
- [ ] `dispatch_binary_complex`: formato `+-` en consola
      (`f"{result.real}+{result.imag}i"` → usar `{result.real:+.4f}` o similar).
- [ ] `_present_uv`: revisar efecto lateral `self.cplx_z = (re, im)`.
      Confirmar que es intencional y que no rompe `cview()`/`_require_z_args()`.
- [ ] `cview()`: documentar que lee `self.cplx_z` (no la pila); es coherente
      con HP-41C (`CIN` carga, `CVIEW` muestra) pero conviene dejarlo explícito.
- [ ] Alias `Z1N` → `Z1/N` (opcional; el log mostró `XEQ Z1N: NO ENCONTRADO`).

## 3. Código — `gui/mainwindow.py`

- [ ] `unary()`: para `inv` → `CINV`, falta `_ensure_not_typing()` antes de `fn()`
      (el binario sí lo llama; unificar).
- [ ] `op()`: usar un helper tipo `self._complex_mode()` si existe, en lugar de
      `self.flags_numeric[9]` directo (mantener el contrato en un solo sitio).
- [ ] Eliminar el bloque `##def op(self, s)` comentado que se añadió en el diff
      (si no se eliminó ya).

## 4. Posibles bugs detectados en pruebas manuales

- [ ] `CHS` en modo typing no cambia el signo: log mostró
      `chs() typing: entry=0.2, val=0.2` (esperado `-0.2`). Revisar `chs()`.
- [ ] `CVIEW` mostró `X=0, Y=0` cuando `cplx_z` era el default; es por diseño,
      pero valorar si `CVIEW` debería leer la pila si `cplx_z == (0,0)`.

## 5. Housekeeping

- [ ] `.gitattributes` con `* text=auto` para silenciar warnings LF/CRLF
      (commit aparte, no mezclar con cambios funcionales).
- [ ] Decidir convención `core.autocrlf` del repo.
- [ ] (Hecho) `patch_tests.py` eliminado.
- [ ] (Hecho) `backup_pre_trim_20261127_182807/` eliminado.

## 6. Verificación U/V — cerrada 8/8

| Punto | Estado |
|---|---|
| 1. `C+ C- C* C/` U/V (Flag 9 OFF, teclado) | ✅ |
| 2. `CINV` U/V | ✅ |
| 3. `SINZ COSZ TANZ EZ LNZ` U/V | ✅ |
| 4. `ZN Z1/N AZ LOGZ` U/V | ✅ |
| 5. `MAGZ` solo U | ✅ |
| 6. `CIN CVIEW` sin U/V | ✅ |
| 7. Solo Flag 9 OFF + teclado (Flag 9 ON y programa sin U/V) | ✅ |
| 8. Programa o Flag 9 ON: solo pila | ✅ |