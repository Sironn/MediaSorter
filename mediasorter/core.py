"""Pure file and organisation logic for MediaSorter. No Qt imports, easy to test."""

from __future__ import annotations

import errno
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any, Iterable
from urllib.parse import quote

MAX_SLOTS = 8
DEFAULT_SLOTS = 2

# The actual decoding happens in Qt Multimedia (FFmpeg), Qt imageformats and
# Pillow. Extensions listed here are recognised and handed to those decoders.
VIDEO_EXTS = {
    ".mp4", ".m4v", ".mov", ".mkv", ".webm", ".avi", ".wmv", ".flv",
    ".mpg", ".mpeg", ".mpe", ".m2v", ".ts", ".mts", ".m2ts", ".3gp",
    ".3g2", ".ogv", ".vob", ".asf", ".divx", ".f4v", ".rm", ".rmvb",
}
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".jpe", ".jfif", ".png", ".apng", ".gif", ".webp",
    ".bmp", ".dib", ".tif", ".tiff", ".ico", ".svg", ".heic", ".heif",
    ".avif", ".jp2", ".j2k", ".ppm", ".pgm", ".pbm", ".pnm", ".tga",
    ".pcx", ".qoi",
}
ANIMATED_EXTS = {".gif"}
VECTOR_EXTS = {".svg"}

LABELS = {
    "jpg": "JPG", "jpeg": "JPEG", "png": "PNG", "gif": "GIF", "webp": "WEBP",
    "bmp": "BMP", "tif": "TIFF", "tiff": "TIFF", "svg": "SVG", "heic": "HEIC",
    "heif": "HEIF", "avif": "AVIF", "mp4": "MP4", "m4v": "M4V", "mov": "MOV",
    "mkv": "MKV", "webm": "WEBM", "avi": "AVI", "wmv": "WMV", "flv": "FLV",
    "mpg": "MPEG", "mpeg": "MPEG", "ts": "MTS", "mts": "MTS", "m2ts": "M2TS",
    "3gp": "3GP", "ogv": "OGV", "vob": "VOB", "asf": "ASF",
}

SLOT_COLORS = [
    "cobalt", "ochre", "vermilion", "teal",
    "plum", "forest", "slate", "rose",
]


def ext_of(path: str) -> str:
    return os.path.splitext(path)[1].lower()


def kind_of(path: str) -> str | None:
    ext = ext_of(path)
    if ext in VIDEO_EXTS:
        return "video"
    if ext in IMAGE_EXTS:
        return "image"
    return None


def label_of(path: str) -> str:
    ext = ext_of(path).lstrip(".")
    return LABELS.get(ext, ext.upper())


def format_size(num: int) -> str:
    value = float(max(0, num))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024 or unit == "TB":
            if unit == "B":
                return f"{int(value)} B"
            if value >= 100:
                return f"{value:.0f} {unit}"
            text = f"{value:.1f}".rstrip("0").rstrip(".")
            return f"{text} {unit}"
        value /= 1024
    return f"{num} B"


def natural_key(text: str) -> list[Any]:
    """Sort IMG_2 before IMG_10 without depending on locale."""
    parts = re.split(r"(\d+)", text.casefold())
    return [int(p) if p.isdigit() else p for p in parts]


def is_media_file(path: str) -> bool:
    return kind_of(path) is not None and os.path.isfile(path)


def _walk_media(folder: str) -> Iterable[str]:
    """Yield supported non-hidden files inside a folder in deterministic order."""
    for root, dirs, files in os.walk(folder, topdown=True, followlinks=False):
        dirs[:] = sorted(
            (
                d for d in dirs
                if not d.startswith(".") and not os.path.islink(os.path.join(root, d))
            ),
            key=natural_key,
        )
        for name in sorted(files, key=natural_key):
            if name.startswith("."):
                continue
            full = os.path.join(root, name)
            if os.path.isfile(full) and kind_of(full):
                yield full


