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

- Sources: single/multiple files, folders (recursive), drag via the stage on workspace (whole page on welcome/finished) or pick via native dialogs. In workspace, files and multiple items can only be dropped on the stage; a single folder dropped on a destination button binds that button without changing the list; all other regions are masked. New drops append to the existing queue or replace it according to the saved preference.
- Settings: gear entry on every page opens a full settings page centred in the window (Esc/返回 restores the source page). Options: remember progress (default off; saves pending paths/current item/counts to `progress.json`, restores to workspace on next launch, prunes missing paths with a top-centre notice, clears on completion or when no valid files remain, never saves an empty record), drop mode (append default / replace), delete confirmation (default on, also turned off by checking “删除时不再提示” in the delete dialog). 清空队列 uses its own confirmation and never deletes files. Confirm dialogs close/cancel on Esc or outside click.
- Fixed transport on its own row: previous, start/pause, next, remove from list (file untouched), delete. Start is disabled for non-video; label switches 开始↔暂停.
- Reveal in file manager: right-click the stage (current file) or a filmstrip tile (selects that item first) to open its containing folder with the file selected (`open -R` on macOS, `explorer /select` on Windows, FileManager1/xdg-open on Linux). Missing files show a toast error. App icons are generated separately per platform: macOS 824px body / 100px margin, Windows/Linux 928px body / 48px margin.
- Custom destinations on their own row: 0–8 buttons; click empty to bind, right-click any slot to bind/change/clear/remove; hover tooltip and menu header show the shortcut; default shortcuts are digits 1–8 and each slot can be rebound to a custom single key or combo with conflict detection and reset-to-default; auto filename collision suffix ` (2)`.
- Safety: moves, deletes and remove-from-list are undoable within the current session (undoing a delete restores the file from OS trash to its original path; removing only restores the list item; undo stack is not persisted); deletes go to the OS trash after confirmation by default (Enter confirms, Esc cancels); remove-from-list only drops the session item; never overwrite. Progress restore reports missing paths in a top-centre toast; clearing the queue asks for confirmation and resets session/progress without touching files.
- Completion: after the list empties, a minimal receipt surface offers only continue (pick files or drop more) and back to start; detailed guidance lives in README, not on the surface. Progress record is cleared on entering this surface.
- Supported: common video containers via Qt FFmpeg; images incl. JPEG/PNG/WebP/GIF/HEIC/AVIF/TIFF/SVG. Filmstrip photos and video covers render whole (uncropped, black bars) on dark cells; video covers are extracted lazily and cached. Playback never auto-starts: a still cover is the poster until 开始 is pressed. Filmstrip progress count toggles between numbers and percent on click; slot context menu and hover tips display assigned shortcuts (1–8).
- Constraints: desktop window, default up to 1280×840 (capped at 85% of screen available area), min 1000×680 scaled down on small logical screens; maximized sessions keep their pre-maximize size for restore; Chinese UI; no RAW, crop/rotate, or library management.

## Evidence on Hand

Original illustrative assets in `assets/demo/` (authored by `tools/make_demo_art.py`) are used only for regression/demo purposes; the welcome surface is deliberately image-free. App icon is authored by `tools/make_icon.py`. No customer quotes or usage metrics exist.

## Product Principles

1. The file stays where it is until the user decides; no hidden copies or uploads.
2. Every frequent action is one click or one key away.
3. Never destroy or overwrite; make the destructive path explicit and recoverable.
4. The media is the hero; chrome recedes when an image fills the stage.

## Accessibility & Inclusion

Keyboard access for navigation, playback, delete confirmation, undo, and all 8 destination slots; visible focus rings; disabled states exposed via labels/tooltips; contrast targets ≥4.5:1 for body text.
