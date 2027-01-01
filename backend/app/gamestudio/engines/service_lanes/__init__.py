"""A design as source for the lane game: the fixed engine, and behind it the settings and data of this game."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ... import assets, music, picture
from ...spec import SKILL
from ..common import FIRST_SCORE, rows, score_file, score_id, source, split, within
from .design import BASE, BONUSES, COLORS, HAZARDS, KINDS, MORE, LaneSpec, auto_plan, scene_of

HERE = Path(__file__).resolve().parent
FRAMELINE = 59  # just above the first lane; the others follow every 40 lines
# border, shared dark, player, four kinds of guests, logo colors (dark to light)
PALETTES = {
    "ocean": (0, 6, 14, (3, 2, 5, 7), (6, 14, 3, 1)),
    "ember": (0, 9, 8, (13, 2, 14, 7), (2, 8, 10, 7)),
    "toxic": (0, 11, 13, (3, 2, 14, 7), (11, 5, 13, 1)),
    "violet": (0, 6, 4, (3, 2, 5, 7), (6, 4, 14, 1)),
    "ice": (0, 11, 3, (13, 10, 14, 7), (11, 12, 15, 1)),
}
# the power-ups on the help page: 3 characters wide, 2 high, in free places of the character set
ICONS = [list(range(at, at + 3)) for at in (64, 67, 70, 73, 76, 79, 82, 86, 89, 92)]
ICON_DOTS = ("23", "12", "23", "2", "23")  # which dots of the sprite are seen in one color
SKIN, GIVE, GET = 10, 8, 1
BOSS_COLOR = 15
BOOST_COLORS = (7, 3, 14, 13, 10)  # as bocol in engine.asm
# for each kind of guest, and last for the second visit of the one that comes back
PACE = (1.0, 1.9, 0.85, 1.6, 1.8, 1.1, 1.2, 0.7, 1.0, 1.25)  # how fast it walks
NEEDS = (1, 1, 2, 1, 1, 1, 1, 3, 1, 1)
POINTS = (100, 300, 1000, 2500, 1500, 200, 1500, 3000, 800, 800)
MONEY = (1, 2, 8, 9, 5, 1, 5, 9, 4, 4)  # thousands
MORE_COLORS = (8, 13, 15, 12, 4)  # of the kinds behind the first four
MORE_RULES = ("MAY WALK AWAY", "COMES BACK", "HARD TO SEE", "WANTS THREE", "PAYS LATE")
DEMOS = 4  # how many levels the demonstration shows in turn
# counter, its front, wall, door: one set for each level, then again from the start
THEMES = (
    (8, 9, 11, 12),
    (14, 6, 11, 3),
    (13, 5, 11, 12),
    (4, 6, 11, 14),
    (10, 2, 11, 8),
    (15, 12, 11, 7),
    (3, 14, 6, 1),
    (7, 8, 9, 10),
)
# characters 96 and up, 8 rows each
TILES = {
    37: ("C6CC183066C60000", 0),  # %
    85: ("0066FFFFFF7E3C18", 0),  # a heart for each life
    96: ("FFFFFF00FFFF0000", 0),  # counter
    97: ("FFFFFFFFFFFFFF00", 1),  # its front
    98: ("7E7E7E7E7E7E7E00", 1),
    99: ("FF00000000000000", 2),  # wall
    100: ("FF10101010101010", 2),
    101: ("0FFF8181818181FF", 3),  # door
    102: ("8181818181818181", 3),
    103: ("FF80BFA0A0A0A0A0", 3),
    104: ("A0A0A0A0A0A0A0A0", 3),
    105: ("FF01FD0505050505", 3),
    106: ("0505050505050505", 3),
    107: ("FF00FF0000000000", 3),
    108: ("050505051D1D0505", 3),
}


def levels(spec: LaneSpec) -> list[dict[str, Any]]:
    """What each level asks of the player. Also used to describe the game in its design."""
    skill, out = SKILL[spec.difficulty], []
    for i, level in enumerate(spec.plan or auto_plan(spec)):
        speed = 57 * skill * spec.customer_speed / 100 * level.speed / 100
        gap = within(level.gap / skill, 12, 250)
        more = (1.5 if level.hazards else 1) * (1.4 if "loyal" in level.who else 1)  # who comes on top
        out.append(
            {
                "name": level.name,
                "lanes": level.lanes,
                "customers": level.customers,
                "gap": gap,
                "speeds": [within(speed * p, 12, 500) for p in PACE],
                "back": within(200 * (0.5 + 0.5 * level.speed / 100 * skill), 130, 700),
                "mix": [KINDS.index(level.who[n % len(level.who)]) for n in range(8)],
                "boss": level.boss,
                "bonus": BONUSES.index(level.bonus),
                "bonus_name": level.bonus_name,
                "scene": scene_of(spec, level, i),
                "hazards": [HAZARDS.index(level.hazards[n % len(level.hazards)]) + 1 if level.hazards else 0 for n in range(4)],
                "longest": level.customers * 600 + 2000
                if level.boss
                else round(more * level.customers * gap + 133 * 256 / max(12, speed) + 400),
            }
        )
    return out


def in_use(spec: LaneSpec) -> list[int]:
    """The kinds of guests that come in this game."""
    return sorted({k for x in levels(spec) for k in x["mix"]})


def disk_files(spec: LaneSpec) -> list[tuple[str, bytes]]:
    return score_file(spec.title)


def pictures(spec: LaneSpec) -> tuple[list[bytes], dict[str, int]]:
    """Sprites and their numbers, from 160 up. For the kinds behind the first four see ``more_pictures``."""
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)
    mirror = lambda lines: [x[::-1] for x in lines]  # noqa: E731
    out = [assets.sprite(art[n] + art["playerlegs"]) for n in ("player", "throw")]
    number = {"player": 160}
    for kind in BASE:
        number[kind] = 160 + len(out)
        out += [assets.sprite(art[kind] + art[f"legs{i}"]) for i in (0, 1)]
        out += [assets.sprite(mirror(art[f"{kind}glad"] + art[f"legs{i}"])) for i in (0, 1)]
    for n in ("give", "get0", "get1", *(f"boost{i}" for i in range(5)), "boss0", "boss1"):
        number[n] = 160 + len(out)
        out.append(assets.sprite(art[n]))
    return out, number


def more_pictures(spec: LaneSpec, first: int) -> tuple[list[bytes], dict[str, int]]:
    """Sprites of those of the other kinds that come in this game, and their numbers from ``first`` up."""
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)
    out: list[bytes] = []
    number = {}
    for k in in_use(spec):
        if (kind := KINDS[k]) in MORE:
            number[kind] = first + len(out)
            out += [assets.sprite(art[kind] + art[f"legs{i}"]) for i in (0, 1)]
            out += [assets.sprite([x[::-1] for x in art[f"{kind}glad"] + art[f"legs{i}"]]) for i in (0, 1)]
    return out, number


def colors(spec: LaneSpec) -> dict[str, int]:
    """The palette by name, with the colors a person chose."""
    _, dark, player, kinds, _ = PALETTES[spec.palette]
    return dict(zip(COLORS, (dark, SKIN, player, *kinds, *MORE_COLORS, GIVE, GET, BOSS_COLOR), strict=True)) | spec.colors


def drawings(spec: LaneSpec) -> dict[str, Any]:
    """What a person can draw again: pictures as rows of dots, and the colors."""
    who = dict(zip(KINDS, (*spec.guest_names, *spec.extra_names), strict=True))
    gives, gets, boss = spec.gives, spec.gets, spec.boss_name
    names = ("Shared dark", "Shared skin", "You", *who.values(), gives, gets, boss)
    label = {"player": "You", "throw": "You, sending", "playerlegs": "Your legs"}
    label |= {f"legs{i}": f"Their legs, step {i + 1}" for i in (0, 1)}
    label |= {"give": gives, "get0": f"{gets}, picture 1", "get1": f"{gets}, picture 2", "boss0": boss, "boss1": f"{boss}, hit"}
    label |= {k: n for k, n in who.items()} | {f"{k}glad": f"{n}, served" for k, n in who.items()}
    label |= {f"boost{i}": n for i, n in enumerate(spec.boost_names)}
    color = {"throw": "player", "playerlegs": "player", "legs0": "easy", "legs1": "easy", "get0": "get", "get1": "get"}
    color |= {"boss0": "boss", "boss1": "boss"} | {f"{k}glad": k for k in KINDS} | {f"boost{i}": f"boost{i}" for i in range(5)}
    below = {"player": "playerlegs", "throw": "playerlegs"} | {f"{k}{x}": "legs0" for k in KINDS for x in ("", "glad")}
    first = assets.read_art(HERE / "art.txt", None)
    away = {KINDS[k] for k in range(len(BASE), len(KINDS))} - {KINDS[k] for k in in_use(spec)}  # who does not come in this game
    hidden = away | {f"{k}glad" for k in away}
    now = assets.with_own(HERE / "art.txt", None, spec.sprites)
    paint = colors(spec)
    return {
        "colors": [{"id": i, "label": n, "color": paint[i]} for i, n in zip(COLORS, names, strict=True) if i not in away]
        + [{"id": f"boost{i}", "label": label[f"boost{i}"], "color": c, "fixed": True} for i, c in enumerate(BOOST_COLORS)],
        "shared": ["dark", "skin"],
        "pictures": [
            {"id": n, "label": label[n], "mirror": False, "color": color.get(n, n), "below": below.get(n)}
            | {"rows": rows, "original": first[n]}
            for n, rows in now.items()
            if n not in hidden
        ],
    }


def room(spec: LaneSpec) -> list[int]:
    """Rows 3 to 22 of the screen: for each lane a wall with a door, the way, the counter and its front with the name."""
    out = []
    for lane, name in enumerate(spec.lane_names):
        out += [99] * 5 + [100 if c % 8 == 0 else 99 for c in range(5, 36)] + [103, 107, 107, 105]
        for r, side in ((0, 106), (4, 108)):  # two pictures of 4 x 2 characters, in turn
            row = [32] * 36 + [104, 32, 32, side]
            for i, at in enumerate((8, 17, 26)):
                first = 109 + 8 * ((i + lane) % 2) + r
                row[at : at + 4] = range(first, first + 4)
            out += row
        out += [96] * 40
        out += [97, 32, *assets.codes(name), 32, *[98] * (37 - len(name))]
    return out


def scenes() -> dict[str, bytes]:
    """The backdrops as characters: two pictures of 4 x 2 for each."""
    art: dict[str, list[str]] = {}
    for line in (HERE / "scenes.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("="):
            here = art.setdefault(line[1:].strip(), [])
        elif line and not line.startswith("#"):
            here.append(line)
    out: dict[str, bytes] = {}
    for name, dots in art.items():
        if len(dots) != 16 or any(len(x) != 32 or set(x) - set(".X") for x in dots):
            raise ValueError(f"The backdrop {name} is not 32 by 16 dots.")
        cells = [(r, c) for r in (0, 8) for c in range(0, 32, 8)]
        chars = bytes(sum(128 >> b for b in range(8) if dots[r + y][c + b] == "X") for r, c in cells for y in range(8))
        out[name[:-1]] = out.get(name[:-1], b"") + chars
    return out


def effects(spec: LaneSpec) -> list[tuple[str, str]]:
    """What each power-up does: for the help page, and shorter for the row above the lanes."""
    return [
        ("ALL POINTS COUNT TWICE", "DOUBLE POINTS"),
        ("EVERYBODY WALKS SLOWLY", "ALL SLOW DOWN"),
        ("EVERYBODY HAPPY, ALL STEP BACK", "A FRESH START"),
        (f"CATCHES EVERY {spec.gets} FOR YOU", "AUTO CATCH"),
        ("YOUR NEXT MISTAKE IS FREE", "MISTAKE COVERED"),
    ]


def _icons(chars: bytearray, spec: LaneSpec) -> None:
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)
    for i, on in enumerate(ICON_DOTS):
        lines = [x for x in art[f"boost{i}"] if set(x) != {"."}]
        for r in range(16):
            line = lines[r - 2] if 2 <= r < 2 + len(lines) else "." * 12
            for c in range(3):
                byte = sum((3 if d in on else 0) << (6 - 2 * n) for n, d in enumerate(line[c * 4 : c * 4 + 4]))
                chars[ICONS[2 * i + r // 8][c] * 8 + r % 8] = byte


def hazards(spec: LaneSpec) -> list[str]:
    """What each hazard does, in the row above the lanes."""
    base = ["COUNTER STOPS", f"SLOW {spec.gives}S", "ALL IN A HURRY", "TWO MORE COME"]
    return [*base, "ONE IS LURED AWAY", "ALL WANT ONE MORE", f"{spec.gets}S WAIT", "LEAVERS RETURN"]


def packed(data: list[int]) -> list[int]:
    """Pairs of a number and a byte that comes so many times; 0 is the end."""
    out: list[int] = []
    for b in data:
        if out and out[-1] == b and out[-2] < 255:
            out[-2] += 1
        else:
            out += [1, b]
    return [*out, 0]


def _logo_page(logo: picture.Picture) -> tuple[int, bytes, list[int], list[int]]:
    """First row, characters (letters first), and rows of characters and colors, 40 wide."""
    chars = bytearray(assets.charset("")[:512])  # letters are 0 to 63
    codes: dict[bytes, int] = {bytes(8): 32}
    cells, colors = [], []
    side = (40 - logo.wide) // 2
    rest = 40 - side - logo.wide
    for r in range(logo.tall):
        here = range(r * logo.wide, (r + 1) * logo.wide)
        for i in here:
            shape = logo.shapes[i]
            if shape not in codes:
                codes[shape] = len(chars) // 8
                chars += shape
        cells += [32] * side + [codes[logo.shapes[i]] for i in here] + [32] * rest
        colors += [logo.ground] * side + [logo.colors[i] for i in here] + [logo.ground] * rest
    return max(1, (21 - logo.tall) // 2), bytes(chars), cells, colors


def _a(word: str) -> str:
    return ("AN " if word[0] in "AEIOU" else "A ") + word


def ranks_at(spec: LaneSpec) -> list[int]:
    """The score for each rank, in steps of 5,000 points: parts of what an able player gets in the whole game."""
    able = 0
    for x in levels(spec):
        points = sum(POINTS[k] + 500 + (1300 if KINDS[k] == "loyal" else 0) for k in x["mix"]) / 8
        able += x["customers"] * points * 2.5 + 5000
    return [0, *(max(i, min(199, round(able * part / 5000))) for i, part in enumerate((0.08, 0.2, 0.4, 0.7, 1.2), 1))]


def generate(spec: LaneSpec, first: int = 0) -> str:
    """The whole source. ``first``: the level a game begins with, only for trying it."""
    border, _, _, _, logo = PALETTES[spec.palette]
    paint = colors(spec)
    kinds = [paint[k] for k in KINDS]
    kinds.append(kinds[KINDS.index("loyal")])
    called = [*spec.guest_names, *spec.extra_names]
    lv = levels(spec)
    pics, number = pictures(spec)
    backdrops = scenes()
    gives, gets, guest, word = spec.gives, spec.gets, spec.guest, spec.level_word
    grey = 12
    win_rows = (1, 2, 4, 5) if len(spec.win_lines) > 3 else (1, 3, 5)
    haz = list(zip([*spec.hazard_names, *spec.extra_hazards], hazards(spec), strict=True))
    # ---- texts: row, column (None: in the middle), color, text
    here = in_use(spec)
    used, others = here[:4], [k for k in here if k >= len(BASE)]  # only who comes in this game stands on the title screen
    shown = [(round((i + 0.5) * 40 / len(used)), kinds[k], called[k]) for i, k in enumerate(used)]
    # names stand in one row if they fit, else every other one goes above its picture
    left = [max(0, min(40 - len(n), at - len(n) // 2)) for at, _, n in shown]
    wide = any(x + len(n) >= y for x, y, (_, _, n) in zip(left, left[1:], shown, strict=False))
    title = [
        (1, None, grey, spec.presents or " "),
        (7, None, logo[2], spec.tagline or " "),
        (9, 10, 1, "HIGH SCORE"),
        *((12 if wide and i % 2 else 17, left[i], c, n) for i, (_, c, n) in enumerate(shown)),
        (11, None, 15, f"SEND {_a(gives)}. CATCH THE {gets}!"),
        (24, None, grey, spec.author or " "),
    ]
    more = [
        ("THUD", 0, 0, grey, "SCORE"),
        ("THUD2", 0, 13, grey, word[0]),
        ("THUD3", 0, 17, grey, "SAT"),
        ("THUD4", 0, 25, grey, "COMBO X"),
        ("THUD5", 1, 35 - len(guest), grey, guest + "S"),
        ("TREADY", 2, None, 7, "GET READY"),
        ("TPAUSE", 2, None, 15, "PAUSE - FIRE TO GO ON"),
        ("TWHY", 2, None, 10, f"{_a(guest)} WAITED TOO LONG!"),
        ("TWHY2", 2, None, 10, f"NOBODY WANTED THAT {gives}!"),
        ("TWHY3", 2, None, 10, f"YOU MISSED {_a(gets)}!"),
        ("TCLEAR", 3, None, 13, f"{word} COMPLETE"),
        ("TPERFECT", 5, None, 7, f"PERFECT {word}! 5000 BONUS"),
        ("TREPORT", 8, 6, grey, "SCORE"),
        ("TREPORT2", 10, 6, grey, "CASH"),
        ("TREPORT3", 12, 6, grey, f"{guest}S SERVED"),
        ("TREPORT4", 14, 6, grey, f"{gets}S CAUGHT"),
        ("TREPORT5", 16, 6, grey, "BEST ROW"),
        ("TREPORT6", 18, 6, grey, "SATISFACTION"),
        ("TOVER", 3, None, 10, "GAME OVER"),
        ("THIGH", 6, None, 7, "NEW HIGH SCORE!"),
        ("TFIRE", 22, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        ("TSAVE", 20, None, grey, "SAVING"),
        ("TRANK", 21, 6, grey, "YOUR RANK"),
        *((f"TRANKS{i or ''}", 21, 18, 7, r) for i, r in enumerate(spec.ranks)),
        *((f"TWIN{i or ''}", win_rows[i], None, 13 if i else 7, x or " ") for i, x in enumerate(spec.win_lines)),
        ("THUDP1", 0, 0, 7, "PLR 1"),
        ("THUDP2", 0, 0, 3, "PLR 2"),
        ("TPLAY1", 2, None, 7, "PLAYER 1 - GET READY"),
        ("TPLAY2", 2, None, 3, "PLAYER 2 - GET READY"),
        ("TONE", 23, None, 15, "1 PLAYER - LEFT OR RIGHT FOR 2"),
        ("TTWO", 23, None, 7, "2 PLAYERS TAKE TURNS - LEFT OR RIGHT"),
        ("TBOTH", 0, 4, 7, "PLAYER 1"),
        ("TBOTH2", 0, 23, 3, "PLAYER 2"),
        ("TNEXT1", 19, None, 7, "FIRE: PLAYER 1 GOES ON"),
        ("TNEXT2", 19, None, 3, "FIRE: PLAYER 2 GOES ON"),
        ("TWON1", 19, None, 7, "PLAYER 1 WINS!"),
        ("TWON2", 19, None, 3, "PLAYER 2 WINS!"),
        ("TDRAW", 19, None, 13, "A DRAW!"),
        *((f"TEND{i or ''}", 23 + i, None, 15, x or " ") for i, x in enumerate(spec.end_lines)),
    ]
    names = [x["name"] or " " for x in lv]
    does = effects(spec)
    tricks = (f"ONE MORE {spec.guest}", "ALL OF THEM CHANGE", f"CATCH THE {spec.gets}")
    image = picture.read(spec.logo) if spec.logo else None
    people = [("TPEOPLE", 1, None, 7, "LOOK OUT FOR THESE")]
    for i, k in enumerate(others):
        row, column = 3 + 5 * (i // 2), 5 + 20 * (i % 2)
        people.append((f"TPEOPLN{i}", row, column, kinds[k], called[k]))
        people.append((f"TPEOPLD{i}", row + 1, column, 15, MORE_RULES[k - len(BASE)]))
        people.append((f"TPEOPLP{i}", row + 2, column, grey, f"{POINTS[k]}{' THEN 800' if KINDS[k] == 'loyal' else ' POINTS'}"))
    people.append(("TPEOPLF", 24, None, grey, f"PRESS FIRE IN PORT {spec.joystick_port}"))
    around = "ENDLESS PLAY: ROUND   "
    more += [
        *people,
        ("TMORE", 19, None, 7, "PRESS FIRE TO PLAY ON WITHOUT END"),
        ("TROUND", 2, None, 7, around),
        ("TDEMO", 24, None, 7, f"DEMONSTRATION - PRESS FIRE IN PORT {spec.joystick_port}"),
    ]
    more += [
        ("THELP", 1, None, 7, "CATCH THESE IN YOUR LANE"),
        *((f"THELPN{i}", 4 + 4 * i, 8, BOOST_COLORS[i], n) for i, n in enumerate(spec.boost_names)),
        *((f"THELPD{i}", 5 + 4 * i, 8, 15, d[0]) for i, d in enumerate(does)),
        *((f"THELPI{i}", 4 + 4 * (i // 2) + i % 2, 4, BOOST_COLORS[i // 2], ICONS[i]) for i in range(10)),
        ("THELPF", 24, None, grey, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        *((f"TBOOST{i or ''}", 2, None, BOOST_COLORS[i], f"{n}: {does[i][1]}") for i, n in enumerate(spec.boost_names)),
        *((f"TWARN{i or ''}", 2, None, 10, f"WARNING: {n}") for i, (n, _) in enumerate(haz)),
        *((f"THAZ{i or ''}", 2, None, 10, f"{n}: {d}") for i, (n, d) in enumerate(haz)),
        ("TBOSS", 2, None, 7, f"SEND {gives}S TO {spec.boss_name}"),
        *((f"TTRICK{i or ''}", 2, None, 10, f"{n}: {d}") for i, (n, d) in enumerate(zip(spec.trick_names, tricks, strict=True))),
        ("TBOSSWIN", 2, None, 13, f"{spec.boss_name} IS BEATEN!"),
        ("THITS", 1, 35 - max(10, len(guest)), grey, "HITS TO GO".rjust(11)),
        ("TBNLEFT", 1, 35 - max(10, len(guest)), grey, "TO COME".rjust(11)),
        ("TBNGOT", 2, 12, 13, "YOU GOT    OF 20"),
        ("TBNWATCH", 2, None, 7, "WATCH THE COUNTERS..."),
        ("TBNTURN", 2, None, 13, "NOW YOU: THE SAME ORDER, WITH FIRE"),
        ("TBNALL", 2, None, 13, "ALL OF THEM! 10000 POINTS!"),
        ("TLOGO", 22, None, 0 if image and image.ground else 1, spec.logo_line or " "),
    ]
    texts = title + [m[1:] for m in more] + [(1, 0, 15, n) for n in names]
    todo = (" ", ": CATCH THEM ALL", ": HIT THEM ALL", ":HIT THE ODD ONE", ": REMEMBER THIS")
    texts += [(2, None, 7, (x["bonus_name"] or "BONUS ROUND") + todo[x["bonus"]] if x["bonus"] else " ") for x in lv]
    throw = round(2.6 * 256 * spec.throw_speed / 100)
    const = {
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "FRAMELINE": FRAMELINE,
        "BORDER": border,
        "MCOL1": paint["dark"],
        "MCOL2": paint["skin"],
        "PCOL": paint["player"],
        "PCOL2": next(c for c in (3, 7, 13, 10) if c != paint["player"]),
        "TWOON": int(spec.two_players and not first),
        "GIVECOL": paint["give"],
        "GETCOL": paint["get"],
        "NLIVES": spec.lives,
        "NLEVELS": spec.levels,
        "FIRSTLEVEL": first,
        "GVLO": throw & 255,
        "GVHI": throw >> 8,
        "EXTRALIFE": int(spec.extra_life),
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$68",
        "BASSAD": "$09",
        "BASSSR": "$49",
        "NTITLE": len(title),
        "TITLEWHO": (1 << len(used)) - 1,
        "NPEOPLE": max(1, len(others)),
        "NPTEXT": len(people),
        "PEOPLEON": int(bool(others)),
        "ENDLESSON": int(spec.endless),
        "DEMOON": int(spec.demo and not first),
        "NDEMO": min(DEMOS, spec.levels),
        "ROUNDAT": (40 - len(around)) // 2 + len(around) - 2,
        "NWIN": len(spec.win_lines),
        "NEND": len(spec.end_lines),
        "TFIREROW": 22,
        "TSAVEROW": 20,
        "SPPLAYER": number["player"],
        "SPGIVE": number["give"],
        "SPGET": number["get0"],
        "SPBOSS": number["boss0"],
        "BOSSCOL": paint["boss"],
        "TRICKSON": int(spec.boss_tricks),
        "SPBOOST": number["boost0"],
        "BOOSTSON": int(spec.boosts),
        "HASLOGO": int(image is not None and not first),
    }
    top, logo_chars, cells, cell_colors = _logo_page(image) if image else (0, b"", [], [])
    const |= {"LOGOAT": 0x400 + 40 * top, "LOGOBG": image.ground if image else 0, "LOGO018": 0x1C}
    const |= {m[0]: len(title) + i for i, m in enumerate(more)}
    const.setdefault("TEND", 0)
    out = [
        source(HERE / "engine.asm"),
        f"; {spec.title}: made from its design, see design.json\n",
        "".join(f"{k:<9} = {v}\n" for k, v in const.items()),
    ]
    # ---- kinds of guests. The pictures of the last ones stand behind the others, or behind the logo's characters
    many, extra = more_pictures(spec, 224 if image else 160 + len(pics))
    number = dict.fromkeys(KINDS, 0) | number | extra
    out += [
        rows("typtr", [number[k] for k in (*KINDS, "loyal")]),
        rows("tycol", kinds),
        rows("tyneed", NEEDS),
        rows("tycash", MONEY),
        rows("tythou", [p // 1000 for p in POINTS]),
        rows("tyhund", [p // 100 % 10 for p in POINTS]),
        rows("titlex", [shown[i][0] * 4 + 6 if i < len(used) else 0 for i in range(4)]),
        rows("titlek", [*used, 0, 0, 0][:4]),
        split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
        rows("logocol", [logo[i] for i in (0, 1, 2, 3, 3, 2, 1, 0, 0, 1, 2)]),
        rows("hidef", FIRST_SCORE),
        rows("hsid", score_id(spec.title)),
    ]
    # ---- effects: step, throw, (none), wants more, served, caught, something went wrong, the five power-ups,
    # an alarm, the boss is hit
    out += [
        rows("sflen", (2, 7, 4, 9, 14, 16, 40, 26, 34, 30, 18, 24, 36, 12)),
        rows("sfstart", (0xF0, 0x18, 0x1C, 0x20, 0x20, 0x30, 0x28, 0x18, 0x50, 0x10, 0x60, 0x0C, 0x30, 0x38)),
        rows("sfstep", (0, 4, -2, -1, 3, 4, -1, 5, -2, 2, -5, 1, 2, -4)),
        rows("sfwave", (0x80, 0x10, 0x10, 0x40, 0x10, 0x10, 0x20, 0x20, 0x10, 0x10, 0x20, 0x20, 0x10, 0x80)),
        rows("sfad", (0x00, 0x08, 0x08, 0x08, 0x09, 0x09, 0x0B, 0x0A, 0x0B, 0x0B, 0x09, 0x0A, 0x0B, 0x0A)),
        rows("sfsr", (0x00,) * 14),
    ]
    # ---- characters and sprites have fixed places; the room and the tunes come behind them
    chars = bytearray(assets.charset(spec.title))
    for code, (data, _) in TILES.items():
        chars[code * 8 : code * 8 + 8] = bytes.fromhex(data)
    _icons(chars, spec)
    songs = [music.compose(spec.music_seed, spec.mood, 8), music.compose(spec.music_seed + 1, spec.mood, 8)]
    out += [
        "        * = $2000\n",
        rows("chars", chars[: 109 * 8]),
        rows("backdrop", chars[109 * 8 : 125 * 8]),  # written for each level
        rows("charsrest", chars[125 * 8 :]),
        "        * = $2800\n",
        rows("pics", b"".join(pics)),
        *([rows("pics2", b"".join(many))] if many and not image else []),
        *(["        * = $3000\n", rows("logochars", logo_chars)] if image else []),
        *(["        * = $3800\n", rows("pics2", b"".join(many))] if many and image else []),
        rows("logomap", packed(cells)),
        rows("logocells", packed(cell_colors)),
        rows("map", room(spec)),
        rows("songlen", [len(s[0]) for s in songs]),
        rows("songtempo", [s[2] for s in songs]),
        "so1lo:  .byte <so1a,<so1b\nso1hi:  .byte >so1a,>so1b\n",
        "so2lo:  .byte <so2a,<so2b\nso2hi:  .byte >so2a,>so2b\n",
    ]
    # ---- levels
    out += [
        rows("lvlanes", [x["lanes"] for x in lv]),
        rows("lvcount", [x["customers"] for x in lv]),
        rows("lvgap", [x["gap"] for x in lv]),
        split("lvsplo", "lvsphi", [s for x in lv for s in x["speeds"]]),
        split("lvgtlo", "lvgthi", [x["back"] for x in lv]),
        rows("lvmix", [k for x in lv for k in x["mix"]]),
        rows("lvat", [len(PACE) * i for i in range(len(lv))]),
        rows("lvname", [len(title) + len(more) + i for i in range(len(lv))]),
        rows("lvboss", [int(x["boss"]) for x in lv]),
        rows("lvhaz", [h for x in lv for h in x["hazards"]]),
        rows("lvbonus", [x["bonus"] for x in lv]),
        rows("lvbname", [len(title) + len(more) + len(lv) + i for i in range(len(lv))]),
        "".join(f"{'lvsclo:' if not i else ''}        .byte <sc{x['scene']}\n" for i, x in enumerate(lv)),
        "".join(f"{'lvschi:' if not i else ''}        .byte >sc{x['scene']}\n" for i, x in enumerate(lv)),
        *(rows(f"sc{n}", backdrops[n]) for n in sorted({x["scene"] for x in lv})),
        rows("lvtheme", [32 * (i % len(THEMES)) for i in range(len(lv))]),
        rows("tilecol", [t[TILES[c][1]] if c in TILES else t[2 if c < 117 else 1] for t in THEMES for c in range(96, 128)]),
        rows("rankat", ranks_at(spec)),
    ]
    for x, s in zip("ab", songs, strict=True):
        out += [rows(f"so1{x}", s[0]), rows(f"so2{x}", s[1])]
    out += [
        split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
    ]
    out += [
        rows("pplk", others or [0]),
        rows("pplat", [8 * (i // 2) + i % 2 for i in range(max(1, len(others)))]),
        rows("pplx", [16 + 80 * (i % 2) for i in range(max(1, len(others)))]),
        rows("pplen", [(1 << max(0, min(2, len(others) - 2 * band))) - 1 for band in range(3)]),
    ]
    out += [(HERE / name).read_text(encoding="utf-8") for name in ("bonus.asm", "more.asm", "tricks.asm")]
    # ---- texts can be long, so they stand at the very end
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
