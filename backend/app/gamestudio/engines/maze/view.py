"""Everything for the picture that can be worked out before: rays, distances, patterns, and the sizes of things."""

from __future__ import annotations

from math import atan, atan2, cos, hypot, log2, pi, sin, tan

from ... import assets
from ..common import rows, split

HALF = 9  # rows of characters above and below the horizon
FOCUS = 230.0  # dots
TURN = 512  # steps around
TALL = 150.0  # dots of a wall one cell away
LOG = 24
VIEW, FIRST_ROW = 0x4000, 1
SCREENS = (VIEW, VIEW + 0x400)
MAN = 0.72  # how high an enemy is, in cells
SETS = ((12, 42), (9, 32), (6, 21), (4, 14), (3, 9))  # sizes of a drawing, in dots of two and lines
# the seven sizes on the screen: height, which drawing, twice as large
SIZES = ((84, 0, 1), (64, 1, 1), (42, 0, 0), (32, 1, 0), (21, 2, 0), (14, 3, 0), (9, 4, 0))
ANGLES = [round(atan((c + 0.5 - 20) * 8 / FOCUS) * TURN / 2 / pi) for c in range(40)]


def _log(cells: float) -> int:
    return max(0, min(255, round(LOG * log2(max(cells, 1 / 64) * 64))))


def _delta(v: float) -> int:
    return 0x1FFF if abs(v) < 256 / 0x1FFF else min(0x1FFF, round(256 / abs(v)))


def height(far: int) -> int:
    """Half a wall in dots, from the logarithm of its distance."""
    return min(HALF * 8, round(TALL / 2 / (2 ** (far / LOG) / 64)))


def size_at(far: int) -> int:
    want = MAN * TALL / (2 ** (far / LOG) / 64)
    return min(range(len(SIZES)), key=lambda i: abs(log2(SIZES[i][0] / max(want, 1))))


