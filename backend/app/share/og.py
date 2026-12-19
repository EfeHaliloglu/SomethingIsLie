"""Open Graph paylaşım görseli (1200×630 PNG).

Görselde hiçbir bilgi metni, kart içeriği ya da yalanın yeri yer almaz: yalnızca dosya numarası,
tarih ve (açılıştan sonra) puan ile kalibrasyon notu.
"""

import io
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[1] / "assets" / "fonts"
W, H = 1200, 630
PAPER = (244, 239, 228)
CARD = (250, 247, 240)
GRID_FINE = (236, 222, 214)
GRID_BOLD = (226, 196, 186)
INK = (28, 26, 23)
MUTED = (104, 98, 90)
RED = (190, 36, 36)


TEXT = {
    "tr": {
        "brand": "GÜNÜN YALANI",
        "file": "Dosya #{n}",
        "points": "puan",
        "grade": "· kalibrasyon {g}",
        "question": "Biri yalan. Hangisi?",
        "sealed": "MÜHÜRLENDİ",
        "footer": "Beş ifade. Biri yalan. Her sabah yenisi.",
        "date": "%d.%m.%Y",
    },
    "en": {
        "brand": "LIE OF THE DAY",
        "file": "File #{n}",
        "points": "points",
        "grade": "· calibration {g}",
        "question": "One is a lie. Which?",
        "sealed": "SEALED",
        "footer": "Five statements. One lie. A new file every morning.",
        "date": "%Y-%m-%d",
    },
}


@dataclass(frozen=True)
class ShareCard:
    number: int
    day: date
    score: float | None
    grade: str | None
    lang: str = "tr"


@lru_cache(maxsize=16)
def _serif(size: int, weight: int = 600) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(FONTS / "Fraunces.ttf"), size)
    wanted = {b"Optical Size": 72.0, b"Weight": float(weight), b"Softness": 0.0, b"Wonky": 0.0}
    values: list[float] = []
    for axis in font.get_variation_axes():
        lo, hi = float(axis["minimum"] or 0), float(axis["maximum"] or 0)
        v = wanted.get(axis["name"], float(axis["default"] or lo))
        values.append(max(lo, min(hi, v)))
    font.set_variation_by_axes(values)
    return font


@lru_cache(maxsize=8)
def _mono(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "IBMPlexMono-SemiBold.ttf" if bold else "IBMPlexMono-Regular.ttf"
    return ImageFont.truetype(str(FONTS / name), size)


def _grid(draw: ImageDraw.ImageDraw) -> None:
    for x in range(0, W, 12):
        draw.line([(x, 0), (x, H)], fill=GRID_BOLD if x % 120 == 0 else GRID_FINE, width=1)
    for y in range(0, H, 12):
        draw.line([(0, y), (W, y)], fill=GRID_BOLD if y % 120 == 0 else GRID_FINE, width=1)


def _stamp(text: str) -> Image.Image:
    font = _serif(50, 800)
    left, top, right, bottom = font.getbbox(text)
    pad = 24
    size = (int(right - left) + pad * 2, int(bottom - top) + pad * 2)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ink = (*RED, 230)
    d.rectangle([3, 3, img.width - 4, img.height - 4], outline=ink, width=5)
    d.rectangle([11, 11, img.width - 12, img.height - 12], outline=ink, width=2)
    d.text((pad - left, pad - top), text, font=font, fill=ink)
    return img.rotate(-6, expand=True, resample=Image.Resampling.BICUBIC)


def render(card: ShareCard) -> bytes:
    t = TEXT.get(card.lang, TEXT["tr"])
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    _grid(draw)
    draw.rectangle([70, 70, W - 70, H - 70], fill=CARD, outline=(200, 192, 180), width=2)
    draw.rectangle([70, 70, 80, H - 70], fill=RED)

    draw.text((120, 108), t["brand"], font=_mono(28, bold=True), fill=MUTED)
    draw.text((120, 150), t["file"].format(n=card.number), font=_serif(92, 700), fill=INK)
    draw.text((124, 272), card.day.strftime(t["date"]), font=_mono(30), fill=MUTED)

    if card.score is not None:
        big = _serif(150, 800)
        score = f"{card.score:.0f}"
        draw.text((116, 318), score, font=big, fill=RED)
        x = 116 + big.getlength(score) + 24
        label = _mono(36, bold=True)
        draw.text((x, 432), t["points"], font=label, fill=INK)
        if card.grade:
            gx = x + label.getlength(t["points"] + " ")
            draw.text((gx, 432), t["grade"].format(g=card.grade), font=_mono(36), fill=INK)
    else:
        draw.text((120, 380), t["question"], font=_serif(64, 600), fill=INK)
        stamp = _stamp(t["sealed"])
        img.paste(stamp, (W - stamp.width - 110, 120), stamp)

    draw.text((120, H - 116), t["footer"], font=_mono(24), fill=MUTED)
    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


@lru_cache(maxsize=256)
def render_cached(card: ShareCard) -> bytes:
    return render(card)
