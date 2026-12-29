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

from mediasorter import core
from mediasorter.backend import MediaSorterBackend, MediaSorterImageProvider, resolve_window_geometry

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
            self.assertTrue(backend.canUndo)
            self.assertEqual(backend.removedCount, 1)
            backend.removeCurrentFromList()
            self.assertEqual(backend.removedCount, 2)
            self.assertEqual(backend.page, "finished")
            self.assertEqual(len(backend.playlist), 0)
            self.assertEqual(backend.currentInfo, {})
            self.assertTrue(a.exists() and b.exists())

            backend.undoLastMove()
            self.assertEqual(backend.page, "workspace")
            self.assertEqual(len(backend.playlist), 1)
            self.assertEqual(backend.currentInfo["name"], "b.jpg")
            self.assertEqual(backend.removedCount, 1)
            backend.undoLastMove()
            self.assertEqual(backend.page, "workspace")
            self.assertEqual([item["name"] for item in backend.playlist], ["a.jpg", "b.jpg"])
            self.assertEqual(backend.currentInfo["name"], "a.jpg")
            self.assertEqual(backend.removedCount, 0)
            self.assertFalse(backend.canUndo)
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
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            folder = base / "相册 2026"
            folder.mkdir()
            backend = MediaSorterBackend(config_path=str(base / "config.json"))
            self.assertGreaterEqual(
                backend.metaObject().indexOfMethod("setSlotFolder(int,QVariant)"), 0
            )
            result = backend.setSlotFolder(0, QUrl.fromLocalFile(str(folder)))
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
        with tempfile.TemporaryDirectory() as tmp:
            backend = MediaSorterBackend(config_path=str(Path(tmp) / "config.json"))
            mo = backend.metaObject()
            self.assertGreaterEqual(mo.indexOfMethod("normalizeShortcut(int,int)"), 0)
            self.assertGreaterEqual(mo.indexOfMethod("checkShortcutConflict(int,QString)"), 0)
            self.assertGreaterEqual(mo.indexOfMethod("setSlotShortcut(int,QString)"), 0)
            self.assertTrue(backend.setSlotShortcut(1, "Ctrl+A"))
            self.assertEqual(backend.slots[1]["shortcutSeq"], "Ctrl+A")


