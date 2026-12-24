"""Backend tests: QML urls must resolve to real local paths (the drag-in bug)."""

import base64
import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QCoreApplication, QEventLoop, QSize, QTimer, QUrl

from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider

_app = QCoreApplication.instance() or QCoreApplication([])


class UrlConversionTests(unittest.TestCase):
    def test_qurl_object(self):
        path = "/tmp/HA113395 测试.jpg"
        self.assertEqual(MediaSorterBackend._local_path(QUrl.fromLocalFile(path)), path)

    def test_qt_qurl_string_form(self):
        url = QUrl.fromLocalFile("/tmp/HA113395.jpg").toString()
        wrapped = f"PySide6.QtCore.QUrl('{url}')"
        self.assertEqual(MediaSorterBackend._local_path(wrapped), "/tmp/HA113395.jpg")

    def test_percent_encoded_file_url(self):
        self.assertEqual(MediaSorterBackend._local_path("file:///tmp/A%20B.jpg"), "/tmp/A B.jpg")

    def test_plain_path_and_blank(self):
        self.assertEqual(MediaSorterBackend._local_path("/tmp/a.jpg"), "/tmp/a.jpg")
        self.assertEqual(MediaSorterBackend._local_path(""), "")
        self.assertEqual(MediaSorterBackend._local_path(None), "")


