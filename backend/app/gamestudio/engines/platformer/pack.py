"""Packs the picture after a level for "page.asm": literal runs and repeats of what stood up to 255 bytes before."""

from __future__ import annotations

from functools import lru_cache

from ...picture import Picture, read

FIRST_SHAPE, ROW = 64, 3  # characters before it are letters; the first row of the largest picture


def packed(data: bytes) -> bytes:
    """The shortest way to say it, found from the end. 1 to 127: so many bytes follow; 128 and more: repeat so many and 3."""
    n = len(data)
    best: list[tuple[int, int, int]] = [(0, 0, 0)] * (n + 1)  # bytes needed from here, how many, how far back (0: as they are)
    for i in range(n - 1, -1, -1):
        choice = min((best[i + k][0] + 1 + k, k, 0) for k in range(1, min(127, n - i) + 1))
        for back in range(1, min(255, i) + 1):
            k = 0
            while k < 130 and i + k < n and data[i + k] == data[i + k - back]:
                k += 1
                if k >= 3:
                    choice = min(choice, (best[i + k][0] + 2, k, back))
        best[i] = choice
    out, i = bytearray(), 0
    while i < n:
        _, k, back = best[i]
        out += bytes((125 + k, back)) if back else bytes((k,)) + data[i : i + k]
        i += k
    return bytes(out) + b"\0"


@lru_cache(maxsize=32)
def page(text: str) -> tuple[int, bytes]:
    """The row a picture begins in, and its shapes, colors and characters, packed."""
    pic: Picture = read(text)
    shapes = list(dict.fromkeys(s for s in pic.shapes if any(s)))
    codes = {bytes(8): 32} | {s: FIRST_SHAPE + i for i, s in enumerate(shapes)}
    side = (40 - pic.wide) // 2
    chars, colors, last = bytearray(), bytearray(), 1
    for r in range(pic.tall):
        row = range(r * pic.wide, (r + 1) * pic.wide)
        chars += bytes([32] * side + [codes[pic.shapes[i]] for i in row] + [32] * (40 - side - pic.wide))
        line = [None] * side + [pic.colors[i] if any(pic.shapes[i]) else None for i in row] + [None] * (40 - side - pic.wide)
        for c in line:  # the color of an empty place does not matter: as the one before, that packs well
            last = last if c is None else c
            colors.append(last)
    return ROW + (18 - pic.tall) // 2, packed(b"".join(shapes)) + packed(bytes(colors)) + packed(bytes(chars))
