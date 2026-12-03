# pyRRPN

Emulador de **HP-41C** en Python con interfaz **PySide6**, máquina virtual de programas, módulos de extensión (`PyMATH`) y núcleo lógico desacoplado de Qt (*Functional Core, Imperative Shell*).


# pyRRPN — Emulador de HP-41C

> **Versión**: v1.11.1
> **Fecha**: 03/12/2026
> **Tests**: **982/982 OK**
> **Estado**: ✅ Proyecto estable, fidelidad HP-41C + PyMATH + VFD + PyInstaller (`982/982 OK`)

---


## 📖 Descripción

**pyRRPN** es un emulador de la calculadora **HP-41C** escrito en Python con **PySide6** (Qt6). Reproduce:

- La **estética** (fondo, teclas BMP, fuente HP-41C, display LCD verde, annunciators).
- La **semántica RPN** (pila X/Y/Z/T, LASTX, operaciones unarias/binarias).
- El **lenguaje de programación HP-41C** (LBL/GTO/RTN, flags, registros, ISG/DSE, PROMPT, etc.).
- **Módulos matemáticos** cargables (PyMATH con matrices, complejos, estadística, triángulos, ecuaciones).
- **VFD física** (display externo serial 2×20, configurable: puerto, baudrate, habilitar/deshabilitar).
- **Persistencia** (programas `.prgm`, texto HP-41C `.hp41`, flags en `flags.json`, config en `pymodules.json`).
- **Import/Export** de programas HP-41C originales (`.hp41`) con fidelidad al original.

**Arquitectura**: separación clara **core** (lógica sin Qt) ↔ **gui** (Qt) ↔ **vfd** (bridge serial) ↔ **bridges** (integración con libs externas) ↔ **tests** (unittest).

---

## 🚀 Instalación

### Requisitos

- **Python** 3.10+
- **PySide6** (Qt6)
- **pyserial** (para VFD física)
- **numpy** / **scipy** (opcional, para `MathBridge`)

### Instalación

```powershell
git clone <repo-url> C:\\pyRRPN
cd C:\\pyRRPN
python -m venv pyrrpn_env
.\\pyrrpn_env\\Scripts\\Activate.ps1
pip install PySide6 pyserial numpy scipy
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
| **Tests** | **876/876** |
| **Docs** | 5/5 (`MODULE_FUNCTIONS`, `HEXDEC2`, `ERROR_MESSAGES`, `hexdec_bug`, `ANALISIS_PROYECTO`) |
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
- ✅ `ST- IND nn` (indirecto)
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

#### VFD (display externo)
- ✅ Módulo `vfd/vfd.py` (bridge serial, Dynapos 2×20, protocolo `l1|l2\\n`)
- ✅ `VFD.probe(port, baud)` para probar conexión sin dejarla abierta
- ✅ Config en `config/pymodules.json`: `vfd.enabled`, `vfd.port`, `vfd.baud`
- ✅ Diálogo `Configuración → Módulos...` con grupo VFD (checkbox, puerto, baudrate, "Probar conexión")
- ✅ Reconexión en caliente (cerrar y abrir el puerto sin reiniciar la app)
- ✅ Helper `_set_display(text)` en `MainWindow`: `display.setText` + `_push_vfd`
- ✅ `_push_vfd` no-op si la VFD no está disponible (cero overhead)
- ✅ Todos los prompts de PyMATH (`MATRIX`, `MDET`, `MTRN`, `MSOLVE`, `SIMEQ`, `VCOL`, `VMAT`, `PVT`, `TRANS`, `POLY`, `ROOTS`, `SOLVE`, `SSS`, `SAA`, `ASA`, `SAS`, `SSA`, `MVIEW`, `MDEL`, `MEDIT`, `MINV`, `MADD`, `MSUB`, `MMUL`, `MSTO`, `MRCL`) van al display **y** a la VFD
- ✅ Resultados de `OUTPUT` (`a11=...`, `X'=...`, `r1=...`, `RE=...`) van al display y a la VFD
- ✅ Deshabilitada por defecto (`enabled=false`); se habilita desde el diálogo

