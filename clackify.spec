# clackify.spec
# Build with: pyinstaller clackify.spec

import sys
from pathlib import Path

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[str(Path('.').resolve())],
    binaries=[],
    datas=[
        # Bundle the default sound pack
        ('sfx/default/*',  'sfx/default'),
        # Bundle assets (icon, etc.)
        ('assets/*',       'assets'),
    ],
    hiddenimports=[
        'pynput.keyboard._win32',   # Windows backend
        'pynput.keyboard._darwin',  # macOS backend
        'pynput.keyboard._xorg',    # Linux backend
        'pynput.mouse._win32',
        'pynput.mouse._darwin',
        'pynput.mouse._xorg',
        'pygame',
        'pygame.mixer',
        'numpy',
        'customtkinter',
        'PIL',
        'pystray',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib', 'scipy', 'pandas',
        'IPython', 'notebook', 'jupyter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='Clackify',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,           # no terminal window on launch
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    # Windows: set icon
    icon='assets/icon.ico' if sys.platform == 'win32' else None,
    # macOS: set icon  
    # icon='assets/icon.icns' if sys.platform == 'darwin' else None,
)

# macOS: wrap in .app bundle
if sys.platform == 'darwin':
    app = BUNDLE(
        exe,
        name='Clackify.app',
        icon='assets/icon.icns',
        bundle_identifier='com.clackify.app',
        info_plist={
            'NSMicrophoneUsageDescription': 'Clackify uses mic detection to auto-mute during calls.',
            'LSUIElement': True,  # hide from Dock (tray app)
        },
    )
