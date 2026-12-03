# =========================================================
# pyRRPN - Ejecutor de comandos pending (sin Qt)
# Archivo: core/pending_executor.py
# =========================================================

from typing import Optional

from core.program import Instruction, Op, step_isg_dse

_PRGM_ARG_OP_MAP = {
    "STO": Op.STO,
    "RCL": Op.RCL,
    "LBL": Op.LBL,
    "GTO": Op.GTO,
    "ST+": Op.STO_ADD,
    "ST-": Op.STO_SUB,
    "ST*": Op.STO_MUL,
    "ST/": Op.STO_DIV,
    "ASTO": Op.ASTO,
    "ASTO IND": Op.ASTO_IND,
    "ISG": Op.ISG,
    "DSE": Op.DSE,
    "RCL IND": Op.RCL_IND,
    "STO IND": Op.STO_IND,
    "GTO IND": Op.GTO_IND,
    "XEQ IND": Op.XEQ_IND,
    "ST+ IND": Op.STO_ADD_IND,
    "ST- IND": Op.STO_SUB_IND,
    "ST* IND": Op.STO_MUL_IND,
    "ST/ IND": Op.STO_DIV_IND,
    "VIEW IND": Op.VIEW_IND,
    "ARCL IND": Op.ARCL_IND,
    "ISG IND": Op.ISG_IND,
    "DSE IND": Op.DSE_IND,
    "FIX IND": Op.FIX_IND,
    "SCI IND": Op.SCI_IND,
    "ENG IND": Op.ENG_IND,
    "TONE IND": Op.TONE_IND,
    "SREG IND": Op.SREG_IND,
    "X<> IND": Op.X_SWAP_IND,
}

_PRGM_FLAG_OPS = {"SF", "CF", "FS?", "FS?C", "FC?", "FC?C"}


def build_prgm_pending_instruction(op: str, digit) -> Optional[Instruction]:
    """Construye la Instruction para grabar `op` con `digit` (o registro de pila) en modo PRGM."""
    arg_str = digit.strip().upper() if isinstance(digit, str) else f"{digit:02d}"
    if op in _PRGM_ARG_OP_MAP:
        return Instruction(_PRGM_ARG_OP_MAP[op], arg_str)
    if op in _PRGM_FLAG_OPS:
        return Instruction(Op.FLAG, f"{op}:{arg_str}")
    if op == "RTN":
        return Instruction(Op.RTN)
    if op.endswith(" IND"):
        base = op[:-4]
        if base in _PRGM_FLAG_OPS:
            return Instruction(Op.FLAG_IND, f"{base}:{arg_str}")
    if op in ("TONE", "FIX", "SCI", "ENG"):
        return Instruction(Op.XEQ, f"{op} {arg_str}")
    return None


def _resolve_ind_reg(win, digit) -> int:
    if isinstance(digit, str):
        t = digit.strip().upper()
        if t in ("X", "Y", "Z", "T"):
            return abs(int(getattr(win.stack, t, 0)))
        if t == "L":
            return abs(int(getattr(win.stack, "lastx", 0)))
        digit = int(t)
    return abs(int(win.registers.get(digit, 0)))


def _read_stack_target(win, target: str):
    t = target.strip().upper()
    if t in ("X", "Y", "Z", "T"):
        return getattr(win.stack, t, 0.0)
    if t == "L":
        return getattr(win.stack, "lastx", 0.0)
    return win.registers.get(int(t), 0.0)


def _write_stack_target(win, target: str, val) -> None:
    t = target.strip().upper()
    if t in ("X", "Y", "Z", "T"):
        setattr(win.stack, t, val)
    elif t == "L":
        win.stack.lastx = val
    else:
        win.registers[int(t)] = val