def scan_paths(paths: Iterable[str]) -> dict[str, Any]:
    """Expand files and folders into a deduplicated, ordered scan result."""
    items: list[str] = []
    seen: set[str] = set()
    ignored = 0
    errors: list[str] = []

    def add(p: str) -> None:
        nonlocal ignored
        if not p:
            return
        real = os.path.realpath(p)
        if real in seen:
            return
        if os.path.isfile(real) and kind_of(real):
            seen.add(real)
            items.append(real)
        else:
            ignored += 1

    for raw in paths:
        if not raw:
            continue
        path = os.path.abspath(os.path.expanduser(raw))
        if not os.path.exists(path):
            errors.append(f"找不到：{os.path.basename(path) or path}")
            ignored += 1
            continue
        if os.path.isdir(path):
            for found in _walk_media(path):
                add(found)
        elif os.path.isfile(path):
            add(path)
        else:
            ignored += 1

    return {"items": items, "ignored": ignored, "errors": errors}


def make_item(path: str) -> dict[str, Any]:
    real = os.path.abspath(path)
    try:
        st = os.stat(real)
        size = st.st_size
        mtime_ns = st.st_mtime_ns
    except OSError:
        size = 0
        mtime_ns = 0
    return {
        "path": real,
        "name": os.path.basename(real),
        "ext": ext_of(real).lstrip("."),
        "label": label_of(real),
        "kind": kind_of(real) or "image",
        "size": size,
        "sizeLabel": format_size(size),
        "mtime": mtime_ns,
    }


def unique_destination(folder: str, filename: str) -> str:
    """Return a non-existing path in folder, adding ' (2)', ' (3)' as needed."""
    candidate = os.path.join(folder, filename)
    if not os.path.lexists(candidate):
        return candidate
    stem, suffix = os.path.splitext(filename)
    if not stem:
        stem, suffix = filename, ""
    counter = 2
    while True:
        candidate = os.path.join(folder, f"{stem} ({counter}){suffix}")
        if not os.path.lexists(candidate):
            return candidate
        counter += 1


class MoveError(Exception):
    """A move/delete failure whose message is suitable for the UI."""


def _move_across(src: str, dst: str) -> None:
    """Copy then remove when source and destination are on different volumes."""
    shutil.copy2(src, dst)
    try:
        os.remove(src)
    except OSError:
        try:
            os.remove(dst)
        except OSError:
            pass
        raise


def move_file(src: str, target_folder: str) -> tuple[str, bool]:
    """Move src into target_folder without overwriting.

    Returns (destination_path, was_renamed_for_collision).
    """
    if not os.path.exists(src):
        raise MoveError("文件已经不存在，可能被其他程序移走了")
    if not os.path.isdir(target_folder):
        raise MoveError("找不到绑定的文件夹，请重新绑定")

    src_real = os.path.realpath(src)
    target_real = os.path.realpath(target_folder)
    if os.path.dirname(src_real) == target_real:
        raise MoveError("它已经在这个文件夹里了")

    filename = os.path.basename(src)
    renamed = os.path.lexists(os.path.join(target_folder, filename))
    dst = unique_destination(target_folder, filename)
    try:
        try:
            os.rename(src, dst)
        except OSError as exc:
            if exc.errno != errno.EXDEV:
                raise
            _move_across(src, dst)
    except OSError as exc:
        raise MoveError(f"移动失败：{exc.strerror or exc}") from exc
    return dst, renamed


def move_back(dst: str, src: str) -> None:
    """Undo a move. Refuses to overwrite an occupied source path."""
    if not os.path.exists(dst):
        raise MoveError("目标位置的文件已不存在")
    if os.path.lexists(src):
        raise MoveError("原位置已有同名文件，无法撤销")
    parent = os.path.dirname(src)
    if not os.path.isdir(parent):
        raise MoveError("原来的文件夹已不存在")
    try:
        try:
            os.rename(dst, src)
        except OSError as exc:
            if exc.errno != errno.EXDEV:
                raise
            _move_across(dst, src)
    except OSError as exc:
        raise MoveError(f"撤销失败：{exc.strerror or exc}") from exc


def _mount_root(path: str) -> str:
    try:
        target = os.path.abspath(path)
        dev = os.lstat(target).st_dev
    except OSError:
        return ""
    cur = target if os.path.isdir(target) else os.path.dirname(target)
    if not cur:
        return ""
    while True:
        parent = os.path.dirname(cur)
        if parent == cur:
            return cur
        try:
            if os.lstat(parent).st_dev != dev:
                return cur
        except OSError:
            return cur
        cur = parent


