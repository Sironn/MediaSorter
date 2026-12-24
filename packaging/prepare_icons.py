#!/usr/bin/env python3
"""Generate Windows .ico and macOS .icns packaging icons from assets/app_icon.png."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "assets" / "app_icon.png"
OUT = ROOT / "build" / "packaging-icons"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    image = Image.open(SRC).convert("RGBA")
    if image.width != image.height:
        side = min(image.width, image.height)
        image = image.crop(
            ((image.width - side) // 2, (image.height - side) // 2,
             (image.width + side) // 2, (image.height + side) // 2)
        )
    # Windows executable / NSIS installer icon (multi-resolution).
    image.save(
        OUT / "app_icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    # macOS bundle icon.
    try:
        image.save(OUT / "app_icon.icns", format="ICNS")
    except Exception as exc:  # noqa: BLE001 - only macOS needs the icns
        print(f"warning: .icns not generated ({exc})")
    print(f"packaging icons written to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