#### GUI
- ✅ Fondo `fondo4.bmp` escalado
- ✅ Teclas BMP (small + matrix top 4×5 + matrix bottom 4×4)
- ✅ Etiquetas naranja (shift) sobre teclas
- ✅ Fuente HP-41C (fallback Courier New)
- ✅ Escalado 130% con `QT_SCALE_FACTOR = 1.3`

#### Funciones HP-41C nativas (VM pura)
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

**Resultado esperado**: `Ran 876 tests ... OK`.

### Cobertura por archivo

| Archivo | Cobertura |
|---|---|
| `test_calculator.py` | GUI (MainWindow): XEQ, CATALOG, FLAGS, PRGM, PROMPT, R/S, backspace, ←, stats, etc. |
| `test_core.py` | Stack + operators |
| `test_complex*.py` | Complejos básicos y avanzados |
| `test_end_to_end.py` | 24 secciones integradas (incluye VFD vía `_set_display`) |
| `test_hexdec2_*.py` | Smoke `HEXDEC2` (VM + GUI) |
| `test_hyperbolic.py` | Hiperbólicas |
| `test_integration.py` | Encadenamiento de operaciones |
| `test_math_bridge.py` | det/inv/solve |
| `test_matrix*.py` | Matrix + commands + ops + solve + io + vcol + vmat + pvt |
| `test_output_sequence.py` | Secuencias R/S (matrices, solve, etc.) |
| `test_poly_roots.py` | POLY/ROOTS |
| `test_program.py` | Program core (VM, flags, roll, tests, etc.) + 13 tests de funciones HP-41C nativas |
| `test_solve.py` | SOLVE |
| `test_stack.py` | Stack strings |
| `test_stats*.py` | StatsBlock + StatsGui |
| `test_trans.py` | TRANS |
| `test_triangles.py` | SSS/SAA/ASA/SAS/SSA |
| `test_vm_contract.py` | Contratos de VM (invariantes) |
| `test_vm_full.py` | VM end-to-end |
| `test_pymath_complex_full.py` | Suite completa PyMATH complejos (`Flag 9` ON/OFF, `U/V`, programa, redirección de teclado) |

---


## Arquitectura

El proyecto separa la lógica pura del emulador (sin dependencias de `PySide6`) del shell gráfico:

