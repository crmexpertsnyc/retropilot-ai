"""Covers to choose from, made by rules from the game's own pictures: no AI, no price, and nothing that is not in the game.

A cover is a picture (a level, a room, a boss, a picture from the test, or the maker's own), a layout, and a line of text.
Everything is drawn from the same dots as the game, so the large size for a printed box is as sharp as the small one.
"""

from __future__ import annotations

import io
import re
from collections.abc import Callable
from typing import Any, NamedTuple

from PIL import Image, ImageDraw, ImageOps

from app.ultimate.streams import PALETTE

from . import assets
from .picture import MOST_BYTES, MOST_DOTS

NEAREST = Image.Resampling.NEAREST
LINE = 48  # letters of the text line
# id: name, width, height, dots of the picture for one dot of the drawing
SIZES = {
    "itch": ("itch.io", 630, 500, 1),
    "library": ("Library", 600, 800, 1),
    "box": ("Printed box, 6 x 8 inches at 300 dpi", 1800, 2400, 3),
}
LAYOUTS = {"classic": "Title on top", "poster": "Poster", "box": "Game box", "strip": "Three pictures"}


class Picture(NamedTuple):
    id: str
    name: str
    words: str
    draw: Callable[[], Image.Image]


def pictures(studio: Any, spec: Any) -> list[Picture]:
    """What the engine can show of this game. The space for the title above the picture is cut off."""

    def cut(s: Any) -> Image.Image:
        img = s.draw().img
        return img.crop((0, s.top, img.width, img.height))

    return [Picture(s.id, s.name, s.words, lambda s=s: cut(s)) for s in studio.scenes(spec)]


def _paper(img: Image.Image) -> Image.Image:
    return img.convert("RGB")


def own_picture(data: bytes) -> bytes:
    """A picture file of the maker, checked and stored as a PNG without anything else that was in the file."""
    if len(data) > MOST_BYTES:
        raise ValueError("The file is too large. Use a picture of at most 5 MB.")
    try:
        img = Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "GIF", "WEBP", "BMP"))
        if img.width * img.height > MOST_DOTS:
            raise ValueError("The picture has too many dots. Make it smaller first.")
        img = ImageOps.exif_transpose(img).convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("This file is not a picture. Use PNG, JPEG, GIF, WebP or BMP.") from None
    if min(img.size) < 100:
        raise ValueError("The picture is too small. It needs at least 100 dots on each side.")
    img.thumbnail((2400, 2400))
    flat = Image.new("RGB", img.size, (0, 0, 0))
    flat.paste(img, mask=img.getchannel("A"))
    out = io.BytesIO()
    flat.save(out, "PNG", optimize=True)
    return out.getvalue()


