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

# --- Prune Qt modules that the app never imports or loads -------------------
# The stock PySide6 hooks collect every QML module and its linked Qt framework
# (including QtWebEngine/Chromium, ~236 MB on macOS). Keep only what the UI uses.
KEPT_QML_MODULES = {"QtQuick", "QtQml", "QtMultimedia", "Qt5Compat", "Qt", "QtCore", "QtNetwork"}
KEPT_QML_CONTROLS_DIRS = {"Basic", "impl", "qmldir", "plugins.qmltypes"}
KEPT_PYSIDE_MODULES = {
    "QtCore", "QtGui", "QtQml", "QtQuick", "QtQuickControls2", "QtMultimedia", "QtNetwork", "QtOpenGL", "QtOpenGL",
}
UNUSED_QT_PREFIXES = (
    "QtWebEngine", "QtWebChannel", "QtWebSockets", "QtWebView",
    "Qt3D", "QtQuick3D", "QtGraphs", "QtCharts", "QtDataVisualization",
    "QtPdf", "QtLocation", "QtPositioning", "QtSensors", "QtTextToSpeech",
    "QtVirtualKeyboard", "QtRemoteObjects", "QtStateMachine", "QtLabs",
    "QtQuickTimeline", "QtScxml", "QtSql", "QtTest", "QtDesigner", "QtHelp",
    "QtUiTools", "QtPrintSupport", "QtMultimediaWidgets", "QtOpenGLWidgets",
    "QtQuickWidgets", "QtShaderTools",
    "QtQuickControls2Imagine", "QtQuickControls2Material", "QtQuickControls2Universal",
    "QtQuickControls2Fusion", "QtQuickControls2IOS", "QtQuickControls2MacOS",
    "QtQuickControls2FluentWinUI3", "QtQuickControls2StyleKit",
)
UNUSED_QT_PLUGIN_DIRS = {"qmltooling", "tls", "networkinformation"}

def _is_unused_qt_lib(lib: str) -> bool:
    stem = lib.split(".")[0]
    if stem.startswith("Qt6"):
        stem = "Qt" + stem[3:]
    return any(stem.startswith(prefix) for prefix in UNUSED_QT_PREFIXES)


def _should_drop(name: str) -> bool:
    path = name.replace("\\", "/")
    if path.startswith(("PySide6/Qt/lib/", "PySide6/Qt/bin/")):
        return _is_unused_qt_lib(path.split("/")[3])
    if path.startswith("PySide6/Qt/qml/"):
        parts = path.split("/")
        module = parts[3]
        if module not in KEPT_QML_MODULES:
            return True
        if module == "QtQuick" and len(parts) >= 7 and parts[4] == "Controls":
            return parts[5] not in KEPT_QML_CONTROLS_DIRS
        return False
    if path.startswith("PySide6/Qt/plugins/"):
        return path.split("/")[3] in UNUSED_QT_PLUGIN_DIRS
    if path.startswith("PySide6/Qt/translations/"):
        filename = path.rsplit("/", 1)[-1]
        return not (filename.endswith("_zh_CN.qm") or filename.endswith("_en.qm"))
    if path.startswith("PySide6/") and path.endswith((".abi3.so", ".pyd")):
        return path.split("/")[1].split(".")[0] not in KEPT_PYSIDE_MODULES
    if "pillow_heif" in path and "x265" in path:
        return True
    return False


a.binaries = [entry for entry in a.binaries if not _should_drop(entry[0])]
a.datas = [entry for entry in a.datas if not _should_drop(entry[0])]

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
            "LSMinimumSystemVersion": "12.0",
            "LSApplicationCategoryType": "public.app-category.photography",
            "NSHumanReadableCopyright": "MediaSorter",
        },
        **bundle_kwargs,
    )
