#!/usr/bin/env python3
"""Dev helper: progress number/percent toggle, digit shortcut, slot menu keycap."""
import sys, tempfile, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer, Qt, QPoint, QPointF
from PySide6.QtGui import QFont, QGuiApplication, QCursor
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

base = Path(tempfile.mkdtemp(prefix="mediasorter-progress-"))
src = base / "inbox"; dst = base / "已归档"
src.mkdir(); dst.mkdir()
for name in ("coast", "arches", "citrus", "portrait"):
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

def grab(name):
    QCursor.setPos(win.mapToGlobal(QPoint(30, 420)))
    win.grabWindow().save(str(out / name)); print("SAVED", name, flush=True)

def progress_center():
    for o in win.findChildren(QQuickItem):
        if o.objectName() == "progressCount":
            p = o.mapToScene(QPointF(o.width() / 2, o.height() / 2))
            return int(p.x()), int(p.y())
    return 0, 0

def start():
    while len(backend.slots) < 3:
        backend.addSlot()
    backend.setSlotFolder(2, str(dst))
    backend.handleDrop([str(src)])
    QTimer.singleShot(1600, step_numeric)

def step_numeric():
    x, y = progress_center(); print("TOGGLE", x, y, flush=True)
    grab("progress_number.png")
    QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))
    QTimer.singleShot(700, step_percent)

def step_percent():
    grab("progress_percent.png")
    QTest.keyClick(win, Qt.Key_3)
    QTimer.singleShot(700, step_after_key)

def step_after_key():
    print("AFTER_KEY3 playlist", len(backend.playlist), "dst", sorted(p.name for p in dst.iterdir()), flush=True)
    grab("progress_after_key3.png")
    # right-click slot 3 -> menu with shortcut keycap
    QTest.mouseClick(win, Qt.RightButton, Qt.NoModifier, QPoint(455, 803))
    QTimer.singleShot(500, step_menu)

def step_menu():
    grab("slot_menu_key.png")
    QTimer.singleShot(250, app.quit)

QTimer.singleShot(900, start)
QTimer.singleShot(12000, app.quit)
sys.exit(app.exec())
