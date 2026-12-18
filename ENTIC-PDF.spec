# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['pdfusion_launcher.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('pdfusion/resources', 'resources'),
        ('LICENSE', '.'),
        ('PRIVACY.md', '.'),
        ('SECURITY.md', '.'),
        ('THIRD_PARTY_NOTICES.md', '.'),
        ('third_party_licenses', 'third_party_licenses'),
    ],
    hiddenimports=[],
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
    a.binaries,
    a.datas,
    [],
    name='ENTIC-PDF',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['pdfusion/resources/icon.ico'],
)
