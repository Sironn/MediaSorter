#!/usr/bin/env python3
"""Dev helper: send a real Qt file drop event to the window and verify import."""
import os, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer, QPoint, QPointF, QMimeData, QCoreApplication, Qt
from PySide6.QtGui import QFont, QGuiApplication, QDragEnterEvent, QDropEvent
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

base = Path(tempfile.mkdtemp(prefix="mediasorter-drop-"))
src = base / "HA113395.jpg"
src.write_bytes((ROOT / "assets/demo/coast.jpg").read_bytes())
QQuickStyle.setStyle("Basic")
app = QGuiApplication(sys.argv[:1])
font = QFont(); font.setFamilies(["PingFang SC", "Microsoft YaHei UI", "Noto Sans CJK SC"]); font.setPixelSize(14); app.setFont(font)
engine = QQmlApplicationEngine()
engine.addImageProvider("mediasorter", MediaSorterImageProvider())
backend = MediaSorterBackend(config_path=str(base / "config.json"))
engine.rootContext().setContextProperty("backend", backend)
engine.warnings.connect(lambda ws: [print("QML:", w.toString(), flush=True) for w in ws])
engine.load(QUrl.fromLocalFile(str(ROOT / "qml/Main.qml")))
win = engine.rootObjects()[0]

def drop():
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(src))])
    pos = QPoint(400, 300)
    enter = QDragEnterEvent(pos, Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
    QCoreApplication.sendEvent(win, enter)
    ev = QDropEvent(QPointF(pos), Qt.CopyAction, mime, Qt.LeftButton, Qt.NoModifier)
    QCoreApplication.sendEvent(win, ev)
    QTimer.singleShot(1600, report)

def report():
    print("PAGE", backend.page, "ERR", repr(backend.pageError), "COUNT", len(backend.playlist), "NAME", backend.currentInfo.get("name"), flush=True)
    img = win.grabWindow(); img.save(str(ROOT / ".impeccable/review/drop_result.png"))
    print("SAVED drop_result.png", flush=True)
    QTimer.singleShot(200, app.quit)

QTimer.singleShot(900, drop)
QTimer.singleShot(7000, app.quit)
sys.exit(app.exec())
