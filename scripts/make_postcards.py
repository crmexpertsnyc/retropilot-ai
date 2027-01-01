"""Draws the pictures after the levels of CRM Quest: Pipeline Run and puts them into its design. Original, made for RetroPilot.

    PYTHONPATH=backend python scripts/make_postcards.py [--sheet FOLDER]

A C64 picture of this kind has one color for each 8 by 8 dots on black, so everything here stands on that grid.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw

from app.gamestudio import picture
from app.gamestudio.engines.platformer.pack import page
from app.ultimate.streams import PALETTE

GAME = Path(__file__).parents[1] / "backend/app/gamestudio/engines/platformer/example-super-crm-brothers.json"
W, H = 304, 136
WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE, BROWN, PINK, GREY, LIGHT, SKY = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 14


class Pen:
    """Everything in cells of 8 dots, except where it says dots."""

    def __init__(self) -> None:
        self.img = Image.new("RGB", (W, H))
        self.d = ImageDraw.Draw(self.img)

    def box(self, x: float, y: float, w: float, h: float, c: int) -> None:
        self.d.rectangle((x * 8, y * 8, (x + w) * 8 - 1, (y + h) * 8 - 1), fill=PALETTE[c])

    def dot(self, x: int, y: int, c: int, w: int = 1, h: int = 1) -> None:
        self.d.rectangle((x, y, x + w - 1, y + h - 1), fill=PALETTE[c])

    def shape(self, points: list[tuple[int, int]], c: int) -> None:
        self.d.polygon(points, fill=PALETTE[c])

    def round(self, x: int, y: int, r: int, c: int) -> None:
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=PALETTE[c])

    def stars(self, n: int, below: int, seed: int = 5) -> None:
        for i in range(n):
            x, y = (i * 61 + seed * 17) % W, (i * i * 7 + seed * 11) % below
            if self.img.getpixel((x, y)) == (0, 0, 0):
                self.dot(x // 8 * 8 + 3, y // 8 * 8 + 4, WHITE if i % 3 else CYAN)

    def tower(self, x: int, top: int, w: int, c: int, bottom: int = 17, lit: int = 3) -> None:
        """A house with dark windows, a few of them larger."""
        self.box(x, top, w, bottom - top, c)
        for cy in range(top, bottom):
            for cx in range(x, x + w):
                for wx, wy in ((1, 2), (5, 2), (1, 6), (5, 6)):
                    if (cx * 5 + cy * 3) % lit:
                        self.dot(cx * 8 + wx, cy * 8 + wy - 1, 0, 2, 2)


def ferry() -> Pen:
    p = Pen()
    for x, top, w, c in (
        (20, 7, 2, GREY),
        (22, 4, 3, LIGHT),
        (25, 8, 2, GREY),
        (27, 5, 2, SKY),
        (29, 2, 3, LIGHT),
        (32, 6, 3, GREY),
        (35, 8, 3, SKY),
    ):
        p.tower(x, top, w, c, 12)
    p.dot(30 * 8 + 3, 4, LIGHT, 2, 12)
    # the statue on her island
    p.shape([(40, 96), (72, 96), (68, 80), (44, 80)], GREY)
    p.shape([(48, 80), (64, 80), (61, 48), (51, 48)], GREEN)
    p.round(56, 43, 5, GREEN)
    for x in (48, 52, 56, 60, 64):
        p.d.line((56, 42, x, 33), fill=PALETTE[GREEN])
    p.d.line((61, 54, 70, 26), fill=PALETTE[GREEN], width=3)
    p.box(8.5, 2, 1, 1, YELLOW)
    # the boat
    p.shape([(88, 96), (264, 96), (248, 119), (104, 119)], ORANGE)
    p.box(13, 10, 18, 2, ORANGE)
    p.box(16, 8, 12, 2, ORANGE)
    p.box(20, 6, 3, 2, YELLOW)
    p.dot(160, 52, BLUE, 24, 4)
    for x in range(14, 30):
        p.dot(x * 8 + 1, 84, 0, 5, 6)
    for x in range(17, 27):
        p.dot(x * 8 + 1, 68, 0, 5, 5)
    p.dot(104, 103, 0, 144, 2)
    for y in (15, 16):
        for x in range(38):
            p.shape([(x * 8, y * 8 + 7), (x * 8 + 4, y * 8 + 1), (x * 8 + 7, y * 8 + 7)], BLUE if y == 16 or x % 3 else SKY)
    p.round(28, 20, 9, YELLOW)
    p.stars(34, 60)
    return p


def avenue() -> Pen:
    p = Pen()
    for x, top, w, c in ((0, 2, 7, BROWN), (7, 4, 8, GREY), (15, 1, 8, BROWN), (23, 3, 7, GREY), (30, 2, 8, BROWN)):
        p.tower(x, top, w, c, 9, 4)
    for i, (x, w, c) in enumerate(((0, 12, RED), (13, 12, GREEN), (26, 12, CYAN))):
        p.box(x, 8, w, 2, c)
        for s in range(x, x + w):  # an awning in stripes, with a wavy edge
            p.box(s, 10, 1, 1, WHITE if (s - x) % 2 else c)
            p.dot(s * 8, 86, 0, 1, 2)
            p.dot(s * 8 + 7, 86, 0, 1, 2)
        p.box(x + 1, 11, 6, 4, YELLOW)
        p.dot((x + 4) * 8, 88, 0, 1, 32)
        for k in range(5):  # goods in the window
            h = 6 + (k * 7 + i * 5) % 12
            p.dot((x + 1) * 8 + 3 + k * 9, 119 - h, 0, 6, h)
        p.box(x + 8, 11, 3, 4, BROWN)
        p.dot((x + 10) * 8, 104, 0, 3, 3)
        for k in range(5):  # five stars on the board
            cx, cy = (x + 2) * 8 + 12 + k * 14, 72
            p.shape(
                [
                    (cx, cy - 6),
                    (cx + 2, cy - 2),
                    (cx + 6, cy - 2),
                    (cx + 3, cy + 1),
                    (cx + 4, cy + 5),
                    (cx, cy + 3),
                    (cx - 4, cy + 5),
                    (cx - 3, cy + 1),
                    (cx - 6, cy - 2),
                    (cx - 2, cy - 2),
                ],
                0,
            )
    p.box(0, 15, 38, 1, LIGHT)
    for x in range(0, 38, 2):
        p.dot(x * 8, 120, 0, 1, 8)
    p.box(0, 16, 38, 1, GREY)
    for x in range(1, 38, 4):
        p.dot(x * 8, 131, 0, 16, 2)
    return p


def mine() -> Pen:
    p = Pen()
    for x in range(38):  # the roof and the ground, broken stone
        top, low = (10, 18, 13, 26, 9, 15, 30, 12)[x * 5 % 8], (8, 12, 9, 14, 10, 8)[x * 7 % 6]
        p.shape([(x * 8, 0), (x * 8 + 7, 0), (x * 8 + 6, top), (x * 8 + 1, top - 5)], BROWN)
        p.dot(x * 8, 128 - low + 8, BROWN, 8, low)
        p.dot(x * 8 + x * 3 % 7, 131, 0, 2, 1)
    for x, y, r, c in (
        (40, 118, 34, CYAN),
        (62, 118, 22, PURPLE),
        (20, 118, 18, SKY),
        (246, 118, 40, PURPLE),
        (272, 118, 26, CYAN),
        (224, 118, 18, PINK),
    ):
        w = r // 3
        p.shape([(x - w, y), (x - w, y - r + w), (x, y - r), (x + w, y - r + w), (x + w, y)], c)
        p.d.line((x, y - r + 3, x, y), fill=0)
        p.d.line((x, y - r + w, x + w - 2, y - r + w + 2), fill=0)
    # two lines of support, a lamp, and the cart with the cards
    for x in (12, 26):
        p.box(x, 3, 1, 12, ORANGE)
    p.box(11, 3, 17, 1, ORANGE)
    p.dot(155, 32, LIGHT, 2, 10)
    p.round(156, 46, 5, YELLOW)
    for i in range(7):
        x, y = 116 + i * 11, 70 - (0, 9, 4, 13, 6, 10, 2)[i]
        p.dot(x, y, YELLOW if i % 2 else WHITE, 12, 26)
        p.dot(x + 2, y + 4, 0, 8, 1)
        p.dot(x + 2, y + 7, 0, 5, 1)
    p.shape([(108, 80), (203, 80), (192, 111), (119, 111)], LIGHT)
    p.dot(112, 86, 0, 88, 2)
    for x in (134, 176):
        p.round(x, 113, 6, GREY)
        p.round(x, 113, 2, 0)
    p.box(0, 15, 38, 0.25, GREY)
    return p


def heights() -> Pen:
    p = Pen()
    p.round(240, 30, 19, YELLOW)
    p.round(232, 25, 15, 0)
    for i, x in enumerate(range(0, 38, 3)):
        p.tower(x, (11, 13, 10, 12, 9, 13, 14, 12, 10, 13, 11, 12, 10)[i], 3, (SKY, GREY, BLUE)[i % 3], lit=3)
    # the tallest one
    p.tower(14, 9, 10, LIGHT, lit=5)
    p.tower(15, 5, 8, LIGHT, 9, 5)
    p.tower(17, 3, 4, LIGHT, 5, 5)
    p.shape([(144, 24), (159, 24), (154, 14), (149, 14)], CYAN)
    p.dot(151, 1, CYAN, 2, 14)
    p.box(18, 14, 2, 3, YELLOW)
    p.dot(151, 112, 0, 2, 24)
    # a chart that goes up, in lights
    last = None
    for i, y in enumerate((88, 76, 80, 60, 64, 44)):
        at = (28 + i * 16, y)
        if last:
            p.d.line((*last, *at), fill=PALETTE[GREEN], width=3)
        last = at
    p.shape([(100, 48), (118, 30), (118, 46)], GREEN)
    for x, y in ((170, 20), (216, 64), (256, 62)):
        for k, r in ((0, 5), (9, 8), (20, 6)):
            p.round(x + 20 + k, y, r, WHITE)
        p.dot(x + 14, y + 3, 0, 36, 8)
    p.stars(40, 70, 3)
    return p


def fortress() -> Pen:
    p = Pen()
    for x, y, c in (
        (40, 28, YELLOW),
        (262, 24, PINK),
        (96, 18, CYAN),
        (212, 40, GREEN),
        (22, 66, PINK),
        (286, 62, YELLOW),
    ):  # fireworks
        for dx, dy in ((0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)):
            p.d.line((x + dx * 5, y + dy * 5, x + dx * 14, y + dy * 14), fill=PALETTE[c], width=2)
            p.dot(x + dx * 18, y + dy * 18, c, 2, 2)
    for x, top, w in ((8, 7, 4), (26, 7, 4), (12, 10, 14)):  # walls with teeth
        p.box(x, top, w, 17 - top, GREY)
        for k in range(x, x + w):
            p.dot(k * 8 + 5, top * 8, 0, 3, 5)
        for cy in range(top + 1, 17):
            p.dot(x * 8, cy * 8 + 3, 0, w * 8, 1)
            for cx in range(x, x + w):
                p.dot(cx * 8 + cy % 2 * 4, cy * 8 + 4, 0, 1, 7)
    for x in (9, 27):
        p.dot(x * 8 + 5, 72, 0, 6, 14)
    p.shape([(136, 136), (136, 112), (152, 98), (167, 112), (167, 136)], YELLOW)
    p.dot(151, 104, 0, 1, 32)
    # the flag of the city on the keep, and a crown that fell down
    p.dot(151, 30, LIGHT, 2, 50)
    p.box(19, 4, 7, 3, GREEN)
    for i in range(3):
        p.dot(165 + i * 12, 50 - i * 7, 0, 7, 5 + i * 7 - 3)
    p.shape([(32, 135), (28, 118), (36, 125), (41, 114), (46, 125), (54, 118), (50, 135)], YELLOW)
    p.dot(33, 129, 0, 16, 1)
    p.stars(30, 60, 8)
    return p


def text(pen: Pen) -> str:
    """Dot for dot, without the scaling that a photo or a logo needs: each cell takes the color that most of its dots have."""
    colors, shapes = bytearray(), []
    for cy in range(H // 8):
        for cx in range(W // 8):
            dots = [pen.img.getpixel((cx * 8 + x, cy * 8 + y)) for y in range(8) for x in range(8)]
            seen = Counter(d for d in dots if d != PALETTE[0])
            colors.append(PALETTE.index(seen.most_common(1)[0][0]) if seen else 0)
            shapes.append(bytes(sum((dots[r * 8 + b] != PALETTE[0]) << (7 - b) for b in range(8)) for r in range(8)))
    made = picture.Picture(W // 8, H // 8, bytes(colors), shapes)
    return picture.read(made.text()).text()


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--sheet", type=Path, help="also save each picture as the C64 shows it here")
    sheet = args.parse_args().sheet
    raw = GAME.read_text(encoding="utf-8")
    d = json.loads(raw)
    for n, (level, draw) in enumerate(zip(d["plan"], (ferry, avenue, mine, heights, fortress), strict=True), 1):
        level["picture"] = text(draw())
        made = picture.read(level["picture"])
        print(n, level["name"], made.wide, made.tall, len(set(made.shapes)), "shapes", len(page(level["picture"])[1]), "bytes")
        if sheet:
            draw().img.save(sheet / f"card{n}-drawn.png")
            (sheet / f"card{n}.png").write_bytes(made.png(1))
    GAME.write_text(json.dumps(d, indent=len(re.match(r"\{\n( *)", raw)[1]) or None, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
