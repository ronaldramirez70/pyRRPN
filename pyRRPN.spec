# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[('assets', 'assets'), ('config', 'config'), ('fonts', 'fonts'), ('bmp', 'bmp'), ('tones', 'tones'), ('vfd', 'vfd')],
    hiddenimports=['core', 'core.stack', 'core.operators', 'core.matrix', 'core.complex_matrix', 'core.program', 'core.input_controller', 'core.pending_executor', 'core.hp41_translator', 'core.catalog_builder', 'core.display_formatter', 'core.flags_store', 'core.stats', 'core.alpha_ops', 'core.math_engine', 'core.keytables', 'core.matrix_menu', 'core.modules', 'core.modules.base', 'core.modules.math_module', 'core.bridges', 'core.bridges.base_bridge', 'core.bridges.math_bridge', 'gui', 'gui.mainwindow', 'gui.program_runner', 'gui.program_io', 'gui.catalog_ui', 'gui.hp41_window', 'gui.hp41_adapter', 'gui.hp48_window', 'gui.hp48_adapter', 'gui.keymap', 'gui.xeq_registry', 'gui.ui_builder', 'gui.assets', 'gui.hp_button', 'gui.config_loader', 'gui.module_config_dialog', 'gui.hp48_matrix_dialog', 'gui.hp48_matrix_menu'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='pyRRPN',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='pyRRPN',
)
