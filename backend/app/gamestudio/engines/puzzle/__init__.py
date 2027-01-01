"""A design as source for the puzzle game: the fixed engine, and behind it the settings and data of this game."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from ... import assets, music
from ..common import FIRST_SCORE, rows, score_file, score_id, source, split
from .design import COLORS, LOOKS, PuzzleSpec, auto_plan, look_of
from .model import COLS, ROWS, cells_of, problem, solved

HERE = Path(__file__).resolve().parent
FRAMELINE = 251  # below the picture
# player, logo colors (dark to light)
PALETTES = {
    "ocean": (14, (6, 14, 3, 1)),
    "ember": (10, (2, 8, 10, 7)),
    "toxic": (13, (11, 5, 13, 1)),
    "violet": (4, (6, 4, 14, 1)),
    "ice": (15, (11, 12, 15, 1)),
}
# floor, light, and the own color (1 to 7) of the walls. Black is behind everything
LOOK = {"store": (11, 15, 2), "frost": (14, 1, 3), "garden": (13, 1, 5), "ruins": (9, 8, 7), "station": (6, 15, 4)}
PICTURES = ("down0", "down1", "up0", "up1", "side0", "side1", "happy")
# in the order of the numbers of model.py; then what only looks different
THINGS = (
    *("ice", "plate", "hole", "crack", "gate", "exit", "up", "down", "left", "right", "gem", "icegem", "pad"),
    *("enemyup", "enemydown", "enemyleft", "enemyright"),
    *("gateopen", "exitopen", "crate"),
)
THING_COLORS = (3, 5, 1, 1, 7, 2, 1, 1, 1, 1, 2, 3, 4, 4, 4, 4, 4, 7, 1, 7)
AT = (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19, 20, 21, 22)
FIRST_TILE = 96
_STAR = (
    ".......##.......",
    ".......##.......",
    "......####......",
    "......####......",
    ".....######.....",
    "################",
    ".##############.",
    "...##########...",
    "....########....",
    "....########....",
    "...##########...",
    "...####..####...",
    "..####....####..",
    "..##........##..",
    ".#............#.",
    "................",
)


def stars(par: int) -> int:
    """The most moves for two stars. Three are for the shortest way."""
    return min(255, par + par // 4 + 2)


def seconds_for(spec: PuzzleSpec, moves: int) -> int:
    """How long a board may take, in steps of five seconds. 0: as long as they like."""
    return min(595, -(-(10 + spec.seconds * moves) // 5) * 5) if spec.seconds else 0


def levels(spec: PuzzleSpec) -> list[dict[str, Any]]:
    """What each board asks of the player. Also used to describe the game in its design."""
    out = []
    for i, board in enumerate(spec.plan or auto_plan(spec)):
        moves = solved(tuple(board.rows)).moves
        out.append(
            {
                "name": board.name,
                "look": look_of(spec, board, i),
                "hint": board.hint,
                "rows": board.rows,
                "moves": len(moves) if moves else 0,
                "seconds": seconds_for(spec, len(moves or ())),
                "gems": sum("".join(board.rows).count(c) for c in "o*"),
                "crates": sum("".join(board.rows).count(c) for c in "BbX"),
            }
        )
    return out


def problems(spec: PuzzleSpec) -> list[str]:
    """Boards drawn by a person that can't be finished. Those made by lot were solved when they were made."""
    return [f"Board {n} {what}" for n, board in enumerate(spec.plan, 1) if (what := problem(board.rows))]


def disk_files(spec: PuzzleSpec) -> list[tuple[str, bytes]]:
    return score_file(spec.title)


def colors(spec: PuzzleSpec) -> dict[str, int]:
    """The palette by name, with the colors a person chose."""
    return dict(zip(COLORS, (0, 1, PALETTES[spec.palette][0]), strict=True)) | spec.colors


