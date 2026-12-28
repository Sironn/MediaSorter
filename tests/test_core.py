"""Unit tests for the non-Qt organisation logic."""

from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mediasorter import core


class ScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "IMG_10.jpg").write_bytes(b"a")
        (self.root / "IMG_2.jpg").write_bytes(b"b")
        (self.root / "clip.mkv").write_bytes(b"c")
        (self.root / "notes.txt").write_text("x")
        (self.root / ".hidden.jpg").write_bytes(b"d")
        (self.root / "._IMG_2.jpg").write_bytes(b"e")
        sub = self.root / "sub"
        sub.mkdir()
        (sub / "nested.png").write_bytes(b"f")
        (self.root / ".secret").mkdir()
        (self.root / ".secret" / "no.jpg").write_bytes(b"g")

    def tearDown(self):
        self.tmp.cleanup()

    def test_scan_folder_sorted_and_filtered(self):
        res = core.scan_paths([str(self.root)])
        names = [os.path.basename(p) for p in res["items"]]
        self.assertEqual(names, ["clip.mkv", "IMG_2.jpg", "IMG_10.jpg", "nested.png"])
        self.assertEqual(res["errors"], [])

    def test_scan_dedupes_and_keeps_order(self):
        a = str(self.root / "IMG_10.jpg")
        res = core.scan_paths([a, a, str(self.root)])
        self.assertEqual(res["items"].count(os.path.realpath(a)), 1)
        self.assertEqual(os.path.basename(res["items"][0]), "IMG_10.jpg")

    def test_scan_missing_and_unsupported(self):
        txt = str(self.root / "notes.txt")
        missing = str(self.root / "nope.mp4")
        res = core.scan_paths([txt, missing])
        self.assertEqual(res["items"], [])
        self.assertEqual(len(res["errors"]), 1)
        self.assertIn("找不到", res["errors"][0])

    def test_kind_and_labels(self):
        self.assertEqual(core.kind_of("a.MP4"), "video")
        self.assertEqual(core.kind_of("b.heic"), "image")
        self.assertIsNone(core.kind_of("c.txt"))
        self.assertEqual(core.label_of("x.jpeg"), "JPEG")

    def test_size_format(self):
        self.assertEqual(core.format_size(999), "999 B")
        self.assertEqual(core.format_size(1536), "1.5 KB")
        self.assertEqual(core.format_size(40 * 1024 * 1024), "40 MB")


class MoveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.src_dir = Path(self.tmp.name) / "inbox"
        self.dst_dir = Path(self.tmp.name) / "album"
        self.src_dir.mkdir()
        self.dst_dir.mkdir()
        self.src = self.src_dir / "IMG_1.jpg"
        self.src.write_bytes(b"photo-data")

    def tearDown(self):
        self.tmp.cleanup()

    def test_move_basic(self):
        dst, renamed = core.move_file(str(self.src), str(self.dst_dir))
        self.assertFalse(renamed)
        self.assertEqual(Path(dst), self.dst_dir / "IMG_1.jpg")
        self.assertFalse(self.src.exists())
        self.assertEqual(Path(dst).read_bytes(), b"photo-data")

    def test_move_collision_auto_numbers_never_overwrites(self):
        existing = self.dst_dir / "IMG_1.jpg"
        existing.write_bytes(b"keep-me")
        dst, renamed = core.move_file(str(self.src), str(self.dst_dir))
        self.assertTrue(renamed)
        self.assertEqual(Path(dst).name, "IMG_1 (2).jpg")
        self.assertEqual(existing.read_bytes(), b"keep-me")
        self.assertEqual(Path(dst).read_bytes(), b"photo-data")

    def test_move_collision_increments_again(self):
        (self.dst_dir / "a.jpg").write_bytes(b"1")
        (self.dst_dir / "a (2).jpg").write_bytes(b"2")
        src = self.src_dir / "a.jpg"
        src.write_bytes(b"3")
        dst, renamed = core.move_file(str(src), str(self.dst_dir))
        self.assertTrue(renamed)
        self.assertEqual(Path(dst).name, "a (3).jpg")

    def test_move_same_folder_rejected(self):
        with self.assertRaises(core.MoveError) as ctx:
            core.move_file(str(self.src), str(self.src_dir))
        self.assertIn("已经在这个文件夹", str(ctx.exception))
        self.assertTrue(self.src.exists())

    def test_move_missing_destination_rejected(self):
        with self.assertRaises(core.MoveError):
            core.move_file(str(self.src), str(self.dst_dir / "missing"))
        self.assertTrue(self.src.exists())

    def test_move_back_and_conflict(self):
        dst, _ = core.move_file(str(self.src), str(self.dst_dir))
        core.move_back(dst, str(self.src))
        self.assertTrue(self.src.exists())
        self.assertFalse(Path(dst).exists())
        dst, _ = core.move_file(str(self.src), str(self.dst_dir))
        self.src.write_bytes(b"new-occupant")
        with self.assertRaises(core.MoveError) as ctx:
            core.move_back(dst, str(self.src))
        self.assertIn("已有同名文件", str(ctx.exception))
        self.assertEqual(self.src.read_bytes(), b"new-occupant")

    def test_trash_uses_send2trash(self):
        with mock.patch("send2trash.send2trash") as trash:
            core.trash_file(str(self.src))
            trash.assert_called_once_with(str(self.src))

    def test_trash_missing(self):
        self.src.unlink()
        with self.assertRaises(core.MoveError):
            core.trash_file(str(self.src))

    def test_trash_records_path_and_restores(self):
        trash_dir = Path(self.tmp.name) / "fake-trash"
        trash_dir.mkdir()

        def fake_send(path):
            os.rename(path, trash_dir / os.path.basename(path))

        with mock.patch.object(core, "_trash_dirs_for", return_value=[str(trash_dir)]), \
                mock.patch("send2trash.send2trash", side_effect=fake_send) as send:
            trashed = core.trash_file(str(self.src))
        send.assert_called_once()
        self.assertEqual(trashed, str(trash_dir / "IMG_1.jpg"))
        self.assertFalse(self.src.exists())

        core.restore_trashed(trashed, str(self.src))
        self.assertTrue(self.src.exists())
        self.assertFalse((trash_dir / "IMG_1.jpg").exists())
        self.assertEqual(self.src.read_bytes(), b"photo-data")

    def test_restore_rejects_occupied_original_or_missing_trash(self):
        trash_dir = Path(self.tmp.name) / "fake-trash"
        trash_dir.mkdir()
        trashed = trash_dir / "IMG_1.jpg"
        trashed.write_bytes(b"photo-data")
        with self.assertRaises(core.MoveError) as ctx:
            core.restore_trashed(str(trashed), str(self.src))
        self.assertIn("同名文件", str(ctx.exception))
        with self.assertRaises(core.MoveError) as ctx:
            core.restore_trashed(str(trash_dir / "missing.jpg"), str(self.src / "new.jpg"))
        self.assertIn("找不到", str(ctx.exception))

    def test_restore_removes_freedesktop_trashinfo(self):
        root = Path(self.tmp.name) / "xdg-trash"
        files = root / "files"
        info = root / "info"
        files.mkdir(parents=True)
        info.mkdir()
        trashed = files / "IMG_1.jpg"
        trashed.write_bytes(b"photo-data")
        marker = info / "IMG_1.jpg.trashinfo"
        marker.write_text("[Trash Info]\n")
        self.src.unlink()
        core.restore_trashed(str(trashed), str(self.src))
        self.assertTrue(self.src.exists())
        self.assertFalse(marker.exists())


