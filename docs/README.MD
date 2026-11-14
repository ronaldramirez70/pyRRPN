Perfecto. Acá está el **`README.md` completo y final**, listo para guardar en `C:\pyRRPN\README.md`.

---

```markdown
# pyRRPN — Emulador de HP-41C

> **Versión**: v1.5.4
> **Fecha**: 13/11/2026
> **Tests**: **730/730 OK**
> **Estado**: ✅ Proyecto estable, listo para producción

---

## 📖 Descripción

**pyRRPN** es un emulador de la calculadora **HP-41C** escrito en Python con **PySide6** (Qt6). Reproduce:

- La **estética** (fondo, teclas BMP, fuente HP-41C, display LCD verde, annunciators).
- La **semántica RPN** (pila X/Y/Z/T, LASTX, operaciones unarias/binarias).
- El **lenguaje de programación HP-41C** (LBL/GTO/RTN, flags, registros, ISG/DSE, PROMPT, etc.).
- **Módulos matemáticos** cargables (PyMATH con matrices, complejos, estadística, triángulos, ecuaciones).
- **Persistencia** (programas `.prgm`, texto HP-41C `.hp41`, flags en `flags.json`).
- **Import/Export** de programas HP-41C originales (`.hp41`) con fidelidad al original.

**Arquitectura**: separación clara **core** (lógica sin Qt) ↔ **gui** (Qt) ↔ **bridges** (integración con libs externas) ↔ **tests** (unittest).

---

## 🚀 Instalación

### Requisitos

- **Python** 3.10+
- **PySide6** (Qt6)
- **numpy** / **scipy** (opcional, para `MathBridge`)

### Instalación

```powershell
# 1. Clonar el repositorio
git clone <repo-url> C:\pyRRPN
cd C:\pyRRPN

# 2. Crear entorno virtual
python -m venv pyrrpn_env
.\pyrrpn_env\Scripts\Activate.ps1

