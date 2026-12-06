# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

block_cipher = None

datas = [
    ('data/oui_database/ouis.json', 'data/oui_database'),
    ('ui/styles/theme.qss', 'ui/styles'),
]

# Include resources folder if present
if Path('resources').exists():
    datas.append(('resources', 'resources'))

hiddenimports = [
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtSvg',
    'psutil',
    'scapy',
    'scapy.layers.l2',
    'scapy.arch.windows',
    'zeroconf',
    'zeroconf._utils.ipaddress',
    'concurrent.futures',
]

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy', 'pandas', 'scipy'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='WiFiScreenCast',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Windowed desktop application
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='WiFiScreenCast',
)
