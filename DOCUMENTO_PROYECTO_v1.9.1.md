# 📘 Documento Completo del Proyecto: pyRRPN

> **Versión actual**: v1.9.1
> **Fecha de cierre de sesión**: 22/11/2026
> **Estado**: ✅ Completado — Suite 782/782 tests OK, 0 skips
> **Rama**: `main`
> **Tags**: v1.6.0, v1.6.1, v1.7.0, v1.8.0, v1.9.0, v1.9.1

---

## Índice

1. [Resumen ejecutivo](#1-resumen-ejecutivo)
2. [Objetivo y alcance](#2-objetivo-y-alcance)
3. [Arquitectura del proyecto](#3-arquitectura-del-proyecto)
4. [Estructura de directorios](#4-estructura-de-directorios)
5. [Componentes principales](#5-componentes-principales)
6. [GUI: selector BMP / HP-41](#6-gui-selector-bmp--hp-41)
7. [GUI HP-41 en detalle](#7-gui-hp-41-en-detalle)
8. [Máquina virtual (VM) y calculadora](#8-máquina-virtual-vm-y-calculadora)
9. [Keymap y módulos](#9-keymap-y-módulos)
10. [Suite de pruebas](#10-suite-de-pruebas)
11. [Historial de versiones](#11-historial-de-versiones)
12. [Estado de Git](#12-estado-de-git)
13. [Deudas técnicas](#13-deudas-técnicas)
14. [Próximos pasos](#14-próximos-pasos)
15. [Procedimientos operativos](#15-procedimientos-operativos)
16. [Glosario](#16-glosario)
17. [Firma de cierre](#17-firma-de-cierre)

---

## 1. Resumen ejecutivo

**pyRRPN** es una implementación en Python de una calculadora programable estilo **HP-41C/CV/CX**, con máquina virtual propia, keymap, módulos externos y una interfaz gráfica que ofrece dos modos de visualización: **BMP** (pantalla genérica) y **HP-41** (emulación fiel del hardware).

La versión **v1.9.1** cierra la GUI HP-41 con:

| Área | Logro |
|---|---|
| GUI HP-41 | Versión 1.6.1 de `gui/hp41_window.py` |
| Small keys | `ON`, `USER`, `PRGM`, `ALPHA` dibujadas y funcionales |
| Display | Dinámico (lee `adapter.get_display()`) |
| Annunciators | Dinámicos (BAT/USER/G/RAD/SHIFT/flags/PRGM/ALPHA) |
| Fuente HP-41C | `_get_lcd_font_family()` lee del instance |
| Layout | Calculado, sin coordenadas hardcodeadas |
| Teclas | 39 (35 principales + 4 small keys) |
| Tests | 782/782 OK, 0 skips |

**Métricas finales:**

| Métrica | Valor |
|---|---|
| Tests | **782/782** |
| Skips | **0** |
| Ramas | `main` |
| Tags | 6 (v1.6.0 → v1.9.1) |
| Deudas abiertas | 2 (display HP-41, annunciators HP-41) |
| Deudas congeladas | 1 (`HEXDEC2`) |
| Working tree | Limpio |

---

## 2. Objetivo y alcance

### 2.1 Objetivo

Proveer una calculadora programable **HP-41C** funcional en Python, con:

- Máquina virtual que ejecuta programas RPN.
- Keymap completo con teclas primarias, `SHIFT` (gold) y `ALPHA`.
- Módulos externos (Card Reader, Extended Memory, Time, Printer — en desarrollo).
- Interfaz gráfica seleccionable: **BMP** o **HP-41**.
- Suite de tests automatizada y reproducible.

### 2.2 Alcance de v1.9.1

**Incluido:**

- Cierre de la GUI HP-41 (small keys, display, annunciators, fuente, layout).
- 16 tests nuevos de integración y lógica de preview.
- Limpieza de duplicados (`test_hp41_apdater.py`).
- Documentación de traspaso (`TRASPASO_v1.9.1.txt`).

**Excluido (diferido):**

- Fidelidad geométrica del display HP-41 (posición, formato 12 chars, fuente 24px, `AlignBottom`) → v2.0.0.
- Posiciones fieles de annunciators al HP-41C real → v2.0.0.
- `HEXDEC2` (hex → decimal) → congelada, opcional.
- Remoto Git (`origin`) → pendiente de configuración.

---

## 3. Arquitectura del proyecto

### 3.1 Capas

```
┌─────────────────────────────────────────────┐
│  GUI (PySide6/Qt)                           │
│  ├─ gui/main_window.py    (selector BMP/HP-41)│
│  ├─ gui/hp41_window.py    (GUI HP-41 v1.6.1)│
│  └─ gui/__init__.py       (paquete)         │
├─────────────────────────────────────────────┤
│  Adaptadores                                │
│  └─ tests/test_hp41_adapter.py (integración)│
├─────────────────────────────────────────────┤
│  Máquina Virtual (VM)                       │
│  ├─ Ejecución RPN                           │
│  ├─ angle_mode (DEG/RAD/GRAD) unificado     │
│  └─ Flags, registros, pila X/Y/Z/T/L        │
├─────────────────────────────────────────────┤
│  Keymap y módulos                           │
│  ├─ config/pymodules.json                   │
│  └─ Módulos: Card Reader, Ext. Memory, etc. │
├─────────────────────────────────────────────┤
│  Núcleo HP-41C                              │
│  └─ 11 nativas HP-41C (v1.6.1)              │
└─────────────────────────────────────────────┘
```

### 3.2 Flujo de una pulsación de tecla

```
Click en GUI (HP-41 o BMP)
    ↓
hit_test() identifica tecla (small key / main key)
    ↓
dispatch → press_key(key_id)
    ↓
MainWindow / VM procesa la operación
    ↓
adapter.get_display() / get_annunciators()
    ↓
GUI redibuja display y annunciators dinámicamente
```

---

## 4. Estructura de directorios

```
C:\pyRRPN\
├── config\
│   └── pymodules.json           # Configuración de módulos
├── gui\
│   ├── __init__.py              # Paquete (creado en v1.9.1)
│   ├── main_window.py           # Selector BMP / HP-41
│   └── hp41_window.py           # GUI HP-41 v1.6.1 (~1202 líneas)
├── tests\
│   ├── test_hp41_adapter.py     # 16 tests (nuevo en v1.9.1)
│   ├── test_hp41_window.py      # Tests de ventana
│   └── ...                      # Resto de la suite (782 total)
├── .gitignore                   # /*.txt excepto !/Requerimientos.txt y !/TRASPASO_*.txt
├── TRASPASO_v1.9.1.txt          # Documento de traspaso (UTF-8)
└── ...                          # Núcleo, VM, módulos
```

> **Nota**: `tests/test_hp41_apdater.py` fue **eliminado** en v1.9.1 por ser un duplicado con typo de `test_hp41_adapter.py` (incluía el bug de `preview` sin `self.`).

---

## 5. Componentes principales

### 5.1 `gui/hp41_window.py` — versión 1.6.1

| Componente | Descripción |
|---|---|
| `KeyDef` | Dataclass para teclas principales (tipado fuerte) |
| `SmallKeyDef` | Dataclass para small keys |
| `_calculate_layout()` | Calcula posiciones (sin hardcodear) |
| `_draw_display()` | Lee `adapter.get_display()` y dibuja |
| `_draw_annunciators()` | Lee `adapter.get_annunciators()` y dibuja |
| `_get_lcd_font_family()` | Fuente HP-41C desde la instancia |
| `hit_test()` | Detecta small key / main key / miss |
| `press_key()` | Envía la tecla a `MainWindow` |

**Teclas**: 39 totales — 35 principales + 4 small keys (`ON`, `USER`, `PRGM`, `ALPHA`).

**Menú**:
- Configuración → Módulos...
- Ayuda → Acerca de...

### 5.2 `gui/main_window.py`

- Selector de GUI: **BMP** o **HP-41**.
- Expone `HP41_FONT_FAMILY` como fallback de fuente.
- Implementa `toggle_user()` (usado por el test de flujo de mouse).

### 5.3 `config/pymodules.json`

- Configuración de módulos externos.
- Modificado en el cierre de sesión (commit `15b9d1d`, +2/−1).

---

## 6. GUI: selector BMP / HP-41

Introducido en **v1.9.0** (761 tests).

| Modo | Descripción |
|---|---|
| **BMP** | Pantalla genérica, estilo bitmap |
| **HP-41** | Emulación fiel del hardware HP-41C |

El selector permite alternar entre ambos sin reiniciar la VM. La GUI HP-41 se completó en v1.9.1.

---

## 7. GUI HP-41 en detalle

### 7.1 Small keys

| Tecla | Función |
|---|---|
| `ON` | Encendido / interrupción |
| `USER` | Modo usuario |
| `PRGM` | Modo programa |
| `ALPHA` | Modo alfanumérico |

Dibujadas y funcionales; delegan a `MainWindow` vía `dispatch_small_key`.

### 7.2 Display dinámico

- `_draw_display()` lee `adapter.get_display()` en cada refresco.
- **Deuda abierta**: posición (`LCD_Y=10`, `LCD_HEIGHT=44`), fuente 21px→24px, `AlignVCenter`→`AlignBottom`, formato 12 chars exacto → v2.0.0.

### 7.3 Annunciators dinámicos

- `_draw_annunciators()` lee `adapter.get_annunciators()`.
- Estados: `BAT`, `USER`, `G`, `RAD`, `SHIFT`, flags numéricos, `PRGM`, `ALPHA`.
- Casos especiales verificados:
  - `""` → todos `False`.
  - `"SHIFT ALPHA"` → `SHIFT` y `ALPHA` `True`.
  - `"GRAD"` → `G` y `RAD` `True`.
  - `"SHIFT 2 4"` → flags 2 y 4 `True`.
- **Deuda abierta**: posiciones fieles al HP-41C real → v2.0.0.

### 7.4 Fuente HP-41C

- `_get_lcd_font_family()` lee de la **instancia** (no de la clase).
- Fallback: `MainWindow.HP41_FONT_FAMILY`.

### 7.5 Layout calculado

- `_calculate_layout()` reemplaza coordenadas hardcodeadas.
- Facilita ajustes futuros de display y annunciators.

---

## 8. Máquina virtual (VM) y calculadora

| Aspecto | Estado |
|---|---|
| Ejecución RPN | ✅ |
| Pila X/Y/Z/T/L | ✅ |
| Flags | ✅ |
| `angle_mode` unificado GUI/VM | ✅ (v1.8.0) |
| `DEG/SIN` en VM | ✅ (v1.7.0) |
| 11 nativas HP-41C | ✅ (v1.6.1) |
| `HEXDEC2` (hex → decimal) | ❄️ Congelada |

---

## 9. Keymap y módulos

- **Keymap**: teclas primarias, `SHIFT` (gold), `ALPHA`; bloques comentados eliminados en `fb691cc`.
- **Módulos externos** (largo plazo): Card Reader, Extended Memory, Time, Printer.
- **Configuración**: `config/pymodules.json`.

---

## 10. Suite de pruebas

### 10.1 Comando

```powershell
python -m unittest discover -s tests
```

**Resultado**: `Ran 782 tests in 12s — OK` (782/782, 0 skipped).

### 10.2 Tests de HP-41

```powershell
python -m unittest tests.test_hp41_adapter -v
```

**Resultado**: 16/16 OK.

### 10.3 Distribución de los 16 tests nuevos

| Grupo | Tests |
|---|---|
| `TestHP41AdapterIntegration` | 3 (get_display, get_annunciators, press_key) |
| `TestHP41PreviewLogic` | 13 (annunciators, small keys, hit test, font family, mouse flow) |

### 10.4 Tests de auditoría destacados

| Test | Qué verifica |
|---|---|
| `test_read_annunciator_states_empty` | Annunciators vacíos → todos `False` |
| `test_read_annunciator_states_active` | `"SHIFT ALPHA"` → `SHIFT`, `ALPHA` `True` |
| `test_read_annunciator_states_grad_special_case` | `"GRAD"` → `G`, `RAD` `True` |
| `test_read_annunciator_states_numeric_flags` | `"SHIFT 2 4"` → flags 2, 4 `True` |
| `test_dispatch_small_key_*` | Small keys delegan a `MainWindow` |
| `test_hit_test_*` | Hit test (small key, main key, miss) |
| `test_get_lcd_font_family_fallback` | Fuente desde `MainWindow.HP41_FONT_FAMILY` |
| `test_mouse_interaction_flow` | Click en USER → `toggle_user()` |

---

## 11. Historial de versiones

| Versión | Cambios | Tests |
|---|---|---|
| v1.6.0 | VFD + PRGM | 735 |
| v1.6.1 | 11 nativas HP-41C | 752 |
| v1.7.0 | DEG/SIN en VM | 753 |
| v1.8.0 | `angle_mode` unificado GUI/VM | 758 |
| v1.9.0 | Selector de GUI (BMP / HP-41) | 761 |
| **v1.9.1** | **GUI HP-41 completa (small keys, display, annunciators)** | **782** |

### 11.1 Grafo de commits (cierre v1.9.1)

```
15b9d1d (HEAD -> main) chore(config): actualizar pymodules.json
2756bc0 docs: traspaso v1.9.1 (782/782, GUI HP-41 completa)
3295e76 (tag: v1.9.1) feat(hp41): GUI HP-41 con small keys, display y annunciators dinámicos
fcd30f9 merge: selector de GUI BMP/HP-41 (v1.9.0)
929af88 (tag: v1.9.0) feat(gui): selector de GUI
fb691cc chore(keymap): eliminar bloques comentados
3b7c715 (tag: v1.8.0) merge: unificar angle_mode GUI/VM
```

---

## 12. Estado de Git

| Aspecto | Estado |
|---|---|
| Rama | `main` |
| HEAD | `15b9d1d` |
| Tag `v1.9.1` | Apunta a `3295e76` ✅ |
| Working tree | **Limpio** (`nothing to commit, working tree clean`) |
| Remoto | ❌ **No configurado** (`origin` ausente) |

### 12.1 Tags

```
v1.6.0
v1.6.1
v1.7.0
v1.8.0
v1.9.0
v1.9.1
```

### 12.2 `.gitignore` relevante

```
/*.txt
!/Requerimientos.txt
!/TRASPASO_*.txt
```

---

## 13. Deudas técnicas

| # | Deuda | Prioridad | Estado |
|---|---|---|---|
| 1 | Mejorar display HP-41 (posición, formato 12 chars, fuente 24px, `AlignBottom`) | Media | **Abierta** → v2.0.0 |
| 2 | Mejorar annunciators HP-41 (posiciones fieles al HP-41C real) | Media | **Abierta** → v2.0.0 |
| 3 | `HEXDEC2` hex → decimal | Opcional | ❄️ **Congelada** |
| 4 | Configurar `origin` + publicar tags | Baja | **Abierta** |

### 13.1 Detalle — Deuda 1 (Display HP-41)

| Parámetro | Actual | Propuesto |
|---|---|---|
| `LCD_Y` | 10 | (revisar) |
| `LCD_HEIGHT` | 44 | (revisar) |
| Fuente | 21px | 24px |
| Alineación | `AlignVCenter` | `AlignBottom` |
| Formato | — | 12 chars exacto |

**Decidido**: v2.0.0.

### 13.2 Detalle — Deuda 2 (Annunciators HP-41)

- Posiciones fijas (actual: texto plano).
- Flags 0-5 visibles (actual: sí, en texto).
- `DEG/RAD/GRAD` en posición fija (actual: en texto).

**Decidido**: v2.0.0.

---

## 14. Próximos pasos

### 14.1 Corto plazo (v2.0.0)

- Mejorar display HP-41 (posición, formato, fuente).
- Mejorar annunciators HP-41 (posiciones fieles).

### 14.2 Mediano plazo

- Configurar `origin` y publicar tags (`v1.6.0` a `v1.9.1`).
- `HEXDEC2` hex → decimal (opcional, ~15 min).

### 14.3 Largo plazo

- Módulos externos: Card Reader, Extended Memory, Time, Printer.
- Tests de integración con GUI (requieren Qt, lentos).

---

## 15. Procedimientos operativos

### 15.1 Ejecutar la suite completa

```powershell
python -m unittest discover -s tests
```

### 15.2 Ejecutar tests de HP-41

```powershell
python -m unittest tests.test_hp41_adapter -v
```

### 15.3 Guardar un traspaso

```powershell
notepad TRASPASO_vX.Y.Z.txt
# pegar contenido, guardar como UTF-8 (sin BOM)

git add TRASPASO_vX.Y.Z.txt
git commit -m "docs: traspaso vX.Y.Z (N/N, resumen)"
```

### 15.4 Publicar al remoto (cuando exista)

```powershell
git remote add origin <URL-del-repo>
git push -u origin main
git push origin --tags
```

### 15.5 Crear un tag de versión

```powershell
git tag vX.Y.Z
git push origin vX.Y.Z
```

---

## 16. Glosario

| Término | Significado |
|---|---|
| **RPN** | Reverse Polish Notation (notación polaca inversa) |
| **HP-41C** | Calculadora programable de Hewlett-Packard (base del proyecto) |
| **VM** | Máquina virtual que ejecuta programas RPN |
| **Small keys** | Teclas pequeñas del HP-41: `ON`, `USER`, `PRGM`, `ALPHA` |
| **Annunciators** | Indicadores del display (`BAT`, `USER`, `G`, `RAD`, `SHIFT`, flags, `PRGM`, `ALPHA`) |
| **Adapter** | Capa que conecta la GUI con la VM (`get_display`, `get_annunciators`, `press_key`) |
| **Keymap** | Mapa de teclas y sus funciones |
| **Módulo** | Extensión de hardware emulada (Card Reader, Extended Memory, etc.) |
| **Traspaso** | Documento de cierre de sesión con estado, cambios y deudas |
| **Mojibake** | Corrupción de codificación (UTF-8 leído como CP1252) |

---

## 17. Firma de cierre

| Campo | Valor |
|---|---|
| **Proyecto** | pyRRPN |
| **Versión** | v1.9.1 |
| **Tests** | 782/782 OK, 0 skips |
| **Rama** | `main` |
| **HEAD** | `15b9d1d` |
| **Tag de código** | `v1.9.1` → `3295e76` |
| **Working tree** | Limpio |
| **Preparado por** | Asistente de Desarrollo |
| **Revisado por** | Usuario |
| **Estado** | ✅ Completado |
| **Fecha de cierre** | 22/11/2026 |

---

**Fin del documento completo del proyecto pyRRPN v1.9.1**



