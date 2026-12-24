#!/usr/bin/env python3
"""Dev helper: exercise custom tooltips and right-click slot menu."""
import os, sys, tempfile, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer, Qt, QPoint, QPointF, QObject
from PySide6.QtGui import QFont, QGuiApplication, QCursor
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

base = Path(tempfile.mkdtemp(prefix="mediasorter-tip-"))
src = base / "inbox"; dst = base / "旅行精选"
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

def grab(name):
    win.grabWindow().save(str(out / name)); print("SAVED", name, flush=True)

def move_to(x, y):
    QCursor.setPos(win.mapToGlobal(QPoint(x, y)))
    QTest.mouseMove(win, QPoint(x, y))

def find_button(text):
    for o in win.findChildren(QQuickItem):
        try:
            if o.property("text") == text and o.isVisible():
                p = o.mapToScene(QPointF(o.width() / 2, o.height() / 2))
                return o, int(p.x()), int(p.y())
        except Exception:
            pass
    return None, 0, 0

def start():
    other = base / "待修"; other.mkdir()
    backend.setSlotFolder(0, str(dst)); backend.setSlotFolder(1, str(other))
    backend.handleDrop([str(src)])
    QTimer.singleShot(1500, hover_next)

def hover_next():
    btn, x, y = find_button("下一个")
    print("NEXT", btn is not None, x, y, flush=True)
    if btn:
        move_to(x, y)
    QTimer.singleShot(750, shot_fixed)

def shot_fixed():
    grab("tip_fixed.png")
    btn, x, y = find_button("开始")
    print("START", btn is not None, x, y, flush=True)
    if btn:
        move_to(x, y)
    QTimer.singleShot(750, shot_disabled)

def shot_disabled():
    grab("tip_disabled.png")
    move_to(100, 802)
    QTimer.singleShot(750, shot_slot)

def shot_slot():
    grab("tip_slot.png")
    QTest.mouseClick(win, Qt.RightButton, Qt.NoModifier, QPoint(100, 802))
    QTimer.singleShot(450, shot_menu)

def shot_menu():
    grab("slot_menu_v2.png")
    QTimer.singleShot(250, app.quit)

QTimer.singleShot(900, start)
QTimer.singleShot(10000, app.quit)
sys.exit(app.exec())
