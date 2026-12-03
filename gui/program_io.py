"""Mixin de persistencia, IMPORT/EXPORT, CLP y CLD extra?do de MainWindow."""
import re
from pathlib import Path

import gui.mainwindow as _mw
from core.program import Op, Program, load_program, save_program


class ProgramIOMixin:
    def _continuous_program_path(self) -> Path:
        return self._ensure_programs_dir().parent / "last_program.prgm"

    def _save_continuous_program(self):
        if not self.continuous_program or self.quiet:
            return
        try:
            path = self._continuous_program_path()
            if self.program is not None and self.program.size > 0:
                save_program(self.program, path)
            elif path.exists():
                path.unlink()
        except Exception as exc:
            self._log(f"PRGM: error guardando memoria continua: {exc}")

    def _load_continuous_program(self):
        if not self.continuous_program or self.quiet:
            return
        path = self._continuous_program_path()
        if not path.exists():
            return
        try:
            self.program = load_program(path)
            self._log(f"PRGM: memoria continua restaurada ({self.program.size} instrucciones)")
        except Exception as exc:
            self._log(f"PRGM: error restaurando memoria continua: {exc}")

    def xeq_export_hp41(self):
        """XEQ EXPORT: exporta self.program a una ruta .hp41 o .prgm."""
        if self.program is None or self.program.size == 0:
            self._log("EXPORT: no hay programa")
            return
        start_dir = self._last_program_dir or str(self._ensure_programs_dir())
        path_str, _ = _mw.QFileDialog.getSaveFileName(
            self,
            "Exportar programa HP-41C",
            start_dir,
            "Programas HP-41 (*.hp41 *.prgm);;Todos (*.*)",
        )
        if not path_str:
            return
        path = Path(path_str)
        if path.suffix.lower() not in (".hp41", ".prgm"):
            path = path.with_suffix(".hp41")
        self._last_program_dir = str(path.parent)
        try:
            if path.suffix.lower() == ".prgm":
                save_program(self.program, path)
            else:
                from core.hp41_translator import save_hp41
                save_hp41(self.program, path)
            self._log(f"PRGM: exportado {path} ({self.program.size} instrucciones)")
        except OSError as exc:
            _mw.QMessageBox.warning(self, "Error", f"No se pudo exportar: {exc}")

    def xeq_import_hp41(self):
        """XEQ IMPORT: importa un archivo .hp41 o .prgm externo a self.program."""
        start_dir = self._last_program_dir or str(self._ensure_programs_dir())
        path_str, _ = _mw.QFileDialog.getOpenFileName(
            self,
            "Importar programa HP-41C",
            start_dir,
            "Programas HP-41 (*.hp41 *.prgm);;Todos (*.*)",
        )
        if not path_str:
            return
        path = Path(path_str)
        self._last_program_dir = str(path.parent)
        try:
            if path.suffix.lower() == ".prgm":
                self.program = load_program(path)
            else:
                from core.hp41_translator import load_hp41
                self.program = load_hp41(path)
            self.flag_prgm = False
            self.run_mode = False
            self.alpha_buffer = ""
            self._save_continuous_program()
            self._log(f"PRGM: importado {path} ({self.program.size} instrucciones)")
            self.refresh()
        except FileNotFoundError:
            _mw.QMessageBox.warning(self, "Error", f"No existe: {path}")
        except (OSError, ValueError) as exc:
            _mw.QMessageBox.warning(self, "Error", f"Archivo inv?lido: {exc}")

    def xeq_clp(self):
        """XEQ CLP: borra el programa del LBL indicado hasta su END (o todo si est? vac?o)."""
        if self.program is None or self.program.size == 0:
            self._log("CLP: no hay programa")
            return
        name, ok = _mw.QInputDialog.getText(
            self, "Clear Program (CLP)", "Etiqueta LBL (vac?o = borrar todo):"
        )
        if not ok:
            return
        target = name.strip().upper()
        if not target:
            self.program = Program()
            self._log("PRGM: memoria de programa limpiada (CLP)")
        else:
            instrs = list(self.program._instructions)
            idx = next(
                (k for k, ins in enumerate(instrs)
                 if ins.op is Op.LBL and (ins.arg or "").upper() == target),
                None,
            )
            if idx is None:
                self._set_display("NONEXISTENT")
                self._log(f"CLP: LBL {target} no encontrado")
                return
            end_idx = next(
                (k for k in range(idx + 1, len(instrs)) if instrs[k].op is Op.END),
                len(instrs) - 1,
            )
            del instrs[idx:end_idx + 1]
            new_prog = Program()
            for ins in instrs:
                new_prog.append(ins)
            self.program = new_prog
            self._log(f"PRGM: borrado LBL {target} ({self.program.size} instrucciones restantes)")
        self.flag_prgm = False
        self.run_mode = False
        self.alpha_buffer = ""
        self._save_continuous_program()
        self.refresh()

    # =====================================================
    def _ensure_programs_dir(self) -> Path:
        """Crea y devuelve config/programs/. Idempotente."""
        base = Path(__file__).resolve().parent.parent
        programs_dir = base / "config" / "programs"
        programs_dir.mkdir(parents=True, exist_ok=True)
        return programs_dir

    def xeq_save(self):
        """XEQ SAVE: guarda self.program a config/programs/<nombre>.prgm."""
        if self.program is None or self.program.size == 0:
            self._log("SAVE: no hay programa para guardar")
            return
        name, ok = _mw.QInputDialog.getText(self, "Guardar programa", "Nombre:")
        if not ok or not name.strip():
            self._log("SAVE: cancelado")
            return
        # Sanitizar nombre: solo letras, números, guiones, puntos
        safe_name = re.sub(r"[^\w\-.]", "_", name.strip())
        if not safe_name.endswith(".prgm"):
            safe_name += ".prgm"
        try:
            programs_dir = self._ensure_programs_dir()
            path = programs_dir / safe_name
            save_program(self.program, path)
            self._log(f"PRGM: guardado {safe_name} ({self.program.size} instrucciones)")
        except OSError as exc:
            _mw.QMessageBox.warning(self, "Error al guardar", f"No se pudo guardar: {exc}")

    def xeq_load(self):
        """XEQ LOAD: carga config/programs/<nombre>.prgm en self.program."""
        name, ok = _mw.QInputDialog.getText(self, "Cargar programa", "Nombre:")
        if not ok or not name.strip():
            self._log("LOAD: cancelado")
            return
        safe_name = re.sub(r"[^\w\-.]", "_", name.strip())
        if not safe_name.endswith(".prgm"):
            safe_name += ".prgm"
        programs_dir = self._ensure_programs_dir()
        path = programs_dir / safe_name
        try:
            self.program = load_program(path)
            self.flag_prgm = False
            self.run_mode = False
            self._log(f"PRGM: cargado {safe_name} ({self.program.size} instrucciones)")
            self.refresh()
        except FileNotFoundError:
            _mw.QMessageBox.warning(self, "Error al cargar", f"No existe: {safe_name}")
        except (ValueError, OSError) as exc:
            _mw.QMessageBox.warning(self, "Error al cargar", f"Archivo inválido: {exc}")

    # =====================================================
    # PENDING OP
