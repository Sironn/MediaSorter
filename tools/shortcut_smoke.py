#!/usr/bin/env python3
"""Dev helper: open shortcut dialog, reject conflict, capture A, save and trigger it."""
import sys, tempfile, shutil
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PySide6.QtCore import QUrl, QTimer, Qt, QPoint, QPointF, QObject, QMetaObject, Q_ARG
from PySide6.QtGui import QFont, QGuiApplication, QCursor
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickItem
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

base = Path(tempfile.mkdtemp(prefix="mediasorter-shortcut-"))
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

def grab(name):
    win.grabWindow().save(str(out / name)); print("SAVED", name, flush=True)

def find_item(name):
    for o in win.findChildren(QQuickItem):
        if o.objectName() == name:
            return o
    return None

def find_button(text):
    for o in win.findChildren(QQuickItem):
        try:
            if o.property("text") == text and o.isVisible():
                p = o.mapToScene(QPointF(o.width() / 2, o.height() / 2))
                return int(p.x()), int(p.y())
        except Exception:
            pass
    return 0, 0

def start():
    backend.setSlotFolder(0, str(dst))
    backend.handleDrop([str(src)])
    QTimer.singleShot(1500, open_dialog)

def open_dialog():
    ws = find_item("workspacePage")
    print("WS", ws is not None, flush=True)
    QMetaObject.invokeMethod(ws, "openShortcutDialog", Qt.ConnectionType.DirectConnection, Q_ARG("QVariant", 0))
    QTimer.singleShot(650, press_conflict)

def press_conflict():
    grab("shortcut_dialog.png")
    QTest.keyClick(win, Qt.Key_2)
    QTimer.singleShot(350, check_conflict)

def check_conflict():
    dlg = next((o for o in win.findChildren(QObject) if o.objectName() == "shortcutDialog"), None)
    print("CONFLICT", dlg.property("conflict") if dlg else "no-dialog", "seq", dlg.property("capturedSeq") if dlg else "", flush=True)
    grab("shortcut_conflict.png")
    QTest.keyClick(win, Qt.Key_A)
    QTimer.singleShot(350, check_capture)

def check_capture():
    dlg = next((o for o in win.findChildren(QObject) if o.objectName() == "shortcutDialog"), None)
    print("CAPTURED", dlg.property("capturedSeq") if dlg else "no-dialog", dlg.property("capturedDisplay") if dlg else "", "conflict", repr(dlg.property("conflict")) if dlg else "", flush=True)
    grab("shortcut_captured.png")
    x, y = find_button("保存")
    print("SAVE_BTN", x, y, flush=True)
    if x:
        QTest.mouseClick(win, Qt.LeftButton, Qt.NoModifier, QPoint(x, y))
    QTimer.singleShot(600, after_save)

def after_save():
    print("AFTER_SAVE seq", backend.slots[0]["shortcutSeq"], "show", backend.slots[0]["shortcut"], flush=True)
    grab("shortcut_menu_updated.png")
    QTest.keyClick(win, Qt.Key_1)
    QTimer.singleShot(450, after_old_key)

def after_old_key():
    print("OLD_KEY_1 playlist", len(backend.playlist), flush=True)
    QTest.keyClick(win, Qt.Key_A)
    QTimer.singleShot(650, after_new_key)

def after_new_key():
    print("NEW_KEY_A playlist", len(backend.playlist), "dst", sorted(p.name for p in dst.iterdir()), flush=True)
    grab("shortcut_custom_triggered.png")
    QTimer.singleShot(250, app.quit)

QTimer.singleShot(900, start)
QTimer.singleShot(15000, app.quit)
sys.exit(app.exec())
