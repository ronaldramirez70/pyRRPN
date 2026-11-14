## `docs/HEXDEC2.md`

```markdown
# 📄 HEXDEC2 — Conversión decimal → hexadecimal

> **Versión**: v1.5.0
> **Fecha**: 13/11/2026
> **Alcance**: `config/programs/HEXDEC2.hp41`
> **Estado**: ✅ Documentado

---

## 1. Qué es

`HEXDEC2.hp41` es un programa HP-41C que convierte un número decimal
(0-255) a su representación hexadecimal de 2 dígitos.

**Reemplaza** a `hexdec.hp41` (original de Howard Owen), que tiene un
bug de lógica en `ISG`/`DSE` (ver §7).

---

## 2. Cómo usarlo

### 2.1 Setup (una vez por sesión)

1. `XEQ IMPORT` → cargar `HEXDEC2.hp41`.
2. `XEQ INITHEX` → inicializar registros `R00..R15` con `"0".."F"`.

### 2.2 Conversión

1. Teclear el número decimal (0-255). Ej: `255`.
2. `XEQ HEXDEC2` → muestra `FF`.

### 2.3 Ejemplo completo

```
FIX 4                          ; modo de presentación
255 ENTER                      ; X = 255
XEQ HEXDEC2                    ; X = "FF" (string en R['X'])
```

**Nota**: el resultado se guarda como string en `registers['X']`. Para
verlo en el display, usar `VIEW X` o `XEQ VIEW X`.

---

## 3. Ejemplos verificados

| Decimal | Hexadecimal | Display |
|---|---|---|
| `0` | `00` | `00` |
| `10` | `0A` | `0A` |
| `16` | `10` | `10` |
| `232` | `E8` | `E8` |
| `255` | `FF` | `FF` |

**Tests**: `test_hexdec2_smoke.py` (5 VM) + `test_hexdec2_gui.py` (5 GUI).

---

## 4. Estructura del programa

### 4.1 `INITHEX` (setup)

Carga `R00..R15` con los caracteres `"0".."F"`:

```
LBL "INITHEX"
"0"  STO 00
"1"  STO 01
...
"F"  STO 15
RTN
```

**Solo se ejecuta una vez por sesión**.

### 4.2 `HEXDEC2` (conversión)

Sin loops, sin `ISG`/`DSE`, sin flags:

```
d1 = int(N / 16)
d2 = N - d1 * 16
hex = HEXCHAR[d1] + HEXCHAR[d2]
```

**24 instrucciones útiles** (61 con setup).

### 4.3 Flujo

```
┌─────────────────────────────────────────────────────────┐
│  X = N (0-255)                                          │
└─────────────────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│  d1 = int(N / 16)                                       │
│  d2 = N - d1 * 16                                       │
└─────────────────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│  hex = R[d1] + R[d2]                                    │
│  (R[d1] y R[d2] son los chars "0".."F")                 │
└─────────────────────────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────────────────────────┐
│  X = "FF" (string)                                      │
│  registers['X'] = "FF"                                  │
└─────────────────────────────────────────────────────────┘
```

---

## 5. Por qué funciona (a diferencia de `hexdec.hp41`)

| Aspecto | `hexdec.hp41` (original) | `HEXDEC2.hp41` (propio) |
|---|---|---|
| Loop | Sí (`DSE 16`) | **No** |
| `ISG`/`DSE` con `ii=00` | Bug (no incrementa) | **No usa** |
| Flags | Sí | **No** |
| Resultado | Solo 1 dígito | **2 dígitos completos** |

**El bug del original** (ver §7): `R16` se inicializa a `0` sin `ii`/`cc`,
y `DSE 16` salta en la primera pasada (porque `0 <= 0`), procesando solo
1 dígito.

---

## 6. Tests

| Test | Archivo | Estado |
|---|---|---|
| `test_smoke_0_00` | `test_hexdec2_smoke.py` | ✅ |
| `test_smoke_10_0a` | `test_hexdec2_smoke.py` | ✅ |
| `test_smoke_16_10` | `test_hexdec2_smoke.py` | ✅ |
| `test_smoke_232_e8` | `test_hexdec2_smoke.py` | ✅ |
| `test_smoke_255_ff` | `test_hexdec2_smoke.py` | ✅ |
| `test_smoke_0_00` (GUI) | `test_hexdec2_gui.py` | ✅ |
| `test_smoke_10_0a` (GUI) | `test_hexdec2_gui.py` | ✅ |
| `test_smoke_16_10` (GUI) | `test_hexdec2_gui.py` | ✅ |
| `test_smoke_232_e8` (GUI) | `test_hexdec2_gui.py` | ✅ |
| `test_smoke_255_ff` (GUI) | `test_hexdec2_gui.py` | ✅ |

**Total**: 10 tests (5 VM + 5 GUI).

---

## 7. Bug del `hexdec.hp41` original

### 7.1 Descripción

El programa original de Howard Owen usa `ISG`/`DSE` para iterar sobre
los dígitos hexadecimales. Pero **`ISG`/`DSE` con `ii=00` no incrementan**
(`step = 0`).

### 7.2 Causa

`R16` se inicializa a `0` (sin `ii`/`cc`):

```
0  STO 16
...
DSE 16    ; R16 = 0, ii=00, cc=00
          ; nuevo = 0 - 0 = 0
          ; 0 <= 0 → salta