class SettingsTests(unittest.TestCase):
    def test_round_trip_and_sanitize(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = str(Path(tmp) / "nested" / "config.json")
            settings = core.load_settings(p)
            self.assertEqual(len(settings["slots"]), core.DEFAULT_SLOTS)
            settings["slots"] = [{"path": "/tmp/a"}] + [{"path": ""}] * 10
            settings["volume"] = 4.2
            settings["muted"] = True
            settings["window"] = {"x": 10, "y": 20, "w": 100, "h": 50, "maximized": True}
            core.save_settings(settings, p)
            loaded = core.load_settings(p)
            self.assertEqual(len(loaded["slots"]), core.MAX_SLOTS)
            self.assertEqual(loaded["volume"], 1.0)
            self.assertTrue(loaded["muted"])
            self.assertEqual(loaded["window"]["w"], 900)
            self.assertEqual(loaded["window"]["h"], 620)

    def test_new_setting_defaults_and_sanitize(self):
        defaults = core.default_settings()
        self.assertFalse(defaults["remember_progress"])
        self.assertEqual(defaults["drop_mode"], "append")
        self.assertTrue(defaults["confirm_delete"])

        cleaned = core.sanitize_settings({
            "remember_progress": "yes",
            "drop_mode": "merge",
            "confirm_delete": "no",
        })
        self.assertFalse(cleaned["remember_progress"])
        self.assertEqual(cleaned["drop_mode"], "append")
        self.assertTrue(cleaned["confirm_delete"])

        cleaned = core.sanitize_settings({
            "remember_progress": True,
            "drop_mode": "replace",
            "confirm_delete": False,
        })
        self.assertTrue(cleaned["remember_progress"])
        self.assertEqual(cleaned["drop_mode"], "replace")
        self.assertFalse(cleaned["confirm_delete"])

    def test_corrupt_file_falls_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "config.json"
            p.write_text("{not json")
            self.assertEqual(core.load_settings(str(p)), core.default_settings())


class IconAssetTests(unittest.TestCase):
    def _bbox(self, name, threshold=1):
        from PIL import Image
        root = Path(__file__).resolve().parents[1]
        img = Image.open(root / "assets" / name).convert("RGBA")
        self.assertEqual(img.size, (1024, 1024))
        alpha = img.getchannel("A")
        mask = alpha.point(lambda v: 255 if v >= threshold else 0)
        return mask.getbbox()

    def test_macos_and_windows_icon_padding(self):
        mac_body = self._bbox("app_icon_mac.png", 128)
        self.assertEqual(mac_body[2] - mac_body[0], 824)
        self.assertEqual(mac_body[0], 100)
        mac_shadow = self._bbox("app_icon_mac.png", 1)
        self.assertEqual(mac_shadow, (72, 84, 952, 964))
        win_body = self._bbox("app_icon_windows.png", 1)
        self.assertEqual(win_body[2] - win_body[0], 928)
        self.assertEqual(win_body[0], 48)
        self.assertEqual(self._bbox("app_icon.png", 1), win_body)


class RevealTests(unittest.TestCase):
    def test_reveal_label_per_platform(self):
        import sys
        with mock.patch.object(sys, "platform", "darwin"):
            self.assertEqual(core.reveal_label(), "在访达中显示")
        with mock.patch.object(sys, "platform", "win32"), \
                mock.patch.object(core.os, "name", "nt"):
            self.assertEqual(core.reveal_label(), "在文件资源管理器中显示")
        with mock.patch.object(sys, "platform", "linux"), mock.patch.object(core.os, "name", "posix"):
            self.assertEqual(core.reveal_label(), "在文件管理器中显示")

    def test_reveal_macos_uses_open_reveal(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a b.jpg"
            path.write_bytes(b"x")
            with mock.patch.object(core.sys, "platform", "darwin"), \
                    mock.patch.object(core.subprocess, "Popen") as popen:
                core.reveal_in_file_manager(str(path))
            args, kwargs = popen.call_args
            self.assertEqual(args[0], ["open", "-R", os.path.abspath(str(path))])
            self.assertTrue(kwargs["stdout"] is core.subprocess.DEVNULL)

    def test_reveal_windows_uses_explorer_select(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a b.jpg"
            path.write_bytes(b"x")
            with mock.patch.object(core.sys, "platform", "win32"), \
                    mock.patch.object(core.os, "name", "nt"), \
                    mock.patch.object(core.subprocess, "Popen") as popen:
                core.reveal_in_file_manager(str(path))
            command = popen.call_args[0][0]
            self.assertTrue(command.startswith("explorer.exe /select,"))
            self.assertIn(os.path.abspath(str(path)), command)

    def test_reveal_missing_file_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(core.MoveError):
                core.reveal_in_file_manager(str(Path(tmp) / "missing.jpg"))


class ProgressTests(unittest.TestCase):
    def test_progress_path_sits_next_to_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = str(Path(tmp) / "config.json")
            self.assertEqual(core.progress_path(cfg), str(Path(tmp) / "progress.json"))

    def test_round_trip_and_sanitize(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = str(Path(tmp) / "progress.json")
            record = {
                "version": 1,
                "saved_at": 123.9,
                "pending": ["/a.jpg", "/a.jpg", "  ", "/b.mp4"],
                "current": "/b.mp4",
                "counts": {"moved": 2.8, "deleted": -3, "removed": True},
            }
            core.save_progress(record, p)
            loaded = core.load_progress(p)
            self.assertEqual(loaded["pending"], ["/a.jpg", "/b.mp4"])
            self.assertEqual(loaded["current"], "/b.mp4")
            self.assertEqual(loaded["saved_at"], 123)
            self.assertEqual(loaded["counts"], {"moved": 2, "deleted": 0, "removed": 0})

    def test_empty_or_invalid_progress_clears_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "progress.json"
            core.save_progress({"pending": ["/a.jpg"]}, str(p))
            self.assertTrue(p.exists())
            core.save_progress({"pending": []}, str(p))
            self.assertFalse(p.exists())
            p.write_text("{broken")
            self.assertIsNone(core.load_progress(str(p)))
            core.clear_progress(str(p))
            self.assertFalse(p.exists())
            core.clear_progress(str(p))


if __name__ == "__main__":
    unittest.main()