def _trash_dirs_for(path: str) -> list[str]:
    """Candidate directories where send2trash may place the file."""
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        dirs = [os.path.join(home, ".Trash")]
        try:
            if os.lstat(path).st_dev != os.lstat(home).st_dev:
                root = _mount_root(path)
                if root:
                    uid = str(os.getuid())
                    dirs.append(os.path.join(root, ".Trashes", uid))
                    dirs.append(os.path.join(root, ".Trash-" + uid))
        except OSError:
            pass
        return dirs
    xdg = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    dirs = [os.path.join(xdg, "Trash", "files")]
    try:
        if os.lstat(path).st_dev != os.lstat(home).st_dev:
            root = _mount_root(path)
            if root:
                uid = str(os.getuid())
                dirs.append(os.path.join(root, ".Trash-" + uid, "files"))
                dirs.append(os.path.join(root, ".Trash", uid, "files"))
    except OSError:
        pass
    return dirs


def _windows_recycle_snapshot(path: str) -> set[str]:
    drive, _ = os.path.splitdrive(os.path.abspath(path))
    base = os.path.join(drive + os.sep if drive else os.sep, "$Recycle.Bin")
    entries: set[str] = set()
    try:
        with os.scandir(base) as sids:
            for sid in sids:
                try:
                    if not sid.is_dir():
                        continue
                    with os.scandir(sid.path) as items:
                        for entry in items:
                            if entry.name.startswith("$I"):
                                entries.add(entry.path)
                except OSError:
                    continue
    except OSError:
        pass
    return entries


def _trash_snapshot(path: str) -> dict[str, Any]:
    if os.name == "nt":
        return {"kind": "win", "entries": _windows_recycle_snapshot(path)}
    entries: dict[str, set[str]] = {}
    for directory in _trash_dirs_for(path):
        try:
            entries[directory] = set(os.listdir(directory))
        except OSError:
            entries[directory] = set()
    return {"kind": "dirs", "entries": entries}


def _find_trashed(path: str, snapshot: dict[str, Any] | None) -> str | None:
    if not snapshot:
        return None
    if snapshot.get("kind") == "win":
        before = snapshot.get("entries") or set()
        after = _windows_recycle_snapshot(path)
        original = os.path.normcase(os.path.abspath(path))
        for info in sorted(after - before):
            try:
                with open(info, "rb") as f:
                    data = f.read()
            except OSError:
                continue
            if len(data) < 24:
                continue
            original_path = data[24:].decode("utf-16-le", errors="ignore").split("\x00", 1)[0]
            if os.path.normcase(original_path) != original:
                continue
            candidate = os.path.join(
                os.path.dirname(info), "$R" + os.path.basename(info)[2:]
            )
            if os.path.exists(candidate):
                return candidate
        return None

    new_entries: list[str] = []
    for directory, before_names in (snapshot.get("entries") or {}).items():
        try:
            after_names = set(os.listdir(directory))
        except OSError:
            continue
        for name in sorted(after_names - before_names):
            full = os.path.join(directory, name)
            if os.path.exists(full):
                new_entries.append(full)
    if not new_entries:
        return None
    base = os.path.basename(path)
    exact = [p for p in new_entries if os.path.basename(p) == base]
    pool = exact or new_entries
    if len(pool) == 1:
        return pool[0]
    try:
        return max(pool, key=lambda p: os.lstat(p).st_mtime)
    except OSError:
        return None


def _cleanup_trash_metadata(trashed_path: str) -> None:
    try:
        if os.name == "nt":
            name = os.path.basename(trashed_path)
            if name.startswith("$R"):
                info = os.path.join(
                    os.path.dirname(trashed_path), "$I" + name[2:]
                )
                try:
                    os.remove(info)
                except OSError:
                    pass
            return
        parent = os.path.dirname(trashed_path)
        if os.path.basename(parent) == "files":
            info = os.path.join(
                os.path.dirname(parent), "info",
                os.path.basename(trashed_path) + ".trashinfo",
            )
            try:
                os.remove(info)
            except OSError:
                pass
    except OSError:
        pass


