"""Qt bridge: playlist state, file actions, settings and image provider."""

from __future__ import annotations

import base64
import hashlib
import os
import sys
import threading
import time

from PySide6.QtCore import QCoreApplication, QObject, Property, QSize, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QImage, QImageReader
from PySide6.QtQuick import QQuickImageProvider

from . import core

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except Exception:
    pass

from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 300_000_000


class MediaSorterImageProvider(QQuickImageProvider):
    """Decode images through Pillow with EXIF orientation and bounded sizes."""

    def __init__(self) -> None:
        super().__init__(
            QQuickImageProvider.Image,
            QQuickImageProvider.ForceAsynchronousImageLoading,
        )

    def requestImage(self, image_id, size, requested_size):
        try:
            mode, rest = image_id.split("/", 1)
            token, _version = rest.rsplit(":", 1)
            padding = "=" * (-len(token) % 4)
            path = base64.urlsafe_b64decode(token + padding).decode("utf-8")
            if mode == "thumb":
                max_w = requested_size.width() if requested_size.width() > 0 else 320
                max_h = requested_size.height() if requested_size.height() > 0 else 240
                max_w = max(32, min(640, max_w))
                max_h = max(32, min(640, max_h))
            else:
                max_w = requested_size.width() if requested_size.width() > 0 else 2560
                max_h = requested_size.height() if requested_size.height() > 0 else 1600
                max_w = max(64, min(8192, max_w))
                max_h = max(64, min(8192, max_h))
            return self._decode(path, max_w, max_h)
        except Exception:
            return QImage()

    @staticmethod
    def _to_qimage(im: Image.Image) -> QImage:
        rgba = im.convert("RGBA")
        data = rgba.tobytes("raw", "RGBA")
        qimg = QImage(
            data, rgba.width, rgba.height, rgba.width * 4,
            QImage.Format.Format_RGBA8888,
        )
        return qimg.copy()

    def _decode(self, path: str, max_w: int, max_h: int) -> QImage:
        try:
            with Image.open(path) as src:
                src.seek(0)
                if src.format == "JPEG":
                    src.draft("RGB", (max_w * 2, max_h * 2))
                im = ImageOps.exif_transpose(src)
                if im is None:
                    im = src
                if im.mode not in ("RGB", "RGBA"):
                    im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
                im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
                return self._to_qimage(im)
        except Exception:
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            image = reader.read()
            if image.isNull():
                return QImage()
            if image.width() > max_w or image.height() > max_h:
                image = image.scaled(
                    QSize(max_w, max_h),
                    _keep_aspect(),
                    _smooth(),
                )
            return image


def _keep_aspect():
    from PySide6.QtCore import Qt
    return Qt.AspectRatioMode.KeepAspectRatio


def _smooth():
    from PySide6.QtCore import Qt
    return Qt.TransformationMode.SmoothTransformation


DEFAULT_WINDOW_W = 1280
DEFAULT_WINDOW_H = 840
MIN_WINDOW_W = 1000
MIN_WINDOW_H = 680


def resolve_window_geometry(saved: dict | None, avail_w: int, avail_h: int,
                            origin_x: int = 0, origin_y: int = 0) -> dict:
    """Fit default/restored window size into the screen's usable area (above taskbar)."""
    avail_w = max(480, int(avail_w))
    avail_h = max(360, int(avail_h))
    saved = saved if isinstance(saved, dict) else {}

    default_w = round(min(DEFAULT_WINDOW_W, avail_w * 0.85))
    default_h = round(min(DEFAULT_WINDOW_H, avail_h * 0.85))
    min_w = min(MIN_WINDOW_W, default_w, avail_w)
    min_h = min(MIN_WINDOW_H, default_h, avail_h)

    raw_w = saved.get("w")
    raw_h = saved.get("h")
    if isinstance(raw_w, (int, float)) and isinstance(raw_h, (int, float)) and raw_w > 0 and raw_h > 0:
        w = max(min_w, min(int(raw_w), avail_w))
        h = max(min_h, min(int(raw_h), avail_h))
    else:
        w, h = default_w, default_h

    raw_x, raw_y = saved.get("x"), saved.get("y")
    has_pos = (isinstance(raw_x, (int, float)) and isinstance(raw_y, (int, float)))
    x = int(raw_x) if has_pos else origin_x + round((avail_w - w) / 2)
    y = int(raw_y) if has_pos else origin_y + round((avail_h - h) / 2)
    x = max(origin_x, min(x, origin_x + avail_w - w))
    y = max(origin_y, min(y, origin_y + avail_h - h))

    return {
        "x": x,
        "y": y,
        "w": w,
        "h": h,
        "min_w": min_w,
        "min_h": min_h,
        "maximized": bool(saved.get("maximized", False)),
    }


def _available_screen_rect() -> tuple[int, int, int, int]:
    app = QCoreApplication.instance()
    if isinstance(app, QGuiApplication):
        screen = app.primaryScreen()
        if screen is not None:
            g = screen.availableGeometry()
            return g.x(), g.y(), g.width(), g.height()
    return (0, 0, 1920, 1040)


