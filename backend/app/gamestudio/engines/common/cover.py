"""Cover art from a game's own sprites and title. 630 x 500 is the size itch.io asks for."""

from __future__ import annotations

import io
from collections.abc import Callable
from typing import NamedTuple

from PIL import Image, ImageDraw

from app.ultimate.streams import PALETTE

from ... import assets


class Cover:
    def __init__(self, ground: tuple[int, int, int], width: int = 630, height: int = 500):
        self.width, self.height = width, height
        self.img = Image.new("RGB", (width, height), ground)
        self.draw = ImageDraw.Draw(self.img)

    def box(self, x: int, y: int, x2: int, y2: int, color: int) -> None:
        self.draw.rectangle((x, y, x2, y2), fill=PALETTE[color])

    def sprite(self, lines: list[str], x: int, y: int, scale: int, colors: dict[str, int]) -> None:
        """``lines``: whole rows of a multicolor sprite."""
        for r, line in enumerate(lines):
            for c, dot in enumerate(line):
                if dot != ".":
                    at = (x + c * 2 * scale, y + r * scale)
                    self.box(*at, at[0] + 2 * scale - 1, at[1] + scale - 1, colors[dot])

    def logo(self, title: str, colors: tuple[int, ...]) -> None:
        bits, left, top = assets.logo(title), (self.width - 512) // 2, 26
        for cy in range(4):
            for cx in range(32):
                for r in range(8):
                    b = bits[(cy * 32 + cx) * 8 + r]
                    for n in range(8):
                        if b >> (7 - n) & 1:
                            x, y = left + (cx * 8 + n) * 2, top + (cy * 8 + r) * 3
                            self.box(x + 3, y + 3, x + 4, y + 5, 0)
                            self.box(x, y, x + 1, y + 2, colors[cy])

    def png(self) -> bytes:
        out = io.BytesIO()
        self.img.save(out, "PNG", optimize=True)
        return out.getvalue()


class Scene(NamedTuple):
    """One picture of the game for a cover, without the title. ``draw`` makes it 630 x 500 with room for the title on top."""

    id: str
    name: str
    words: str  # what the picture shows, to find the one that fits a description
    draw: Callable[[], Cover]
    top: int = 130  # where the picture begins below the title


def about_score(on_disk: bool) -> str:
    if not on_disk:
        return "The high score is kept until you switch the computer off."
    return (
        "Started from its disk, the game saves a new high score there: leave the disk in the drive and do not switch off "
        "while SAVING is on the screen. A write-protected disk stays as it is. Started as a program file, the high score "
        "is kept until you switch the computer off."
    )


def start(port: int) -> str:
    return f"""## Start

You need a Commodore 64 (PAL or NTSC), a compatible computer or an emulator, and a joystick in port {port}.

- Disk: `LOAD"*",8,1`, then `RUN`.
- Program file: load it, then `RUN`. On an Ultimate choose "Run"."""
