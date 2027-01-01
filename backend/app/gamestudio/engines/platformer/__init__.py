"""A design as source for the platform game: the fixed engine, and behind it the settings and data of this game."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from ... import assets, music
from ...spec import SKILL
from ..common import FIRST_SCORE, rows, score_file, score_id, source, split, within
from .design import (
    COLORS,
    COPIES,
    HERO_COLORS,
    HERO_PICTURES,
    MAX_FOES,
    MAX_WIDE,
    MOVES,
    SKYLINES,
    THEMES,
    PlatformSpec,
    auto_plan,
    cells_of_sign,
    doors_of,
    sign_cells,
    theme_of,
)
from .model import (
    BOB,
    COLS,
    GRAVITY,
    HOP,
    JUMP,
    LEAP,
    LIFT_X,
    LIFT_Y,
    ROWS,
    SPRING_UP,
    WALK,
    boss_of,
    explore,
    explore_wide,
    numbers,
)
from .pack import page
from .scroll import code as scroll_code

HERE = Path(__file__).resolve().parent
FRAMELINE = 251  # below the picture
# shared dark, player, logo colors (dark to light)
PALETTES = {
    "ocean": (11, 14, (6, 14, 3, 1)),
    "ember": (11, 10, (2, 8, 10, 7)),
    "toxic": (11, 13, (11, 5, 13, 1)),
    "violet": (11, 4, (6, 4, 14, 1)),
    "ice": (11, 3, (11, 12, 15, 1)),
}
FOES = ("walker", "jumper", "flyer", "spiky")
FOE_COLORS = (8, 5, 4, 2)
LIFT_COLOR = 15
BOSS_COLOR = 2
THROW_COLOR = 7
THROW_REACH = 24  # steps of 6 dots
BOSS_PACE = 96
SKIN = 1
PACE = (110, 0, 150, 90)  # how fast each kind moves, in 1/256 of 2 dots a step
PICTURES = (
    "hero0",
    "hero1",
    "hero2",
    "herojump",
    "herodead",
    *(f"{k}{i}" for k in FOES for i in (0, 1)),
    "puff",
    "heroclimb",
    "lift",
    "boss0",
    "boss1",
)
THINGS = ("spikes", "coin", "key", "door", "spring", "heart", "dooropen", "doortop", "ladder")  # cells 3 to 8, and more
THING_COLORS = (1, 7, 3, 7, 5, 2, 7, 7, 7)
# background, two shared colors, and the own colors (0 to 7) of ground, inside, platform and what is far away
LOOKS = {
    "woods": (0, 9, 8, (5, 5, 5, 6)),
    "cave": (0, 11, 12, (3, 3, 3, 6)),
    "castle": (0, 9, 8, (7, 7, 7, 6)),
    "snow": (6, 14, 1, (3, 3, 3, 3)),
    "works": (0, 11, 12, (4, 4, 4, 6)),
    "city": (6, 0, 11, (3, 3, 2, 7)),
    "harbor": (6, 0, 8, (7, 7, 7, 1)),
}
QUIZ_TOP, QUIZ_SAYS = 11, 18  # rows of the first answer, and of what the game says to it
MOST_TEXTS = 180  # the others are the engine's own; 256 in all
# the secret rooms: cards stand in the rows 1 to 4, the player begins in column 2, and the door is at the same place in each
SECRET_ROOMS = tuple(
    ["#" * 20, *["#" + "." * 18 + "#"] * 4, *x, "#" * 20, "#" * 20]
    for x in (
        ["#...ooo....ooo.....#", "#...===....===.....#", "#..................#", "#...o.o.o.o.o.o....#"],
        ["#...............L..#", "#......ooo.ooo.==..#", "#......===.===.....#", "#...S....oo........#"],
    )
)
DOOR_AT, DOOR_COLOR = 27, 3
# 16 by 16 dots, one color: an arch with an arrow that points down. Left and right half above, then below
HIDDEN_DOOR = "030F1C3830606060 C0F0381C0C060606 6163636361606060 86C6C6C686060606"
MOVE_NAMES = ("", "SLOW TIME", "DISCOVERY", "HELPERS")  # as MOVES in design.py
MOVE_SIGNS = {42: "00187EFF7E3C6600", 60: "0818387838180800", 62: "10181C1E1C181000"}  # a star and two arrows
SECRET_START, SECRET_DOOR = 2, (17, 8)
THROWN = ("throw0", "throw1")  # only in games where the player throws, behind the pictures to the left
FIRST_TILE = 96
MORE_HEROES = (13, 7, 3, 4, 8, 6, 1, 2, 5, 10, 15)  # their colors, when nobody chose others
FREE = (64, 68, 72, 76, 88, 92)  # characters no level uses: room for more tiles


def levels(spec: PlatformSpec) -> list[dict[str, Any]]:
    """What each level asks of the player. Also used to describe the game in its design."""
    out = []
    for i, level in enumerate(spec.plan or auto_plan(spec)):
        speed = SKILL[spec.difficulty] * spec.enemy_speed / 100 * level.speed / 100
        out.append(
            {
                "name": level.name,
                "theme": theme_of(spec, level, i),
                "time": level.time,
                "speeds": [within(p * speed, 20, 250) if p else 0 for p in PACE],
                "rooms": level.rooms,
                "signs": level.signs,
                "lesson": level.lesson,
                "secrets": level.secrets,
                "picture": level.picture,
                "quiz": level.quiz.model_dump() if level.quiz else None,
                "boss": boss_of(level.rooms[-1]),
                "boss_hits": level.boss_hits,
                "boss_speed": within(BOSS_PACE * speed, 40, 180),
                "longest": level.time * 60 + 1000,
            }
        )
    return out


@lru_cache(maxsize=64)
def _checked(level: tuple[tuple[str, ...], ...], scroll: bool) -> tuple[str, ...]:
    return tuple((explore_wide if scroll else explore)([list(x) for x in level]))


def problems(spec: PlatformSpec) -> list[str]:
    """Levels drawn by a person that can't be finished. Those made from numbers were tried when they were made."""
    out = [
        f"Level {n}, {what}"
        for n, level in enumerate(spec.plan, 1)
        for what in _checked(tuple(tuple(x) for x in level.rooms), spec.scroll)
    ]
    for n, level in enumerate(spec.plan if spec.scroll and not out else [], 1):
        for door in doors_of(level.rooms):
            if _checked(way_to(level.rooms, door), True):
                out.append(f"Level {n}, screen {door[0] + 1}: the hidden door can't be reached")
    asked = sum(len(x.quiz.ask + x.quiz.answers) for x in spec.plan if x.quiz)
    texts = asked + sum(1 + len(x.lesson) + sum(map(len, x.secrets)) for x in spec.plan)
    if texts > MOST_TEXTS:
        out.append(f"All levels together have {texts} lines of names, lessons, questions and secrets; {MOST_TEXTS} fit")
    return out