```text
pyRRPN/
├── main.py                      # Punto de entrada de la aplicación
├── core/                        # Núcleo puro (sin Qt)
│   ├── program.py               # VM de programas (Program, Instruction, Op, VMContext)
│   ├── stack.py                 # Pila RPN (X, Y, Z, T, LASTX)
│   ├── operators.py             # Operadores binarios base
│   ├── stats.py                 # Acumuladores estadísticos Σ (StatsBlock)
│   ├── math_engine.py           # Operaciones unarias puras, conversión angular y mapeo complejo
│   ├── keytables.py             # Tablas puras ALPHA_KEYMAP y PRGM_KEYMAP
│   ├── flags_store.py           # Persistencia JSON de flags numéricos 00–10
│   ├── catalog_builder.py       # Constructores puros de listas de catálogos
│   ├── hp41_translator.py       # Formato e intercambio HP-41C (to_hp41)
│   ├── modules/                 # Extensiones virtuales (ej. PyMATH para complejos/matrices)
│   └── bridges/                 # Puentes opcionales (BaseBridge)
├── gui/                         # Adaptador gráfico (PySide6)
│   ├── input_controller.py      # Máquina de estados de teclado pura (InputState, Action, InputController)
│   ├── keymap.py                # Fábrica de bindings de ventana (build_keymap)
│   ├── mainwindow.py            # Shell Qt: press_key() + _apply_actions(), display LCD y VFD
│   ├── ui_builder.py            # Construcción de interfaz
│   ├── xeq_registry.py          # Registro de comandos XEQ
│   ├── config_loader.py         # Carga/guardado de configuración
│   └── module_config_dialog.py  # Diálogo de módulos y VFD
├── config/
│   └── flags.json               # Estado persistente de flags 00–10
└── tests/                       # Suite de regresión (904 tests)

---

## Flujo de entrada (InputController → MainWindow)
    MainWindow.press_key(key_id) delega el estado de teclado a InputController (gui/input_controller.py), que evalúa los modos en orden explícito de precedencia:

      catalog_active (visor secuencial SST/BST/CLX)

      Toggle ALPHA

      PRGM (SHIFT+tecla33 → LBL, navegación circular SST/BST, grabación de instrucciones)

      Captura de etiqueta alfabética (_pending_lbl_alpha)

      Módulos pendientes (pymodules)

      Comandos pending (XEQ _, LBL, acumuladores numéricos STO/RCL/SF/CF/GTO)

      Entrada alfabética (flag_alpha), flag_shift y despacho normal

      InputController devuelve una lista ordenada de acciones declarativas (SetDisplay, RefreshDisplay, RefreshAnnunciators, RecordInstruction, SetProgramPc, ExecutePendingOp, etc.).

      MainWindow._apply_actions() ejecuta esas acciones sobre la vista, la pila y la VM.



## 🔌 VFD (display externo)

La VFD es un display físico **Dynapos 2×20** conectado por serial (USB-serial o RS-232). pyRRPN le manda el contenido del display para que se vea en hardware real.

### Configuración

Desde `Configuración → Módulos...`:

- **Habilitar VFD** (checkbox)
- **Puerto**: `COM3`, `COM4`, `/dev/ttyUSB0`, etc.
- **Baudrate**: 9600 (default), 19200, 38400, 115200
- **Probar conexión**: abre el puerto, lo cierra, y muestra `✓ OK` o el error

Al guardar, la VFD se reconecta **en caliente** (sin reiniciar la app). La config se persiste en `config/pymodules.json`:

```json
{
  "vfd": {
    "enabled": false,
    "port": "COM3",
    "baud": 9600
  }
}
```

**Default**: `enabled=false` (para que un clone nuevo no intente conectar a COM3 sin hardware).

### Protocolo

`vfd/vfd.py` implementa el protocolo Dynapos: `l1|l2\\n` (dos líneas de máximo 20 chars cada una). Deduplica si el mensaje es igual al último enviado.

```python
from vfd.vfd import VFD
vfd = VFD(port="COM3", baud=9600)
if vfd.is_available():
    vfd.write("HOLA", "MUNDO")
vfd.close()
```

### Probar sin abrir la GUI

```powershell
# Probar conexión (abre y cierra el puerto)
python -c "from vfd.vfd import VFD; print(VFD.probe('COM3', 9600))"
# → (True, 'OK') o (False, 'could not open port COM3: ...')

# Script de prueba completo (manda secuencias al Arduino)
python test_vfd_arduino.py
```

---

## 📚 Documentación

| Documento | Descripción |
|---|---|
| `docs/MODULE_FUNCTIONS.md` | 5 módulos externos (Card Reader, Extended Memory, Time, Printer, IL) con ~60 funciones |
| `docs/HEXDEC2.md` | Programa funcional decimal → hex (reemplaza `hexdec.hp41`) |
| `docs/ERROR_MESSAGES.md` | Mensajes y errores de la HP-41C (del manual oficial) |
| `docs/hexdec_bug.md` | Bug del `hexdec.hp41` original (`ISG`/`DSE` con `ii=00`) |
| `docs/ANALISIS_PROYECTO.md` | Análisis integral: técnico, gerencial, procesos, FODA, plan de acción |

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

# Solo el resumen (sin spam)
python -m unittest discover -s tests 2>&1 | Select-String -Pattern "^(Ran |OK|FAILED)"

# Un archivo específico
python -m unittest tests.test_program -v

# Un test específico
python -m unittest tests.test_program.TestProgramCore.test_op_aview -v
```

