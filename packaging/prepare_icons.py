#!/usr/bin/env python3
"""Generate Windows .ico and macOS .icns packaging icons from platform sources."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
MAC_SRC = ASSETS / "app_icon_mac.png"
WINDOWS_SRC = ASSETS / "app_icon_windows.png"
OUT = ROOT / "build" / "packaging-icons"


def _load_square(path: Path) -> Image.Image:
    image = Image.open(path).convert("RGBA")
    if image.width != image.height:
        side = min(image.width, image.height)
        image = image.crop(
            ((image.width - side) // 2, (image.height - side) // 2,
             (image.width + side) // 2, (image.height + side) // 2)
        )
    return image


def _save_icns(image: Image.Image, target: Path) -> None:
    """Write all 10 macOS icon sizes via iconutil when available."""
    iconutil = shutil.which("iconutil") if sys.platform == "darwin" else None
    if iconutil:
        specs = {
            "icon_16x16.png": 16, "icon_16x16@2x.png": 32,
            "icon_32x32.png": 32, "icon_32x32@2x.png": 64,
            "icon_128x128.png": 128, "icon_128x128@2x.png": 256,
            "icon_256x256.png": 256, "icon_256x256@2x.png": 512,
            "icon_512x512.png": 512, "icon_512x512@2x.png": 1024,
        }
        with tempfile.TemporaryDirectory() as tmp:
            iconset = Path(tmp) / "app.iconset"
            iconset.mkdir()
            for name, size in specs.items():
                image.resize((size, size), Image.Resampling.LANCZOS).save(iconset / name)
            subprocess.run(
                [iconutil, "-c", "icns", str(iconset), "-o", str(target)],
                check=True, capture_output=True,
            )
        return
    image.save(target, format="ICNS")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    mac = _load_square(MAC_SRC)
    windows = _load_square(WINDOWS_SRC)

    # Windows executable / NSIS installer icon (multi-resolution, padded for Windows).
    windows.save(
        OUT / "app_icon.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    # macOS bundle icon (padded for the macOS icon grid).
    try:
        _save_icns(mac, OUT / "app_icon.icns")
    except Exception as exc:  # noqa: BLE001 - only macOS needs the icns
        print(f"warning: .icns not generated ({exc})")
    # Linux / generic packaging icon.
    windows.save(OUT / "app_icon.png")
    print(f"packaging icons written to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
