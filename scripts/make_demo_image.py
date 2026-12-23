#!/usr/bin/env python3
"""Regenerate assets/demo.png + assets/social-preview.png (needs Pillow+raqm)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
F = "/usr/share/fonts/truetype"
FONTS = {
    "latin": f"{F}/dejavu/DejaVuSans-Bold.ttf",
    "bn": f"{F}/noto/NotoSansBengali-Bold.ttf",
    "hi": f"{F}/noto/NotoSansDevanagari-Bold.ttf",
    "ur": f"{F}/noto/NotoNastaliqUrdu-Bold.ttf",
}
NAVY, BLUE, YELLOW, RED, WHITE, MUTED = (
    (2, 6, 23), (11, 92, 255), (255, 212, 0), (255, 45, 45), (255, 255, 255),
    (180, 205, 255))


def font(kind, size):
    return ImageFont.truetype(FONTS[kind], size)


def centered(d, cx, y, text, kind, size, fill):
    f = font(kind, size)
    box = d.textbbox((0, 0), text, font=f)
    d.text((cx - (box[2] - box[0]) / 2 - box[0], y), text, font=f, fill=fill)
    return box[3] - box[1]


def panel(d, x, y, w, h, title, color):
    d.rounded_rectangle([x, y, x + w, y + h], 28, fill=(10, 18, 40),
                        outline=color, width=4)
    centered(d, x + w / 2, y + 22, title, "latin", 30, color)


def build(w, h, path):
    img = Image.new("RGB", (w, h), NAVY)
    d = ImageDraw.Draw(img)
    for i in range(h):  # navy gradient
        t = i / h
        d.line([(0, i), (w, i)], fill=(2, int(6 + 30 * t), int(23 + 84 * t)))
    centered(d, w / 2, 34, "CaptionLock", "latin", 76, WHITE)
    centered(d, w / 2, 128, "AI video garbles your language. CaptionLock doesn't.",
             "latin", 34, YELLOW)
    pw, ph, py = (w - 120) // 2, h - 300, 215
    panel(d, 40, py, pw, ph, "AI VIDEO MODEL  ✗", RED)
    panel(d, 80 + pw, py, pw, ph, "CAPTIONLOCK  ✓", (0, 220, 140))
    garbled = [("bn", "এআই ভিডও আপ্নার ভষা নষট"), ("hi", "एआइ वडियो आपक भषा"),
               ("ur", "اے آئ ویڈو آپ ک زبن")]
    exact = [("bn", "এআই ভিডিও আপনার ভাষা"), ("hi", "एआई वीडियो आपकी भाषा"),
             ("ur", "اے آئی ویڈیو آپ کی زبان")]
    for i, ((gk, g), (ek, e)) in enumerate(zip(garbled, exact)):
        y = py + 92 + i * 100
        centered(d, 40 + pw / 2, y, g, gk, 40, (255, 150, 150))
        centered(d, 80 + pw + pw / 2, y, e, ek, 40, WHITE)
    centered(d, w / 2, h - 62,
             "SRT in → pixel-perfect burned captions out · local · no API key",
             "latin", 28, MUTED)
    img.save(path)
    print("wrote", path)


if __name__ == "__main__":
    (ROOT / "assets").mkdir(exist_ok=True)
    build(1280, 720, ROOT / "assets" / "demo.png")
    build(1280, 640, ROOT / "assets" / "social-preview.png")