### Verificar la suite tras cambios

```powershell
python -m unittest discover -s tests 2>&1 | Select-String -Pattern "^(Ran |OK|FAILED)"
```

**Esperado**: `Ran 735 tests ... OK`.

### Ver config VFD actual

```powershell
python -c "from gui.config_loader import load_config; print(load_config()['vfd'])"
```

---

## 🐛 Bugs conocidos

Ninguno. La suite pasa **735/735**.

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
4. **VFD opcional**: la app debe funcionar sin VFD (no-op silencioso).
5. **Docs actualizadas**: cambios en comportamiento → cambios en docs.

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

### Cómo agregar un comando de PyMATH

1. **Agregar método** en `core/modules/math_module.py`.
2. **Registrar en `functions()`** con el nombre del comando.
3. **Agregar a `categories()`** para que aparezca en el catálogo.
4. **Usar `self.w._set_display(...)`** para prompts (así va a display + VFD).
5. **Usar `self._start_output(...)`** para resultados secuenciales.
6. **Agregar tests** en `tests/test_output_sequence.py` o similar.

---

## Modo Complejo (PyMATH / Flag 9 / CZ)

Todas las operaciones complejas siguen la convención única de pila HP-41C:
- **Entrada (`y ENTER x`)**: parte imaginaria en `Y` (`Im`), parte real en `X` (`Re`).
- **Salida**: `X = Re`, `Y = Im` (preservando `LASTX` y el encadenamiento RPN sin `X<>Y` intermedios).

### Comportamiento por contexto y `Flag 9`

La Small Key **`CZ`** conmuta `Flag 9` (annunciator `Z`). En ejecución de programa (`R/S` y `SST`), `ctx.executing = True` fuerza siempre el flujo por pila sin alterar `R00/R01`:

| Contexto | Flag 9 (`CZ`) | Teclas `+`, `-`, `*`, `/`, `1/X`,`SIN`, `COS`, `TAN`, `E^X`, `LN`, `LOG`, `Y^X` | Pila (`X`/`Y`) | `R00`/`R01` (`U`/`V`) | Display |
|---|---|---|---|---|---|
| **Programa** (`R/S` / `SST`) | Cualquiera | Flujo de programa | `X=Re, Y=Im` | No se tocan | Normal |
| **Teclado** | **ON** | `+`, `-`, `*`, `/`, `1/X`, `SIN`, `COS`, `TAN`, `E^X`, `LN`, `LOG`, `Y^X` → `C+`, `C-`, `C*`, `C/`, `CINV`, `SINZ`, `COSZ`, `TANZ`, `EZ`, `LNZ`, `LOGZ`, `ZW` | `X=Re, Y=Im` | No se tocan | Normal |
| **Teclado** | **OFF** | Reales (`+`, `-`, `*`, `/`, `1/X`, `SIN`, `COS`, `TAN`, `E^X`, `LN`, `LOG`, `Y^X`) | `X=Re, Y=Im` (vía `XEQ`) | `R00=U, R01=V` | `U=…` → `R/S` → `V=…` → `R/S` → `X` |

### Funciones cubiertas (`MATH_PAC_FUNCTIONS`, 19)

- **Aritmética y cálculo complejo (16)**: `C+`, `C-`, `C*`, `C/`, `CINV`, `ZN`, `Z1/N`, `EZ`, `LNZ`, `AZ`, `LOGZ`, `ZW`, `Z1/W`, `SINZ`, `COSZ`, `TANZ`.
- **`MAGZ`**: devuelve el módulo real en `X`; en modo `U/V` (`Flag 9 OFF` desde teclado) escribe solo `R00` (`U = |z|`) sin modificar `R01`.
- **`CIN` / `CVIEW`**: cargan y muestran el número complejo en `X`/`Y` sin disparar la presentación `U/V`.