def trash_file(path: str) -> str | None:
    """Move a file to the OS trash and return its trashed path when detectable."""
    if not os.path.exists(path):
        raise MoveError("文件已经不存在")
    try:
        from send2trash import send2trash
    except Exception as exc:
        raise MoveError("未安装系统废纸篓支持，无法删除") from exc
    norm = os.path.normpath(path)
    try:
        before = _trash_snapshot(norm)
    except Exception:
        before = None
    try:
        send2trash(norm)
    except Exception as exc:
        raise MoveError(f"无法移到系统废纸篓：{exc}") from exc
    try:
        return _find_trashed(norm, before)
    except Exception:
        return None


def restore_trashed(trashed_path: str, original_path: str) -> None:
    """Undo a delete by moving a file from the OS trash back to its original path."""
    if not trashed_path:
        raise MoveError("无法定位废纸篓里的文件，不能撤销")
    if not os.path.exists(trashed_path):
        raise MoveError("废纸篓里已经找不到这个文件，无法撤销")
    if not original_path:
        raise MoveError("缺少原文件路径，无法撤销")
    if os.path.lexists(original_path):
        raise MoveError("原位置已有同名文件，无法撤销")
    parent = os.path.dirname(original_path)
    if not parent or not os.path.isdir(parent):
        raise MoveError("原来的文件夹已不存在")
    try:
        try:
            os.rename(trashed_path, original_path)
        except OSError as exc:
            if exc.errno != errno.EXDEV:
                raise
            _move_across(trashed_path, original_path)
    except OSError as exc:
        raise MoveError(f"恢复失败：{exc.strerror or exc}") from exc
    _cleanup_trash_metadata(trashed_path)


def reveal_label() -> str:
    if sys.platform == "darwin":
        return "在访达中显示"
    if os.name == "nt":
        return "在文件资源管理器中显示"
    return "在文件管理器中显示"


def reveal_in_file_manager(path: str) -> None:
    """Open the containing folder and select the given file."""
    if not path or not os.path.exists(path):
        raise MoveError("文件已经不存在")
    target = os.path.abspath(path)
    output = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    try:
        if sys.platform == "darwin":
            subprocess.Popen(["open", "-R", target], **output)
            return
        if os.name == "nt":
            subprocess.Popen(
                f'explorer.exe /select,"{os.path.normpath(target)}"', **output
            )
            return
        if shutil.which("dbus-send"):
            url = "file://" + quote(target)
            try:
                result = subprocess.run(
                    [
                        "dbus-send", "--session", "--type=method_call",
                        "--dest=org.freedesktop.FileManager1",
                        "/org/freedesktop/FileManager1",
                        "org.freedesktop.FileManager1.ShowItems",
                        f"array:string:{url}", "string:",
                    ],
                    timeout=2, **output,
                )
            except subprocess.TimeoutExpired:
                return
            except OSError:
                result = None
            if result is not None and result.returncode == 0:
                return
        opener = shutil.which("xdg-open")
        if opener:
            subprocess.Popen([opener, os.path.dirname(target)], **output)
            return
        raise MoveError("找不到可用的文件管理器")
    except OSError as exc:
        raise MoveError(f"无法打开所在文件夹：{exc}") from exc


# ------------------------------ settings ------------------------------

def config_dir() -> str:
    override = os.environ.get("MEDIASORTER_CONFIG_DIR")
    if override:
        return os.path.abspath(os.path.expanduser(override))
    if sys.platform == "darwin":
        return os.path.join(
            os.path.expanduser("~/Library/Application Support"), "MediaSorter"
        )
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "MediaSorter")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "mediasorter")


def config_path() -> str:
    return os.path.join(config_dir(), "config.json")


def default_settings() -> dict[str, Any]:
    return {
        "version": 1,
        "slots": [{"path": ""} for _ in range(DEFAULT_SLOTS)],
        "window": None,
        "volume": 0.8,
        "muted": False,
        "last_dir": "",
        "remember_progress": False,
        "drop_mode": "append",
        "confirm_delete": True,
    }