def execute_pending_op(win, op: str, digit: int) -> None:
    """Ejecuta o graba (si PRGM activo) un comando pending de `MainWindow`."""
    if win.flag_prgm and win.program is not None:
        instr = build_prgm_pending_instruction(op, digit)
        if instr is not None:
            win.program.insert_after_pc(instr)
            return

    if op == "GTO IND":
        if win.program is not None:
            idx = _resolve_ind_reg(win, digit)
            pos = win.program.find_label(f"{idx:02d}")
            if pos is None:
                pos = win.program.find_label(str(idx))
            if pos is not None:
                win.program.pc = pos
            else:
                win._log(f"GTO IND {digit:02d}: LBL {idx:02d} no encontrado")
        return
    if op == "XEQ IND":
        idx = _resolve_ind_reg(win, digit)
        lbl = f"{idx:02d}"
        if win.program is not None and win.program.find_label(lbl) is None:
            alt = str(idx)
            if win.program.find_label(alt) is not None:
                lbl = alt
        win._execute_xeq_label(lbl)
        return
    if op in (
        "ST+ IND", "ST- IND", "ST* IND", "ST/ IND",
        "VIEW IND", "ARCL IND", "ASTO IND",
        "SF IND", "CF IND", "FS? IND", "FS?C IND", "FC? IND", "FC?C IND",
        "FIX IND", "SCI IND", "ENG IND", "ISG IND", "DSE IND",
        "TONE IND", "SREG IND", "X<> IND", "CATALOG IND",
    ):
        digit = _resolve_ind_reg(win, digit)
        op = op[:-4]

    if isinstance(digit, str) and not op.endswith(" IND"):
        if op == "STO":
            _write_stack_target(win, digit, win.stack.X)
        elif op == "RCL":
            win.stack.push(_read_stack_target(win, digit))
            win.refresh()
        elif op == "ST+":
            _write_stack_target(win, digit, _read_stack_target(win, digit) + win.stack.X)
        elif op == "ST-":
            _write_stack_target(win, digit, _read_stack_target(win, digit) - win.stack.X)
        elif op == "ST*":
            _write_stack_target(win, digit, _read_stack_target(win, digit) * win.stack.X)
        elif op == "ST/":
            val = float("nan") if win.stack.X == 0 else _read_stack_target(win, digit) / win.stack.X
            _write_stack_target(win, digit, val)
        elif op == "VIEW":
            val = _read_stack_target(win, digit)
            win._set_display(win.format_number(val))
        elif op == "ARCL":
            val = _read_stack_target(win, digit)
            formatted = val if isinstance(val, str) else win.format_number(val).lstrip()
            win.entry += formatted
            win._set_display(win.entry)
        elif op == "ASTO":
            _write_stack_target(win, digit, win.entry)
            win._clear_entry()
        elif op == "X<>":
            old_x = win.stack.X
            win.stack.X = _read_stack_target(win, digit)
            _write_stack_target(win, digit, old_x)
            win.refresh()
        return

    if op == "STO":
        win.sto(digit)
    elif op == "RCL":
        win.rcl(digit)
    elif op == "SF":
        win.flags_numeric[digit] = True
        if digit in (28, 29):
            win.refresh()
        if digit == 42:
            win.flags_numeric[43] = False
        elif digit == 43:
            win.flags_numeric[42] = False
        if digit in (42, 43):
            win._sync_angle_from_flags()
        if 0 <= digit <= 10:
            win._save_flags()
        if (0 <= digit <= 4 or digit == 9) and hasattr(win, "refresh_annunciators"):
            win.refresh_annunciators()
    elif op == "CF":
        win.flags_numeric[digit] = False
        if digit in (28, 29):
            win.refresh()
        if digit in (42, 43):
            win._sync_angle_from_flags()
        if 0 <= digit <= 10:
            win._save_flags()
        if (0 <= digit <= 4 or digit == 9) and hasattr(win, "refresh_annunciators"):
            win.refresh_annunciators()
    elif op == "FS?":
        is_set = bool(win.flags_numeric.get(digit, False))
        win._set_display("YES" if is_set else "NO")
    elif op == "FS?C":
        was_set = bool(win.flags_numeric.get(digit, False))
        win.flags_numeric[digit] = False
        if digit in (42, 43):
            win._sync_angle_from_flags()
        if 0 <= digit <= 10:
            win._save_flags()
        if (0 <= digit <= 4 or digit == 9) and hasattr(win, "refresh_annunciators"):
            win.refresh_annunciators()
        win._set_display("YES" if was_set else "NO")
    elif op == "FC?":
        is_clear = not bool(win.flags_numeric.get(digit, False))
        win._set_display("YES" if is_clear else "NO")
    elif op == "FC?C":
        was_clear = not bool(win.flags_numeric.get(digit, False))
        win.flags_numeric[digit] = False
        if digit in (42, 43):
            win._sync_angle_from_flags()
        if 0 <= digit <= 10:
            win._save_flags()
        if (0 <= digit <= 4 or digit == 9) and hasattr(win, "refresh_annunciators"):
            win.refresh_annunciators()
        win._set_display("YES" if was_clear else "NO")
    elif op == "CATALOG":
        dispatch = {
            1: win.catalog_programs,
            2: win.catalog_extensions,
            3: win.catalog_standard_functions,
            4: win.catalog_registers,
            5: win.catalog_flags,
        }
        fn = dispatch.get(digit)
        if fn is None:
            print(f"CATALOG {digit}: catálogo inexistente (use 1-5)")
        else:
            fn()
    elif op in ("FIX", "SCI", "ENG"):
        win.display_mode = op
        win.fix_digits = max(0, min(9, digit))
    elif op == "ST+":
        win.registers[digit] = win.registers.get(digit, 0.0) + win.stack.X
    elif op == "ST-":
        win.registers[digit] = win.registers.get(digit, 0.0) - win.stack.X
    elif op == "ST*":
        win.registers[digit] = win.registers.get(digit, 0.0) * win.stack.X
    elif op == "ST/":
        if win.stack.X == 0:
            win.registers[digit] = float("nan")
        else:
            win.registers[digit] = win.registers.get(digit, 0.0) / win.stack.X