def way_to(rooms: list[list[str]], door: list[int]) -> tuple[tuple[str, ...], ...]:
    """The level as if it ended at this hidden door: to find out whether somebody can get there."""
    n, col, row = door
    plain = [[line.translate(str.maketrans("KEBD", "....")) for line in room] for room in rooms[: n + 1]]
    plain[n][row] = plain[n][row][:col] + "E" + plain[n][row][col + 1 :]
    return tuple(tuple(x) for x in plain)


def disk_files(spec: PlatformSpec) -> list[tuple[str, bytes]]:
    return score_file(spec.title)


def colors(spec: PlatformSpec) -> dict[str, int]:
    """The palette by name, with the colors a person chose."""
    dark, player, _ = PALETTES[spec.palette]
    more = dict(zip(HERO_COLORS[1:], MORE_HEROES, strict=True))
    own = (dark, SKIN, player, *FOE_COLORS, LIFT_COLOR, BOSS_COLOR, THROW_COLOR)
    return dict(zip(COLORS, own, strict=True)) | more | spec.colors


def hero_pictures(n: int) -> list[str]:
    """The names of the pictures of a hero, from 0."""
    return [f"{p}_{n + 1}" if n else p for p in HERO_PICTURES]


def drawings(spec: PlatformSpec) -> dict[str, Any]:
    """What a person can draw again: pictures as rows of dots, and the colors."""
    label = {"hero0": "You", "hero1": "You, step 1", "hero2": "You, step 2", "herojump": "You, jumping", "herodead": "You, hurt"}
    label |= {f"{k}{i}": f"{k.capitalize()}, picture {i + 1}" for k in FOES for i in (0, 1)}
    label |= {"puff": "Cloud", "heroclimb": "You, climbing", "lift": "Moving platform"}
    label |= {"boss0": "Boss, picture 1", "boss1": "Boss, picture 2"}
    first, paint = assets.with_own(HERE / "art.txt", None, {}, COPIES), colors(spec)
    now = assets.with_own(HERE / "art.txt", None, spec.sprites, COPIES)
    names = ["Shared dark", "Shared light", "You", *(k.capitalize() for k in FOES), "Moving platform", "Boss"]
    who = [x.capitalize() if len(x) > 2 else x for x in spec.heroes]
    several = len(who) > 1
    ids, every = list(COLORS), [(n, n.startswith("hero") and "player") for n in PICTURES]
    if spec.throwing:
        label |= {"throw0": "What you throw, picture 1", "throw1": "What you throw, picture 2"}
        names.append("What you throw")
        every += [(n, "throw") for n in THROWN]
    else:
        ids.remove("throw")
    if who:
        names[2] = who[0]
        label |= {n: label[n].replace("You", who[0]) for n in HERO_PICTURES}
    if several:
        for i, x in enumerate(who[1:], 1):
            ids.append(HERO_COLORS[i])
            names.append(x)
            for a, b in zip(hero_pictures(0), hero_pictures(i), strict=True):
                label[b] = label[a].replace(who[0], x)
                every.append((b, HERO_COLORS[i]))
    return {
        "colors": [{"id": i, "label": n, "color": paint[i]} for i, n in zip(ids, names, strict=True)],
        "shared": ["dark", "light"],
        **tile_set(),
        "pictures": [
            {
                "id": n,
                "label": label[n],
                "mirror": False,
                "color": hero or ("light" if n == "puff" else n if n == "lift" else n[:-1]),
                "below": None,
                "rows": now[n],
                "original": first[n],
            }
            for n, hero in every
        ],
    }