def page_tables() -> str:
    """Products from squares; these have to begin at a page."""
    up, down = [i * i // 4 for i in range(512)], [(i - 255) ** 2 // 4 for i in range(512)]
    return split("sq1l", "sq1h", up) + split("sq2l", "sq2h", down)


def tables() -> str:
    turn = [2 * pi * i / TURN for i in range(TURN)]
    octant = [2 ** (-i / LOG) for i in range(256)]  # the smaller side as a part of the larger one
    step = 2 * pi / TURN
    out = [
        split("dxtl", "dxth", [_delta(cos(t)) for t in turn]),
        split("dytl", "dyth", [_delta(sin(t)) for t in turn]),
        rows("loga", [_log((i + 0.5) / 16) for i in range(256)]),
        rows("logb", [_log((i + 0.5) / 128) for i in range(256)]),
        rows("hgt", [height(i) for i in range(256)]),
        rows("osz", [size_at(i) for i in range(256)]),
        rows("atn", [round(atan2(t, 1) / step) for t in octant]),
        rows("lcm", [round(LOG * log2(hypot(1, t))) for t in octant]),
        rows("lcr", [round(-LOG * log2(cos(i * step))) for i in range(58)]),
        rows("tanp", [round(FOCUS / 2 * tan(i * step)) for i in range(58)]),
        rows("angl", [a & 255 for a in ANGLES]),
        rows("angh", [a >> 8 & 1 for a in ANGLES]),
        rows("lc", [round(-LOG * log2(cos(a * step))) for a in ANGLES]),
    ]
    for k in range(HALF):
        whole = range(HALF * 8 + 1)
        out.append(rows(f"up{k}", [2 if k < h // 8 else 2 + h % 8 if k == h // 8 and h % 8 else 0 for h in whole]))
        out.append(rows(f"lo{k}", [2 if k < h // 8 else 9 + h % 8 if k == h // 8 and h % 8 else 1 for h in whole]))
    return "".join(out)


PATTERNS = (  # rows of four dots: 3 the color of the wall, 2 the shade
    [0xFF] * 7 + [0xAA],
    [0xFF, 0xEE] * 3 + [0xFF, 0xAA],
    [0xFF, 0xBB] * 3 + [0xEE, 0xAA],
    [0xFF, 0xFF, 0xEB, 0xEB, 0xEB, 0xEB, 0xFF, 0xAA],  # doors
    [0xC3, 0xF0, 0x3C, 0x0F, 0xC3, 0xF0, 0x3C, 0x0F],  # the way out
)


def chars(font: bytes) -> bytes:
    """The characters while playing: 64 of the font, then a bank of 32 for each pattern."""
    c = bytearray(font[: 64 * 8]) + bytes(2048 - 64 * 8)
    c[:8] = bytes([0xFF] * 8)  # a wall on the map
    for b, p in enumerate(PATTERNS):
        at = 64 + 32 * b
        cell = [[0] * 8, [0x55] * 8, p]
        cell += [[0] * (8 - k) + p[8 - k :] for k in range(1, 8)]  # the upper edge: k lines of wall below the ceiling
        cell += [p[:k] + [0x55] * (8 - k) for k in range(1, 8)]
        for i, lines in enumerate(cell):
            c[(at + i) * 8 : (at + i) * 8 + 8] = bytes(lines)
    return bytes(c)


def rays() -> str:
    """A walk along the grid for each quarter of the circle. X is the cell."""
    out = []
    for n, (x, y) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        over, down = "INX" if x > 0 else "DEX", "CLC\n        ADC #16" if y > 0 else "SEC\n        SBC #16"
        out.append(f"""
dda{n}:   LDA sxl
        CMP syl
        LDA sxh
        SBC syh
        BCS ddy{n}
        {over}
        LDA cmap,X
        BNE rx{n}
        LDA sxl
        CLC
        ADC dxl
        STA sxl
        LDA sxh
        ADC dxh
        STA sxh
        JMP dda{n}
ddy{n}:   TXA
        {down}
        TAX
        LDA cmap,X
        BNE ry{n}
        LDA syl
        CLC
        ADC dyl
        STA syl
        LDA syh
        ADC dyh
        STA syh
        JMP dda{n}
rx{n}:    JMP hitx
ry{n}:    JMP hity
""")
    return "".join(out)


def columns() -> str:
    """One column of the picture, X, with a wall of half height Y; for each of the two screens."""
    out = []
    for n, base in enumerate(SCREENS):
        out.append(f"draw{n}:\n")
        for k in range(HALF):
            for name, row in ((f"up{k}", FIRST_ROW + HALF - 1 - k), (f"lo{k}", FIRST_ROW + HALF + k)):
                out.append(f"        LDA {name},Y\n        ORA bank\n        STA ${base + 40 * row:04X},X\n")
        out.append("        RTS\n")
    return "".join(out)


def smaller(lines: list[str], wide: int, tall: int) -> list[str]:
    """A drawing made smaller: the dot that is there most often, and rather a dot than none."""
    w, h = len(lines[0]), len(lines)
    out = []
    for r in range(tall):
        row = ""
        for c in range(wide):
            box = [
                lines[y][x]
                for y in range(r * h // tall, max(r * h // tall + 1, (r + 1) * h // tall))
                for x in range(c * w // wide, max(c * w // wide + 1, (c + 1) * w // wide))
            ]
            dots = [d for d in box if d != "."]
            row += max("231", key=dots.count) if 2 * len(dots) >= len(box) else "."
        out.append(row)
    return out


def placed(lines: list[str], tall: int) -> list[str]:
    """In the middle of a sprite (or of two), at its lower end."""
    wide = len(lines[0])
    left = (12 - wide) // 2
    return ["." * 12] * (tall - len(lines)) + ["." * left + x + "." * (12 - wide - left) for x in lines]


def man(top: list[str], low: list[str]) -> list[bytes]:
    """An enemy in all sizes: seven sprites, the two largest have two each."""
    out = []
    for wide, tall in SETS:
        small = placed(smaller(top + low, wide, tall), 42 if tall > 21 else 21)
        out += [assets.sprite(small[i : i + 21]) for i in range(0, len(small), 21)]
    return out


def thing(lines: list[str]) -> list[bytes]:
    """What lies on the floor: five sprites. It is drawn in the lower half of an enemy's height."""
    return [assets.sprite(placed(smaller(lines, w, max(1, round(tall / 2))), 21)) for w, tall in SETS]


MAN_AT = [(0, 2, 4, 5, 6)[s] for _, s, _ in SIZES]
MAN_TWO = [int(s < 2) for _, s, _ in SIZES]
THING_AT = [s for _, s, _ in SIZES]
DOUBLE = [d for _, _, d in SIZES]