### Ejemplo en cadena (Flag 9 ON / `CZ`)

Para calcular $(1 + 2i) + (3 + 4i) = 4 + 6i$:

```text
2 ENTER 1   →  Y=2, X=1   (1 + 2i)
4 ENTER 3   →  T=2, Z=1, Y=4, X=3
+           →  Y=6, X=4   (4 + 6i, listo para encadenar)
```

---

## ✨ Actualización reciente (03/12/2026)

- **Fidelidad HP-41C**: `ISG`/`DSE` en formato `cccccc.fffii` (`DSE <= limit`), *goose* `0xFE` en `PSE`, salida en `X` sin `DONE`/`HALT`, prefijo `0x60` en `ALPHA`, `PI` en LCD, `NONEXISTENT` y `ALPHA DATA` en pantalla, `FIX`/`SCI`/`ENG` directos en `PRGM` y corrección de `←` en `LBL _` y `XEQ _`.
- **Gestión de programas**: `XEQ CLP` (por etiqueta `LBL` o total), `XEQ CLD`, `EXPORT`/`IMPORT` con `QFileDialog` para rutas externas (`.hp41`/`.prgm`) y memoria continua (`config/last_program.prgm`).
- **Arquitectura modular**: extracción de `ProgramRunnerMixin` (`gui/program_runner.py`), `ProgramIOMixin` (`gui/program_io.py`) y `CatalogMixin` (`gui/catalog_ui.py`) desde `gui/mainwindow.py` (~609 líneas menos).
- **Auditoría y empaquetado**: suite transversal `tests/test_hp41_full_audit.py` (**982/982 OK**) y compilación `--onedir` con PyInstaller (`pyRRPN.spec`).

## 📊 Historial de versiones

| Versión | Cambios | Tests |
|---|---|---|
| v1.4.0 | Limpieza (import muerto, log RTN) | 636 |
| v1.4.1 | Fix tecla `←` (contextual A/B/C) | 640 |
| v1.4.2 | Fix `unary()` sobre strings | 658 |
| v1.4.3 | LASTX nativo, STO_SUB_IND, MODULE_FUNCTIONS, parser π/CLX/7DSZ/ST-IND | 658 |
| v1.4.4 | GUI: `lastx()`/`execute_xeq()` commitean entry | 658 |
| v1.4.5 | `Y^X`/`MOD` teclas dedicadas | 662 |
| v1.4.6 | SCI automático `\\|x\\| < 1e-9` | 665 |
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
| v1.5.4 | `_RE_SCI` con `+` | 730 |
| **v1.6.0** | **VFD configurable + `_set_display` + `vfd/vfd.py` en repo** | **735** |
| v1.7.0–v1.9.1 | Matriz `DEG/RAD/GRAD`, selector GUI (BMP / HP-41), unificación `angle_mode` | 797 |
| v1.10.0 | Modo complejo (`Flag 9`, anunciador `Z`, Small Key `CZ`, `ERROR Z ARG`) | 797 |
| v1.10.1–v1.10.4 | Unificación a pila RPN pura, entrada `y ENTER x` y salida `X=Re, Y=Im` | 812 |
| v1.11.0 | Modo dual `X/Y` vs `U/V`, redirección `+ - * / 1/X`, `stack lift` tras `ENTER`, `SST` con `executing=True` | 867 |
| **v1.11.1** | **Redirección `SIN`, `COS`, `TAN`, `E^X`, `LN`, `LOG`, `Y^X` (`ZW`) bajo `CZ` + limpieza `chs()`/`z1n()`** | **876** |