# 3. Instalar dependencias
pip install PySide6 numpy scipy
```

### Ejecutar

```powershell
python main.py
```

**Resultado esperado**: la ventana de la HP-41C emulada, escalada al 130% (`QT_SCALE_FACTOR = 1.3`).

---

## 🎯 Estado del proyecto

| Métrica | Valor |
|---|---|
| **Tests** | **730/730** |
| **Docs** | 4/4 (`MODULE_FUNCTIONS`, `HEXDEC2`, `ERROR_MESSAGES`, `hexdec_bug`) |
| **Funciones HP-41C nativas** | 11 implementadas en VM pura |
| **Archivos `.raw` parseados** | 466/466 |
| **Deudas abiertas** | 0 |
| **Deudas congeladas** | 1 (`HEXDEC2` hex → decimal) |

### Funcionalidades implementadas

#### Cálculo numérico
- ✅ Pila RPN (X/Y/Z/T, push, lift, drop, swap, roll)
- ✅ Operaciones binarias (`+ - * /`, `pow`, `mod`, `%`, `%CH`, `RND`)
- ✅ Unarias (`sin cos tan asin acos atan sinh cosh tanh asinh acosh atanh log ln exp sqrt square inv abs int frc sign round fact`)
- ✅ `CHS`, `EEX`, `PI`, `LASTX`
- ✅ `DEG`/`RAD`/`GRAD`, `D-R`, `R-D`, `P-R`, `R-P`
- ✅ `FIX`/`SCI`/`ENG`
- ✅ Stats Σ (`Σ+`, `Σ-`, `CLΣ`, `MEAN`, `SDEV`, `LR`, `CORR`, `SREG`)
- ✅ Tests condicionales (`x=0?`, `x≠0?`, `x<0?`, `x>0?`, `x≤0?`, `x≥0?`, `x=y?`, `x≠y?`, `x<y?`, `x>y?`, `x≤y?`, `x≥y?`)

#### Memoria y flags
- ✅ Registros directos (`STO nn`, `RCL nn`)
- ✅ Registros indirectos (`STO IND`, `RCL IND`, `ASTO IND`)
- ✅ Aritmética de registros (`ST+ ST- ST* ST/`)
- ✅ `ST- IND nn` (indirecto) — **v1.5.3**
- ✅ Flags HP-41C (0-55)
- ✅ `SF`, `CF`, `FS?`, `FC?`, `FC?C`, `FS?C`
- ✅ Flags 22 (numérico) y 23 (ALPHA) auto
- ✅ Persistencia flags 00-10

#### Programación
- ✅ PRGM mode (toggle, append, graba `PUSH`/`RPN`/`UNARY`/`STO`/`RCL`/`LBL`/`GTO`/`RTN`/`END`/`FLAG`/`ROLL`/`ISG`/`DSE`/`ALPHA`/`ALPHA_APPEND`)
- ✅ R/S (run/stop), SST (step), BST (step back)
- ✅ VM (`step()`, `run()`, `reset()`, `find_label()`)
- ✅ `XEQ` local + externo (dispatch a registry)
- ✅ `ISG`/`DSE` (formato `fff.iiicc`)
- ✅ `PROMPT` (pausa, consume entry al reanudar con R/S)
- ✅ `PSE` (pausa)
- ✅ `STOP`/`RTN`
- ✅ Loop guard (`max_steps`)
- ✅ `SAVE`/`LOAD` (`.prgm`)
- ✅ `EXPORT`/`IMPORT` (`.hp41`)
- ✅ Traducción HP-41C (`to_hp41`/`from_hp41`)
- ✅ `LASTX` nativo
- ✅ `7DSZ` (módulo externo, importa con warning)

#### ALPHA
- ✅ Modo ALPHA (toggle)
- ✅ Letras vía keymap (`alpha`)
- ✅ SHIFT+letra vía `alpha_shift`
- ✅ Backspace en ALPHA
- ✅ `ALPHA_APPEND` en PRGM
- ✅ `CLA`, `ARCL`, `ASTO`, `ASTO IND`
- ✅ `PROMPT` consume entry/alpha al reanudar

#### Display y estados
- ✅ Display LCD (QLabel con fuente HP-41C)
- ✅ Annunciators (USER/SHIFT/PRGM/ALPHA/DEG/RAD/GRAD/flags 0-5)
- ✅ Pending visible (`XEQ _`, `STO _ _`, `CAT _`, etc.)
- ✅ CATALOG 1-5 (programas, extensiones, funciones, registros, flags)
- ✅ Visor secuencial CATALOG (R/S, SST, BST, CLX)
- ✅ Output secuencial (R/S avanza en listas de matrices/vectores/solve)
- ✅ `format_number` con FIX/SCI/ENG + strings
- ✅ Display HP-41C 12 chars fijo
- ✅ `CHS` sobre exponente
- ✅ `EEX` con límites (8 díg sig, 2 díg exp)

#### GUI
- ✅ Fondo `fondo4.bmp` escalado
- ✅ Teclas BMP (small + matrix top 4×5 + matrix bottom 4×4)
- ✅ Etiquetas naranja (shift) sobre teclas
- ✅ Fuente HP-41C (fallback Courier New)
- ✅ **Escalado 130%** con `QT_SCALE_FACTOR = 1.3` — **v1.5.1**

#### Funciones HP-41C nativas (VM pura) — **v1.5.0**
- ✅ `AVIEW` — Alpha view
- ✅ `CLRG` — Clear registers
- ✅ `CLST` — Clear stack
- ✅ `DEG`/`RAD`/`GRAD` — Modo angular
- ✅ `P-R`/`R-P`/`D-R` — Conversiones
- ✅ `%`/`%CH` — Porcentaje

#### Módulos externos (XROM)
- ✅ `MODULE_FUNCTIONS` (7DSZ, DSZ)
- ✅ Importación sin fallar
- ✅ Warning al log
- ✅ Fallo en ejecución con mensaje claro

---

## 🧪 Tests

### Ejecutar suite completa

```powershell
python -m unittest discover -s tests -v
```

**Resultado esperado**: `Ran 730 tests ... OK`.

### Cobertura por archivo

| Archivo | Cobertura |
|---|---|
| `test_calculator.py` | GUI (MainWindow): XEQ, CATALOG, FLAGS, PRGM, PROMPT, R/S, backspace, ←, stats, etc. |
| `test_core.py` | Stack + operators |
| `test_complex*.py` | Complejos básicos y avanzados |
| `test_end_to_end.py` | **24 secciones** integradas |
| `test_hexdec2_*.py` | Smoke `HEXDEC2` (VM + GUI) |
| `test_hyperbolic.py` | Hiperbólicas |
| `test_integration.py` | Encadenamiento de operaciones |
| `test_math_bridge.py` | det/inv/solve |
| `test_matrix*.py` | Matrix + commands + ops + solve + io + vcol + vmat + pvt |
| `test_output_sequence.py` | Secuencias R/S (matrices, solve, etc.) |
| `test_poly_roots.py` | POLY/ROOTS |
| `test_program.py` | Program core (VM, flags, roll, tests, etc.) + **13 tests de funciones HP-41C nativas** |
| `test_solve.py` | SOLVE |
| `test_stack.py` | Stack strings |
| `test_stats*.py` | StatsBlock + StatsGui |
| `test_trans.py` | TRANS |
| `test_triangles.py` | SSS/SAA/ASA/SAS/SSA |
| `test_vm_contract.py` | Contratos de VM (invariantes) |
| `test_vm_full.py` | VM end-to-end |

---

## 📁 Estructura del proyecto

```
C:\pyRRPN\
├── main.py                      # Punto de entrada (QApplication + MainWindow)
├── pyRRPN.spec                  # Spec de PyInstaller (build .exe)
├── pyrrpn_env\                  # venv
├── config\
│   ├── flags.json               # Persistencia flags 00-10
│   ├── programs\                # Programas .prgm y .hp41
│   └── modules.json             # Config de módulos cargados
├── core\                        # Lógica pura (sin Qt)
│   ├── stack.py                 # Pila X/Y/Z/T + LASTX
│   ├── operators.py             # Diccionario OPERATORS
│   ├── program.py               # Instruction, Op, Program, VMContext, VM + MODULE_FUNCTIONS
│   ├── stats.py                 # StatsBlock (Σ+ / Σ- / media / regresión)
│   ├── modules\                 # PyMATH (60 comandos)
│   ├── bridges\                 # BaseBridge + MathBridge (numpy/scipy)
│   └── hp41_translator.py       # to_hp41 / from_hp41 / save_hp41 / load_hp41
├── gui\                         # Interfaz Qt
│   ├── mainwindow.py            # MainWindow (orquestador)
│   ├── ui_builder.py            # Construcción de widgets
│   ├── keymap.py                # Mapeo tecla → {normal, shift, alpha, alpha_shift, prgm}
│   ├── hp_button.py             # HPButton (QLabel clickeable con BMP)
│   ├── xeq_registry.py          # Registro de comandos XEQ
│   ├── assets.py                # bmp() → ruta a gui/assets/bmp/*.bmp
│   ├── config_loader.py         # load_config / save_config
│   ├── module_config_dialog.py  # Diálogo de config de módulos
│   └── assets\                  # BMPs y fuente 41chrset.ttf
├── docs\                        # Documentación
│   ├── MODULE_FUNCTIONS.md      # Módulos externos (XROM)
│   ├── HEXDEC2.md               # Programa funcional decimal → hex
│   ├── ERROR_MESSAGES.md        # Mensajes de error HP-41C
│   └── hexdec_bug.md            # Bug del hexdec.hp41 original
└── tests\                       # Suite unittest (730 tests)
```

---

## 📚 Documentación

| Documento | Descripción |
|---|---|
| `docs/MODULE_FUNCTIONS.md` | 5 módulos externos (Card Reader, Extended Memory, Time, Printer, IL) con ~60 funciones |
| `docs/HEXDEC2.md` | Programa funcional decimal → hex (reemplaza `hexdec.hp41`) |
| `docs/ERROR_MESSAGES.md` | Mensajes y errores de la HP-41C (del manual oficial) |
| `docs/hexdec_bug.md` | Bug del `hexdec.hp41` original (`ISG`/`DSE` con `ii=00`) |

---

## 🔧 Comandos útiles

### Ejecutar la GUI

```powershell
python main.py
```

### Ejecutar tests

```powershell
# Suite completa
python -m unittest discover -s tests -v

