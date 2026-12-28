#!/usr/bin/env python3
"""Generate platform-specific app icons.

macOS keeps the Big Sur–Sequoia template: 824px body on a 1024px canvas
(100px transparent margin for the system shadow). Windows/Linux use a fuller
body (928px on 1024px, 48px margin) because Windows does not apply the macOS
icon grid and padded artwork looks undersized in the taskbar.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
S = 1024
BASE_TILE = 824  # reference design size
MAC_MARGIN = 100  # 824px body, matches the macOS 11+ icon template
WINDOWS_MARGIN = 48  # 928px body, clearly larger than the macOS icon


def add_macos_shadow(body: Image.Image) -> Image.Image:
    """Bake the official macOS icon shadow: y+12, sigma 12, 50% black.

    macOS 13–15 system icons keep an opaque 824px body on a 1024 canvas while
    the baked shadow reaches roughly 880px (28px past the body on each side,
    16px above and 40px below), which sets the visual footprint in the Dock.
    """
    alpha = body.getchannel("A")
    shifted = Image.new("L", (S, S), 0)
    shifted.paste(alpha, (0, 12))
    blurred = shifted.filter(ImageFilter.GaussianBlur(radius=12))
    shadow_alpha = blurred.point(lambda v: round(v * 0.5))
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    shadow.putalpha(shadow_alpha)
    return Image.alpha_composite(shadow, body)


def draw_icon(margin: int, *, shadow: bool = False) -> Image.Image:
    tile = S - margin * 2
    scale = tile / BASE_TILE

    def scaled(value: int) -> int:
        return round(512 + (value - 512) * scale)

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = (18, 23, 25, 255)
    paper = (247, 243, 234, 255)
    blue = (37, 79, 216, 255)
    d.rounded_rectangle(
        (margin, margin, margin + tile - 1, margin + tile - 1),
        radius=round(186 * scale),
        fill=ink,
    )

    lw = round(34 * scale)
    x0 = y0 = scaled(298)
    x1 = y1 = scaled(726)
    cx = cy = 512
    d.rounded_rectangle(
        (x0, y0, x1, y1), radius=round(30 * scale), outline=paper, width=lw
    )
    d.rectangle((cx - lw // 2, y0 + lw - 4, cx + lw // 2 - 1, y1 - lw + 4), fill=paper)
    d.rectangle((x0 + lw - 4, cy - lw // 2, x1 - lw + 4, cy + lw // 2 - 1), fill=paper)
    # Top-left cell: cobalt square sitting in the frame corner
    cell = round(150 * scale)
    gap = round(8 * scale)
    left = cx - lw // 2 - gap - cell
    top = cy - lw // 2 - gap - cell
    d.rounded_rectangle((left, top, left + cell, top + cell), radius=round(14 * scale), fill=blue)
    return add_macos_shadow(img) if shadow else img


def main() -> int:
    assets = ROOT / "assets"
    mac = draw_icon(MAC_MARGIN, shadow=True)
    windows = draw_icon(WINDOWS_MARGIN)
    mac.save(assets / "app_icon_mac.png")
    windows.save(assets / "app_icon_windows.png")
    # Linux / fallback runtime icon follows the fuller Windows-style body.
    windows.save(assets / "app_icon.png")
    windows.resize((512, 512), Image.Resampling.LANCZOS).save(assets / "app_icon_512.png")
    windows.resize((256, 256), Image.Resampling.LANCZOS).save(assets / "app_icon_256.png")
    print("icons written: app_icon_mac.png, app_icon_windows.png, app_icon.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
