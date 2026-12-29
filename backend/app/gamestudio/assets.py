"""Original art as C64 bytes: a font, sprites drawn as text, and a logo made of the game's title.

The font is RetroPilot's own (5x7 shapes with double-width stems, MIT). The character ROM of the C64 is not copied.
"""

from __future__ import annotations

from pathlib import Path

# 5 columns, 7 rows, one hex pair per row (bit 4 is the left dot)
_FONT = {
    "A": "0E11111F111111",
    "B": "1E11111E11111E",
    "C": "0E11101010110E",
    "D": "1E11111111111E",
    "E": "1F10101E10101F",
    "F": "1F10101E101010",
    "G": "0E11101713110F",
    "H": "1111111F111111",
    "I": "0E04040404040E",
    "J": "0702020202120C",
    "K": "11121418141211",
    "L": "1010101010101F",
    "M": "111B1515111111",
    "N": "11191513111111",
    "O": "0E11111111110E",
    "P": "1E11111E101010",
    "Q": "0E11111115120D",
    "R": "1E11111E141211",
    "S": "0F10100E01011E",
    "T": "1F040404040404",
    "U": "1111111111110E",
    "V": "11111111110A04",
    "W": "1111111515150A",
    "X": "11110A040A1111",
    "Y": "11110A04040404",
    "Z": "1F01020408101F",
    "0": "0E11131519110E",
    "1": "040C040404040E",
    "2": "0E11010204081F",
    "3": "1F02040201110E",
    "4": "02060A121F0202",
    "5": "1F101E0101110E",
    "6": "0608101E11110E",
    "7": "1F010204080808",
    "8": "0E11110E11110E",
    "9": "0E11110F01020C",
    " ": "00000000000000",
    "!": "04040404040004",
    ".": "00000000000C0C",
    ",": "000000000C0408",
    "-": "0000001F000000",
    ":": "000C0C000C0C00",
    "'": "0C040800000000",
    "?": "0E110102040004",
    "/": "00010204081000",
    "+": "0004041F040400",
    "=": "00001F001F0000",
    "(": "02040808080402",
    ")": "08040202020408",
    "&": "0C12140815120D",
    "*": "0004150E150400",
    "#": "0A0A1F0A1F0A0A",
}
LETTERS = frozenset(_FONT)


def rows(letter: str) -> list[int]:
    return list(bytes.fromhex(_FONT[letter]))


def screen_code(letter: str) -> int:
    n = ord(letter)
    return n - 64 if 65 <= n <= 90 else n


def codes(text: str) -> list[int]:
    return [screen_code(c) for c in clean(text)]


def clean(text: str) -> str:
    """The text with only letters this font has."""
    return "".join(c if c in LETTERS else " " for c in text.upper())


# what is not a letter: 8 rows each
_EXTRA = {
    80: "1818183C3C181818",
    81: "183C3C1800000000",
    82: "00000000183C3C18",
    85: "1818183C7EFFDB81",
    86: "7EC3BDA5A55A3C18",
    87: "007E7E7E7E7E7E00",
    88: "0000003C3C000000",
    89: "18307EFE7E0C1830",
}


def charset(title: str) -> bytes:
    """256 characters: the font in the C64's order, stars, shots, signs, and the title as a picture (128 and up)."""
    out = bytearray(2048)
    for letter in _FONT:
        at = screen_code(letter) * 8
        for r, five in enumerate(rows(letter)):
            wide = five << 2
            out[at + r] = (wide | wide >> 1) & 0xFF
    for phase in range(8):
        out[(64 + phase) * 8 + phase] = 0x10
    for code, data in _EXTRA.items():
        out[code * 8 : code * 8 + 8] = bytes.fromhex(data)
    out[1024:] = logo(title)
    return bytes(out)


def logo_lines(title: str) -> list[str]:
    """One line of the title, or two when it is long and has a space near the middle."""
    title = " ".join(clean(title).split()) or "GAME"
    if len(title) <= 10 or " " not in title:
        return [title[:21]]
    words = title.split()
    cuts = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    return [x[:21] for x in min(cuts, key=lambda c: max(map(len, c)))]


