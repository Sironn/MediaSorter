# Product

<!-- impeccable:product-schema 1 -->

## Platform

adaptive (desktop: macOS, Windows, Linux)

## Stack

delegated: PySide6 + QML, with Qt Multimedia (FFmpeg backend) for video, Pillow + pillow-heif for stills, send2trash for deletion, JSON config. Chosen for native drag/drop, hardware-accelerated playback, broad local codecs and a footprint far below Electron.

## Users

People sorting a shoot, trip, or download folder on a laptop/desktop: photographers, editors, and anyone who needs to triage mixed photos and videos without importing them into a library. They work in long, fast, repetitive sessions, often with one hand on the keyboard.

## Product Purpose

Drop in files/folders, review one item at a time, and send the current file into a pre-bound destination folder with one click. Success: a batch of media is triaged without copying files, losing names, or uploading anything.

## Positioning

Not a library or DAM: no import step, no catalog, no thumbnails database. It is a thin, local, keyboard-first sorting bench with user-defined destination buttons and safe collisions.

## Operating Context

Mixed local folders and external drives; sessions may contain photos, video clips, and folders with hundreds of items. Used offline. Common flow: drag in → glance → press a numbered destination → next.

## Capabilities and Constraints

- Sources: single/multiple files, folders (recursive), drag anywhere or pick via native dialogs.
- Fixed transport on its own row: previous, start/pause, next, remove from list (file untouched), delete. Start is disabled for non-video; label switches 开始↔暂停.
- Custom destinations on their own row: 0–8 buttons; click empty to bind, right-click any slot to bind/change/clear/remove; hover tooltip and menu header show the shortcut; default shortcuts are digits 1–8 and each slot can be rebound to a custom single key or combo with conflict detection and reset-to-default; auto filename collision suffix ` (2)`.
- Safety: moves are undoable; deletes go to the OS trash after confirmation (Enter confirms, Esc cancels); remove-from-list only drops the session item; never overwrite. Filmstrip header shows batch progress (handled / total) including removed items.
- Completion: after the list empties, a minimal receipt surface offers only continue (pick files or drop more) and back to start; detailed guidance lives in README, not on the surface.
- Supported: common video containers via Qt FFmpeg; images incl. JPEG/PNG/WebP/GIF/HEIC/AVIF/TIFF/SVG. Filmstrip photos and video covers render whole (uncropped, black bars) on dark cells; video covers are extracted lazily and cached. Playback never auto-starts: a still cover is the poster until 开始 is pressed. Filmstrip progress count toggles between numbers and percent on click; slot context menu and hover tips display assigned shortcuts (1–8).
- Constraints: desktop window, min 1000×680; Chinese UI; no RAW, crop/rotate, or library management.

## Evidence on Hand

Original illustrative assets in `assets/demo/` (authored by `tools/make_demo_art.py`) are used only for regression/demo purposes; the welcome surface is deliberately image-free. App icon is authored by `tools/make_icon.py`. No customer quotes or usage metrics exist.

## Product Principles

1. The file stays where it is until the user decides; no hidden copies or uploads.
2. Every frequent action is one click or one key away.
3. Never destroy or overwrite; make the destructive path explicit and recoverable.
4. The media is the hero; chrome recedes when an image fills the stage.

## Accessibility & Inclusion

Keyboard access for navigation, playback, delete confirmation, undo, and all 8 destination slots; visible focus rings; disabled states exposed via labels/tooltips; contrast targets ≥4.5:1 for body text.