class MediaSorterBackend(QObject):
    playlistChanged = Signal()
    currentChanged = Signal()
    currentIndexChanged = Signal()
    pageChanged = Signal()
    pageErrorChanged = Signal()
    scanningChanged = Signal()
    slotsChanged = Signal()
    canUndoChanged = Signal()
    sessionChanged = Signal()
    settingsChanged = Signal()
    notify = Signal(str, str)
    videoCoverReady = Signal(str, str)
    scanFinished = Signal(object, int, list)
    quitRequested = Signal()

    def __init__(self, parent=None, config_path: str | None = None) -> None:
        super().__init__(parent)
        self._config_path = config_path
        self._settings = core.load_settings(config_path)
        self._win_geom = self._compute_window_geom()
        self._slots = [dict(s) for s in self._settings["slots"]][:core.MAX_SLOTS]
        self._ensure_slot_shortcuts()
        self._playlist = []
        self._playlist_view = []
        self._current = {}
        self._current_index = -1
        self._page = "welcome"
        self._page_error = ""
        self._scanning = False
        self._undo = []
        self._moved = 0
        self._deleted = 0
        self._removed = 0
        self._settings_return_page = "welcome"
        self._startup_notice = ""
        self._startup_notice_kind = "info"
        self._progress_error_notified = False
        base_dir = os.path.dirname(os.path.abspath(self._config_path)) if self._config_path else core.config_dir()
        self._cover_dir = os.path.join(base_dir, "covers")
        self._progress_file = core.progress_path(self._config_path)
        self._cover_queue = []
        self._cover_queued = set()
        self._cover_active = None
        self._progress_timer = QTimer(self)
        self._progress_timer.setSingleShot(True)
        self._progress_timer.setInterval(250)
        self._progress_timer.timeout.connect(self._write_progress)
        self.scanFinished.connect(self._on_scan_finished)
        self._restore_progress_on_start()

    # ---------------------------- properties ----------------------------

    def _get_playlist(self):
        return self._playlist_view

    playlist = Property("QVariantList", _get_playlist, notify=playlistChanged)

    def _get_current(self):
        return self._current

    currentInfo = Property("QVariantMap", _get_current, notify=currentChanged)

    def _get_index(self):
        return self._current_index

    currentIndex = Property(int, _get_index, notify=currentIndexChanged)

    def _get_page(self):
        return self._page

    page = Property(str, _get_page, notify=pageChanged)

    def _get_page_error(self):
        return self._page_error

    pageError = Property(str, _get_page_error, notify=pageErrorChanged)

    def _get_scanning(self):
        return self._scanning

    scanning = Property(bool, _get_scanning, notify=scanningChanged)

    RESERVED_SHORTCUTS = {
        "Left": "上一个",
        "Right": "下一个",
        "Space": "播放 / 暂停",
        "X": "移除当前文件",
        "Del": "删除当前文件",
        "Backspace": "删除当前文件",
        "M": "静音切换",
        "Ctrl+Z": "撤销上一步移动",
        "Esc": "关闭弹窗",
        "Tab": "切换焦点",
        "Return": "确认",
        "Enter": "确认",
    }

    @staticmethod
    def _canonical_shortcut(sequence) -> str:
        text = str(sequence or "").strip()
        if not text:
            return ""
        try:
            from PySide6.QtGui import QKeySequence
            seq = QKeySequence(text)
            if seq.isEmpty():
                return ""
            return seq.toString(QKeySequence.SequenceFormat.PortableText).strip()
        except Exception:
            return ""

    def _describe_shortcut(self, sequence) -> str:
        seq = self._canonical_shortcut(sequence)
        if not seq:
            return ""
        try:
            from PySide6.QtGui import QKeySequence
            native = QKeySequence(seq).toString(QKeySequence.SequenceFormat.NativeText).strip()
            return native or seq
        except Exception:
            return seq

    def _free_default_digit(self, index: int, used) -> str:
        preferred = str(index + 1) if 0 <= index < 9 else ""
        candidates = ([preferred] if preferred else []) + [str(d) for d in range(1, 10)]
        for candidate in candidates:
            if self._canonical_shortcut(candidate) not in used:
                return candidate
        return str(index + 1)

    def _ensure_slot_shortcuts(self) -> None:
        used = set()
        pending = []
        for i, slot in enumerate(self._slots):
            seq = self._canonical_shortcut(slot.get("shortcut", ""))
            if seq and seq not in used:
                slot["shortcut"] = seq
                used.add(seq)
            else:
                slot["shortcut"] = ""
                pending.append((i, slot))
        for i, slot in pending:
            digit = self._free_default_digit(i, used)
            slot["shortcut"] = digit
            used.add(self._canonical_shortcut(digit))

    def _slot_views(self):
        views = []
        for i, slot in enumerate(self._slots):
            path = slot.get("path", "")
            seq = self._canonical_shortcut(slot.get("shortcut", "")) or str(i + 1)
            views.append({
                "index": i,
                "key": str(i + 1),
                "path": path,
                "name": os.path.basename(os.path.normpath(path)) if path else "",
                "bound": bool(path),
                "available": bool(path) and os.path.isdir(path),
                "color": core.SLOT_COLORS[i % len(core.SLOT_COLORS)],
                "shortcutSeq": seq,
                "shortcut": self._describe_shortcut(seq),
            })
        return views

    slots = Property("QVariantList", _slot_views, notify=slotsChanged)

    def _get_can_undo(self):
        return bool(self._undo)

    canUndo = Property(bool, _get_can_undo, notify=canUndoChanged)

    def _get_moved(self):
        return self._moved

    movedCount = Property(int, _get_moved, notify=sessionChanged)

    def _get_deleted(self):
        return self._deleted

    deletedCount = Property(int, _get_deleted, notify=sessionChanged)

    def _get_removed(self):
        return self._removed

    removedCount = Property(int, _get_removed, notify=sessionChanged)

    def _get_volume(self):
        return float(self._settings.get("volume", 0.8))

    volume = Property(float, _get_volume, notify=sessionChanged)

    def _get_muted(self):
        return bool(self._settings.get("muted", False))

    muted = Property(bool, _get_muted, notify=sessionChanged)

    def _get_remember_progress(self):
        return bool(self._settings.get("remember_progress", False))

    rememberProgress = Property(bool, _get_remember_progress, notify=settingsChanged)

    def _get_drop_mode(self):
        return str(self._settings.get("drop_mode", "append"))

    dropMode = Property(str, _get_drop_mode, notify=settingsChanged)

    def _get_confirm_delete(self):
        return bool(self._settings.get("confirm_delete", True))

    confirmDelete = Property(bool, _get_confirm_delete, notify=settingsChanged)

    def _get_startup_notice(self):
        return self._startup_notice

    startupNotice = Property(str, _get_startup_notice, constant=True)

    def _get_startup_notice_kind(self):
        return self._startup_notice_kind

    startupNoticeKind = Property(str, _get_startup_notice_kind, constant=True)

    @property
    def trash_name(self):
        return "废纸篓" if sys.platform == "darwin" else "回收站"

    trashName = Property(str, lambda self: self.trash_name, constant=True)
    undoKeyLabel = Property(str, lambda self: "⌘Z" if sys.platform == "darwin" else "Ctrl+Z", constant=True)
    revealLabel = Property(str, lambda self: core.reveal_label(), constant=True)

    # window geometry -----------------------------------------------------

    def _compute_window_geom(self) -> dict:
        ox, oy, aw, ah = _available_screen_rect()
        return resolve_window_geometry(self._settings.get("window"), aw, ah, ox, oy)

    windowX = Property(int, lambda self: self._win_geom["x"], constant=True)
    windowY = Property(int, lambda self: self._win_geom["y"], constant=True)
    windowW = Property(int, lambda self: self._win_geom["w"], constant=True)
    windowH = Property(int, lambda self: self._win_geom["h"], constant=True)
    windowMinW = Property(int, lambda self: self._win_geom["min_w"], constant=True)
    windowMinH = Property(int, lambda self: self._win_geom["min_h"], constant=True)
    windowMaximized = Property(bool, lambda self: self._win_geom["maximized"], constant=True)

    def _get_media_filter(self):
        exts = sorted(core.IMAGE_EXTS | core.VIDEO_EXTS)
        patterns = " ".join("*" + e for e in exts)
        return f"照片与视频 ({patterns})"

    mediaFilter = Property(str, _get_media_filter, constant=True)

    def _get_mono_family(self):
        if sys.platform == "darwin":
            return "Menlo"
        if sys.platform.startswith("win"):
            return "Consolas"
        return "DejaVu Sans Mono"

    monoFamily = Property(str, _get_mono_family, constant=True)

    # ---------------------------- helpers ----------------------------

    @staticmethod
    def _local_path(value) -> str:
        """Normalise a QML url/string (QUrl, file: URL or literal path) to a local path."""
        if isinstance(value, QUrl):
            if value.isLocalFile():
                return value.toLocalFile()
            return value.toString()
        text = str(value or "").strip()
        if not text:
            return ""
        # PySide6 may hand us the string form "PySide6.QtCore.QUrl('file:///...')".
        if text.startswith("QUrl(") or text.startswith("PySide6.QtCore.QUrl("):
            inner = text[text.find("(") + 1:-1]
            if len(inner) >= 2 and inner[0] in ("'", '"') and inner[-1] == inner[0]:
                text = inner[1:-1].strip()
        if text.startswith("file:"):
            url = QUrl(text)
            if url.isLocalFile():
                return url.toLocalFile()
            return url.toString()
        return os.path.expanduser(text)

    def _persist(self) -> None:
        self._settings["slots"] = [
            {"path": s.get("path", ""), "shortcut": s.get("shortcut", "")}
            for s in self._slots
        ]
        self._settings["volume"] = float(self._settings.get("volume", 0.8))
        self._settings["muted"] = bool(self._settings.get("muted", False))
        try:
            core.save_settings(self._settings, self._config_path)
        except OSError as exc:
            self.notify.emit("error", f"配置保存失败：{exc}")

    @staticmethod
    def _encode(path: str) -> str:
        return base64.urlsafe_b64encode(path.encode("utf-8")).decode("ascii").rstrip("=")

    def _image_url(self, path: str, version: int, mode: str) -> str:
        return f"image://mediasorter/{mode}/{self._encode(path)}:{version}"

    @staticmethod
    def _file_url(path: str) -> str:
        return QUrl.fromLocalFile(path).toString(QUrl.ComponentFormattingOption.FullyEncoded)

    @staticmethod
    def _image_meta(path: str) -> str:
        try:
            with Image.open(path) as im:
                w, h = im.size
            return f"{w} × {h}"
        except Exception:
            return ""

    def _set_page(self, page: str) -> None:
        if self._page != page:
            self._page = page
            self.pageChanged.emit()

    # ---------------------------- progress & pages ----------------------------

    def _progress_record(self):
        if not self._playlist:
            return None
        current = ""
        if 0 <= self._current_index < len(self._playlist):
            current = self._playlist[self._current_index]["path"]
        return {
            "version": 1,
            "saved_at": int(time.time()),
            "pending": [item["path"] for item in self._playlist],
            "current": current,
            "counts": {
                "moved": int(self._moved),
                "deleted": int(self._deleted),
                "removed": int(self._removed),
            },
        }

    def _write_progress(self) -> None:
        if self._progress_timer.isActive():
            self._progress_timer.stop()
        try:
            if not self._settings.get("remember_progress", False) or not self._playlist:
                core.clear_progress(self._progress_file)
            else:
                core.save_progress(self._progress_record(), self._progress_file)
        except OSError as exc:
            if not self._progress_error_notified:
                self._progress_error_notified = True
                self.notify.emit("error", f"进度保存失败：{exc}")

    def _schedule_progress_save(self) -> None:
        if not self._playlist or not self._settings.get("remember_progress", False):
            return
        self._progress_timer.start()

    def _sync_progress_after_change(self) -> None:
        if not self._playlist:
            self._progress_timer.stop()
            try:
                core.clear_progress(self._progress_file)
            except OSError:
                pass
            return
        self._schedule_progress_save()

    def _restore_progress_on_start(self) -> None:
        if not self._settings.get("remember_progress", False):
            try:
                core.clear_progress(self._progress_file)
            except OSError:
                pass
            return
        record = core.load_progress(self._progress_file)
        if not record:
            try:
                core.clear_progress(self._progress_file)
            except OSError:
                pass
            return
        pending = record["pending"]
        available = []
        seen = set()
        for path in pending:
            if not os.path.isfile(path) or not core.kind_of(path):
                continue
            real = os.path.realpath(path)
            if real in seen:
                continue
            seen.add(real)
            available.append(path)
        missing = max(0, len(pending) - len(available))
        if not available:
            try:
                core.clear_progress(self._progress_file)
            except OSError:
                pass
            self._startup_notice = f"上次进度恢复 0 个文件，{missing} 个路径不存在，已清除记录"
            self._startup_notice_kind = "error"
            return

        self._playlist = [core.make_item(path) for path in available]
        counts = record["counts"]
        self._moved = counts["moved"]
        self._deleted = counts["deleted"]
        self._removed = counts["removed"]
        self._undo = []
        self._current_index = 0
        current = record.get("current", "")
        if current:
            current_real = os.path.realpath(current)
            for i, path in enumerate(available):
                if path == current or os.path.realpath(path) == current_real:
                    self._current_index = i
                    break
        self._refresh_playlist()
        self._sync_current()
        self._set_page("workspace")
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        self._write_progress()
        if missing:
            self._startup_notice = f"已恢复上次进度：{len(available)} 个文件，{missing} 个路径不存在"
            self._startup_notice_kind = "info"
        else:
            self._startup_notice = f"已恢复上次进度：{len(available)} 个文件"
            self._startup_notice_kind = "success"

    @Slot()
    def flushProgress(self) -> None:
        self._write_progress()

    def _base_page(self) -> str:
        if self._page == "settings":
            return self._settings_return_page or "welcome"
        return self._page

    @Slot()
    def openSettings(self) -> None:
        if self._page == "settings":
            return
        self._settings_return_page = self._page
        self._set_page("settings")

    @Slot()
    def closeSettings(self) -> None:
        if self._page != "settings":
            return
        target = self._settings_return_page or "welcome"
        self._settings_return_page = ""
        self._set_page(target)

    def _refresh_playlist(self) -> None:
        view = []
        for item in self._playlist:
            entry = dict(item)
            if entry["kind"] == "image":
                entry["thumbUrl"] = self._image_url(entry["path"], entry["mtime"], "thumb")
            else:
                entry["thumbUrl"] = ""
            view.append(entry)
        self._playlist_view = view
        self.playlistChanged.emit()

    def _sync_current(self) -> None:
        if 0 <= self._current_index < len(self._playlist):
            item = self._playlist[self._current_index]
            data = dict(item)
            ext = core.ext_of(item["path"])
            data["imageUrl"] = (
                self._image_url(item["path"], item["mtime"], "main")
                if item["kind"] == "image"
                else ""
            )
            if ext in core.ANIMATED_EXTS:
                data["render"] = "animated"
            elif ext in core.VECTOR_EXTS:
                data["render"] = "vector"
            else:
                data["render"] = "raster"
            data["fileUrl"] = self._file_url(item["path"])
            data["imageMeta"] = self._image_meta(item["path"]) if item["kind"] == "image" else ""
            self._current = data
        else:
            self._current = {}
        self.currentChanged.emit()
        self.currentIndexChanged.emit()

    # ---------------------------- video covers ----------------------------

    def _cover_key(self, path: str) -> str:
        try:
            st = os.stat(path)
        except OSError:
            return ""
        raw = f"{os.path.realpath(path)}|{st.st_mtime_ns}|{st.st_size}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:24]

    def _cover_cache_file(self, path: str) -> str:
        key = self._cover_key(path)
        return os.path.join(self._cover_dir, key + ".jpg") if key else ""

    def _cover_url(self, path: str) -> str:
        cache_file = self._cover_cache_file(path)
        if cache_file and os.path.isfile(cache_file) and os.path.getsize(cache_file) > 0:
            return self._file_url(cache_file)
        return ""

    @Slot(str)
    def requestVideoCover(self, path: str) -> None:
        """Lazily extract a preview frame for a video tile (cached on disk)."""
        real = os.path.abspath(path)
        if not os.path.isfile(real):
            return
        cached = self._cover_url(real)
        if cached:
            self.videoCoverReady.emit(real, cached)
            return
        if self._cover_active and self._cover_active.get("path") == real:
            return
        if real in self._cover_queued:
            return
        self._cover_queued.add(real)
        self._cover_queue.append(real)
        QTimer.singleShot(0, self._pump_cover_queue)

    @Slot(str, result=str)
    def cachedVideoCover(self, path: str) -> str:
        real = os.path.abspath(path)
        return self._cover_url(real) if os.path.isfile(real) else ""

    def _pump_cover_queue(self) -> None:
        if self._cover_active is not None:
            return
        while self._cover_queue:
            path = self._cover_queue.pop(0)
            self._cover_queued.discard(path)
            if not os.path.isfile(path):
                continue
            cached = self._cover_url(path)
            if cached:
                self.videoCoverReady.emit(path, cached)
                continue
            self._start_cover_extraction(path)
            return

    def _start_cover_extraction(self, path: str) -> None:
        try:
            from PySide6.QtMultimedia import QMediaPlayer, QVideoSink
        except Exception:
            return
        try:
            player = QMediaPlayer(self)
            sink = QVideoSink(self)
            timer = QTimer(self)
            timer.setSingleShot(True)
        except Exception:
            return
        player.setVideoSink(sink)
        active = {
            "path": path, "player": player, "sink": sink, "timer": timer,
            "done": False, "started": False, "frames": 0, "last": None,
        }
        self._cover_active = active
        sink.videoFrameChanged.connect(lambda frame, a=active: self._on_cover_frame(a, frame))
        player.mediaStatusChanged.connect(lambda status, a=active: self._on_cover_status(a, status))
        player.errorOccurred.connect(lambda error, message, a=active: self._on_cover_error(a, error, message))
        timer.timeout.connect(lambda a=active: self._finish_cover(
            a, a["last"] is not None, a["last"]
        ))
        timer.start(3200)
        player.setSource(QUrl.fromLocalFile(path))

    def _on_cover_frame(self, active, frame) -> None:
        if active.get("done") or active is not self._cover_active:
            return
        if frame is None or not frame.isValid():
            return
        image = frame.toImage()
        if image.isNull() or image.width() == 0 or image.height() == 0:
            return
        active["last"] = image
        active["frames"] += 1
        if active["frames"] >= 3:
            self._finish_cover(active, True, image)

    def _on_cover_status(self, active, status) -> None:
        if active.get("done") or active is not self._cover_active:
            return
        from PySide6.QtMultimedia import QMediaPlayer
        if status in (QMediaPlayer.LoadedMedia, QMediaPlayer.BufferedMedia):
            if not active["started"]:
                active["started"] = True
                active["player"].play()
        elif status in (QMediaPlayer.InvalidMedia, QMediaPlayer.NoMedia):
            self._finish_cover(active, False)

    def _on_cover_error(self, active, error, message) -> None:
        if active.get("done") or active is not self._cover_active:
            return
        try:
            from PySide6.QtMultimedia import QMediaPlayer
            if error != QMediaPlayer.NoError:
                self._finish_cover(active, False)
        except Exception:
            self._finish_cover(active, False)

    def _finish_cover(self, active, ok: bool, image=None) -> None:
        if active.get("done"):
            return
        active["done"] = True
        path = active["path"]
        player = active["player"]
        sink = active["sink"]
        timer = active["timer"]
        timer.stop()
        try:
            player.stop()
        except Exception:
            pass
        try:
            player.setVideoSink(None)
        except Exception:
            pass
        player.deleteLater()
        sink.deleteLater()
        timer.deleteLater()
        if self._cover_active is active:
            self._cover_active = None
        if ok and image is not None and not image.isNull():
            try:
                if self._save_cover(path, image):
                    url = self._cover_url(path)
                    if url:
                        self.videoCoverReady.emit(path, url)
            except Exception:
                pass
        QTimer.singleShot(0, self._pump_cover_queue)

    def _save_cover(self, path: str, image) -> bool:
        target = self._cover_cache_file(path)
        if not target:
            return False
        try:
            os.makedirs(self._cover_dir, exist_ok=True)
        except FileExistsError:
            pass
        except OSError:
            return False
        from PySide6.QtCore import Qt
        scaled = image.scaled(
            320, 200,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        tmp = target + ".part"
        try:
            if not scaled.save(tmp, "JPG", 86):
                return False
            os.replace(tmp, target)
            return True
        except OSError:
            try:
                if os.path.exists(tmp):
                    os.remove(tmp)
            except OSError:
                pass
            return False

    def _cancel_all_covers(self) -> None:
        self._cover_queue = []
        self._cover_queued = set()
        active = self._cover_active
        if active is not None:
            self._finish_cover(active, False)

    def _cancel_cover_for(self, path: str) -> None:
        """Stop an in-flight frame grab for a file that is about to be moved/deleted."""
        if not path:
            return
        real = os.path.realpath(path)
        self._cover_queue = [p for p in self._cover_queue if os.path.realpath(p) != real]
        self._cover_queued = set(self._cover_queue)
        active = self._cover_active
        if active and os.path.realpath(active["path"]) == real:
            self._finish_cover(active, False)

    # ---------------------------- scanning ----------------------------

    @Slot("QVariantList", result=bool)
    def isSingleFolderDrop(self, urls) -> bool:
        try:
            entries = list(urls or [])
        except TypeError:
            return False
        if len(entries) != 1:
            return False
        path = self._local_path(entries[0])
        return bool(path) and os.path.isdir(path)

    @Slot("QVariantList")
    def handleDrop(self, urls) -> None:
        paths = []
        for raw in urls:
            path = self._local_path(raw)
            if path:
                paths.append(path)

        if self._scanning:
            self.notify.emit("info", "正在读取上一批文件，请稍候")
            return
        if not paths:
            return
        self._scanning = True
        self.scanningChanged.emit()

        def work() -> None:
            result = core.scan_paths(paths)
            self.scanFinished.emit(result["items"], result["ignored"], result["errors"])

        threading.Thread(target=work, daemon=True).start()

    @Slot(object, int, list)
    def _on_scan_finished(self, items, ignored, errors) -> None:
        self._scanning = False
        self.scanningChanged.emit()

        paths = []
        for entry in items:
            if isinstance(entry, str) and os.path.isfile(entry):
                paths.append(entry)
            elif isinstance(entry, dict) and os.path.isfile(entry.get("path", "")):
                paths.append(entry["path"])

        if not paths:
            if errors:
                message = errors[0]
            elif ignored:
                message = "没有找到可整理的照片或视频。支持 JPG、PNG、HEIC、WebP、MP4、MOV、MKV 等格式。"
            else:
                message = "没有找到可整理的照片或视频"
            if self._page == "workspace":
                self.notify.emit("error", message)
            else:
                self._set_page_error(message)
            return

        new_items = [core.make_item(p) for p in paths]
        base_page = self._base_page()

        if base_page == "workspace" and self._playlist:
            if self._settings.get("drop_mode", "append") == "replace":
                self._cancel_all_covers()
                self._playlist = new_items
                self._current_index = 0
                self._undo = []
                self._moved = 0
                self._deleted = 0
                self._removed = 0
                self._set_page_error("")
                self._refresh_playlist()
                self._sync_current()
                self.canUndoChanged.emit()
                self.sessionChanged.emit()
                self._sync_progress_after_change()
                self.notify.emit("success", f"已替换为 {len(new_items)} 个新文件")
                if errors:
                    self.notify.emit("info", errors[0])
                return

            existing = {it["path"] for it in self._playlist}
            fresh = [it for it in new_items if it["path"] not in existing]
            if not fresh:
                self.notify.emit("info", "这些文件已经在当前列表里了")
                return
            self._playlist.extend(fresh)
            self._refresh_playlist()
            self._sync_progress_after_change()
            self.notify.emit("success", f"已添加 {len(fresh)} 个文件")
            if errors:
                self.notify.emit("info", errors[0])
            return

        # A fresh batch starts a new session (also from welcome/finished).
        self._cancel_all_covers()
        self._playlist = new_items
        self._current_index = 0
        self._undo = []
        self._moved = 0
        self._deleted = 0
        self._removed = 0
        self._set_page_error("")
        self._refresh_playlist()
        self._set_page("workspace")
        self._sync_current()
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        self._sync_progress_after_change()
        if errors:
            self.notify.emit("info", errors[0])

    def _set_page_error(self, message: str) -> None:
        self._page_error = message
        self.pageErrorChanged.emit()

    # ---------------------------- navigation ----------------------------

    @Slot(int)
    def selectIndex(self, index: int) -> None:
        if not self._playlist:
            return
        index = max(0, min(len(self._playlist) - 1, int(index)))
        if index == self._current_index:
            return
        self._current_index = index
        self._sync_current()
        self._schedule_progress_save()

    @Slot()
    def next(self) -> None:
        self.selectIndex(self._current_index + 1)

    @Slot()
    def previous(self) -> None:
        self.selectIndex(self._current_index - 1)

    def _reset_to_welcome(self) -> None:
        self._progress_timer.stop()
        self._cancel_all_covers()
        self._playlist = []
        self._playlist_view = []
        self._current_index = -1
        self._undo = []
        self._moved = 0
        self._deleted = 0
        self._removed = 0
        self._set_page_error("")
        self._refresh_playlist()
        self._set_page("welcome")
        self._sync_current()
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        try:
            core.clear_progress(self._progress_file)
        except OSError:
            pass

    @Slot()
    def resetToWelcome(self) -> None:
        self._reset_to_welcome()

    @Slot()
    def clearQueue(self) -> None:
        if not self._playlist:
            return
        self._reset_to_welcome()
        self.notify.emit("info", "已清空当前队列，文件未改动")

    # ---------------------------- slots ----------------------------

    @Slot(result=int)
    def addSlot(self) -> int:
        if len(self._slots) >= core.MAX_SLOTS:
            self.notify.emit("info", f"最多添加 {core.MAX_SLOTS} 个归档按钮")
            return -1
        used = {self._canonical_shortcut(s.get("shortcut", "")) for s in self._slots}
        new_index = len(self._slots)
        self._slots.append({"path": "", "shortcut": self._free_default_digit(new_index, used)})
        self.slotsChanged.emit()
        self._persist()
        return len(self._slots) - 1

    @Slot(int, "QVariant", result=bool)
    def setSlotFolder(self, index: int, folder) -> bool:
        if not (0 <= index < len(self._slots)):
            return False
        path = self._local_path(folder)
        if not path or not os.path.isdir(path):
            self.notify.emit("error", "这个文件夹不可用，请重新选择")
            return False
        self._slots[index]["path"] = os.path.abspath(path)
        self.slotsChanged.emit()
        self._persist()
        name = os.path.basename(os.path.normpath(path))
        self.notify.emit("success", f"按钮 {index + 1} 已绑定「{name}」")
        return True

    @Slot(int, int, result=str)
    def normalizeShortcut(self, key: int, modifiers: int) -> str:
        """Turn a captured QML key event into a portable QKeySequence string."""
        try:
            from PySide6.QtCore import QKeyCombination, Qt
            from PySide6.QtGui import QKeySequence
            key_enum = Qt.Key(int(key))
            modifier_keys = {
                Qt.Key.Key_Shift, Qt.Key.Key_Control, Qt.Key.Key_Meta, Qt.Key.Key_Alt,
                Qt.Key.Key_AltGr, Qt.Key.Key_CapsLock, Qt.Key.Key_Super_L, Qt.Key.Key_Super_R,
            }
            if key_enum in modifier_keys:
                return ""
            mask = (
                int(Qt.KeyboardModifier.ControlModifier.value)
                | int(Qt.KeyboardModifier.AltModifier.value)
                | int(Qt.KeyboardModifier.ShiftModifier.value)
                | int(Qt.KeyboardModifier.MetaModifier.value)
            )
            mods = Qt.KeyboardModifier(int(modifiers) & mask)
            seq = QKeySequence(QKeyCombination(mods, key_enum))
            if seq.isEmpty():
                return ""
            return seq.toString(QKeySequence.SequenceFormat.PortableText).strip()
        except Exception:
            return ""

    @Slot(str, result=str)
    def describeShortcut(self, sequence: str) -> str:
        return self._describe_shortcut(sequence)

    @Slot(int, str, result=str)
    def checkShortcutConflict(self, index: int, sequence: str) -> str:
        seq = self._canonical_shortcut(sequence)
        if not seq:
            return "这个按键不能作为快捷键"
        display = self._describe_shortcut(seq)
        if seq.endswith("+Tab"):
            return f"「{display}」已用于「切换焦点」，请换一个"
        reserved = self.RESERVED_SHORTCUTS.get(seq)
        if reserved:
            return f"「{display}」已用于「{reserved}」，请加修饰键或换一个"
        for i, slot in enumerate(self._slots):
            if i == index:
                continue
            other = self._canonical_shortcut(slot.get("shortcut", "")) or str(i + 1)
            if other == seq:
                path = slot.get("path", "")
                name = os.path.basename(os.path.normpath(path)) if path else ""
                label = f"按钮 {i + 1}" + (f"「{name}」" if name else "")
                return f"与{label}的快捷键「{display}」冲突"
        return ""

    @Slot(int, str, result=bool)
    def setSlotShortcut(self, index: int, sequence: str) -> bool:
        if not (0 <= index < len(self._slots)):
            return False
        seq = self._canonical_shortcut(sequence)
        conflict = self.checkShortcutConflict(index, seq)
        if conflict:
            self.notify.emit("error", conflict)
            return False
        self._slots[index]["shortcut"] = seq
        self.slotsChanged.emit()
        self._persist()
        self.notify.emit("success", f"按钮 {index + 1} 快捷键已设为「{self._describe_shortcut(seq)}」")
        return True

    @Slot(int, result=bool)
    def resetSlotShortcut(self, index: int) -> bool:
        if not (0 <= index < len(self._slots)):
            return False
        used = {
            (self._canonical_shortcut(s.get("shortcut", "")) or str(j + 1))
            for j, s in enumerate(self._slots) if j != index
        }
        digit = self._free_default_digit(index, used)
        self._slots[index]["shortcut"] = digit
        self.slotsChanged.emit()
        self._persist()
        self.notify.emit("success", f"按钮 {index + 1} 快捷键已恢复为「{self._describe_shortcut(digit)}」")
        return True

    @Slot(int)
    def clearSlot(self, index: int) -> None:
        if not (0 <= index < len(self._slots)):
            return
        self._slots[index]["path"] = ""
        self.slotsChanged.emit()
        self._persist()
        self.notify.emit("info", f"按钮 {index + 1} 的绑定已清除")

    @Slot(int, result=bool)
    def removeSlot(self, index: int) -> bool:
        if not (0 <= index < len(self._slots)):
            return False
        name = ""
        path = self._slots[index].get("path", "")
        if path:
            name = os.path.basename(os.path.normpath(path))
        self._slots.pop(index)
        self.slotsChanged.emit()
        self._persist()
        if name:
            self.notify.emit("info", f"已移除「{name}」按钮")
        else:
            self.notify.emit("info", "已移除一个归档按钮")
        return True

    @Slot(result=bool)
    def removeLastSlot(self) -> bool:
        if not self._slots:
            return False
        return self.removeSlot(len(self._slots) - 1)

    # ---------------------------- file actions ----------------------------

    @Slot(int)
    def moveCurrent(self, slot_index: int) -> None:
        if not self._playlist or not (0 <= self._current_index < len(self._playlist)):
            return
        if not (0 <= slot_index < len(self._slots)):
            return
        slot = self._slots[slot_index]
        target = slot.get("path", "")
        if not target:
            self.notify.emit("error", f"按钮 {slot_index + 1} 还没有绑定文件夹")
            return
        if not os.path.isdir(target):
            self.notify.emit("error", f"找不到「{os.path.basename(os.path.normpath(target))}」，请重新绑定")
            return

        old_index = self._current_index
        item = self._playlist[old_index]
        src = item["path"]
        self._cancel_cover_for(src)
        try:
            dst, renamed = core.move_file(src, target)
        except core.MoveError as exc:
            self.notify.emit("error", str(exc))
            return

        self._undo.append({
            "kind": "move", "src": src, "dst": dst,
            "index": old_index, "name": item["name"],
        })
        self._playlist.pop(old_index)
        if self._playlist:
            self._current_index = min(old_index, len(self._playlist) - 1)
        else:
            self._current_index = -1
        self._moved += 1

        self._refresh_playlist()
        self._sync_current()
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        self._sync_progress_after_change()
        if not self._playlist:
            self._set_page("finished")
        folder_name = os.path.basename(os.path.normpath(target))
        suffix = "，重名已自动编号" if renamed else ""
        self.notify.emit("success", f"已移到「{folder_name}」{suffix}")

    @Slot()
    def undoLastMove(self) -> None:
        if not self._undo:
            self.notify.emit("info", "没有可以撤销的操作")
            return
        action = self._undo[-1]
        kind = action.get("kind", "move")
        if kind == "delete":
            trashed = action.get("trash", "")
            try:
                core.restore_trashed(trashed, action["src"])
            except core.MoveError as exc:
                if not trashed or not os.path.exists(trashed):
                    self._undo.pop()
                    self.canUndoChanged.emit()
                self.notify.emit("error", str(exc))
                return
            self._undo.pop()
            item = core.make_item(action["src"])
            insert_at = max(0, min(len(self._playlist), int(action["index"])))
            self._playlist.insert(insert_at, item)
            self._current_index = insert_at
            self._deleted = max(0, self._deleted - 1)
            message = f"已从{self.trash_name}恢复「{item['name']}」"
        elif kind == "remove":
            if not os.path.isfile(action["src"]):
                self._undo.pop()
                self.canUndoChanged.emit()
                self.notify.emit("error", "文件已经不存在，无法恢复回列表")
                return
            self._undo.pop()
            item = core.make_item(action["src"])
            insert_at = max(0, min(len(self._playlist), int(action["index"])))
            self._playlist.insert(insert_at, item)
            self._current_index = insert_at
            self._removed = max(0, self._removed - 1)
            message = f"已把「{item['name']}」恢复回列表"
        else:
            try:
                core.move_back(action["dst"], action["src"])
            except core.MoveError as exc:
                if not os.path.exists(action["dst"]):
                    self._undo.pop()
                    self.canUndoChanged.emit()
                self.notify.emit("error", str(exc))
                return
            self._undo.pop()
            item = core.make_item(action["src"])
            insert_at = max(0, min(len(self._playlist), int(action["index"])))
            self._playlist.insert(insert_at, item)
            self._current_index = insert_at
            self._moved = max(0, self._moved - 1)
            message = f"已撤回「{item['name']}」"

        self._set_page_error("")
        self._refresh_playlist()
        self._set_page("workspace")
        self._sync_current()
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        self._sync_progress_after_change()
        self.notify.emit("success", message)

    @Slot()
    def deleteCurrent(self) -> None:
        if not self._playlist or not (0 <= self._current_index < len(self._playlist)):
            return
        old_index = self._current_index
        item = self._playlist[old_index]
        self._cancel_cover_for(item["path"])
        try:
            trashed_path = core.trash_file(item["path"])
        except core.MoveError as exc:
            self.notify.emit("error", str(exc))
            return

        self._undo.append({
            "kind": "delete", "src": item["path"],
            "trash": trashed_path or "",
            "index": old_index, "name": item["name"],
        })
        self._playlist.pop(old_index)
        if self._playlist:
            self._current_index = min(old_index, len(self._playlist) - 1)
        else:
            self._current_index = -1
        self._deleted += 1
        self._refresh_playlist()
        self._sync_current()
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        self._sync_progress_after_change()
        if not self._playlist:
            self._set_page("finished")
        self.notify.emit("success", f"已移到{self.trash_name}")

    @Slot()
    def removeCurrentFromList(self) -> None:
        """Take the current file out of this session's list; never touch the file."""
        if not self._playlist or not (0 <= self._current_index < len(self._playlist)):
            return
        old_index = self._current_index
        item = self._playlist[old_index]
        self._cancel_cover_for(item["path"])
        self._undo.append({
            "kind": "remove", "src": item["path"],
            "index": old_index, "name": item["name"],
        })
        self._playlist.pop(old_index)
        if self._playlist:
            self._current_index = min(old_index, len(self._playlist) - 1)
        else:
            self._current_index = -1
        self._removed += 1
        self._refresh_playlist()
        self._sync_current()
        self.canUndoChanged.emit()
        self.sessionChanged.emit()
        self._sync_progress_after_change()
        if not self._playlist:
            self._set_page("finished")
        self.notify.emit("info", f"已从列表移除「{item['name']}」，文件仍在原处")

    @Slot(str)
    def revealFile(self, path: str) -> None:
        try:
            core.reveal_in_file_manager(path)
        except core.MoveError as exc:
            self.notify.emit("error", str(exc))

    # ---------------------------- settings ----------------------------

    @Slot(bool)
    def setRememberProgress(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if bool(self._settings.get("remember_progress", False)) == enabled:
            return
        self._settings["remember_progress"] = enabled
        self._persist()
        self.settingsChanged.emit()
        if enabled:
            if self._playlist:
                self._write_progress()
        else:
            self._progress_timer.stop()
            try:
                core.clear_progress(self._progress_file)
            except OSError as exc:
                self.notify.emit("error", f"清除进度记录失败：{exc}")

    @Slot(str)
    def setDropMode(self, mode: str) -> None:
        mode = str(mode or "")
        if mode not in ("append", "replace"):
            return
        if self._settings.get("drop_mode") == mode:
            return
        self._settings["drop_mode"] = mode
        self._persist()
        self.settingsChanged.emit()

    @Slot(bool)
    def setConfirmDelete(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if bool(self._settings.get("confirm_delete", True)) == enabled:
            return
        self._settings["confirm_delete"] = enabled
        self._persist()
        self.settingsChanged.emit()

    @Slot(float, bool)
    def savePlayback(self, volume: float, muted: bool) -> None:
        self._settings["volume"] = max(0.0, min(1.0, float(volume)))
        self._settings["muted"] = bool(muted)
        self._persist()

    @Slot(int, int, int, int, bool)
    def saveWindow(self, x: int, y: int, w: int, h: int, maximized: bool) -> None:
        self._settings["window"] = {
            "x": int(x), "y": int(y), "w": int(w), "h": int(h),
            "maximized": bool(maximized),
        }
        self._persist()

    @Slot(str)
    def rememberFolder(self, folder: str) -> None:
        if os.path.isdir(folder):
            self._settings["last_dir"] = folder

    def initial_last_dir(self) -> str:
        return self._settings.get("last_dir", "")
