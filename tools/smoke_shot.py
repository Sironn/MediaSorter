#!/usr/bin/env python3
"""Dev helper: load the UI, optionally drive backend, save a window grab."""
import os, sys, time
from pathlib import Path
os.environ.setdefault("MEDIASORTER_CONFIG_DIR", "/tmp/mediasorter-shot-config")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer, Qt
from PySide6.QtGui import QFont, QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

out = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / ".impeccable/review/welcome.png")
mode = sys.argv[2] if len(sys.argv) > 2 else "welcome"
QQuickStyle.setStyle("Basic")
app = QGuiApplication(sys.argv[:1])
app.setApplicationName("MediaSorter")
font = QFont()
font.setFamilies(["PingFang SC", "Microsoft YaHei UI", "Noto Sans CJK SC", "Segoe UI", "Helvetica Neue"])
font.setPixelSize(14)
app.setFont(font)
engine = QQmlApplicationEngine()
engine.addImageProvider("mediasorter", MediaSorterImageProvider())
backend = MediaSorterBackend()
engine.rootContext().setContextProperty("backend", backend)
engine.warnings.connect(lambda ws: [print("QML:", w.toString(), flush=True) for w in ws])
engine.load(QUrl.fromLocalFile(str(ROOT / "qml/Main.qml")))
if not engine.rootObjects():
    print("LOAD FAILED", flush=True)
    sys.exit(2)
win = engine.rootObjects()[0]
print("LOADED", type(win).__name__, flush=True)

def grab(name):
    img = win.grabWindow()
    img.save(name)
    print("SAVED", name, img.width(), img.height(), flush=True)

def step1():
    if mode == "workspace":
        backend.handleDrop([os.environ.get("MEDIASORTER_DEMO_DIR", str(ROOT / "assets/demo"))])
        QTimer.singleShot(1300, step2)
    elif mode == "video":
        backend.handleDrop([os.environ.get("MEDIASORTER_DEMO_DIR", "/tmp/mediasorter-media-demo")])
        QTimer.singleShot(3200, video_paused)
    elif mode == "finished":
        backend.handleDrop([os.environ.get("MEDIASORTER_DEMO_DIR", str(ROOT / "assets/demo"))])
        QTimer.singleShot(1200, lambda: (grab(out), QTimer.singleShot(200, app.quit)))
    else:
        grab(out)
        QTimer.singleShot(200, app.quit)

def stage_obj():
    from PySide6.QtQuick import QQuickItem
    for obj in win.findChildren(QQuickItem):
        if obj.objectName() == "mediaStage":
            return obj
    return None

def print_stage(tag):
    st = stage_obj()
    if st is None:
        print("STAGE missing", tag, flush=True); return
    keys = ["hasVideo", "hasImage", "canPlay", "videoReady", "playing", "failed", "loading", "imageState", "duration", "position", "errorDetail"]
    print(tag, {k: st.property(k) for k in keys}, flush=True)

def video_paused():
    print_stage("PAUSED")
    grab(out.replace(".png", "_paused.png"))
    st = stage_obj()
    from PySide6.QtCore import QMetaObject, Qt as QtNS
    QMetaObject.invokeMethod(st, "togglePlayback", QtNS.ConnectionType.DirectConnection)
    QTimer.singleShot(1500, video_playing)

def video_playing():
    print_stage("PLAYING")
    grab(out.replace(".png", "_playing.png"))
    QTimer.singleShot(250, app.quit)

def dump_items():
    from PySide6.QtQuick import QQuickItem
    ci = win.contentItem()
    print("CONTENT", ci.x(), ci.y(), ci.width(), ci.height(), flush=True)
    names = {"deck", "deckLayout", "actionRow", "slotsArea", "filmstrip", "filmList", "welcomePage", "workspacePage", "finishedPage"}
    for obj in win.findChildren(QQuickItem):
        if obj.objectName() and obj.objectName() in names:
            p = obj.mapToScene(obj.position())
            print("ITEM", obj.objectName(), round(p.x()), round(p.y()), round(obj.width()), round(obj.height()), type(obj).__name__, flush=True)
        elif obj.objectName().startswith("fl_"):
            pass

def step2():
    dump_items()
    grab(out)
    QTimer.singleShot(250, app.quit)

QTimer.singleShot(1100, step1)
QTimer.singleShot(9000, app.quit)
sys.exit(app.exec())
