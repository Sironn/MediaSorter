#!/usr/bin/env python3
"""Dev helper: verify the completion page after remove-only and after moves."""
import sys, tempfile, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer, QPoint, Qt
from PySide6.QtGui import QCursor
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

base = Path(tempfile.mkdtemp(prefix="mediasorter-finish-"))
src = base / "inbox"; dst = base / "已归档"
src.mkdir(); dst.mkdir()
for name in ("coast", "arches", "citrus"):
    shutil.copy(ROOT / "assets/demo" / f"{name}.jpg", src / f"IMG_{name}.jpg")
out = ROOT / ".impeccable/review"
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

def park_cursor():
    QCursor.setPos(win.mapToGlobal(QPoint(30, 420)))

def grab(name):
    park_cursor()
    win.grabWindow().save(str(out / name)); print("SAVED", name, flush=True)

def start():
    backend.handleDrop([str(src / "IMG_coast.jpg")])
    QTimer.singleShot(1300, step_remove_only)

def step_remove_only():
    backend.removeCurrentFromList()
    QTimer.singleShot(3000, shot_removed_only)

def shot_removed_only():
    grab("finished_removed_only.png")
    backend.resetToWelcome()
    QTimer.singleShot(400, start_mixed)

def start_mixed():
    backend.setSlotFolder(0, str(dst))
    backend.handleDrop([str(src)])
    QTimer.singleShot(1300, step_mixed)

def step_mixed():
    backend.removeCurrentFromList()
    backend.moveCurrent(0)
    QTimer.singleShot(350, step_m2)

def step_m2():
    backend.moveCurrent(0)
    QTimer.singleShot(3000, shot_mixed)

def shot_mixed():
    print("STATE", backend.page, "moved", backend.movedCount, "deleted", backend.deletedCount, "removed", backend.removedCount, flush=True)
    grab("finished_mixed.png")
    QTimer.singleShot(250, app.quit)

QTimer.singleShot(900, start)
QTimer.singleShot(12000, app.quit)
sys.exit(app.exec())
