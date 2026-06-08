# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置 — 浮光软件 (Fuguang)"""

import sys
from pathlib import Path

_base = Path(".")

a = Analysis(
    ["fuguang/main.py"],
    pathex=[],
    binaries=[],
    datas=[
        ("resources/icons/*.png", "resources/icons"),
        ("resources/themes/*", "resources/themes"),
    ],
    hiddenimports=[
        "PIL._tkinter_finder",
        "keyboard._keyboard_event",
        "win32clipboard",
        "win32gui",
        "win32con",
        "darkdetect",
        "sqlite3",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "scipy",
        "pandas",
        "jedi",
        "IPython",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="Fuguang",
    debug=False,
    bootloader_ignore_signals=False,
    strip=True,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon="resources/icons/app.ico" if Path("resources/icons/app.ico").exists() else None,
)
