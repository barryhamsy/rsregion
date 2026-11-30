# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

datas = [
    ('payroll/templates', 'payroll/templates'),
    ('payroll/static', 'payroll/static'),
]
datas += collect_data_files('webview')
datas += collect_data_files('pythonnet')
datas += collect_data_files('clr_loader')

hiddenimports = [
    'webview.platforms.winforms',
    'webview.platforms.edgechromium',
    'webview.platforms.mshtml',
    'clr',
    'clr_loader',
    'pythonnet',
]
hiddenimports += collect_submodules('reportlab.graphics.barcode')

excludes = [
    'PyQt5',
    'PyQt6',
    'PySide2',
    'PySide6',
    'qtpy',
    'webview.platforms.qt',
    'webview.platforms.gtk',
    'webview.platforms.cocoa',
    'webview.platforms.android',
    'webview.platforms.cef',
    'torch',
    'torchvision',
    'torchaudio',
    'tensorflow',
    'transformers',
    'vllm',
    'scipy',
    'numpy',
    'pandas',
    'matplotlib',
    'tkinter',
    'customtkinter',
    'dearpygui',
    'selenium',
    'Django',
    'fastapi',
    'uvicorn',
    'cv2',
    'IPython',
    'notebook',
    'pytest',
]

a = Analysis(
    ['run.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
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
    name='RS_REGION_Payroll',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='payroll/static/rs_region_logo.ico',
    version='version_info.txt',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='RS_REGION_Payroll',
)