def sanitize_settings(raw: Any) -> dict[str, Any]:
    base = default_settings()
    if not isinstance(raw, dict):
        return base

    slots_in = raw.get("slots")
    if isinstance(slots_in, list):
        slots: list[dict[str, str]] = []
        for entry in slots_in[:MAX_SLOTS]:
            shortcut = ""
            if isinstance(entry, dict) and isinstance(entry.get("path", ""), str):
                path = entry.get("path", "")
                sc = entry.get("shortcut", "")
                if isinstance(sc, str):
                    shortcut = sc.strip()
            elif isinstance(entry, str):
                path = entry
            else:
                continue
            slot = {"path": os.path.expanduser(path) if path else ""}
            if shortcut:
                slot["shortcut"] = shortcut
            slots.append(slot)
        base["slots"] = slots

    win = raw.get("window")
    if isinstance(win, dict):
        try:
            base["window"] = {
                "x": int(win["x"]),
                "y": int(win["y"]),
                "w": max(900, int(win["w"])),
                "h": max(620, int(win["h"])),
                "maximized": bool(win.get("maximized", False)),
            }
        except (KeyError, TypeError, ValueError):
            base["window"] = None

    vol = raw.get("volume", 0.8)
    if isinstance(vol, (int, float)) and not isinstance(vol, bool):
        base["volume"] = max(0.0, min(1.0, float(vol)))
    base["muted"] = bool(raw.get("muted", False))
    last = raw.get("last_dir", "")
    base["last_dir"] = last if isinstance(last, str) and os.path.isdir(last) else ""

    remember = raw.get("remember_progress", False)
    base["remember_progress"] = remember if isinstance(remember, bool) else False
    drop_mode = raw.get("drop_mode", "append")
    base["drop_mode"] = drop_mode if drop_mode in ("append", "replace") else "append"
    confirm = raw.get("confirm_delete", True)
    base["confirm_delete"] = confirm if isinstance(confirm, bool) else True
    return base


def load_settings(path=None):
    p = path or config_path()
    try:
        with open(p, "r", encoding="utf-8") as f:
            return sanitize_settings(json.load(f))
    except (OSError, ValueError):
        return default_settings()


def save_settings(settings, path=None):
    p = path or config_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    payload = sanitize_settings(settings)
    fd, tmp = tempfile.mkstemp(prefix=".config-", suffix=".json", dir=os.path.dirname(p))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def progress_path(config_file: str | None = None) -> str:
    """Store saved session progress next to config.json in its own file."""
    if config_file:
        return os.path.join(
            os.path.dirname(os.path.abspath(config_file)), "progress.json"
        )
    return os.path.join(config_dir(), "progress.json")


def sanitize_progress(raw: Any) -> dict[str, Any] | None:
    """Normalise a progress record. Empty/invalid records are discarded."""
    if not isinstance(raw, dict):
        return None
    pending_in = raw.get("pending")
    if not isinstance(pending_in, list):
        return None
    pending: list[str] = []
    seen: set[str] = set()
    for entry in pending_in:
        if not isinstance(entry, str):
            continue
        path = entry.strip()
        if not path or path in seen:
            continue
        seen.add(path)
        pending.append(path)
    if not pending:
        return None
    current = raw.get("current", "")
    if not isinstance(current, str):
        current = ""
    counts_in = raw.get("counts") if isinstance(raw.get("counts"), dict) else {}

    def count(name: str) -> int:
        value = counts_in.get(name, 0)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return 0
        return max(0, int(value))

    saved_at = raw.get("saved_at", 0)
    if isinstance(saved_at, bool) or not isinstance(saved_at, (int, float)):
        saved_at = 0
    return {
        "version": 1,
        "saved_at": int(saved_at),
        "pending": pending,
        "current": current,
        "counts": {
            "moved": count("moved"),
            "deleted": count("deleted"),
            "removed": count("removed"),
        },
    }


def load_progress(path: str | None = None) -> dict[str, Any] | None:
    p = path or progress_path()
    try:
        with open(p, "r", encoding="utf-8") as f:
            return sanitize_progress(json.load(f))
    except (OSError, ValueError):
        return None


def clear_progress(path: str | None = None) -> None:
    p = path or progress_path()
    try:
        os.remove(p)
    except FileNotFoundError:
        pass


def save_progress(record: Any, path: str | None = None) -> None:
    """Atomically persist a non-empty progress record; clear when empty."""
    p = path or progress_path()
    payload = sanitize_progress(record)
    if payload is None:
        clear_progress(p)
        return
    directory = os.path.dirname(os.path.abspath(p))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".progress-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, p)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

