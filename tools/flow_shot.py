#!/usr/bin/env python3
"""Dev helper: bind -> move -> finish -> undo screenshots."""
import os, sys, tempfile, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

base = Path(tempfile.mkdtemp(prefix="mediasorter-flow-"))
src = base / "inbox"; dst = base / "旅行精选"; other = base / "待修"
for d in (src, dst, other): d.mkdir()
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

def start():
    backend.setSlotFolder(0, str(dst)); backend.setSlotFolder(1, str(other))
    backend.handleDrop([str(src)])
    QTimer.singleShot(1500, step_ws)

def step_ws():
    grab("workspace_bound_v3.png")
    backend.moveCurrent(0)
    QTimer.singleShot(450, step_moved)

def step_moved():
    grab("after_move_v3.png")
    backend.moveCurrent(0)
    QTimer.singleShot(350, step_m3)

def step_m3():
    backend.moveCurrent(0)
    QTimer.singleShot(650, step_fin)

def step_fin():
    grab("finished_v3.png")
    print("DST", sorted(p.name for p in dst.iterdir()), "SRC", sorted(p.name for p in src.iterdir()), flush=True)
    backend.undoLastMove()
    QTimer.singleShot(600, step_undo)

def step_undo():
    grab("undo_v3.png")
    QTimer.singleShot(200, app.quit)

QTimer.singleShot(900, start)
QTimer.singleShot(12000, app.quit)
sys.exit(app.exec())