def letters(img: Image.Image, text: str, middle: int, top: int, wide: int, most: int, color: int, shadow: bool = True) -> int:
    """The text in the C64 letters of the games, as large as fits into ``wide``. Gives back how high it is."""
    text = " ".join(assets.clean(text).split())
    if not text:
        return 0
    unit = max(1, min(most, wide // (6 * len(text))))
    draw, left = ImageDraw.Draw(img), middle - (6 * len(text) - 1) * unit // 2
    for off, shade in ((unit, PALETTE[0]), (0, PALETTE[color])) if shadow else ((0, PALETTE[color]),):
        for i, letter in enumerate(text):
            for r, five in enumerate(assets.rows(letter)):
                for n in range(5):
                    if five >> (4 - n) & 1:
                        x, y = left + (i * 6 + n) * unit + off, top + r * unit + off
                        draw.rectangle((x, y, x + unit - 1, y + unit - 1), fill=shade)
    return 7 * unit


def title(img: Image.Image, text: str, colors: tuple[int, ...], middle: int, top: int, wide: int) -> int:
    """The title of the game as its title page shows it: 256 x 32 dots with stripes. Gives back how high it is."""
    bits = assets.logo(text)
    mask = Image.new("1", (256, 32))
    mask.putdata([bits[(y // 8 * 32 + x // 8) * 8 + y % 8] >> (7 - x % 8) & 1 for y in range(32) for x in range(256)])
    box = mask.getbbox() or (0, 0, 256, 32)
    unit = max(1, min(4, wide // (box[2] - box[0])))
    size = ((box[2] - box[0]) * unit, 32 * unit * 3 // 2)
    shape = mask.crop((box[0], 0, box[2], 32)).resize(size, NEAREST)
    fill = Image.new("RGB", size)
    paint = ImageDraw.Draw(fill)
    for n, color in enumerate(colors):
        paint.rectangle((0, size[1] * n // len(colors), size[0], size[1] * (n + 1) // len(colors)), fill=PALETTE[color])
    left = middle - size[0] // 2
    img.paste(PALETTE[0], (left + 3, top + 3), shape)
    img.paste(fill, (left, top), shape)
    return size[1]


def fit(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """The picture over the whole area, cut at the sides where it has to be. Its dots stay sharp."""
    by = max(size[0] / img.width, size[1] / img.height)
    big = img.resize((max(size[0], round(img.width * by)), max(size[1], round(img.height * by))), NEAREST)
    x, y = (big.width - size[0]) // 2, (big.height - size[1]) // 2
    return big.crop((x, y, x + size[0], y + size[1]))


def dither(img: Image.Image, top: int, bottom: int) -> None:
    """Black that grows downwards from ``top`` and is full at ``bottom``, in dots like on the machine."""
    order = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    draw = ImageDraw.Draw(img)
    for y in range(top, img.height, 3):
        full = min(16, (y - top) * 17 // max(1, bottom - top))
        if full == 16:
            draw.rectangle((0, y, img.width, img.height), fill=PALETTE[0])
            return
        for x in range(0, img.width, 3):
            if order[y // 3 % 4][x // 3 % 4] < full:
                draw.rectangle((x, y, x + 2, y + 2), fill=PALETTE[0])


def make(name: str, line: str, colors: tuple[int, ...], shown: list[Image.Image], layout: str, size: str) -> bytes:
    """A cover as a PNG. ``shown``: the picture, and for the strip up to two more."""
    _, width, height, by = SIZES[size]
    w, h = width // by, height // by
    img = Image.new("RGB", (w, h), PALETTE[0])
    draw, first = ImageDraw.Draw(img), _paper(shown[0])
    ink = colors[-1]
    if layout == "poster":
        low = h - 200 if w > h else h - 230  # where the title begins
        img.paste(fit(first, (w, low + 80)), (0, 0))
        dither(img, low - 110, low + 14)
        y = low
        y += title(img, name, colors, w // 2, y, w - 60) + 18
        letters(img, line, w // 2, y, w - 60, 3, ink)
    elif layout == "box":
        draw.rectangle((0, 0, w, h), fill=PALETTE[colors[0]])
        for n, color in enumerate(colors):  # stripes across a corner of the box
            a, b = 150 - n * 26, 124 - n * 26
            draw.polygon([(w - a, 0), (w - b, 0), (w, b), (w, a)], fill=PALETTE[color])
        draw.rectangle((22, 22, w - 23, h - 23), fill=PALETTE[0], outline=PALETTE[ink], width=4)
        y = 40 + title(img, name, colors, w // 2, 40, w - 90) + 14
        low = h - 82
        draw.rectangle((40, y, w - 41, low), fill=PALETTE[ink])
        img.paste(fit(first, (w - 90, low - y - 9)), (45, y + 5))
        letters(img, line, w // 2, low + 12, w - 90, 2, ink)
        letters(img, "FOR THE COMMODORE 64", w // 2, h - 44, w - 90, 1, 15, shadow=False)
    elif layout == "strip":
        y = 24 + title(img, name, colors, w // 2, 24, w - 50) + 16
        low, n = h - (46 if line.strip() else 18), len(shown)
        tall, across = low - y, w - 36
        for i, pic in enumerate(shown):
            if w > h:
                a, b = 18 + across * i // n, 18 + across * (i + 1) // n
                area = (a, y, b - (8 if i < n - 1 else 0), low)
            else:
                area = (18, y + tall * i // n, w - 18, y + tall * (i + 1) // n - (8 if i < n - 1 else 0))
            draw.rectangle((area[0], area[1], area[2] - 1, area[3] - 1), fill=PALETTE[colors[-2]])
            img.paste(fit(_paper(pic), (area[2] - area[0] - 8, area[3] - area[1] - 8)), (area[0] + 4, area[1] + 4))
        letters(img, line, w // 2, h - 32, w - 40, 2, ink)
    else:
        y = 26 + title(img, name, colors, w // 2, 26, w - 50) + 18
        low = h - (44 if line.strip() else 0)
        img.paste(fit(first, (w, low - y)), (0, y))
        letters(img, line, w // 2, h - 30, w - 40, 2, ink)
    if by > 1:
        img = img.resize((width, height), NEAREST)
    out = io.BytesIO()
    img.save(out, "PNG", optimize=True, **({"dpi": (300, 300)} if size == "box" else {}))
    return out.getvalue()


# words that say nothing about a picture
SMALL = frozenset({"and", "are", "for", "from", "has", "into", "the", "this", "with", "you", "your", "game", "level"})


def _words(text: str) -> set[str]:
    return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", text.lower())} - SMALL


def ranked(shown: list[Picture], about: str) -> list[Picture]:
    """The pictures that show what the description speaks of come first; otherwise the order of the game."""
    wanted = _words(about)
    return sorted(shown, key=lambda p: -len(wanted & _words(f"{p.name} {p.words}")))


def suggest(shown: list[Picture], about: str, lines: list[str]) -> list[dict[str, str]]:
    """Up to eight covers that differ, the best first."""
    best, line = ranked(shown, about), lines[0] if lines else ""
    plan = [("classic", 0), ("poster", 0), ("box", 0), *([("strip", 0)] if len(best) > 1 else [])]
    plan += [("poster", 1), ("box", 1), ("classic", 1), ("poster", 2)]
    return [{"picture": best[n].id, "layout": layout, "line": line} for layout, n in plan if n < len(best)]
