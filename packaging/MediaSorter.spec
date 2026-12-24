# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec shared by Windows (onedir + NSIS) and macOS (.app + DMG)."""

import os
import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform.startswith("win")

version_match = re.search(
    r'^__version__\s*=\s*"([^"]+)"',
    (ROOT / "mediasorter" / "__init__.py").read_text(encoding="utf-8"),
    re.M,
)
VERSION = version_match.group(1) if version_match else "0.0.0"

icon_name = "app_icon.icns" if IS_MAC else "app_icon.ico" if IS_WIN else "app_icon.png"
icon_path = ROOT / "build" / "packaging-icons" / icon_name

datas = [
    (str(ROOT / "qml"), "qml"),
    (str(ROOT / "assets"), "assets"),
]

hiddenimports = [
    "mediasorter.backend",
    "mediasorter.core",
    "PySide6.QtMultimedia",
    "PIL",
    "pillow_heif",
    "send2trash",
]

a = Analysis(
    [str(ROOT / "app.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets"],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe_kwargs = {}
if IS_WIN and icon_path.exists():
    exe_kwargs["icon"] = str(icon_path)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MediaSorter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    **exe_kwargs,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="MediaSorter",
)

if IS_MAC:
    bundle_kwargs = {}
    if icon_path.exists():
        bundle_kwargs["icon"] = str(icon_path)
    app = BUNDLE(
        coll,
        name="MediaSorter.app",
        bundle_identifier="com.mediasorter.app",
        info_plist={
            "CFBundleDisplayName": "MediaSorter",
            "CFBundleName": "MediaSorter",
            "CFBundleShortVersionString": VERSION,
            "CFBundleVersion": VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "11.0",
            "LSApplicationCategoryType": "public.app-category.photography",
            "NSHumanReadableCopyright": "MediaSorter",
        },
        **bundle_kwargs,
    )