def pictures(spec: PlatformSpec) -> list[bytes]:
    """Everybody looking to the right, then all of them looking to the left."""
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)
    return [assets.sprite([x[::-1] if left else x for x in art[n]]) for left in (False, True) for n in PICTURES] + [
        assets.sprite(art[n]) for n in THROWN if spec.throwing
    ]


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


@lru_cache(maxsize=1)
def skylines() -> dict[str, tuple[dict[str, tuple[str, int]], list[str]]]:
    """What stands far behind the looks that have it: what each letter is, tile and color, and 11 rows of 32 letters."""
    out: dict[str, tuple[dict[str, tuple[str, int]], list[str]]] = {}
    for line in (HERE / "skylines.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("= "):
            here = out[line[2:]] = ({}, [])
        elif line and not line.startswith("# "):
            letter, *what = line.split()
            if what:
                here[0][letter] = (what[0], int(what[1]))
            else:
                here[1].append(line)
    if any(len(m) != ROWS or any(len(r) != 32 or set(r) - {".", *k} for r in m) for k, m in out.values()):
        raise ValueError("A skyline is 32 by 11 blocks.")
    return out


def look(theme: str) -> dict[str, Any]:
    """The colors of a theme by name, for the page that draws levels."""
    ground, one, two, own = LOOKS[theme]
    return {"ground": ground, "one": one, "two": two, "own": own}


def tile_set() -> dict[str, Any]:
    """The tiles as dots and their colors, so the page can show a level as the game does."""
    art = tiles()
    return {
        "tiles": art,
        "looks": {t: look(t) for t in THEMES},
        "skylines": {t: {"tiles": {k: list(v) for k, v in key.items()}, "rows": m} for t, (key, m) in skylines().items()},
        "things": dict(zip(THINGS, THING_COLORS, strict=True)),
    }


def far_away(spec: PlatformSpec, themes: list[str], lv: list[dict[str, Any]], places: dict[str, int]) -> str:
    """The skylines and the signs, for "scroll.asm"."""
    kinds, maps = [("", 0)], {}
    for t in themes:
        if t in SKYLINES:
            key, drawn = skylines()[t]
            kinds += [x for x in dict.fromkeys(key.values()) if x not in kinds]
            maps[t] = [kinds.index(key[drawn[r][c]]) if drawn[r][c] != "." else 0 for c in range(32) for r in range(ROWS)]
    parts = sign_cells(spec.plan) or {("    ", 1): 0}
    letters = [[assets.codes(what)[i] for what, _ in parts] for i in range(4)]
    hidden = any(doors_of(x["rooms"]) for x in lv)
    if hidden:  # its picture stands where the font has no letters
        letters = [x + [DOOR_AT + i] * 2 for i, x in enumerate(letters)]
    out = [
        rows("bdtile", [places.get(n, 0) for n, _ in kinds]),
        rows("bdcol", [8 + c for _, c in kinds]),
        split("bdlo", "bdhi", [ROWS * c for c in range(32)]),
        "".join(f"{'' if i else 'thbdlo:'} .byte {f'<bd{t}' if t in maps else 0}\n" for i, t in enumerate(themes)),
        "".join(f"{'' if i else 'thbdhi:'} .byte {f'>bd{t}' if t in maps else 0}\n" for i, t in enumerate(themes)),
        *(rows(f"bd{t}", m) for t, m in maps.items()),
        *(rows(f"sg{i}", x) for i, x in enumerate(letters)),
        rows("sgcol", [c for _, c in parts] + [DOOR_COLOR] * 2 * hidden),
        "".join(f"{'' if i else 'lvsglo:'} .byte <ls{i}\n" for i in range(len(lv))),
        "".join(f"{'' if i else 'lvsghi:'} .byte >ls{i}\n" for i in range(len(lv))),
    ]
    for i, x in enumerate(lv):
        data: dict[int, int] = {}
        for sign in x["signs"]:
            if sign.screen > len(x["rooms"]):
                continue
            for col, what in cells_of_sign(sign):
                if x["rooms"][sign.screen - 1][sign.row][col] == "." and what.strip():
                    at = 0xC200 + ((sign.screen - 1) * COLS + col) * ROWS + sign.row
                    data[at] = 16 + parts[what, sign.color]
        out.append(rows(f"ls{i}", [b for at, n in data.items() for b in (at & 255, at >> 8, n)] + [0, 0, 0]))
    return "".join(out)


def packed(rooms: list[list[str]], scroll: bool) -> list[int]:
    """Screens as the engine keeps them: two cells in a byte."""
    cells = [c for room in rooms for c in numbers(room)[:220]]
    if scroll:  # column by column
        cells = [cells[n + r * COLS + c] for n in range(0, len(cells), 220) for c in range(COLS) for r in range(ROWS)]
    return [a << 4 | b for a, b in zip(cells[::2], cells[1::2], strict=True)]


def generate(spec: PlatformSpec, first: int = 0) -> str:
    """The whole source. ``first``: the level a game begins with, only for trying it."""
    logo, paint = PALETTES[spec.palette][2], colors(spec)
    lv = levels(spec)
    kinds = ["scroll" if spec.scroll else "rooms", *(["heroes"] if len(spec.heroes) > 1 else [])]
    if any(x["lesson"] for x in lv):
        kinds.append("lessons")
    if any(x["quiz"] for x in lv):
        kinds.append("quiz")
    if any(x["picture"] for x in lv):
        kinds.append("pages")
    if spec.scroll and any(doors_of(x["rooms"]) for x in lv):
        kinds.append("secrets")
    moves = [MOVES.index(x) for x in spec.moves[: max(1, len(spec.heroes))]]
    if spec.scroll and any(moves):
        kinds.append("moves")
    if two := spec.two_players and not first:
        kinds.append("two")
    if spec.throwing:
        kinds.append("throws")
    grey = 12
    pic = {n: 160 + i for i, n in enumerate(PICTURES)}
    used = [n for n in range(4) if any("wjfs"[n] in r for x in lv for room in x["rooms"] for r in room)]
    places = [40, *(40 + round((i + 1) * 100 / max(len(used), 1)) for i in range(len(used)))]  # in steps of 2 dots
    where = {-1: places[0], **dict(zip(used, places[1:], strict=True))}
    climbs = any("H" in row for x in lv for room in x["rooms"] for row in room)
    help_line = "FIRE JUMPS, UP AND DOWN ON LADDERS" if climbs else "LEFT, RIGHT, AND FIRE OR UP TO JUMP"
    if spec.throwing:
        help_line = "FIRE JUMPS, DOWN THROWS"
    if "moves" in kinds:
        help_line = "FIRE JUMPS, DOWN THROWS, BOTH: SPECIAL" if spec.throwing else "FIRE JUMPS, DOWN AND FIRE: SPECIAL"
    # ---- texts: row, column (None: in the middle), color, text
    title = [
        (1, None, grey, spec.presents or " "),
        (7, None, logo[2], spec.tagline or " "),
        (9, 10, 1, "HIGH SCORE"),
        (11, None, 15, "FIND ALL KEYS, THEN REACH THE DOOR"),
        (19, None, 11, help_line),
        (24, None, grey, spec.author or " "),
    ]
    if len(spec.heroes) > 1:
        title.append((13, None, 11, "LEFT, RIGHT - WHO PLAYS?"))
    win = [2, 4, 6, 8] if len(spec.win_lines) > 3 else [3, 5, 7]
    more = [
        ("THUD", 0, 1, 3, "SCORE"),
        ("THUD2", 0, 15, 3, "L"),
        ("THUD3", 0, 22, 3, "KEYS"),
        ("THUD4", 0, 29, 3, "TIME"),
        ("THUD5", 0, 38, 2, [85]),
        ("TREADY", 1, None, 7, "GET READY"),
        ("TPAUSE", 1, None, 7, "PAUSE - FIRE TO GO ON"),
        ("TLATE", 1, None, 7, "THE TIME IS OVER"),
        ("TBOSS", 1, None, 7, "NOW BEAT THE BOSS!"),
        ("TOPEN", 1, None, 7, "THE DOOR IS OPEN!"),
        ("TCLEAR", 8, None, 13, "LEVEL COMPLETE"),
        ("TTIME", 11, 11, grey, "TIME LEFT"),
        ("TLEFT", 13, 11, grey, "COINS LEFT"),
        ("TALL", 13, None, 7, "ALL COINS FOUND! 5000 BONUS"),
        ("TOVER", 8, None, 10, "GAME OVER"),
        ("TSCORE", 13, 14, grey, "SCORE"),
        ("THIGH", 16, None, 7, "NEW HIGH SCORE!"),
        ("TFIRE", 22, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        ("TSAVE", 20, None, grey, "SAVING"),
        *((f"TWIN{i or ''}", win[i], None, 13 if i else 7, x or " ") for i, x in enumerate(spec.win_lines)),
    ]
    if two:
        more += [
            ("THUDP1", 0, 1, 7, "PLR 1"),
            ("THUDP2", 0, 1, 3, "PLR 2"),
            ("TPLAY1", 1, None, 7, "PLAYER 1 - GET READY"),
            ("TPLAY2", 1, None, 3, "PLAYER 2 - GET READY"),
            ("TONE", 21, None, 15, "1 PLAYER - UP OR DOWN FOR 2"),
            ("TTWO", 21, None, 7, "2 PLAYERS TAKE TURNS - UP OR DOWN"),
            ("TPICK", 13, None, 11, "LEFT, RIGHT - WHO PLAYS?"),
            ("TPICK1", 13, None, 7, "PLAYER 1: LEFT, RIGHT, THEN FIRE"),
            ("TPICK2", 13, None, 3, "PLAYER 2: LEFT, RIGHT, THEN FIRE"),
            ("TBOTH", 0, 4, 7, "PLAYER 1"),
            ("TBOTH2", 0, 23, 3, "PLAYER 2"),
            ("TNEXT1", 18, None, 7, "FIRE: PLAYER 1 GOES ON"),
            ("TNEXT2", 18, None, 3, "FIRE: PLAYER 2 GOES ON"),
            ("TWON1", 18, None, 7, "PLAYER 1 WINS!"),
            ("TWON2", 18, None, 3, "PLAYER 2 WINS!"),
            ("TDRAW", 18, None, 13, "A DRAW!"),
        ]
    if "quiz" in kinds:
        more += [
            ("TQUIZ", 2, None, 7, "ONE QUESTION"),
            ("TQHELP", 22, None, grey, "UP, DOWN: CHOOSE - FIRE: ANSWER"),
            ("TRIGHT", QUIZ_SAYS, None, 13, "RIGHT!"),
            ("TBEST", QUIZ_SAYS, None, 13, "RIGHT! 1000 POINTS"),
            ("TWRONG", QUIZ_SAYS, None, 10, "NOT QUITE. TRY AGAIN"),
        ]
    if "secrets" in kinds:
        more.append(("TSECRET", 1, None, 7, "SECRET FOUND! PULL DOWN AT THE DOOR"))
    texts = title + [m[1:] for m in more] + [(1, None, 1, x["name"] or " ") for x in lv]
    heroes = spec.heroes if len(spec.heroes) > 1 else []
    first_hero = len(texts)
    named = heroes
    if "moves" in kinds:
        named = [f"{x}: {MOVE_NAMES[m]}" if m else x for x, m in zip(heroes, moves + [0] * 12, strict=False)]
    dark = (0, 2, 6, 8, 9, 11)  # hard to read on black
    texts += [(14, None, 1 if paint[HERO_COLORS[i]] in dark else paint[HERO_COLORS[i]], x) for i, x in enumerate(named)]
    lessons = []  # where the texts of each level begin and end
    for x in lv:
        lessons.append((len(texts), len(texts) + len(x["lesson"])))
        texts += [(16 + i + (i > 0), None, 1 if i else 7, line or " ") for i, line in enumerate(x["lesson"])]
    cards = []  # those of each secret room, two for each level
    for x in lv:
        for card in [*x["secrets"], [], []][:2]:
            cards.append((len(texts), len(texts) + len(card)))
            texts += [(4 + i + (i > 0), None, 1 if i else 7, line or " ") for i, line in enumerate(card)]
    questions = []  # and those of its question
    for x in lv:
        first_line, q = len(texts), x["quiz"]
        if q:
            texts += [(5 + 2 * i, None, 1, line or " ") for i, line in enumerate(q["ask"])]
            texts += [(QUIZ_TOP + 2 * i, 7, 3, line) for i, line in enumerate(q["answers"])]
        questions.append((first_line, len(texts)))
    themes = [t for t in THEMES if any(x["theme"] == t for x in lv)]  # only those of this game
    jump, up = JUMP & 0xFFFF, SPRING_UP & 0xFFFF
    const = {
        "QZTOP": 40 * QUIZ_TOP + 5,
        "QZSAYS": QUIZ_SAYS,
        "QZOK": 4,
        "QZBAD": 6,
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "FRAMELINE": FRAMELINE,
        "MCOL1": paint["dark"],
        "MCOL2": paint["light"],
        "PCOL": paint["player"],
        "NLIVES": spec.lives,
        "NLEVELS": spec.levels,
        "FIRSTLEVEL": first,
        "NFOE": max([MAX_FOES, *(sum(c in "wjfsmu" for room in x["rooms"] for r in room for c in r) for x in lv)])
        if spec.scroll
        else MAX_FOES,
        "WALKLO": WALK,
        "GRAV": GRAVITY,
        "JUMPHI": jump >> 8,
        "JUMPLO": jump & 255,
        "SPRINGHI": up >> 8,
        "SPRINGLO": up & 255,
        "EXTRALIFE": int(spec.extra_life),
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$68",
        "BASSAD": "$09",
        "BASSSR": "$49",
        "NTITLE": len(title),
        "NHUD": 5,
        "NWIN": len(spec.win_lines),
        "TFIREROW": 22,
        "TSAVEROW": 20,
        "SPHERO": pic["hero0"],
        "SPPUFF": pic["puff"],
        "SPCLIMB": pic["heroclimb"],
        "SPLIFT": pic["lift"],
        "LIFTCOL": paint["lift"],
        "SPBOSS": pic["boss0"],
        "BOSSCOL": paint["boss"],
        "LIFTX": LIFT_X,
        "LIFTY": LIFT_Y,
        "SPLEFT": len(PICTURES),
        "FIRSTTHEME": FIRST_TILE + 4 * len(THINGS),
    }
    if spec.scroll:
        const |= {"backdrop": "$3400", "backdropsize": 1024}  # the second picture, which the game draws itself
    if "moves" in kinds:
        const["DOORAT"] = DOOR_AT
    if "pages" in kinds or "moves" in kinds:  # and the tiles, when a picture takes their place or hidden doors blink
        const |= {"backdrop": "$3400" if spec.scroll else "$3800", "backdropsize": 3072 if spec.scroll else 2048}
    if "secrets" in kinds:
        const |= {"SECRET": 16 + max(1, len(sign_cells(spec.plan))), "SECCOL": SECRET_START}
        const |= {"SECDOOR": SECRET_DOOR[0] * ROWS + SECRET_DOOR[1]}
    if spec.throwing:
        const |= {"THREACH": THROW_REACH, "THRCOL": paint["throw"], "SPTHROW": 160 + 2 * len(PICTURES)}
    if heroes:
        const |= {"NHEROES": len(heroes), "THERO": first_hero}
    sounds = 8 if spec.throwing else 7  # the last one is for throwing
    const |= {m[0]: len(title) + i for i, m in enumerate(more)}
    middle = [where.get(i, 0) for i in range(-1, 4)]
    left = [x * 2 + 12 for x in middle]
    letters = bytearray(assets.charset(spec.title))
    if "quiz" in kinds:
        letters[62 * 8 : 63 * 8] = bytes.fromhex("6078 7E7F 7E78 6000")  # the font has no arrow
    out = [
        source(HERE / "engine.asm", *kinds),
        f"; {spec.title}: made from its design, see design.json\n",
        "".join(f"{k:<9} = {v}\n" for k, v in const.items()),
        rows("foepic", [pic[f"{k}0"] for k in FOES]),
        rows("foecol", [paint[k] for k in FOES]),
        rows("titlex", left),
        rows("titlehi", [x >> 8 for x in left]),
        rows("titlesp", [pic["hero0"], *(pic[f"{k}0"] for k in FOES)]),
        rows("titlecol", [paint["player"], *(paint[k] for k in FOES)]),
        rows("titleon", [int(i in where) for i in range(-1, 4)]),
        split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
        rows("logocol", [logo[i] for i in (0, 1, 2, 3, 3, 2, 1, 0, 0, 1, 2)]),
        rows("hidef", FIRST_SCORE),
        rows("hsid", score_id(spec.title)),
        rows("bob", BOB),
        rows("hop", HOP),
        rows("leap", LEAP),
        rows("tileat", [0, 0, 0, *(FIRST_TILE + 4 * i for i in range(len(THINGS)))]),
        rows("tilecol", [0, 0, 0, *(8 + c for c in THING_COLORS)]),
        # ---- effects: step, coin, jump, beaten or spring, key, level done, hurt
        rows("sflen", (2, 8, 10, 12, 20, 36, 34, 7)[:sounds]),
        rows("sfstart", (0xF0, 0x38, 0x10, 0x30, 0x28, 0x18, 0x50, 0x60)[:sounds]),
        rows("sfstep", (0, 3, 2, -3, 3, 2, -2, -4)[:sounds]),
        rows("sfwave", (0x80, 0x10, 0x10, 0x20, 0x10, 0x10, 0x20, 0x10)[:sounds]),
        rows("sfad", (0x00, 0x08, 0x08, 0x09, 0x09, 0x0B, 0x0B, 0x08)[:sounds]),
        rows("sfsr", (0x00,) * sounds),
        # ---- levels
        rows("lvrooms", [len(x["rooms"]) for x in lv]),
        rows("lvtime", [x["time"] for x in lv]),
        rows("lvtheme", [themes.index(x["theme"]) for x in lv]),
        rows("lvspeed", [s for x in lv for s in x["speeds"]]),
        rows("lvbosshp", [x["boss_hits"] if x["boss"] else 0 for x in lv]),
        rows("lvbosssp", [x["boss_speed"] for x in lv]),
        rows("lvbossx", [x["boss"].x >> 8 if x["boss"] else 0 for x in lv]),
        rows("lvbossy", [x["boss"].y if x["boss"] else 0 for x in lv]),
        rows("lvtens", [48 + (i + 1) // 10 for i in range(len(lv))]),
        rows("lvones", [48 + (i + 1) % 10 for i in range(len(lv))]),
        rows("lvname", [len(title) + len(more) + i for i in range(len(lv))]),
    ]
    starts = [next((r, line.index("P")) for r, line in enumerate(x["rooms"][0]) if "P" in line) for x in lv]
    out += [
        rows("lvstartx", [c * 8 + 4 for _, c in starts]),
        rows("lvstarty", [r * 16 + 16 for r, _ in starts]),
        rows("thback", [LOOKS[t][0] for t in themes]),
        rows("thmc1", [LOOKS[t][1] for t in themes]),
        rows("thmc2", [LOOKS[t][2] for t in themes]),
        rows("thcols", [8 + c for t in themes for c in LOOKS[t][3]]),
        # characters and sprites have fixed places; levels, tunes and texts come behind them
        "        * = $2000\n",
        rows("chars", letters),
        "        * = $2800\n",
        rows("pics", b"".join(pictures(spec))),
        "        * = $3800\n",
    ]
    art = tiles()
    chars = bytearray(assets.charset("")[: FIRST_TILE * 8])
    chars[85 * 8 : 86 * 8] = bytes.fromhex("0066FFFFFF7E3C18")  # a heart
    if "secrets" in kinds:
        chars[DOOR_AT * 8 : DOOR_AT * 8 + 32] = bytes.fromhex(HIDDEN_DOOR)
    if "moves" in kinds:
        for n, shape in MOVE_SIGNS.items():
            chars[n * 8 : n * 8 + 8] = bytes.fromhex(shape)
    for n in (*THINGS, *(f"{t}{i}" for t in themes for i in range(4))):
        chars += tile_chars(art[n])
    # what stands far away: behind the other tiles, then where characters are free
    behind = list(dict.fromkeys(w[0] for t in themes if spec.scroll and t in SKYLINES for w in skylines()[t][0].values()))
    room = [*range(len(chars) // 8, 253, 4), *FREE]
    places_of = dict(zip(behind, room, strict=False))
    if len(places_of) < len(behind):
        raise ValueError("This game has too many different looks for its characters.")
    chars += bytes(max(0, 8 * (max([0, *places_of.values()]) + 4) - len(chars)))
    for n, at in places_of.items():
        chars[at * 8 : at * 8 + 32] = tile_chars(art[n])
    songs = [music.compose(spec.music_seed, spec.mood, 8), music.compose(spec.music_seed + 1, spec.mood, 8)]
    out += [
        rows("playchars", chars),
        "        * = $4000\n",
        rows("fartab", [int((i * 73 + (i * i >> 3)) % 17 == 0) for i in range(256)]),
        rows("songlen", [len(s[0]) for s in songs]),
        rows("songtempo", [s[2] for s in songs]),
        "so1lo:  .byte <so1a,<so1b\nso1hi:  .byte >so1a,>so1b\n",
        "so2lo:  .byte <so2a,<so2b\nso2hi:  .byte >so2a,>so2b\n",
    ]
    for x, s in zip("ab", songs, strict=True):
        out += [rows(f"so1{x}", s[0]), rows(f"so2{x}", s[1])]
    out += [
        split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
        "".join(f"{'lvdatlo:' if not i else ''}        .byte <ld{i}\n" for i in range(len(lv))),
        "".join(f"{'lvdathi:' if not i else ''}        .byte >ld{i}\n" for i in range(len(lv))),
    ]
    bosses = any(x["boss"] for x in lv)
    no_boss = "addboss:\nmoveboss:\nmeetboss:\nbosspic:\nlocboss:\n        RTS\n"
    out.append(source(HERE / "boss.asm", *kinds) if bosses else no_boss)
    if heroes:
        art = assets.with_own(HERE / "art.txt", None, spec.sprites, COPIES)
        at = [PICTURES.index(p) + len(PICTURES) * left for left in (0, 1) for p in HERO_PICTURES]
        out += [
            source(HERE / "heroes.asm"),
            rows("herocol", [paint[HERO_COLORS[i]] for i in range(len(heroes))]),
            split("herotolo", "herotohi", [0x2800 + 64 * i for i in at]),
            split("herosteplo", "herostephi", [63 * i for i in range(len(HERO_PICTURES))]),
            rows("heroturn", [(b & 3) << 6 | (b & 12) << 2 | (b & 48) >> 2 | b >> 6 for b in range(256)]),
            "".join(f"{'' if i else 'herolo:'} .byte <hero{i}s\n" for i in range(len(heroes))),
            "".join(f"{'' if i else 'herohi:'} .byte >hero{i}s\n" for i in range(len(heroes))),
        ]
        for i in range(len(heroes)):
            out.append(rows(f"hero{i}s", b"".join(assets.sprite(art[p])[:63] for p in hero_pictures(i))))
    if two:
        out.append(source(HERE / "turns.asm", *kinds))
    if spec.throwing:
        out.append(source(HERE / "throw.asm", *kinds))
    if "lessons" in kinds:
        out += [rows("lsat", [a for a, _ in lessons]), rows("lsend", [b for _, b in lessons])]
    if "quiz" in kinds:
        out += [
            source(HERE / "quiz.asm", *kinds),
            rows("qzat", [a for a, _ in questions]),
            rows("qzend", [b for _, b in questions]),
            rows("qzmany", [len(x["quiz"]["answers"]) if x["quiz"] else 0 for x in lv]),
            rows("qzright", [x["quiz"]["right"] if x["quiz"] else 255 for x in lv]),
        ]
    if "moves" in kinds:
        out += [
            source(HERE / "moves.asm", *kinds),
            rows("heromove", moves + [0] * (max(1, len(heroes)) - len(moves))),
            rows("mvcols", [(n + 1) * COLS for n in range(MAX_WIDE)]),
        ]
    if "pages" in kinds:
        shown = [page(x["picture"]) if x["picture"] else (0, b"") for x in lv]
        out += [
            source(HERE / "page.asm", *kinds),
            rows("pgrow", [r for r, _ in shown]),
            "".join(f"{'' if i else 'pglo:'} .byte {f'<pg{i}s' if x else 0}\n" for i, (_, x) in enumerate(shown)),
            "".join(f"{'' if i else 'pghi:'} .byte {f'>pg{i}s' if x else 0}\n" for i, (_, x) in enumerate(shown)),
            *(rows(f"pg{i}s", x) for i, (_, x) in enumerate(shown) if x),
        ]
    if "secrets" in kinds:
        doors = [(doors_of(x["rooms"]) + [None, None])[:2] for x in lv]
        at = [0xC200 + (d[0] * COLS + d[1]) * ROWS + d[2] if d else 0 for two_of in doors for d in two_of]
        out += [
            source(HERE / "secret.asm", *kinds),
            split("secalo", "secahi", at),
            rows("secat", [a for a, _ in cards]),
            rows("secend", [b for _, b in cards]),
            "".join(f"{'' if i else 'seclo:'} .byte <se{'ab'[i // 2 + i & 1]}\n" for i in range(2 * len(lv))),
            "".join(f"{'' if i else 'sechi:'} .byte >se{'ab'[i // 2 + i & 1]}\n" for i in range(2 * len(lv))),
            *(rows(f"se{n}", packed([x], True)) for n, x in zip("ab", SECRET_ROOMS, strict=True)),
        ]
    if spec.scroll:
        out += [source(HERE / "scroll.asm", *kinds), scroll_code(), far_away(spec, themes, lv, places_of)]
    for i, x in enumerate(lv):
        out.append(rows(f"ld{i}", packed(x["rooms"], spec.scroll)))
    labels = [f"tx{i}" for i in range(len(texts))]
    out += [
        rows("txrow", [t[0] for t in texts]),
        rows("txat", [(40 - len(t[3])) // 2 if t[1] is None else t[1] for t in texts]),
        rows("txcol", [t[2] for t in texts]),
        "".join(f"        .byte <{n}\n" if i else f"txlo:   .byte <{n}\n" for i, n in enumerate(labels)),
        "".join(f"        .byte >{n}\n" if i else f"txhi:   .byte >{n}\n" for i, n in enumerate(labels)),
    ]
    out += [rows(n, [*(assets.codes(t[3]) if isinstance(t[3], str) else t[3]), 0]) for n, t in zip(labels, texts, strict=True)]
    return "".join(out)
