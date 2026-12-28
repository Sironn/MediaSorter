#!/usr/bin/env python3
"""MediaSorter — entry point."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QFont, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle


def base_dir() -> Path:
    bundle = getattr(sys, "_MEIPASS", None)
    return Path(bundle) if bundle else Path(__file__).resolve().parent


def icon_asset_name(platform: str) -> str:
    if platform == "darwin":
        return "app_icon_mac.png"
    if platform.startswith("win"):
        return "app_icon_windows.png"
    return "app_icon.png"


def main() -> int:
    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv)
    app.setApplicationName("MediaSorter")
    app.setOrganizationName("MediaSorter")
    app.setApplicationDisplayName("MediaSorter")
    font = QFont()
    font.setFamilies([
        "PingFang SC", "Microsoft YaHei UI", "Noto Sans CJK SC",
        "Source Han Sans SC", "Segoe UI", "Helvetica Neue", "sans-serif",
    ])
    font.setPixelSize(14)
    app.setFont(font)
    icon_path = base_dir() / "assets" / icon_asset_name(sys.platform)
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

    engine = QQmlApplicationEngine()
    engine.addImageProvider("mediasorter", MediaSorterImageProvider())
    backend = MediaSorterBackend()
    app.aboutToQuit.connect(backend.flushProgress)
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QUrl.fromLocalFile(str(base_dir() / "qml" / "Main.qml")))
    if not engine.rootObjects():
        return 1
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
