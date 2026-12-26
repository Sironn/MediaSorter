#!/usr/bin/env python3
"""Generate crisp SVG icon assets from the 24px stroke grid used by the UI."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "icons"
OUT.mkdir(parents=True, exist_ok=True)

PATHS = {
    "play": "M8 5.2 L19 12 L8 18.8 Z",
    "pause": "M8.5 5.5 V18.5 M15.5 5.5 V18.5",
    "previous": "M14.5 5.5 L8 12 L14.5 18.5",
    "next": "M9.5 5.5 L16 12 L9.5 18.5",
    "undo": "M8.5 5 L4 9.2 L8.5 13.5 M4.3 9.2 H14.2 C17.1 9.2 19.5 11.5 19.5 14.4 C19.5 17.3 17.1 19.5 14.2 19.5 H10.5",
    "plus": "M12 5 V19 M5 12 H19",
    "minus": "M5 12 H19",
    "minusCircle": "M12 3.5 A8.5 8.5 0 1 1 11.99 3.5 M8 12 H16",
    "trash": "M4.5 7 H19.5 M9.5 7 V4.8 H14.5 V7 M6.3 7 L7.3 19.5 H16.7 L17.7 7 M10 10.5 V16 M14 10.5 V16",
    "folder": "M3.5 6.8 C3.5 5.7 4.4 4.8 5.5 4.8 H9.4 L11.3 7.1 H18.5 C19.6 7.1 20.5 8 20.5 9.1 V17.2 C20.5 18.3 19.6 19.2 18.5 19.2 H5.5 C4.4 19.2 3.5 18.3 3.5 17.2 Z",
    "chevronDown": "M6.5 9.2 L12 14.8 L17.5 9.2",
    "close": "M6 6 L18 18 M18 6 L6 18",
    "check": "M5 12.5 L10 17.5 L19 7",
    "image": "M4 5.5 H20 V18.5 H4 Z M4 15.5 L9 11 L13 15 L16 12.2 L20 16 M15.4 9.4 A.9 .9 0 1 1 15.4 9.3",
    "video": "M3.5 6 H14.5 V18 H3.5 Z M14.5 10.2 L20.5 6.8 V17.2 L14.5 13.8 Z",
    "dots": "M6 12 H6.01 M12 12 H12.01 M18 12 H18.01",
    "volume": "M4 9.5 H7.5 L12 5.5 V18.5 L7.5 14.5 H4 Z M15.5 9 C16.6 10.5 16.6 13.5 15.5 15 M18 6.5 C20.5 9 20.5 15 18 17.5",
    "mute": "M4 9.5 H7.5 L12 5.5 V18.5 L7.5 14.5 H4 Z M15.5 9.5 L20.5 14.5 M20.5 9.5 L15.5 14.5",
    "warning": "M12 3.8 L21.5 19.5 H2.5 Z M12 9.2 V14 M12 17.2 V17.25",
    "arrowDown": "M12 4.5 V19 M5.5 12.5 L12 19 L18.5 12.5",
    "restart": "M19 12 A7 7 0 1 1 16.5 6.4 M19 4.5 V8.5 H15",
    "file": "M6.5 3.5 H14 L18.5 8 V20.5 H6.5 Z M14 3.5 V8 H18.5",
    "keyboard": "M3.5 6.5 H20.5 V17.5 H3.5 Z M7 10 H7.01 M11 10 H11.01 M15 10 H15.01 M19 10 H19.01 M8 14 H16",
    "move": "M4 7.5 C4 6.4 4.9 5.5 6 5.5 H10 L12 7.8 H18 C19.1 7.8 20 8.7 20 9.8 V16.5 C20 17.6 19.1 18.5 18 18.5 H6 C4.9 18.5 4 17.6 4 16.5 Z M9 13 H15 M12.8 10.8 L15 13 L12.8 15.2",
    "settings": "M12 5.6 A6.4 6.4 0 1 1 11.99 5.6 Z M12 8.9 A3.1 3.1 0 1 1 11.99 8.9 Z M18.6 12 H21 M3 12 H5.4 M12 5.4 V3 M12 18.6 V21 M16.67 16.67 L18.36 18.36 M7.33 16.67 L5.64 18.36 M7.33 7.33 L5.64 5.64 M16.67 7.33 L18.36 5.64",
}
FILLED = {"play"}
WIDTHS = {"pause": 2.7, "dots": 2.8, "check": 2.2, "close": 2.0, "plus": 2.0, "minus": 2.0, "warning": 1.9, "settings": 1.7}

for name, d in PATHS.items():
    if name in FILLED:
        body = f'<path d="{d}" fill="#FFFFFF" stroke="none"/>'
    else:
        sw = WIDTHS.get(name, 1.9)
        body = (f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="{sw}" '
                'stroke-linecap="round" stroke-linejoin="round"/>')
    OUT.joinpath(name + ".svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24">'
        + body + "</svg>\n",
        encoding="utf-8",
    )
print("icons written:", len(PATHS))
