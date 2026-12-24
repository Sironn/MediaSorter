#!/usr/bin/env python3
"""Author the artwork used by the welcome contact sheet and the app icon."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageChops

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DEMO = ASSETS / "demo"
DEMO.mkdir(parents=True, exist_ok=True)
W, H = 640, 480


def vgrad(top, bottom, w=W, h=H):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def grain(img, sigma=9, amount=0.35):
    noise = Image.effect_noise(img.size, sigma).convert("RGB")
    lifted = ImageChops.add(img, noise, 1.0, -128)
    return Image.blend(img, lifted, amount)


def save(img, name, quality=88):
    img = img.filter(ImageFilter.GaussianBlur(0.35))
    img.save(DEMO / name, "JPEG", quality=quality, optimize=True)


def overlay(base, layer):
    return Image.alpha_composite(base.convert("RGBA"), layer).convert("RGB")


def coast():
    img = vgrad((238, 183, 128), (88, 132, 186), h=292).resize((W, H))
    d = ImageDraw.Draw(img)
    # sky wash + sun
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    sd.ellipse((386, 108, 526, 248), fill=(255, 232, 195, 235))
    sun = sun.filter(ImageFilter.GaussianBlur(2))
    img = overlay(img, sun)
    d = ImageDraw.Draw(img)
    # sea
    for y in range(292, H):
        t = (y - 292) / (H - 292)
        c = (int(32 + 24 * t), int(79 + 32 * t), int(128 + 34 * t))
        d.line((0, y, W, y), fill=c)
    # sun reflection
    for i, y in enumerate(range(302, H, 10)):
        wdt = 18 + i * 9
        d.rounded_rectangle((456 - wdt, y, 456 + wdt, y + 3), radius=1, fill=(247, 206, 159))
    # distant headland
    d.polygon([(0, 292), (118, 250), (206, 268), (290, 292)], fill=(30, 51, 74))
    # foreground rocks
    d.polygon([(0, 480), (0, 388), (74, 372), (156, 412), (214, 480)], fill=(13, 22, 31))
    d.polygon([(474, 480), (520, 432), (582, 448), (640, 418), (640, 480)], fill=(16, 27, 37))
    # tiny birds
    for bx, by in ((250, 118), (278, 96), (304, 126)):
        d.arc((bx - 10, by - 7, bx, by + 6), 200, 340, fill=(39, 49, 61), width=2)
        d.arc((bx, by - 7, bx + 10, by + 6), 200, 340, fill=(39, 49, 61), width=2)
    return grain(img, 8, 0.3)


def arches():
    img = Image.new("RGB", (W, H), (224, 190, 154))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 0), (300, 0), (150, H), (0, H)], fill=(239, 212, 180))
    d.rectangle((0, 390, W, H), fill=(176, 139, 108))
    # big arched opening
    d.rectangle((300, 230, 560, 420), fill=(28, 47, 82))
    d.ellipse((300, 84, 560, 344), fill=(28, 47, 82))
    d.rectangle((300, 240, 560, 420), fill=(26, 45, 79))
    # inner sky through arch
    d.rectangle((336, 250, 524, 420), fill=(92, 130, 184))
    d.ellipse((336, 140, 524, 328), fill=(92, 130, 184))
    d.rectangle((336, 270, 524, 420), fill=(92, 130, 184))
    d.ellipse((424, 198, 500, 274), fill=(247, 215, 166))
    # low wall inside
    d.rectangle((336, 374, 524, 420), fill=(60, 88, 132))
    # fountain curve
    d.arc((18, 250, 260, 520), 250, 355, fill=(155, 112, 80), width=18)
    # light shaft
    shaft = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shaft).polygon([(0, 0), (230, 0), (60, H), (0, H)], fill=(255, 226, 190, 60))
    img = overlay(img, shaft)
    return grain(img, 7, 0.28)


def citrus():
    img = vgrad((30, 78, 82), (18, 54, 61))
    d = ImageDraw.Draw(img)
    # table edge
    d.rectangle((0, 334, W, H), fill=(184, 173, 148))
    d.rectangle((0, 334, W, 348), fill=(206, 193, 164))
    # shadows
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((88, 330, 570, 430), fill=(18, 27, 26, 150))
    shadow = shadow.filter(ImageFilter.GaussianBlur(16))
    img = overlay(img, shadow)
    d = ImageDraw.Draw(img)
    # bowl
    d.ellipse((168, 262, 522, 352), fill=(224, 203, 168))
    d.pieslice((168, 182, 522, 352), 0, 180, fill=(238, 223, 194))
    d.ellipse((168, 182, 522, 292), fill=(212, 190, 156))
    # oranges
    for cx, cy, r, col in [
        (284, 228, 68, (236, 134, 43)),
        (378, 206, 62, (244, 156, 54)),
        (434, 252, 52, (225, 118, 38)),
        (330, 272, 48, (247, 174, 64)),
    ]:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
        d.ellipse((cx - r + 12, cy - r + 8, cx - r + 44, cy - r + 30), fill=(252, 196, 110))
    # leaves
    d.ellipse((354, 116, 430, 160), fill=(55, 112, 82))
    d.ellipse((392, 138, 474, 176), fill=(38, 91, 68))
    # cut orange
    d.ellipse((438, 320, 544, 420), fill=(240, 144, 48))
    d.ellipse((454, 335, 528, 404), fill=(252, 196, 112))
    for ang in range(0, 360, 45):
        x = 491 + 34 * math.cos(math.radians(ang))
        y = 369 + 31 * math.sin(math.radians(ang))
        d.line((491, 369, x, y), fill=(247, 166, 74), width=3)
    return grain(img, 8, 0.3)


def portrait():
    img = vgrad((225, 166, 132), (176, 112, 97))
    d = ImageDraw.Draw(img)
    # backdrop disc
    d.ellipse((150, 20, 560, 430), fill=(206, 134, 107))
    # neck and shoulders
    d.rounded_rectangle((300, 280, 404, 480), radius=34, fill=(63, 42, 35))
    d.ellipse((120, 364, 620, 660), fill=(31, 44, 58))
    # head
    d.ellipse((238, 70, 470, 356), fill=(74, 47, 37))
    # hair mass
    d.ellipse((212, 54, 432, 288), fill=(26, 27, 31))
    d.ellipse((328, 96, 520, 348), fill=(26, 27, 31))
    # face plane
    d.ellipse((286, 132, 458, 340), fill=(168, 104, 79))
    # rim light
    d.arc((212, 54, 432, 288), 112, 214, fill=(232, 174, 126), width=7)
    # eye
    d.ellipse((352, 196, 398, 214), fill=(35, 27, 26))
    d.ellipse((376, 188, 412, 212), fill=(33, 26, 25))
    d.arc((342, 146, 424, 206), 196, 338, fill=(29, 25, 25), width=6)
    # earring
    d.ellipse((445, 252, 465, 272), fill=(243, 203, 128))
    return grain(img, 8, 0.32)


def city():
    img = vgrad((14, 24, 46), (68, 108, 156))
    d = ImageDraw.Draw(img)
    # moon
    d.ellipse((452, 74, 528, 150), fill=(244, 228, 194))
    # stars
    rng = random.Random(4)
    for _ in range(46):
        x, y = rng.randrange(20, W - 20), rng.randrange(20, 230)
        d.point((x, y), fill=(220, 226, 230))
    # skyline
    buildings = [
        (0, 286, 96, 480, (13, 25, 43)),
        (88, 236, 182, 480, (19, 34, 55)),
        (170, 306, 256, 480, (15, 28, 47)),
        (244, 190, 344, 480, (23, 41, 66)),
        (332, 272, 418, 480, (13, 26, 44)),
        (406, 222, 512, 480, (20, 36, 59)),
        (500, 300, 590, 480, (14, 27, 45)),
        (580, 256, 640, 480, (21, 38, 61)),
    ]
    for x0, y0, x1, y1, col in buildings:
        d.rectangle((x0, y0, x1, y1), fill=col)
        # roof details
        d.rectangle(((x0 + x1) // 2 - 3, y0 - 22, (x0 + x1) // 2 + 3, y0), fill=col)
    # windows
    for x0, y0, x1, y1, col in buildings:
        for wy in range(y0 + 18, min(y1, 450), 22):
            for wx in range(x0 + 12, x1 - 8, 18):
                if rng.random() < 0.38:
                    warm = rng.random() < 0.72
                    c = (246, 206, 132) if warm else (178, 206, 226)
                    d.rectangle((wx, wy, wx + 7, wy + 10), fill=c)
    # street glow
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((120, 410, 560, 600), fill=(245, 178, 100, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(38))
    img = overlay(img, glow)
    return grain(img, 8, 0.3)


def road():
    img = vgrad((244, 194, 140), (112, 128, 170), h=280).resize((W, H))
    d = ImageDraw.Draw(img)
    d.ellipse((430, 150, 512, 232), fill=(253, 228, 184))
    # mountains
    d.polygon([(0, 294), (110, 210), (218, 272), (332, 198), (430, 280), (540, 226), (640, 284), (640, 480), (0, 480)], fill=(53, 69, 98))
    d.polygon([(0, 330), (160, 270), (288, 318), (432, 276), (640, 324), (640, 480), (0, 480)], fill=(42, 67, 64))
    # road
    d.polygon([(270, 480), (312, 320), (340, 320), (404, 480)], fill=(50, 53, 66))
    for y0, y1, w in [(330, 342, 3), (352, 368, 5), (382, 404, 8), (426, 460, 13)]:
        d.polygon([(328 - w / 2, y0), (330 + w / 2, y0), (332 + w, y1), (330 - w, y1)], fill=(236, 220, 184))
    # roadside posts
    for x, y, hgt in ((296, 338, 24), (276, 392, 38), (250, 464, 56)):
        d.rectangle((x - 2, y - hgt, x + 2, y), fill=(34, 38, 48))
    return grain(img, 8, 0.3)
if __name__ == "__main__":
    save(coast(), "coast.jpg")
    save(arches(), "arches.jpg")
    save(citrus(), "citrus.jpg")
    save(portrait(), "portrait.jpg")
    save(city(), "city.jpg")
    save(road(), "road.jpg")
    print("demo art written to", DEMO)
