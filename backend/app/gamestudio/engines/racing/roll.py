"""The copying loops of ``engine.asm``: one line for each row and cell, too many to write by hand."""

from __future__ import annotations

from .model import COLS

SCREENS = (0x400, 0x3400)
ROWS = 22  # of the road, the last ones partly behind the numbers


def code() -> str:
    """``copy0`` and ``copy1`` move the picture of one screen a row further down in the other one. The rest draws the upper row:
    the lower or upper half of a row of cells, for each screen."""
    out, names = [], []
    for n, (shown, hidden) in enumerate((SCREENS, SCREENS[::-1])):
        out.append(f"copy{n}:  LDX #39\ncopy{n}l:\n")
        for r in range(ROWS - 1):
            out.append(f"        LDA ${shown + 40 * r:04X},X\n        STA ${hidden + 40 * r + 40:04X},X\n")
        out.append(f"        DEX\n        BMI copy{n}e\n        JMP copy{n}l\ncopy{n}e: RTS\n")
    for half in ("lo", "up"):
        for n in (0, 1):
            names.append(f"new{half}{n}")
            hidden = SCREENS[1 - n]
            out.append(f"new{half}{n}:\n")
            for c in range(COLS):
                out.append(f"        LDY #{c}\n        LDA (newp),Y\n        TAX\n        LDA t{half}l,X\n")
                out.append(f"        STA ${hidden + 2 * c:04X}\n        LDA t{half}r,X\n        STA ${hidden + 2 * c + 1:04X}\n")
            out.append("        RTS\n")
    for end, sign in (("lo", "<"), ("hi", ">")):
        out.append(f"row{end}:\n" + "".join(f"        .byte {sign}{x}\n" for x in names))
    return "".join(out)
