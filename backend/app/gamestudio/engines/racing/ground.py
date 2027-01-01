"""The ground of a track as characters: a cell gets the picture of its kind, with a kerb and cut corners where the road ends."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from .model import COLS, TILES

HERE = Path(__file__).resolve().parent
NAMES = {"-": "road", "i": "ice", "o": "oil", "+": "pad", "f": "fuel", "w": "water"}
FIRST, MOST = 96, 159  # characters; the last of the 256 stays empty: the VIC shows its last line between two pictures


@lru_cache(maxsize=1)
def art() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for line in (HERE / "tiles.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("="):
            here = out.setdefault(line[1:].strip(), [])
        elif line and not line.startswith("#"):
            here.append(line)
    if any(len(x) != 16 or any(len(r) != 8 or set(r) - set(".123") for r in x) for x in out.values()):
        raise ValueError("A picture of the ground is 8 by 16 dots.")
    return out


def _paved(letter: str) -> bool:
    return letter in "-io+f"


def key(rows: tuple[str, ...], look: str, i: int, c: int) -> tuple[str, str]:
    """What is to be seen in a cell: its picture, and the sides (n, s, w, e) where the road ends."""
    letter = rows[i][c]
    if not _paved(letter):
        return {".": f"ground_{look}", "T": f"tree_{look}", "H": f"house_{look}", "w": "water"}[letter], ""
    n = len(rows)
    sides = {"n": rows[(i + 1) % n][c], "s": rows[i - 1][c]}  # forward is up
    sides |= {"w": rows[i][c - 1] if c else ".", "e": rows[i][c + 1] if c < COLS - 1 else "."}
    return "start" if i == 0 and letter == "-" else NAMES[letter], "".join(k for k, x in sides.items() if not _paved(x))


@lru_cache(maxsize=2048)
def picture(name: str, ends: str) -> tuple[str, ...]:
    dots = [list(r) for r in art()[name]]
    for y in range(16):
        kerb = "3" if y & 8 else "2"
        for x, side in ((0, "w"), (7, "e")):
            if side in ends:
                dots[y][x] = kerb
    for corner in ("nw", "ne", "sw", "se"):
        if corner[0] not in ends or corner[1] not in ends:
            continue
        for y in range(16):
            for x in range(8):
                far = (y if corner[0] == "n" else 15 - y) + 2 * (x if corner[1] == "w" else 7 - x)
                if far < 14:
                    dots[y][x] = "."  # plain, so all landscapes share these characters
                elif far < 17:
                    dots[y][x] = "3" if y & 8 else "2"
    return tuple("".join(r) for r in dots)


def chars_of(dots: tuple[str, ...]) -> list[bytes]:
    """Four characters: above left and right, below left and right."""
    return [
        bytes(sum(int(d.replace(".", "0")) << (6 - 2 * n) for n, d in enumerate(dots[r + y][c : c + 4])) for y in range(8))
        for r in (0, 8)
        for c in (0, 4)
    ]


class Ground:
    """The characters and tiles that the tracks of one game need."""

    def __init__(self) -> None:
        self.chars: dict[bytes, int] = {}
        self.tiles: dict[tuple[int, ...], int] = {}

    def add(self, rows: tuple[str, ...], look: str) -> bytes:
        """The numbers of the tiles of a track, row by row."""
        out = bytearray()
        for i in range(len(rows)):
            for c in range(COLS):
                quad = [FIRST + self.chars.setdefault(x, len(self.chars)) for x in chars_of(picture(*key(rows, look, i, c)))]
                tile = (TILES[rows[i][c]], *quad)
                out.append(self.tiles.setdefault(tile, len(self.tiles)) & 255)
        return bytes(out)

    @property
    def fits(self) -> bool:
        return len(self.chars) <= MOST and len(self.tiles) <= 256