```

**En la primera pasada, `DSE 16` salta** (porque `0 <= 0`), procesando
solo 1 dígito.

### 7.3 Solución

`HEXDEC2.hp41` **no usa `ISG`/`DSE`**. En su lugar, calcula directamente:

```
d1 = int(N / 16)
d2 = N - d1 * 16
```

**Sin loops, sin flags, sin bugs**.

### 7.4 Documentación completa

Ver `docs/hexdec_bug.md` (pendiente).

---

## 8. Limitaciones

| Limitación | Descripción |
|---|---|
| **Rango** | `0-255` (2 dígitos hex). Para números mayores, extender el programa. |
| **Sentido inverso** | **No implementado**. Ver §9. |
| **Setup** | Requiere `INITHEX` una vez por sesión. |
| **Tipo de resultado** | String (`"FF"`), no número. |

---

## 9. `HEXDEC2` hex → decimal (pendiente)

Actualmente `HEXDEC2` solo convierte **decimal → hex**. La conversión
inversa (**hex → decimal**) **no está implementada**.

### 9.1 Propuesta

```
LBL "HEXDEC"
  ; X = "FF" (string de 2 chars)
  ; d1 = char a valor (0-15)
  ; d2 = char a valor (0-15)
  ; N = d1 * 16 + d2
  ; X = N (número)
RTN
```

**Estado**: Opcional (prioridad baja).

---

## 10. Ver también

- `docs/MODULE_FUNCTIONS.md` — Módulos externos (XROM).
- `docs/hexdec_bug.md` — Bug del `hexdec.hp41` original (pendiente).
- `docs/ERROR_MESSAGES.md` — Mensajes de error HP-41C.
- `config/programs/HEXDEC2.hp41` — Código fuente.
- `config/programs/hexdec.hp41` — Original (bug de lógica).

---

**Fin de `HEXDEC2.md`**
```

## Verificación

```powershell
Test-Path docs/HEXDEC2.md
# → True
```

## Estado de las deudas

| # | Deuda | Prioridad | Estado |
|---|---|---|---|
| 1 | `docs/HEXDEC2.md` | **Alta** | ✅ **Resuelto** |
| 2 | `docs/hexdec_bug.md` | Media | ⏳ Pendiente |
| 3 | Tests de `7DSZ` (→ 726) | Media | ⏳ Pendiente |
| 4 | `ST- IND nn` en parser | Media | ⏳ Pendiente |
| 5 | `_RE_SCI` con `+` | Baja | ⏳ Pendiente |
| 6 | `HEXDEC2` hex → decimal | Opcional | ⏳ Pendiente |
| 7 | `π` con 10 dígitos | Baja | ⏳ Pendiente |
| 8 | `QT_SCALE_FACTOR` | Media | ⏳ Pendiente |

## Próximo paso

¿Seguimos con:
1. **`docs/hexdec_bug.md`** (Media, ~5 min) → documenta el bug del original.
2. **Tests de `7DSZ`** (`test_from_hp41_modulo_dsz` + `test_to_hp41_modulo_dsz`) → **726/726**.
3. **`QT_SCALE_FACTOR`** (tamaño de ventana, 2 líneas).

**Mi recomendación**: los **tests de `7DSZ`** (Media, ~15 min) → **726/726**, y después `docs/hexdec_bug.md`.

¿Arrancamos con los tests de `7DSZ`?