# Un archivo específico
python -m unittest tests.test_program -v

# Un test específico
python -m unittest tests.test_program.TestProgramCore.test_op_aview -v
```

### Convertir `.raw` a `.txt` (programas HP-41C)

```powershell
# 1 archivo
python scripts/raw_to_hp41.py C:/v41/raw/hexp67.raw C:/v41/txt/hexp67.txt

# Batch (todos los .raw)
python scripts/batch_convert.py

# Analizar todos los .txt
python scripts/batch_analyze.py
```

### Verificar la suite tras cambios

```powershell
python -m unittest discover -s tests -v
```

**Esperado**: `Ran 730 tests ... OK`.

---

## 🐛 Bugs conocidos

Ninguno. La suite pasa **730/730**.

### Deudas congeladas

| # | Deuda | Prioridad | Estado |
|---|---|---|---|
| 1 | `HEXDEC2` hex → decimal | Opcional | ❄️ Congelada |

### Deudas canceladas

| # | Deuda | Prioridad | Estado |
|---|---|---|---|
| 1 | `π` con 10 dígitos | Baja | ❌ Cancelada (decisión: `math.pi`) |

---

## 🤝 Contribuciones

### Filosofía del proyecto

1. **Fidelidad a HP-41C**: el comportamiento debe coincidir con la calculadora real.
2. **Tests primero**: todo cambio debe estar cubierto por tests.
3. **Core sin Qt**: `core/` no importa `PySide6`.
4. **Docs actualizadas**: cambios en comportamiento → cambios en docs.

### Cómo agregar una función HP-41C nativa

1. **Agregar `Op` al enum** en `core/program.py`.
2. **Agregar rama en `step()`**.
3. **Agregar rama en el parser** (`core/hp41_translator.py`).
4. **Agregar rama en la emisión** (`_instruction_to_hp41`).
5. **Agregar tests** en `tests/test_program.py`.
6. **Correr la suite**: `python -m unittest discover -s tests -v`.

### Cómo agregar un módulo externo

1. **Agregar a `MODULE_FUNCTIONS`** en `core/program.py`.
2. **El parser lo detecta automáticamente** (warning al log).
3. **Agregar tests** en `tests/test_hp41_translator.py`.
4. **Documentar en `docs/MODULE_FUNCTIONS.md`**.

---

## 📊 Historial de versiones

| Versión | Cambios | Tests |
|---|---|---|
| v1.4.0 | Limpieza (import muerto, log RTN) | 636 |
| v1.4.1 | Fix tecla `←` (contextual A/B/C) | 640 |
| v1.4.2 | Fix `unary()` sobre strings | 658 |
| v1.4.3 | LASTX nativo, STO_SUB_IND, MODULE_FUNCTIONS, parser π/CLX/7DSZ/ST-IND | 658 |
| v1.4.4 | GUI: `lastx()`/`execute_xeq()` commitean entry | 658 |
| v1.4.5 | `Y^X`/`MOD` teclas dedicadas | 662 |
| v1.4.6 | SCI automático `\|x\| < 1e-9` | 665 |
| v1.4.7 | Notación HP-41C display | 671 |
| v1.4.8 | `CHS` niega exponente | 676 |
| v1.4.9 | Display 12 chars fijo | 680 |
| v1.4.10 | Exponente 2 dígitos | 684 |
| v1.4.11 | FIX/SCI/ENG respetan `fix_digits` | 702 |
| v1.4.12 | Límites de tecleo | 707 |
| v1.4.13 | Display EEX sin espacios + font 24px | 708 |
| v1.4.14 | `CHS` toggle signo sin límite | 709 |
| v1.4.15 | `CHS` sobre exp actualiza `lastx` | 712 |
| v1.4.16 | Parser: 466/466 archivos `.raw` OK | 712 |
| v1.4.17 | Docs: `MODULE_FUNCTIONS` + `ERROR_MESSAGES` | 712 |
| v1.5.0 | 11 funciones HP-41C nativas en VM pura | 724 |
| v1.5.1 | `QT_SCALE_FACTOR` (UI escalada) | 724 |
| v1.5.2 | Docs: `HEXDEC2` + `hexdec_bug` + tests `7DSZ` | 726 |
| v1.5.3 | `ST- IND nn` en parser | 728 |
| **v1.5.4** | **`_RE_SCI` con `+`** | **730** |

---

## 📄 Licencia

**pyRRPN** es un proyecto educativo/emulador. La HP-41C es una marca registrada de Hewlett-Packard. Este proyecto **no está afiliado** a HP.

---

## ✍️ Autores

- **Asistente de Desarrollo** — Implementación y documentación.
- **Usuario** — Revisión, testing, decisiones de diseño.

---

**Fin del README**
```

---

## Resumen

| Ítem | Estado |
|---|---|
| **`README.md`** | ✅ **Listo para guardar** en `C:\pyRRPN\README.md` |
| **Tests** | ✅ **730/730** |
| **Deudas abiertas** | ✅ **0** |
| **Deudas congeladas** | 1 (`HEXDEC2` hex → decimal) |
| **Proyecto** | ✅ **Listo para producción** |

---

## Últimos pasos

1. **Guardar el `README.md`** (copiar/pegar en `C:\pyRRPN\README.md`).
2. **Verificar**:
```powershell
Test-Path README.md
# → True
```

3. **Cerrar la sesión** con el proyecto en **730/730**, **0 deudas abiertas**, y **documentación completa**.

**Buen trabajo. Sesión productiva: v1.5.4 cerrada, parser robusto, docs completas, 730/730 tests.**

Nos vemos en la próxima sesión para atacar `HEXDEC2` hex → decimal (si se descongela) o implementar módulos externos. 🚀