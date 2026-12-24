#!/usr/bin/env python3
"""Generate the padded macOS-friendly app icon (824px tile on a 1024px canvas)."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
S = 1024
MARGIN = 100  # macOS Big Sur icon grid: 824px body inside 1024px canvas
TILE = S - MARGIN * 2
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
ink = (18, 23, 25, 255)
paper = (247, 243, 234, 255)
blue = (37, 79, 216, 255)
d.rounded_rectangle((MARGIN, MARGIN, S - MARGIN, S - MARGIN), radius=186, fill=ink)

lw = 34
x0 = y0 = 298
x1 = y1 = 726
cx = cy = 512
d.rounded_rectangle((x0, y0, x1, y1), radius=30, outline=paper, width=lw)
d.rectangle((cx - lw // 2, y0 + lw - 4, cx + lw // 2 - 1, y1 - lw + 4), fill=paper)
d.rectangle((x0 + lw - 4, cy - lw // 2, x1 - lw + 4, cy + lw // 2 - 1), fill=paper)
# Top-left cell: cobalt square sitting in the frame corner
cell = 150
gap = 8
left = cx - lw // 2 - gap - cell
top = cy - lw // 2 - gap - cell
d.rounded_rectangle((left, top, left + cell, top + cell), radius=14, fill=blue)

assets = ROOT / "assets"
img.save(assets / "app_icon.png")
img.resize((512, 512), Image.Resampling.LANCZOS).save(assets / "app_icon_512.png")
img.resize((256, 256), Image.Resampling.LANCZOS).save(assets / "app_icon_256.png")
print("icon written")