##    elif op == "ARCL":
##        value = win.registers.get(digit, 0.0)
##        win.entry += str(value)
##        win._set_display(win.entry)
    elif op == "ARCL":
          value = win.registers.get(digit, 0.0)
          formatted = value if isinstance(value, str) else win.format_number(value).lstrip()
          win.entry += formatted
          win._set_display(win.entry)
    elif op == "VIEW":
        value = win.registers.get(digit, 0.0)
        win._set_display(win.format_number(value))
    elif op == "ASTO":
        win.registers[digit] = win.entry
        win._clear_entry()
    elif op == "ISG":
        new_val, _ = step_isg_dse(win.registers.get(digit, 0.0), is_isg=True)
        win.registers[digit] = new_val
        win._log(f"ISG {digit:02d}: → {new_val}")
    elif op == "DSE":
        new_val, _ = step_isg_dse(win.registers.get(digit, 0.0), is_isg=False)
        win.registers[digit] = new_val
        win._log(f"DSE {digit:02d}: → {new_val}")
    elif op == "RTN":
        win._log("RTN: no-op fuera de programa")
    elif op == "RCL IND":
        idx = _resolve_ind_reg(win, digit)
        win.stack.push(win.registers.get(idx, 0.0))
        win.refresh()
    elif op == "STO IND":
        idx = _resolve_ind_reg(win, digit)
        win.registers[idx] = win.stack.X
    elif op == "SREG":
        win.stats.set_base(digit)
        win._set_display(f"SREG {digit:02d}")
        win._log(f"SREG: bloque Σ movido a R{digit:02d}..R{digit+5:02d}")
    elif op == "TONE":
        if hasattr(win, "play_tone"):
            win.play_tone(digit)
        else:
            if hasattr(win, "beep"):
                win.beep()
            win._log(f"TONE {digit:02d}")
    elif op == "X<>":
        old_x = win.stack.X
        win.stack.X = win.registers.get(digit, 0.0)
        win.registers[digit] = old_x
        win.refresh()
    elif op == "GTO_LINE":
        if win.program is not None:
            win.program.pc = min(digit, win.program.size)
    elif op == "GTO_END":
        if win.program is not None:
            win.program.pc = win.program.size