| `1.10.0` | Implementación inicial de operaciones complejas |
| `1.10.1` | Unificación de operaciones binarias a pila RPN pura |
| `1.10.2` | Alineación HP-41C: orden de entrada `y ENTER x` |
| `1.10.3` | Operaciones unarias alineadas con convención HP-41C |
| `1.10.4` | Salida `X=real, Y=imag` para encadenamiento |
| `1.11.0` | Simetría `X/Y`, modo dual `X/Y` vs `U/V` (`Flag 9` / `CZ`), redirección de teclado `+ - * / 1/X`, `stack lift` tras `ENTER` y `SST` con contexto de programa |


`v1.11.1` (`876` tests)

| `1.13.0` | (extracción de núcleo funcional):

              Extracción de press_key(), entrada numérica (EEX, CHS, backspace), ALPHA, CATALOG, pending y PRGM a InputController.

              Extracción de lógica matemática unaria y angular a core/math_engine.py.

              Extracción de persistencia de flags 00–10 a core/flags_store.py y catálogos a core/catalog_builder.py.

              Separación de tablas puras ALPHA_KEYMAP y PRGM_KEYMAP en core/keytables.py.

              Limpieza de métodos legacy sin uso en gui/mainwindow.py y gui/keymap.py. test `904`


### v1.6.0 — Detalles

- `feat(vfd)`: integrar VFD física (COM3, 9600)
- `refactor(vfd)`: helper `_set_display` (display + VFD atómicos)
- `refactor(vfd)`: 49 `display.setText` → `_set_display` en `mainwindow.py`
- `refactor(vfd)`: 59 `display.setText` → `_set_display` en `math_module.py` (todos los prompts de PyMATH)
- `feat(config)`: sección `vfd` en `pymodules.json` (`enabled`, `port`, `baud`)
- `feat(config)`: grupo VFD en el diálogo con "Probar conexión"
- `feat(vfd)`: `VFD.probe()` para probar conexión sin dejarla abierta
- `feat(vfd)`: conexión según config + reconexión en caliente
- `fix(vfd)`: `_push_vfd` no-op si la VFD no está disponible (cero overhead)
- `fix(git)`: `vfd/vfd.py` no estaba versionado (`.gitignore` ignoraba toda la carpeta); se corrigió el `.gitignore` y se agregó el módulo
- `chore(vfd)`: borrar `vfd/driver.py` (huérfano, reemplazado por `vfd.py`)
- `test(vfd)`: script `test_vfd_arduino.py` para probar el protocolo serial

---

## 📄 Licencia y avisos de terceros

Copyright (C) 2026 **rrrr pyRRPN** (`rrrr.ramirez@gmail.com`)

Este programa es software libre: puedes redistribuirlo y/o modificarlo bajo los términos de la **Licencia Pública General de GNU (GNU GPLv3)** publicada por la Free Software Foundation, versión 3 o posterior. Este software se distribuye **SIN GARANTÍA ALGUNA**, ni siquiera la garantía implícita de comercialización o idoneidad para un propósito particular. Consulta [`LICENSE`](LICENSE) para el texto completo del contrato.

### Componentes y recursos de terceros

- **PySide6 / Qt for Python** — Licencia **LGPLv3** (enlace dinámico en distribución `--onedir`).
- **NumPy** y **SciPy** — Licencia **BSD-3-Clause**.
- **Pillow (PIL)** — Licencia **HPND / MIT-CMU**.
- **Fuente `fonts/41chrset.ttf` (HP41 Character Set)** — Incluida para representación fiel del display de 14 segmentos de la HP-41C.
- **HP41UC (opcional, externo)** — Utilidad de **Leo Duran** referenciada únicamente en `scripts/raw_to_hp41.py` para conversión offline de archivos `.raw`; **no se redistribuye** en el repositorio ni en el ejecutable.

La HP-41C es una marca registrada de Hewlett-Packard. Este proyecto **no está afiliado** a HP.

---

## ✍️ Autores

- **rrrr pyRRPN** (`rrrr.ramirez@gmail.com`) — Autor, arquitectura, revisión y pruebas.
- **Asistente de Desarrollo** — Implementación, refactorización y documentación.