def logo(title: str) -> bytes:
    """32 x 4 characters, 256 x 32 dots, with a shadow. Row by row, for characters 128 to 255."""
    lines = logo_lines(title)
    dots = [[0] * 256 for _ in range(32)]
    high = 32 // len(lines)
    for n, line in enumerate(lines):
        unit = min(5, 256 // (6 * len(line)))  # dots for one dot of the font
        tall = 4 if len(lines) == 1 else 2
        left, top = (256 - (6 * len(line) - 1) * unit) // 2, n * high + (high - 7 * tall) // 2
        for i, letter in enumerate(line):
            for r, five in enumerate(rows(letter)):
                for c in range(5):
                    if not five >> (4 - c) & 1:
                        continue
                    for y in range(tall):
                        for x in range(unit):
                            # a dark last row in each block gives the letters their stripes
                            if tall == 4 and y == 3 and r % 2:
                                continue
                            dots[top + r * tall + y][left + (i * 6 + c) * unit + x] = 1
    out = bytearray()
    for cy in range(4):
        for cx in range(32):
            for r in range(8):
                out.append(sum(dots[cy * 8 + r][cx * 8 + b] << (7 - b) for b in range(8)))
    return bytes(out)


# ------------------------------------------------------------------ sprites
_DOT = {".": 0, "1": 1, "2": 2, "3": 3}


def _sprite(rows12: list[str]) -> bytes:
    out = bytearray()
    for r in rows12:
        for i in range(0, 12, 4):
            out.append(sum(_DOT[d] << (6 - 2 * n) for n, d in enumerate(r[i : i + 4])))
    return bytes(out) + b"\0"


def sprite(lines: list[str]) -> bytes:
    """A drawing of 12 by 21 dots."""
    if len(lines) != 21 or any(len(x) != 12 for x in lines):
        raise ValueError("A sprite is 12 by 21 dots.")
    return _sprite(lines)


def read_art(path: Path, size: tuple[int, int] | None = (6, 21)) -> dict[str, list[str]]:
    """The drawings of a file. ``size``: of a half that is mirrored; None: parts of whole sprites, 12 dots wide."""
    art: dict[str, list[str]] = {}
    name = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("="):
            name = line[1:].strip()
            art[name] = []
        elif line and not line.startswith("#"):
            art[name].append(line)
    for name, lines in art.items():
        wide, tall = (12, len(lines)) if size is None else (12, 42) if name.startswith("boss") else size
        if len(lines) != tall or any(len(x) != wide or set(x) - set(_DOT) for x in lines):
            raise ValueError(f"The drawing {name} is not {wide} by {tall} dots.")
    return art


def _with_copies(path: Path, size: tuple[int, int] | None, copies: dict[str, str]) -> dict[str, list[str]]:
    art = read_art(path, size)
    return art | {name: art[first] for name, first in copies.items()}


def with_own(
    path: Path, size: tuple[int, int] | None, own: dict[str, str], copies: dict[str, str] | None = None
) -> dict[str, list[str]]:
    """The drawings of an engine, with those that a person drew again. Each of these is one text, rows parted by "/".
    ``copies``: more names, for pictures that begin as another one."""
    return _with_copies(path, size, copies or {}) | {name: text.split("/") for name, text in own.items()}


def check_own(
    path: Path, size: tuple[int, int] | None, own: dict[str, str], copies: dict[str, str] | None = None
) -> dict[str, str]:
    """Drawings from a person: the engine's names and sizes, and only dots that exist. Those like the engine's are left out."""
    art = _with_copies(path, size, copies or {})
    for name, text in own.items():
        if name not in art:
            raise ValueError("this engine has no picture of that name")
        lines = text.split("/")
        if [len(x) for x in lines] != [len(x) for x in art[name]] or set(text) - set(_DOT) - {"/"}:
            raise ValueError(f"the picture {name} has another size or other colors")
    return {name: text for name, text in own.items() if text.split("/") != art[name]}


def check_colors(names: tuple[str, ...], own: dict[str, int]) -> dict[str, int]:
    if set(own) - set(names):
        raise ValueError("this engine has no color of that name")
    if any(not 0 <= v <= 15 for v in own.values()):
        raise ValueError("a color is a number from 0 to 15")
    return own


def sprites(half: list[str]) -> list[bytes]:
    """A mirrored drawing as one sprite, or as four (left and right, top and bottom) when it is a boss."""
    full = [x + x[::-1] for x in half]
    if len(full[0]) == 12:
        return [_sprite(full)]
    return [_sprite([r[a : a + 12] for r in full[b : b + 21]]) for b in (0, 21) for a in (0, 12)]


def letter_box(letter: str) -> bytes:
    """A round token with a letter, for power-ups."""
    grid = [["." for _ in range(12)] for _ in range(21)]
    for y in range(3, 18):
        edge = {3: 3, 4: 2, 5: 1, 15: 1, 16: 2, 17: 3}.get(y, 0)
        for x in range(edge, 12 - edge):
            grid[y][x] = "2" if y not in (3, 17) and edge < x < 11 - edge else "1"
    for r, five in enumerate(rows(letter)):
        for c in range(5):
            if five >> (4 - c) & 1:
                grid[7 + r][3 + c] = "3"
    return _sprite(["".join(r) for r in grid])
