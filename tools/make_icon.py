#!/usr/bin/env python3
"""Generate platform-specific app icons.

macOS keeps the Big Sur–Sequoia template: 824px body on a 1024px canvas
(100px margin plus the baked drop shadow). Windows/Linux draw full-bleed
(1024px body, margin 0) like stock Windows apps such as MuMu, so the icon
fills the desktop shortcut and taskbar slot instead of sitting inside it.
"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
S = 1024
BASE_TILE = 824  # reference design size
MAC_MARGIN = 100  # 824px body, matches the macOS 11+ icon template
WINDOWS_MARGIN = 0  # full-bleed body, matches standard Windows icon footprints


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


def draw_icon(margin: int, *, shadow: bool = False, radius_base: int = 186,
              inner_zoom: float = 1.0, border: bool = False) -> Image.Image:
    """Paper card with an ink grid and a cobalt top-left cell filled flush."""
    tile = S - margin * 2
    scale = tile / BASE_TILE
    grid_scale = scale * inner_zoom

    def grid_scaled(value: int) -> int:
        return round(512 + (value - 512) * grid_scale)

    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = (18, 23, 25, 255)
    paper = (247, 243, 234, 255)
    blue = (37, 79, 216, 255)

    box = (margin, margin, margin + tile - 1, margin + tile - 1)
    radius = round(radius_base * scale)
    if border:
        # Faint rim keeps a full-bleed paper icon crisp on light Windows surfaces.
        d.rounded_rectangle(box, radius=radius, fill=(214, 209, 199, 255))
        inset = max(4, round(10 * scale))
        d.rounded_rectangle(
            (box[0] + inset, box[1] + inset, box[2] - inset, box[3] - inset),
            radius=max(4, radius - inset),
            fill=paper,
        )
    else:
        d.rounded_rectangle(box, radius=radius, fill=paper)

    lw = round(34 * grid_scale)
    x0c = y0c = grid_scaled(298)
    x1c = y1c = grid_scaled(726)
    cx = cy = 512
    outer_l, outer_t = x0c - lw // 2, y0c - lw // 2
    outer_r, outer_b = x1c + (lw - 1) // 2, y1c + (lw - 1) // 2
    inner_l, inner_t = outer_l + lw, outer_t + lw
    inner_r, inner_b = outer_r - lw, outer_b - lw
    r_out = round(52 * grid_scale)
    r_in = max(0, r_out - lw)

    # Solid nested rounded rectangles form a uniform ring (no stroke-corner stubs).
    d.rounded_rectangle((outer_l, outer_t, outer_r, outer_b), radius=r_out, fill=ink)
    inner_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(inner_mask).rounded_rectangle(
        (inner_l, inner_t, inner_r, inner_b), radius=r_in, fill=255
    )
    img.paste(Image.new("RGBA", (S, S), paper), (0, 0), inner_mask)
    quad = Image.new("L", (S, S), 0)
    ImageDraw.Draw(quad).rectangle((0, 0, cx, cy), fill=255)
    blue_mask = ImageChops.multiply(inner_mask, quad)
    img.paste(Image.new("RGBA", (S, S), blue), (0, 0), blue_mask)
    d = ImageDraw.Draw(img)
    half = lw // 2
    d.rectangle((cx - half, inner_t - 4, cx + (lw - 1) // 2, inner_b + 4), fill=ink)
    d.rectangle((inner_l - 4, cy - half, inner_r + 4, cy + (lw - 1) // 2), fill=ink)
    return add_macos_shadow(img) if shadow else img


def main() -> int:
    assets = ROOT / "assets"
    mac = draw_icon(MAC_MARGIN, shadow=True, inner_zoom=1.25)
    windows = draw_icon(WINDOWS_MARGIN, radius_base=140, inner_zoom=1.15, border=True)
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
