"""A person's own logo as C64 characters: one color for each 8 x 8 dots, on black or on white. No other program is used.

A picture travels inside the design as one text, so versions, copies and builds hold it like any other field.
"""

from __future__ import annotations

import base64
import io
import zlib
from dataclasses import dataclass

from PIL import Image, ImageDraw, ImageFilter

from app.ultimate.streams import PALETTE

WIDE, TALL = 38, 18  # most cells
SHAPES = 192  # different characters; the first 64 of the 256 are letters
MOST_BYTES, MOST_DOTS = 5_000_000, 40_000_000
MOST_TEXT = 9000


@dataclass(frozen=True)
class Picture:
    wide: int
    tall: int
    colors: bytes  # one for each cell, row by row
    shapes: list[bytes]  # 8 rows for each cell
    ground: int = 0  # 0 black, 1 white

    def text(self) -> str:
        raw = bytes((self.wide, self.tall, self.ground)) + self.colors + b"".join(self.shapes)
        return base64.b64encode(zlib.compress(raw, 9)).decode()

    def png(self, scale: int = 2) -> bytes:
        img = Image.new("RGB", (self.wide * 8, self.tall * 8), PALETTE[self.ground])
        self.draw(img, 0, 0, 1)
        out = io.BytesIO()
        img.resize((img.width * scale, img.height * scale), Image.Resampling.NEAREST).save(out, "PNG", optimize=True)
        return out.getvalue()

    def draw(self, img: Image.Image, x: int, y: int, scale: int) -> None:
        pen = ImageDraw.Draw(img)
        for i, shape in enumerate(self.shapes):
            for r, byte in enumerate(shape):
                for b in range(8):
                    if byte >> (7 - b) & 1:
                        at = (x + (i % self.wide * 8 + b) * scale, y + (i // self.wide * 8 + r) * scale)
                        pen.rectangle((*at, at[0] + scale - 1, at[1] + scale - 1), fill=PALETTE[self.colors[i]])


def read(text: str) -> Picture:
    """The picture in a design. ValueError: it is damaged, or not one of ours."""
    most = 3 + WIDE * TALL * 9
    try:
        if len(text) > MOST_TEXT:
            raise ValueError
        unpack = zlib.decompressobj()
        raw = unpack.decompress(base64.b64decode(text, validate=True), most + 1)
        wide, tall, ground = raw[:3]
        n = wide * tall
        fits = 1 <= wide <= WIDE and 1 <= tall <= TALL and len(raw) == 3 + 9 * n and unpack.eof
        if not fits or max(raw[3 : 3 + n]) > 15 or ground > 1:
            raise ValueError
    except (ValueError, zlib.error, IndexError):
        raise ValueError("This is not a picture made by the studio.") from None
    shapes = [raw[i : i + 8] for i in range(3 + n, len(raw), 8)]
    if len(set(shapes)) > SHAPES:
        raise ValueError("The picture has too many different characters.")
    return Picture(wide, tall, raw[3 : 3 + n], shapes, ground)


def _parts(rgb: tuple[int, ...]) -> tuple[float, float, float]:
    """Brightness, and twice as important: how blue and how red. So a pale blue does not become green."""
    y = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    return y, 1.7 * (rgb[2] - y) * 0.564, 1.7 * (rgb[0] - y) * 0.713


def _cut(img: Image.Image) -> Image.Image:
    """Without an even ground around it: when the four corners have one color, that color is made see-through from there."""
    corners = [(0, 0), (img.width - 1, 0), (0, img.height - 1), (img.width - 1, img.height - 1)]
    first = img.getpixel(corners[0])
    for dot in map(img.getpixel, corners):
        if dot[3] < 250 or max(abs(a - b) for a, b in zip(first, dot, strict=True)) > 12:
            return img
    for c in corners:
        if img.getpixel(c)[3]:
            ImageDraw.floodfill(img, c, (0, 0, 0, 0), thresh=60)
    # the edge was mixed with the ground: take it off too
    img.putalpha(img.getchannel("A").filter(ImageFilter.MinFilter(5 if min(img.size) > 250 else 3)))
    return img


def convert(data: bytes, white: bool = False) -> Picture:
    """An image file as a picture on black or on white."""
    if len(data) > MOST_BYTES:
        raise ValueError("The file is too large. Use a picture of at most 5 MB.")
    try:
        img = Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "GIF", "WEBP", "BMP"))
        if img.width * img.height > MOST_DOTS:
            raise ValueError("The picture has too many dots. Make it smaller first.")
        img = img.convert("RGBA")
    except (OSError, SyntaxError, Image.DecompressionBombError):
        raise ValueError("This file is not a picture. Use PNG, JPEG, GIF, WebP or BMP.") from None
    img.thumbnail((1200, 1200))
    img = _cut(img)
    box = img.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    if not box:
        raise ValueError("The picture is empty.")
    img = img.crop(box)
    ground = PALETTE[int(white)]
    flat = Image.new("RGBA", img.size, (*ground, 255))
    flat.alpha_composite(img)
    by = min(WIDE * 8 / img.width, (TALL * 8 - 7) / img.height)  # 7 rows to move it up and down in
    size = max(1, round(img.width * by)), max(1, round(img.height * by))
    small = flat.convert("RGB").resize(size, Image.Resampling.LANCZOS)
    wide = min(WIDE, -(-size[0] // 8))
    side = (wide * 8 - size[0]) // 2
    known = [_parts(c) for c in PALETTE]
    far: dict[tuple[int, ...], list[float]] = {}
    dots = {}  # how unlike each of the 16 colors a dot is
    for (x, y), rgb in zip(((x, y) for y in range(size[1]) for x in range(size[0])), small.getdata(), strict=True):
        if rgb not in far:
            here = _parts(rgb)
            far[rgb] = [sum((a - b) ** 2 for a, b in zip(here, k, strict=True)) for k in known]
        dots[x + side, y] = far[rgb]
    empty = [sum((a - b) ** 2 for a, b in zip(known[int(white)], k, strict=True)) for k in known]
    # colors change every 8 rows: of the 8 heights the one where that fits best
    tries = [_cells(dots, empty, wide, -(-(size[1] + down) // 8), down, int(white)) for down in range(8)]
    _, tall, colors, shapes = min(tries, key=lambda t: t[0])
    return Picture(wide, tall, bytes(colors), _fewer(shapes), int(white))


def _cells(
    dots: dict[tuple[int, int], list[float]], empty: list[float], wide: int, tall: int, down: int, ground: int
) -> tuple[float, int, bytearray, list[bytes]]:
    total, colors, shapes = 0.0, bytearray(), []
    for cy in range(tall):
        for cx in range(wide):
            cell = [dots.get((cx * 8 + x, cy * 8 + y - down), empty) for y in range(8) for x in range(8)]
            none = sum(d[ground] for d in cell)
            miss, color = min((sum([min(d[ground], d[c]) for d in cell]), c) for c in range(16) if c != ground)
            if none - miss < 40000:  # hardly to be seen: dust, or a thin dark line on black
                miss, color = none, 0
                shapes.append(bytes(8))
            else:
                bits = [d[color] < d[ground] for d in cell]
                shapes.append(bytes(sum(bits[r * 8 + b] << (7 - b) for b in range(8)) for r in range(8)))
            colors.append(color)
            total += miss
    return total, tall, colors, shapes


def _fewer(shapes: list[bytes]) -> list[bytes]:
    """At most SHAPES different ones: the two that look most alike become one, again and again."""
    count: dict[int, int] = {}
    for s in shapes:
        n = int.from_bytes(s, "big")
        count[n] = count.get(n, 0) + 1
    now = {n: n for n in count}
    left = sorted(count)
    while len(left) > SHAPES:
        _, a, b = min(((a ^ b).bit_count() * min(count[a], count[b]), a, b) for i, a in enumerate(left) for b in left[i + 1 :])
        keep, drop = (a, b) if count[a] >= count[b] else (b, a)
        count[keep] += count[drop]
        left.remove(drop)
        now = {k: keep if v == drop else v for k, v in now.items()}
    return [now[int.from_bytes(s, "big")].to_bytes(8, "big") for s in shapes]
