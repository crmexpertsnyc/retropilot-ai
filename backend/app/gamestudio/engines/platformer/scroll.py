"""The copying loops of ``scroll.asm``: one line for each row of the picture, too many to write by hand."""

from __future__ import annotations

from ..common import rows, split

SHOWN, HIDDEN = 0x400, 0x3400
COLORS = 0xD800
FIRST, LINES = 2, 23  # the rows of the picture below the numbers
PARTS = ((0, 12), (12, 23))  # one of them in a step
BANDS = ((0, 6), (6, 12), (12, 18), (18, 23))  # the colors, from above: each is done before the beam comes to it
MAX_COLS = 160


def _at(base: int, line: int) -> str:
    return f"${base + 40 * (FIRST + line):04X}"


def _part(name: str, a: int, b: int, lines: tuple[int, int], right: bool) -> str:
    out = [f"{name}: LDX #38\n{name}l:"]
    for n in range(*lines):
        src, dst = _at(a, n), _at(b, n)
        out.append(f"        LDA {src}{'+1' if right else ''},X\n        STA {dst}{'' if right else '+1'},X\n")
    return "".join(out) + f"        DEX\n        BMI {name}e\n        JMP {name}l\n{name}e: RTS\n"


def _colors(name: str, right: bool) -> str:
    out = [f"{name}:\n"]
    for k, lines in enumerate(BANDS):
        out.append(f"        LDX #{0 if right else 38}\n{name}{k}:")
        for n in range(*lines):
            at = _at(COLORS, n)
            out.append(f"        LDA {at}{'+1' if right else ''},X\n        STA {at}{'' if right else '+1'},X\n")
        out.append(f"        INX\n        CPX #39\n        BNE {name}{k}\n" if right else f"        DEX\n        BPL {name}{k}\n")
        for n in range(*lines):
            out.append(f"        LDA colcol+{n}\n        STA {_at(COLORS, n)}{'+39' if right else ''}\n")
    return "".join(out) + "        RTS\n"


def code() -> str:
    """The loops, and the tables of columns and screens."""
    names, out = [], []
    for front, back in ((SHOWN, HIDDEN), (HIDDEN, SHOWN)):
        for right in (True, False):
            for lines in PARTS:
                names.append(f"part{len(names)}")
                out.append(_part(names[-1], front, back, lines, right))
    out += [_colors("colorsright", True), _colors("colorsleft", False)]
    out.append("".join(f"{'' if i else 'partlo:'}        .byte <{n}\n" for i, n in enumerate(names)))
    out.append("".join(f"{'' if i else 'parthi:'}        .byte >{n}\n" for i, n in enumerate(names)))
    screens = MAX_COLS // 20
    out.append(rows("col11", [11 * i for i in range(23)]))
    out.append(rows("rm20", [20 * i for i in range(screens + 1)]))
    out.append(split("rmlo", "rmhi", [0xC200 + 220 * i for i in range(screens)]))
    return "".join(out)
