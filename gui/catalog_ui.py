"""Mixin de cat?logos (CATALOG 1..5) extra?do de MainWindow."""
from core.catalog_builder import (
    build_extensions_catalog,
    build_flags_catalog,
    build_programs_catalog,
    build_registers_catalog,
    build_standard_functions_catalog,
)


class CatalogMixin:
    def xeq_catalog_prompt(self):
        """XEQ CATALOG: pide número de catálogo (CAT _), como HP-41C."""
        self.set_pending("CATALOG")


    # =========================================================
    # Fase 20.6 — visor secuencial de CATALOG
    # =========================================================

    def _start_catalog(self, title: str, items: list):
        self._apply_actions(self.input_controller.start_catalog(title, items))

    def _catalog_next(self):
        self._apply_actions(self.input_controller.catalog_next())

    def _catalog_prev(self):
        self._apply_actions(self.input_controller.catalog_prev())

    def _catalog_exit(self):
        self._apply_actions(self.input_controller.catalog_exit())

    def _catalog_print_all(self, title: str, items: list):
        """Modo legacy: imprime todo a consola (si quiet=False)."""
        if getattr(self, "quiet", False):
            return
        print(f"{title} ({len(items)}):")
        for it in items:
            print(f"  {it}")

    # =====================================================
    # RTN
    # =====================================================
    def rtn(self):
        """RTN fuera de programa: no-op (no hay subrutina que retornar).
        En PRGM, PRGM_KEYMAP graba Op.RTN vía InputController.
        """
        if self.flag_prgm and self.program is not None:
            self.program.insert_after_pc(Instruction(Op.RTN))
            self._log(f"PRGM: grabado RTN (size={self.program.size})")
        else:
            self._log("RTN: no-op fuera de programa")

    # =====================================================
    # FASE 20.1 — CATALOG 1: PROGRAMAS
    # =====================================================

    def catalog_pymodules(self):
        print("PyModules cargados:")
        for name, mod in self.pymodules.items():
            funcs = self.pymodule_catalog.get(name, [])
            print(f"  {name} ({len(funcs)} comandos):")
            cats = mod.categories()
            for cat, nombres in cats.items():
                presentes = [n for n in nombres if n in funcs]
                if presentes:
                    print(f"    {cat}: {', '.join(presentes)}")
            categorized = {n for nombres in cats.values() for n in nombres}
            orphans = [n for n in funcs if n not in categorized]
            if orphans:
                print(f"    Otros: {', '.join(orphans)}")

        pymath = self.pymodules.get("PyMATH")
        if pymath is None:
            return
        if getattr(pymath, "matrices", None):
            mats = ", ".join(
                f"{n} ({m.rows}x{m.cols})" for n, m in pymath.matrices.items()
            )
            print(f"Matrices: {mats}")
        if getattr(pymath, "matrix_regs", None):
            regs = ", ".join(
                f"reg {r:02d} → {n}" for r, n in sorted(pymath.matrix_regs.items())
            )
            print(f"Regs:     {regs}")

    def catalog_programs(self):
        items = build_programs_catalog(self._ensure_programs_dir())
        self._catalog_print_all("Programas", items)
        self._start_catalog("Programas", items)

    def catalog_extensions(self):
        items = build_extensions_catalog(self.pymodules, self.pymodule_catalog)
        self._catalog_print_all("Extensiones", items)
        self._start_catalog("Extensiones", items)

    def catalog_standard_functions(self):
        items = build_standard_functions_catalog(self.xeq_registry)
        self._catalog_print_all("Funciones estándar", items)
        self._start_catalog("Funciones estándar", items)

    def catalog_registers(self):
        items = build_registers_catalog(self.registers)
        self._catalog_print_all("Registros", items)
        self._start_catalog("Registros", items)

    def catalog_flags(self):
        items = build_flags_catalog(self.flags_numeric)
        self._catalog_print_all("Flags activos", items)
        self._start_catalog("Flags activos", items)

    # =====================================================
    # FASE 20.3 — CATALOG 2: REGISTROS
    # FASE 20.3 — CATALOG 3: FLAGS ACTIVOS
    # FASE 20.4 — PERSISTENCIA DE FLAGS 00-10