class SettingsProgressTests(unittest.TestCase):
    def _drop_and_wait(self, backend, paths, timeout=2000):
        loop = QEventLoop()
        backend.scanFinished.connect(lambda *args: loop.quit())
        QTimer.singleShot(timeout, loop.quit)
        backend.handleDrop([QUrl.fromLocalFile(str(p)) for p in paths])
        loop.exec()

    def _files(self, base, *names):
        paths = []
        for name in names:
            path = base / name
            path.write_bytes(b"img-" + name.encode("utf-8"))
            paths.append(path)
        return paths

    def test_remember_progress_default_off_and_toggle_persists(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            backend = MediaSorterBackend(config_path=cfg)
            self.assertFalse(backend.rememberProgress)
            self.assertEqual(backend.dropMode, "append")
            self.assertTrue(backend.confirmDelete)

            backend.setRememberProgress(True)
            backend.setDropMode("replace")
            backend.setConfirmDelete(False)
            reloaded = MediaSorterBackend(config_path=cfg)
            self.assertTrue(reloaded.rememberProgress)
            self.assertEqual(reloaded.dropMode, "replace")
            self.assertFalse(reloaded.confirmDelete)

    def test_progress_saved_restored_and_cleared_on_finish(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a, b = self._files(base, "a.jpg", "b.jpg")
            dest = base / "done"
            dest.mkdir()
            progress = base / "progress.json"
            backend = MediaSorterBackend(config_path=cfg)
            backend.setRememberProgress(True)
            self.assertTrue(backend.setSlotFolder(0, QUrl.fromLocalFile(str(dest))))
            self._drop_and_wait(backend, [a, b])
            backend.moveCurrent(0)
            backend.flushProgress()

            self.assertTrue(progress.exists())
            record = core.load_progress(str(progress))
            self.assertEqual(record["pending"], [os.path.realpath(str(b))])
            self.assertEqual(record["counts"]["moved"], 1)

            restored = MediaSorterBackend(config_path=cfg)
            self.assertEqual(restored.page, "workspace")
            self.assertEqual(len(restored.playlist), 1)
            self.assertEqual(restored.currentInfo["name"], "b.jpg")
            self.assertEqual(restored.movedCount, 1)
            self.assertIn("已恢复上次进度：1 个文件", restored.startupNotice)

            restored.removeCurrentFromList()
            self.assertEqual(restored.page, "finished")
            self.assertFalse(progress.exists())
            restored.flushProgress()
            self.assertFalse(progress.exists())

            again = MediaSorterBackend(config_path=cfg)
            self.assertEqual(again.page, "welcome")
            self.assertEqual(again.startupNotice, "")

    def test_progress_partial_missing_skips_and_keeps_current(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a, b, c = self._files(base, "a.jpg", "b.jpg", "c.jpg")
            progress = base / "progress.json"
            backend = MediaSorterBackend(config_path=cfg)
            backend.setRememberProgress(True)
            self._drop_and_wait(backend, [a, b, c])
            backend.selectIndex(2)
            backend.flushProgress()
            b.unlink()

            restored = MediaSorterBackend(config_path=cfg)
            self.assertEqual(restored.page, "workspace")
            self.assertEqual([item["name"] for item in restored.playlist], ["a.jpg", "c.jpg"])
            self.assertEqual(restored.currentInfo["name"], "c.jpg")
            self.assertIn("2 个文件", restored.startupNotice)
            self.assertIn("1 个路径不存在", restored.startupNotice)
            self.assertEqual(
                core.load_progress(str(progress))["pending"],
                [os.path.realpath(str(a)), os.path.realpath(str(c))],
            )

    def test_all_missing_clears_record_and_never_saves_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a, b = self._files(base, "a.jpg", "b.jpg")
            progress = base / "progress.json"
            backend = MediaSorterBackend(config_path=cfg)
            backend.setRememberProgress(True)
            self._drop_and_wait(backend, [a, b])
            backend.flushProgress()
            self.assertTrue(progress.exists())
            a.unlink()
            b.unlink()

            restored = MediaSorterBackend(config_path=cfg)
            self.assertEqual(restored.page, "welcome")
            self.assertIn("恢复 0 个文件", restored.startupNotice)
            self.assertIn("2 个路径不存在", restored.startupNotice)
            self.assertFalse(progress.exists())
            restored.flushProgress()
            self.assertFalse(progress.exists())

            again = MediaSorterBackend(config_path=cfg)
            self.assertEqual(again.page, "welcome")
            self.assertEqual(again.startupNotice, "")

    def test_disable_remember_clears_existing_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a = self._files(base, "a.jpg")[0]
            progress = base / "progress.json"
            backend = MediaSorterBackend(config_path=cfg)
            backend.setRememberProgress(True)
            self._drop_and_wait(backend, [a])
            backend.flushProgress()
            self.assertTrue(progress.exists())
            backend.setRememberProgress(False)
            self.assertFalse(progress.exists())
            restored = MediaSorterBackend(config_path=cfg)
            self.assertEqual(restored.page, "welcome")

    def test_drop_mode_append_and_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a, b = self._files(base, "a.jpg", "b.jpg")
            c, d = self._files(base, "c.jpg", "d.jpg")
            backend = MediaSorterBackend(config_path=cfg)
            self._drop_and_wait(backend, [a, b])
            backend.selectIndex(0)

            self._drop_and_wait(backend, [c])
            self.assertEqual([item["name"] for item in backend.playlist], ["a.jpg", "b.jpg", "c.jpg"])
            self.assertEqual(backend.currentInfo["name"], "a.jpg")

            backend.setDropMode("replace")
            self._drop_and_wait(backend, [d])
            self.assertEqual([item["name"] for item in backend.playlist], ["d.jpg"])
            self.assertEqual(backend.currentIndex, 0)
            self.assertEqual(backend.movedCount, 0)
            self.assertEqual(backend.page, "workspace")

    def test_replace_mode_keeps_current_list_when_drop_finds_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a = self._files(base, "a.jpg")[0]
            backend = MediaSorterBackend(config_path=cfg)
            self._drop_and_wait(backend, [a])
            backend.setDropMode("replace")
            self._drop_and_wait(backend, [base / "missing.jpg"])
            self.assertEqual([item["name"] for item in backend.playlist], ["a.jpg"])
            self.assertEqual(backend.page, "workspace")

    def test_clear_queue_keeps_files_and_clears_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a, b = self._files(base, "a.jpg", "b.jpg")
            progress = base / "progress.json"
            backend = MediaSorterBackend(config_path=cfg)
            backend.setRememberProgress(True)
            self._drop_and_wait(backend, [a, b])
            backend.flushProgress()
            self.assertTrue(progress.exists())

            backend.clearQueue()
            self.assertEqual(backend.page, "welcome")
            self.assertEqual(backend.playlist, [])
            self.assertEqual(backend.movedCount + backend.deletedCount + backend.removedCount, 0)
            self.assertFalse(backend.canUndo)
            self.assertTrue(a.exists() and b.exists())
            self.assertFalse(progress.exists())
            backend.flushProgress()
            self.assertFalse(progress.exists())

    def test_delete_is_undoable_and_restores_from_trash(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a, b = self._files(base, "a.jpg", "b.jpg")
            trash_dir = base / "fake-trash"
            trash_dir.mkdir()

            def fake_trash(path):
                dst = trash_dir / os.path.basename(path)
                os.rename(path, dst)
                return str(dst)

            backend = MediaSorterBackend(config_path=cfg)
            self._drop_and_wait(backend, [a, b])
            with mock.patch.object(core, "trash_file", side_effect=fake_trash):
                backend.deleteCurrent()

            self.assertFalse(a.exists())
            self.assertEqual(backend.deletedCount, 1)
            self.assertEqual([item["name"] for item in backend.playlist], ["b.jpg"])
            self.assertTrue(backend.canUndo)
            self.assertEqual(backend.page, "workspace")

            backend.undoLastMove()
            self.assertTrue(a.exists())
            self.assertEqual(backend.deletedCount, 0)
            self.assertEqual([item["name"] for item in backend.playlist], ["a.jpg", "b.jpg"])
            self.assertEqual(backend.currentInfo["name"], "a.jpg")
            self.assertFalse(backend.canUndo)
            self.assertEqual(backend.page, "workspace")

    def test_undo_delete_restores_from_finished_page(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a = self._files(base, "a.jpg")[0]
            trash_dir = base / "fake-trash"
            trash_dir.mkdir()

            def fake_trash(path):
                dst = trash_dir / os.path.basename(path)
                os.rename(path, dst)
                return str(dst)

            backend = MediaSorterBackend(config_path=cfg)
            self._drop_and_wait(backend, [a])
            with mock.patch.object(core, "trash_file", side_effect=fake_trash):
                backend.deleteCurrent()
            self.assertEqual(backend.page, "finished")
            self.assertEqual(backend.playlist, [])
            self.assertTrue(backend.canUndo)

            backend.undoLastMove()
            self.assertEqual(backend.page, "workspace")
            self.assertEqual([item["name"] for item in backend.playlist], ["a.jpg"])
            self.assertEqual(backend.deletedCount, 0)
            self.assertTrue(a.exists())

    def test_reveal_file_slot_and_label(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            backend = MediaSorterBackend(config_path=cfg)
            self.assertTrue(backend.revealLabel)
            self.assertGreaterEqual(backend.metaObject().indexOfMethod("revealFile(QString)"), 0)
            path = str(base / "clip.jpg")
            with mock.patch.object(core, "reveal_in_file_manager") as reveal:
                backend.revealFile(path)
            reveal.assert_called_once_with(path)
            notices = []
            backend.notify.connect(lambda kind, message: notices.append((kind, message)))
            with mock.patch.object(core, "reveal_in_file_manager", side_effect=core.MoveError("文件已经不存在")):
                backend.revealFile(path)
            self.assertEqual(notices[-1], ("error", "文件已经不存在"))

    def test_icon_asset_name_per_platform(self):
        from app import icon_asset_name
        self.assertEqual(icon_asset_name("darwin"), "app_icon_mac.png")
        self.assertEqual(icon_asset_name("win32"), "app_icon_windows.png")
        self.assertEqual(icon_asset_name("linux"), "app_icon.png")

    def test_settings_page_returns_to_source_without_losing_progress(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            a = self._files(base, "a.jpg")[0]
            progress = base / "progress.json"
            backend = MediaSorterBackend(config_path=cfg)
            backend.setRememberProgress(True)
            self._drop_and_wait(backend, [a])
            backend.flushProgress()
            self.assertTrue(progress.exists())

            backend.openSettings()
            self.assertEqual(backend.page, "settings")
            backend.flushProgress()
            self.assertTrue(progress.exists())
            backend.closeSettings()
            self.assertEqual(backend.page, "workspace")
            self.assertEqual(len(backend.playlist), 1)

    def test_single_folder_drop_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            cfg = str(base / "config.json")
            folder = base / "album"
            folder.mkdir()
            other = base / "other"
            other.mkdir()
            file = base / "a.jpg"
            file.write_bytes(b"x")
            backend = MediaSorterBackend(config_path=cfg)
            self.assertTrue(backend.isSingleFolderDrop([QUrl.fromLocalFile(str(folder))]))
            self.assertTrue(backend.isSingleFolderDrop([str(folder)]))
            self.assertFalse(backend.isSingleFolderDrop([QUrl.fromLocalFile(str(file))]))
            self.assertFalse(backend.isSingleFolderDrop([
                QUrl.fromLocalFile(str(folder)), QUrl.fromLocalFile(str(other))
            ]))
            self.assertFalse(backend.isSingleFolderDrop([]))
            self.assertFalse(backend.isSingleFolderDrop([str(base / "missing")]))


class WindowGeometryTests(unittest.TestCase):
    def test_first_launch_on_1920x1080_at_125_percent_fits_above_taskbar(self):
        g = resolve_window_geometry(None, 1536, 825)
        self.assertEqual(g["w"], 1280)
        self.assertLessEqual(g["h"], round(825 * 0.85))
        self.assertEqual(g["x"], round((1536 - g["w"]) / 2))
        self.assertGreaterEqual(g["y"], 0)
        self.assertLessEqual(g["y"] + g["h"], 825)
        self.assertGreaterEqual(g["min_w"], 1000)
        self.assertLessEqual(g["min_h"], g["h"])
        self.assertFalse(g["maximized"])

    def test_large_screen_keeps_1280x840_default(self):
        g = resolve_window_geometry(None, 1920, 1040)
        self.assertEqual((g["w"], g["h"]), (1280, 840))
        self.assertEqual((g["min_w"], g["min_h"]), (1000, 680))

    def test_saved_size_larger_than_screen_is_clamped_and_positioned_inside(self):
        # 150% scaling on 1920x1080 -> 1280x720 logical, ~678 usable height.
        g = resolve_window_geometry(
            {"x": -500, "y": -200, "w": 2400, "h": 1800, "maximized": True},
            1280, 678, 0, 0,
        )
        self.assertLessEqual(g["w"], 1280)
        self.assertLessEqual(g["h"], 678)
        self.assertLessEqual(g["min_w"], g["w"])
        self.assertLessEqual(g["min_h"], g["h"])
        self.assertGreaterEqual(g["x"], 0)
        self.assertGreaterEqual(g["y"], 0)
        self.assertLessEqual(g["x"] + g["w"], 1280)
        self.assertLessEqual(g["y"] + g["h"], 678)
        self.assertTrue(g["maximized"])

    def test_negative_saved_position_kept_when_visible(self):
        g = resolve_window_geometry(
            {"x": -1200, "y": 50, "w": 1000, "h": 700, "maximized": False},
            4000, 2000, 0, 0,
        )
        # Fully off-screen positions are pulled back into the visible area.
        self.assertGreaterEqual(g["x"], 0)
        self.assertGreaterEqual(g["y"], 50)


if __name__ == "__main__":
    unittest.main()
