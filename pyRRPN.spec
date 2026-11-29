# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[('assets', 'assets'), ('config', 'config'), ('fonts', 'fonts')],
    hiddenimports=['core', 'core.stack', 'core.operators', 'core.matrix', 'core.program', 'core.modules', 'core.modules.base', 'core.modules.math_module', 'core.bridges', 'core.bridges.base_bridge', 'core.bridges.math_bridge', 'gui', 'gui.mainwindow', 'gui.keymap', 'gui.xeq_registry', 'gui.ui_builder', 'gui.assets', 'gui.hp_button', 'gui.config_loader', 'gui.module_config_dialog'],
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
    console=False,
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