@lru_cache(maxsize=1)
def tiles() -> dict[str, list[str]]:
    art: dict[str, list[str]] = {}
    for line in (HERE / "tiles.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("="):
            here = art.setdefault(line[1:].strip(), [])
        elif line and not line.startswith("#"):
            here.append(line)
    if any(len(x) != 16 or any(len(r) != 8 or set(r) - set(".123") for r in x) for x in art.values()):
        raise ValueError("A tile is 8 by 16 dots.")
    return art


def tile_chars(dots: list[str]) -> bytes:
    """Four characters: above left and right, below left and right."""
    return bytes(
        sum(int(d.replace(".", "0")) << (6 - 2 * n) for n, d in enumerate(dots[r + y][c : c + 4]))
        for r in (0, 8)
        for c in (0, 4)
        for y in range(8)
    )


def crate_sprite() -> list[str]:
    """The crate while it moves: the same dots as the tile. What is black there is the dark color here."""
    return ["............"] * 5 + [f"..{x.replace('.', '1').replace('3', '2')}.." for x in tiles()["crate"]]


def drawings(spec: PuzzleSpec) -> dict[str, Any]:
    """What a person can draw again: pictures as rows of dots, and the colors. And the tiles, so the page shows a board as
    the game does."""
    label = {
        "down0": "You, from the front",
        "down1": "You, from the front, step",
        "up0": "You, from behind",
        "up1": "You, from behind, step",
        "side0": "You, from the side",
        "side1": "You, from the side, step",
        "happy": "You, when a board is solved",
    }
    first, now = assets.read_art(HERE / "art.txt", None), assets.with_own(HERE / "art.txt", None, spec.sprites)
    paint = colors(spec)
    return {
        "colors": [
            {"id": i, "label": n, "color": paint[i]} for i, n in zip(COLORS, ("Shared dark", "Shared light", "You"), strict=True)
        ],
        "shared": ["dark", "light"],
        "tiles": tiles(),
        "looks": {k: {"ground": 0, "one": floor, "two": light, "own": [wall]} for k, (floor, light, wall) in LOOK.items()},
        "things": dict(zip(THINGS, THING_COLORS, strict=True)),
        "pictures": [
            {
                "id": n,
                "label": label[n],
                "mirror": False,
                "color": "player",
                "below": None,
                "rows": now[n],
                "original": first[n],
            }
            for n in PICTURES
        ],
    }


def generate(spec: PuzzleSpec, first: int = 0) -> str:
    """The whole source. ``first``: the board a game begins with, only for trying it."""
    player, logo = PALETTES[spec.palette]
    paint, lv, grey = colors(spec), levels(spec), 12
    player = paint["player"]
    pic = {n: 160 + i for i, n in enumerate(PICTURES)}
    # ---- texts: row, column (None: in the middle), color, text
    title = [
        (1, None, grey, spec.presents or " "),
        (8, None, logo[2], spec.tagline or " "),
        (10, 10, 1, "HIGH SCORE"),
        (12, None, 15, "FIND ALL GEMS, THEN THE WAY OUT"),
        (14, 10, 7, "BEGIN BOARD"),
        (20, None, 11, "LEFT, RIGHT: ANOTHER BOARD"),
        (24, None, grey, spec.author or " "),
    ]
    win = [2, 4, 6, 8] if len(spec.win_lines) > 3 else [3, 5, 7]
    more = [
        ("THUD", 0, 1, 3, "BOARD"),
        ("THUD2", 0, 11, 3, "MOVES"),
        ("THUD3", 0, 22, 3, "GOAL"),
        ("THUD4", 0, 32, 3, "LEFT"),
        ("TPAUSE", 1, None, 7, "FIRE GO ON - UP AGAIN - DOWN QUIT"),
        ("TTIME", 1, None, 2, "TIME IS UP - ONCE MORE"),
        ("TCAUGHT", 1, None, 2, "CAUGHT - THE MOVE IS TAKEN BACK"),
        ("TCLEAR", 3, None, 5, "SOLVED!"),
        ("TMOVES", 12, 12, grey, "YOUR MOVES"),
        ("TBEST", 14, 12, grey, "GOAL"),
        ("TSCORE", 13, 14, grey, "SCORE"),
        ("THIGH", 16, None, 7, "NEW HIGH SCORE!"),
        ("TFIRE", 22, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        ("TSAVE", 20, None, grey, "SAVING"),
        *((f"TWIN{i or ''}", win[i], None, 5 if i else 7, x or " ") for i, x in enumerate(spec.win_lines)),
    ]
    names = [(1, None, 1, x["name"] or " ") for x in lv]
    hints = [(24, None, 7, x["hint"] or " ") for x in lv]
    texts = [*title, *(m[1:] for m in more), *names, *hints]
    const = {
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "FRAMELINE": FRAMELINE,
        "MCOL1": paint["dark"],
        "MCOL2": paint["light"],
        "PCOL": player,
        "NLEVELS": len(lv),
        "FIRSTLEVEL": first,
        "CLOCK": int(spec.seconds > 0),
        "ENEMIES": int(any(c in "".join(x["rows"]) for x in lv for c in "WwMm")),
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$68",
        "BASSAD": "$09",
        "BASSSR": "$49",
        "NTITLE": len(title),
        "NHUD": 4,
        "NWIN": len(spec.win_lines),
        "TFIREROW": 22,
        "TSAVEROW": 20,
        "SPDOWN": pic["down0"],
        "SPUP": pic["up0"],
        "SPSIDE": pic["side0"],
        "SPHAPPY": pic["happy"],
        "NPICS": len(PICTURES),
        "SPCRATE": 160 + 2 * len(PICTURES),
        "FIRSTTILE": FIRST_TILE,
        "FIRSTWALL": FIRST_TILE + 4 * len(LOOKS),
    }
    const |= {m[0]: len(title) + i for i, m in enumerate(more)}
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)
    first_thing = FIRST_TILE + 12 * len(LOOKS)
    tile_at, tile_col = [32] * 24, [9] * 24
    for i, n in enumerate(AT):
        tile_at[n], tile_col[n] = first_thing + 4 * i, 8 + THING_COLORS[i]
    # nothing: four times the last character, which is empty
    tile_at[14] = first_thing + 4 * len(THINGS)
    boards = [cells_of(x["rows"]) for x in lv]
    look = [LOOK[x["look"]] for x in lv]
    out = [
        source(HERE / "engine.asm"),
        f"; {spec.title}: made from its design, see design.json\n",
        "".join(f"{k:<9} = {v}\n" for k, v in const.items()),
        split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
        rows("logocol", [logo[i] for i in (0, 1, 2, 3, 3, 2, 1, 0, 0, 1, 2)]),
        rows("hidef", FIRST_SCORE),
        rows("hsid", score_id(spec.title)),
        rows("tileat", tile_at),
        rows("tilecol", tile_col),
        # ---- effects: step, gem, push, a crate in its place, gates, board solved, blocked or nothing to take back
        rows("sflen", (3, 12, 6, 14, 18, 36, 6)),
        rows("sfstart", (0x18, 0x30, 0x0C, 0x20, 0x14, 0x18, 0x08)),
        rows("sfstep", (0, 4, 0, 2, 3, 2, -1)),
        rows("sfwave", (0x10, 0x10, 0x80, 0x10, 0x20, 0x10, 0x20)),
        rows("sfad", (0x00, 0x09, 0x03, 0x09, 0x09, 0x0B, 0x05)),
        rows("sfsr", (0x00,) * 7),
        # ---- boards
        rows("lvpar", [x["moves"] for x in lv]),
        rows("lvtwo", [stars(x["moves"]) for x in lv]),
        rows("lvstart", [at for _, at in boards]),
        rows("lvlook", [LOOKS.index(x["look"]) for x in lv]),
        rows("lvfloor", [x[0] for x in look]),
        rows("lvlight", [x[1] for x in look]),
        rows("lvwall", [8 + x[2] for x in look]),
        rows("lvmin", [x["seconds"] // 60 for x in lv]),
        rows("lvten", [x["seconds"] % 60 // 10 for x in lv]),
        rows("lvsec", [x["seconds"] % 10 for x in lv]),
        rows("lvtens", [48 + (i + 1) // 10 for i in range(len(lv))]),
        rows("lvones", [48 + (i + 1) % 10 for i in range(len(lv))]),
        rows("lvname", [len(title) + len(more) + i for i in range(len(lv))]),
        rows("lvhint", [len(title) + len(more) + len(lv) + i for i in range(len(lv))]),
        # characters and sprites have fixed places; boards, tunes and texts come behind them
        "        * = $2000\n",
    ]
    letters = bytearray(assets.charset(spec.title))
    for n, (r, c) in enumerate(((0, 0), (0, 8), (8, 0), (8, 8))):
        letters[(90 + n) * 8 : (91 + n) * 8] = bytes(
            sum((_STAR[r + y][c + b] == "#") << (7 - b) for b in range(8)) for y in range(8)
        )
    pics = [assets.sprite([x[::-1] if left else x for x in art[n]]) for left in (False, True) for n in PICTURES]
    chars = bytearray(assets.charset("")[: FIRST_TILE * 8])
    for n in (
        *(f"floor_{t}" for t in LOOKS),
        *(f"wall_{t}_{side}" for t in LOOKS for side in ("front", "top")),
        *THINGS,
    ):
        chars += tile_chars(tiles()[n])
    chars += bytes(32)
    songs = [music.compose(spec.music_seed, spec.mood, 8), music.compose(spec.music_seed + 1, spec.mood, 8)]
    where = [divmod(i, COLS) for i in range(COLS * ROWS)]
    out += [
        rows("chars", letters),
        "        * = $2800\n",
        rows("pics", b"".join(pics) + assets.sprite(crate_sprite())),
        "        * = $3800\n",
        rows("playchars", chars),
        "        * = $4000\n",
        split("celllo", "cellhi", [0x400 + 80 + 80 * r + 2 * c for r, c in where]),
        rows("cellx", [(16 * c + 20) & 255 for _, c in where]),
        rows("cellxh", [(16 * c + 20) >> 8 for _, c in where]),
        rows("celly", [16 * r + 61 for r, _ in where]),
        rows("songlen", [len(s[0]) for s in songs]),
        rows("songtempo", [s[2] for s in songs]),
        "so1lo:  .byte <so1a,<so1b\nso1hi:  .byte >so1a,>so1b\n",
        "so2lo:  .byte <so2a,<so2b\nso2hi:  .byte >so2a,>so2b\n",
    ]
    for x, s in zip("ab", songs, strict=True):
        out += [rows(f"so1{x}", s[0]), rows(f"so2{x}", s[1])]

    def pointers(name: str, labels: list[str]) -> str:
        half = (("lo", "<"), ("hi", ">"))
        return "".join(f"{name}{end}:\n" + "".join(f"        .byte {sign}{x}\n" for x in labels) for end, sign in half)

    labels = [f"tx{i}" for i in range(len(texts))]
    out += [
        split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
        pointers("lvdat", [f"ld{i}" for i in range(len(lv))]),
        *(rows(f"ld{i}", cells) for i, (cells, _) in enumerate(boards)),
        rows("txrow", [t[0] for t in texts]),
        rows("txat", [(40 - len(t[3])) // 2 if t[1] is None else t[1] for t in texts]),
        rows("txcol", [t[2] for t in texts]),
        pointers("tx", labels),
        *(rows(n, [*assets.codes(t[3]), 0]) for n, t in zip(labels, texts, strict=True)),
    ]
    return "".join(out)