class ImageProviderTests(unittest.TestCase):
    def test_wide_image_thumb_is_whole_not_cropped(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "wide.png"
            Image.new("RGB", (1262, 157), "white").save(path)
            token = base64.urlsafe_b64encode(str(path).encode("utf-8")).decode("ascii").rstrip("=")
            provider = MediaSorterImageProvider()
            img = provider.requestImage(f"thumb/{token}:1", QSize(), QSize(224, 164))
            self.assertFalse(img.isNull())
            self.assertEqual(img.width(), 224)
            self.assertIn(img.height(), (27, 28))
            self.assertAlmostEqual(img.width() / img.height(), 1262 / 157, places=1)


class DragDropFlowTests(unittest.TestCase):
    def test_handle_drop_with_qurl_from_qml(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "HA113395.jpg"
            src.write_bytes(b"fake-jpg")
            backend = MediaSorterBackend(config_path=str(base / "config.json"))
            loop = QEventLoop()
            backend.scanFinished.connect(lambda *args: loop.quit())
            QTimer.singleShot(2000, loop.quit)
            # QML's DropArea hands over QUrl objects, exactly like this.
            backend.handleDrop([QUrl.fromLocalFile(str(src))])
            loop.exec()
            self.assertEqual(backend.page, "workspace")
            self.assertEqual(backend.pageError, "")
            self.assertEqual(backend.currentInfo["path"], os.path.realpath(str(src)))
            self.assertEqual(backend.currentInfo["name"], "HA113395.jpg")

    def _drop_and_wait(self, backend, paths):
        loop = QEventLoop()
        backend.scanFinished.connect(lambda *args: loop.quit())
        QTimer.singleShot(2000, loop.quit)
        backend.handleDrop([QUrl.fromLocalFile(p) for p in paths])
        loop.exec()

    def test_remove_from_list_never_touches_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            a = base / "a.jpg"
            b = base / "b.jpg"
            a.write_bytes(b"a")
            b.write_bytes(b"b")
            backend = MediaSorterBackend(config_path=str(base / "config.json"))
            self._drop_and_wait(backend, [str(a), str(b)])
            self.assertEqual(len(backend.playlist), 2)
            backend.removeCurrentFromList()
            self.assertEqual(backend.page, "workspace")
            self.assertEqual(len(backend.playlist), 1)
            self.assertEqual(backend.currentInfo["name"], "b.jpg")
            self.assertTrue(a.exists() and b.exists())
            self.assertFalse(backend.canUndo)
            self.assertEqual(backend.removedCount, 1)
            backend.removeCurrentFromList()
            self.assertEqual(backend.removedCount, 2)
            self.assertEqual(backend.page, "finished")
            self.assertEqual(len(backend.playlist), 0)
            self.assertEqual(backend.currentInfo, {})
            self.assertTrue(a.exists() and b.exists())

    def test_set_slot_folder_accepts_qurl(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "旅行 精选"
            folder.mkdir()
            backend = MediaSorterBackend(config_path=str(base / "config.json"))
            self.assertTrue(backend.setSlotFolder(0, QUrl.fromLocalFile(str(folder))))
            slot = backend.slots[0]
            self.assertTrue(slot["available"])
            self.assertEqual(slot["name"], "旅行 精选")

    def test_set_slot_folder_qt_slot_exposes_two_arguments(self):
        # Regression: the @Slot signature only listed (int), so QML calls with
        # (index, selectedFolder) raised "missing 1 required positional argument".
        from PySide6.QtCore import Q_ARG, QMetaObject, Qt
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "相册 2026"
            folder.mkdir()
            backend = MediaSorterBackend(config_path=str(base / "config.json"))
            self.assertGreaterEqual(
                backend.metaObject().indexOfMethod("setSlotFolder(int,QVariant)"), 0
            )
            result = QMetaObject.invokeMethod(
                backend, "setSlotFolder", Qt.ConnectionType.DirectConnection,
                Q_ARG(int, 0), Q_ARG("QVariant", QUrl.fromLocalFile(str(folder))),
            )
            self.assertTrue(result)
            slot = backend.slots[0]
            self.assertTrue(slot["available"])
            self.assertEqual(slot["name"], "相册 2026")


class ShortcutTests(unittest.TestCase):
    def test_defaults_and_custom_conflicts(self):
        from PySide6.QtCore import Qt
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            backend = MediaSorterBackend(config_path=cfg)
            self.assertEqual([s["shortcutSeq"] for s in backend.slots], ["1", "2"])
            self.assertEqual(backend.addSlot(), 2)
            self.assertEqual(backend.slots[2]["shortcutSeq"], "3")

            # Portable normalization (Cmd on macOS is still Ctrl in portable text).
            self.assertEqual(backend.normalizeShortcut(int(Qt.Key.Key_A.value), 0), "A")
            self.assertEqual(
                backend.normalizeShortcut(
                    int(Qt.Key.Key_A.value), int(Qt.KeyboardModifier.ControlModifier.value)
                ),
                "Ctrl+A",
            )
            self.assertEqual(backend.normalizeShortcut(int(Qt.Key.Key_Control.value), 0), "")

            # Reserved fixed shortcuts and other slots' defaults are rejected.
            self.assertNotEqual(backend.checkShortcutConflict(0, "Right"), "")
            self.assertNotEqual(backend.checkShortcutConflict(0, "Space"), "")
            self.assertNotEqual(backend.checkShortcutConflict(0, "X"), "")
            self.assertNotEqual(backend.checkShortcutConflict(0, "2"), "")
            self.assertIn("按钮 2", backend.checkShortcutConflict(0, "2"))
            self.assertEqual(backend.checkShortcutConflict(0, "A"), "")

            self.assertTrue(backend.setSlotShortcut(0, "A"))
            self.assertEqual(backend.slots[0]["shortcutSeq"], "A")
            self.assertEqual(backend.slots[0]["shortcut"], "A")
            self.assertFalse(backend.setSlotShortcut(0, "2"))
            self.assertEqual(backend.slots[0]["shortcutSeq"], "A")

            # Persisted across reload.
            reloaded = MediaSorterBackend(config_path=cfg)
            self.assertEqual(reloaded.slots[0]["shortcutSeq"], "A")
            self.assertEqual(reloaded.slots[2]["shortcutSeq"], "3")

            # Restore default picks a free digit (prefers own position number).
            self.assertTrue(reloaded.resetSlotShortcut(0))
            self.assertEqual(reloaded.slots[0]["shortcutSeq"], "1")

    def test_new_slot_avoids_custom_digit_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            backend = MediaSorterBackend(config_path=str(Path(tmp) / "config.json"))
            self.assertTrue(backend.setSlotShortcut(0, "3"))
            # Slot 3's preferred default "3" is taken, so it gets another free digit.
            idx = backend.addSlot()
            self.assertEqual(idx, 2)
            seqs = [s["shortcutSeq"] for s in backend.slots]
            self.assertEqual(len(seqs), len(set(seqs)))
            self.assertNotEqual(seqs[2], "3")

    def test_shortcut_slots_are_callable_from_qt_meta_object(self):
        from PySide6.QtCore import Q_ARG, QMetaObject, Qt
        with tempfile.TemporaryDirectory() as tmp:
            backend = MediaSorterBackend(config_path=str(Path(tmp) / "config.json"))
            mo = backend.metaObject()
            self.assertGreaterEqual(mo.indexOfMethod("normalizeShortcut(int,int)"), 0)
            self.assertGreaterEqual(mo.indexOfMethod("checkShortcutConflict(int,QString)"), 0)
            self.assertGreaterEqual(mo.indexOfMethod("setSlotShortcut(int,QString)"), 0)
            ok = QMetaObject.invokeMethod(
                backend, "setSlotShortcut", Qt.ConnectionType.DirectConnection,
                Q_ARG(int, 1), Q_ARG("QString", "Ctrl+A"),
            )
            self.assertTrue(ok)
            self.assertEqual(backend.slots[1]["shortcutSeq"], "Ctrl+A")


if __name__ == "__main__":
    unittest.main()
