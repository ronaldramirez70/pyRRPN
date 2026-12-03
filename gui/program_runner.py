"""Mixin de ejecuci?n y edici?n PRGM extra?do de MainWindow."""
from pathlib import Path

from core.math_engine import eval_unary
from core.operators import OPERATORS
from core.program import Instruction, Op, Program


class ProgramRunnerMixin:
    def _handle_prgm_toggle(self):
        """Toggle modo PRGM. Crea Program si es None al entrar."""
        self.flag_prgm = not self.flag_prgm
        if self.flag_prgm and self.program is None:
            self.program = Program()
            self.run_mode = False
        if not self.flag_prgm:
            self.run_mode = False
            if self.program is not None:
                self.program.pc = 0
        self._log(f"PRGM: flag_prgm={self.flag_prgm}, program size={self.program.size if self.program else 0}")
        # Al entrar a PRGM con un programa cargado, mostrar la instrucción
        # actual (pc). Así el usuario ve el listado sin tener que presionar SST.
        if self.flag_prgm and self.program is not None:
            self._show_program_line()
        else:
            self.refresh()

    def _handle_rs_program(self):
        # --- Diagnóstico de entrada ---------------------------------------
        pc_in = self.program.pc if self.program else -1
        halted_in = self.program._halted if self.program else False
        size_in = self.program.size if self.program else 0
        status_in = self.output_state.get("status", "idle")
        self._log(
            f"RS IN: status={status_in}, size={size_in}, pc={pc_in}, "
            f"halted={halted_in}, typing={self.typing}, entry={self.entry!r}, "
            f"alpha_buffer={self.alpha_buffer!r}, flag22={self.flags_numeric[22]}"
        )

        if self.program is None or self.program.size == 0:
            self._log("RS: sin programa, salgo")
            return False
        if self.flag_prgm:
            self._log("RS: en PRGM, salgo")
            return False

        # --- FASE 19.3: no resetear si hay PROMPT pendiente ---------------
        if self.output_state.get("status") == "prompt":
            self._log("RS: reanudo desde PROMPT (sin reset)")
        elif self.program.pc >= self.program.size or self.program._halted:
            self._log("RS: reset (pc>=size o halted)")
            self.program.reset()

        # --- FASE 19.3 Fix 3: PROMPT consume entry Y/O alpha_buffer -------
        # En HP-41C real, lo tecleado durante PROMPT se pushea a X al
        # reanudar con R/S:
        #   - Si es número → push float + flag 22.
        #   - Si es ALPHA  → push string + flag 23.  (NO descartar)
        # Prioridad: self.entry (lo último tecleado) > alpha_buffer
        # (alpha_buffer puede tener residual del PROMPT anterior).
        entry_is_number = False
        entry_is_alpha = False
        prompt_msg = self.output_state.get("prompt_message", "")

        candidate = self.entry
        if not candidate or candidate == "-":
            # Fallback a alpha_buffer solo si no es el mensaje del PROMPT
            if self.alpha_buffer and self.alpha_buffer != prompt_msg:
                candidate = self.alpha_buffer

        if self.typing and candidate not in ("", "-"):
            try:
                val = float(candidate)
                entry_is_number = True
                self.stack.push(val)
                self._log(f"RS: PROMPT pushea numérico {val} al stack")
            except ValueError:
                # Es ALPHA: pushear el STRING tal cual, no descartar.
                entry_is_alpha = True
                self.stack.push(candidate)
                self._log(
                    f"RS: PROMPT pushea alpha {candidate!r} al stack"
                )

        # --- FASE 19.3 Fix 3: flags 22/23 según tipo de input -------------
        # Mutuamente excluyentes: se setean explícitamente a True/False
        # para no arrastrar valores de una corrida anterior.
        if entry_is_number:
            self.flags_numeric[22] = True
            self.flags_numeric[23] = False
            self._log(f"RS: flag22=True (entry numérico={candidate!r})")
        elif entry_is_alpha:
            self.flags_numeric[22] = False
            self.flags_numeric[23] = True
            self._log(f"RS: flag23=True (entry alpha={candidate!r})")
        else:
            # Sin entry: no tocar flags (dejar los que estaban)
            self._log("RS: sin entry, flags 22/23 sin cambios")

        # Limpiar entry/typing/alpha_buffer para no contaminar el próximo ENTER
        self._clear_entry()
        self.alpha_buffer = ""

        # --- FASE 19.3 Fix 11: resetear _halted antes de reanudar ----------
        # PROMPT deja _halted=True; run() lo chequea y retorna sin ejecutar.
        self.program._halted = False

        # --- Ejecutar VM ---------------------------------------------------
        self._sync_vm_context_in()
        result = self.program.run(self.vm_context)
        # Persistir alpha_buffer que devolvió la VM
        self._sync_vm_context_out()

        # --- Diagnóstico de salida -----------------------------------------
        self._log(
            f"RS OUT: status={result.status}, pc={self.program.pc}, "
            f"stack.X={self.stack.X!r}, error={result.error!r}, "
            f"flag22={self.flags_numeric[22]}, flag23={self.flags_numeric[23]}, "
            f"msg={result.message!r}"
        )

        self._show_program_result(result)
        return True

    def _handle_sst(self):
        self._log(f"_handle_sst: flag_prgm={self.flag_prgm}, pc={self.program.pc if self.program else 'None'}")
        if self.program is None:
            return
        if self.flag_prgm:
            if self.program.size > 0:
                self.program.pc = (self.program.pc + 1) % self.program.size
            self._log(f"_handle_sst PRGM: pc={self.program.pc}")
            self._show_program_line()
            return
        self.vm_context.alpha_buffer = self.alpha_buffer
        prev_executing = self.vm_context.executing
        self.vm_context.executing = True
        try:
            result = self.program.step(self.vm_context)
        finally:
            self.vm_context.executing = prev_executing
        self.alpha_buffer = self.vm_context.alpha_buffer
        self._show_program_result(result)

    def _handle_bst(self):
        """BST: retrocede PC sin ejecutar. En PRGM, muestra la instrucción."""
        if self.program is None:
            return
        if self.flag_prgm:
            if self.program.size > 0:
                self.program.pc = (self.program.pc - 1) % self.program.size
            self._show_program_line()
            return
        self.program.pc = max(0, self.program.pc - 1)
        self.refresh()

    def _handle_end(self):
        self._append_if_prgm(Op.END)

    def _unary_dispatch_vm(self, op: str, ctx):
        """Dispatcher de operaciones unarias para la VM.

        Aplica la operación directamente sobre ctx.stack usando
        ctx.angle_mode (fuente de verdad única).
        """
        ctx.stack.unary_op(OPERATORS[op], ctx.angle_mode)

    def _binary_dispatch_vm(self, op: str, ctx):
        """Dispatcher de operaciones binarias para la VM."""
        mapping = {
            "add": "+", "sub": "-", "mul": "*", "div": "/",
            "+": "+", "-": "-", "*": "*", "/": "/",
        }
        if op in mapping:
            self.op(mapping[op])
        elif op == "pow":
            self.power()
        elif op == "mod":
            self.stack.binary_op(lambda y, x: y % x if x != 0 else float("nan"))
            self.refresh()
        else:
            raise ValueError(f"unknown binary op: {op}")

    def _sync_vm_context_in(self):
        """GUI → VM: sincroniza alpha_buffer antes de run()."""
        self.vm_context.alpha_buffer = self.alpha_buffer
        self.vm_context.display_mode = self.display_mode
        self.vm_context.fix_digits = self.fix_digits

    def _sync_vm_context_out(self):
        """VM → GUI: sincroniza alpha_buffer después de run()."""
        self.alpha_buffer = self.vm_context.alpha_buffer

    def _on_vm_display(self, msg: str):
        self._set_display(msg)
        #self._push_vfd(msg)

    def _set_display(self, text: str):
        """Setea el display y lo manda a la VFD (si hay)."""
        self._log(f"DISPLAY: {text!r}")
        self.display.setText(text)
        if hasattr(self.display, "repaint"):
            self.display.repaint()
        self._push_vfd(text)
        cb = getattr(self, "_on_ui_change", None)
        if cb is not None:
            cb()

    def _connect_vfd(self, port: str, baud: int):
        """(Re)conecta la VFD. Cierra la anterior si había. No-op si falla."""
        if self.vfd is not None:
            try:
                self.vfd.close()
            except Exception:
                pass
            self.vfd = None
        try:
            from vfd.vfd import VFD
            self.vfd = VFD(port=port, baud=baud)
            state = "conectada" if self.vfd.is_available() else "no disponible"
            self._log(f"VFD: {state} ({port}, {baud})")
        except ImportError:
            self._log("VFD: módulo no encontrado (vfd/vfd.py)")
        except Exception as exc:
            self._log(f"VFD: error al abrir {port}: {exc}")

    def _push_vfd(self, text: str):
        """Manda el display a la VFD física.

        No-op si la VFD está deshabilitada (self.vfd is None) o si el
        puerto no está abierto (is_available() == False). Solo se envían
        comandos cuando la VFD está realmente activa.
        """
        if self.vfd is None or not self.vfd.is_available():
            return
        try:
            self.vfd.write(text[:20], "")
        except Exception as exc:
            self._log(f"VFD: error: {exc}")
            self.vfd = None

    def _show_program_result(self, result):
        """Muestra el resultado de step/run en el display."""
        if result.status in ("completed", "halted"):
            x = self.stack.X
            r_x = self.registers.get('X')
            if result.message and not result.message.startswith("["):
                self._set_display(result.message)
            elif isinstance(r_x, str) and r_x:
                self._set_display(r_x)
            elif isinstance(x, str):
                self._set_display(x)
            else:
                text = self.format_number(x if isinstance(x, (int, float)) else 0)
                self._set_display(text)
            self.run_mode = False
            self.output_state = {"status": result.status, "values": [], "index": 0}
        elif result.status == "prompt":
            msg = result.message or "PROMPT"
            self._set_display(msg)
            #self._push_vfd(msg)
            self.run_mode = True
            self.output_state = {
                "status": "prompt",
                "prompt_message": msg,
                "values": [],
                "index": 0,
            }
        elif result.status == "pse":
            msg = self.format_number(self.stack.X)
            self._set_display(msg)
            if hasattr(self.display, "repaint"):
                self.display.repaint()
            self.run_mode = True
            self.output_state = {"status": "pse", "values": [], "index": 0}
            if not self.quiet:
                from PySide6.QtCore import QTimer
                QTimer.singleShot(1200, self._resume_from_pse)
        elif result.error or result.status == "error":
            err_text = f"ERR: {result.error or 'error'}"
            self._set_display(err_text)
            #self._push_vfd(err_text)
            self.run_mode = False
            self.output_state = {"status": "error", "values": [], "index": 0}
        elif result.status == "ok" and result.message:
            self._set_display(result.message)
            #self._push_vfd(result.message)                  # ← agregar
        self.refresh_annunciators()


    def _is_pse_active(self) -> bool:
        return (
            self.run_mode
            and not self.flag_prgm
            and self.pending is None
            and not self.typing
            and not self.flag_alpha
            and self.output_state.get("status") == "pse"
        )

    def _resume_from_pse(self):
        if self._is_pse_active():
            if self.quiet:
                self._handle_rs_program()
                return
            self._goose_step(0)

    def _goose_step(self, step: int):
        if not self._is_pse_active():
            return
        frames = ("  \xfe         ", "     \xfe      ", "        \xfe   ")
        if step < len(frames):
            self._set_display(frames[step])
            from PySide6.QtCore import QTimer
            QTimer.singleShot(60, lambda s=step + 1: self._goose_step(s))
        else:
            self._handle_rs_program()

    def _show_program_line(self):
        """v1.4.2: en PRGM, muestra la instrucción actual con formato HP-41C."""
        if self.program is None or self.program.size == 0:
            self._set_display("(vacío)")
            self.refresh_annunciators()
            return
        # v1.4.2: usar to_hp41 para el formato HP-41C original
        from core.hp41_translator import to_hp41
        lines = to_hp41(self.program).splitlines()
        if self.program.pc < len(lines):
            line = lines[self.program.pc]
            if line.startswith(">"):
                line = "\x60" + line[1:]
            elif line == "?":
                line = "PI"
            self._log(f"_show_program_line: display='{self.program.pc:02d} {line}'")   # ← AGREGAR
            self._set_display(f"{self.program.pc:02d} {line}")
        else:
            self._set_display(f"{self.program.pc:02d} (fin)")
        self.refresh_annunciators()

    # =====================================================
    # FASE 13.2 — PROGRAMACIÓN (Sesión B: PRGM handlers)
