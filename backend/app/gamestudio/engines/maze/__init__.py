"""A design as source for the maze seen from inside: the fixed engine, and behind it the settings and data of this game."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ... import assets, music
from ..common import FIRST_SCORE, rows, score_file, score_id, source, split
from . import model, view
from .design import COLORS, MazeSpec, auto_plan, look_of, problem

HERE = Path(__file__).resolve().parent
FRAMELINE = 251  # below the picture
# what the player holds, logo colors (dark to light)
PALETTES = {
    "ocean": (14, (6, 14, 3, 1)),
    "ember": (10, (2, 8, 10, 7)),
    "toxic": (13, (11, 5, 13, 1)),
    "violet": (4, (6, 4, 14, 1)),
    "ice": (15, (11, 12, 15, 1)),
}
# ceiling, floor, shade on the walls
LOOK = {"vault": (0, 11, 6), "cellar": (0, 9, 11), "station": (0, 12, 11), "ruins": (0, 8, 9), "lab": (6, 11, 0)}
WALLS = (0, 3, 4, 5, 7, 7, 2, 6, 1)  # colors up to 7: free, four walls, door, red, blue, way out
PICTURES = {
    "sentry_top": "Sentry, upper half",
    "sentry_low": "Sentry, lower half",
    "sentry_step": "Sentry, lower half, a step",
    "sentry_aim": "Sentry, upper half, aiming",
    "crawler": "Crawler",
    "crawler_step": "Crawler, a moment later",
    "warden_top": "Warden, upper half",
    "warden_low": "Warden, lower half",
    "warden_step": "Warden, lower half, a step",
    "warden_aim": "Warden, upper half, aiming",
    "junk": "What is left of them",
    "gem": "Crystal",
    "med": "Health",
    "ammo": "Charge",
    "key": "Key",
    "heavy": "Heavy blaster, on the floor",
    "gun": "What you hold",
    "heavygun": "The heavy blaster in your hand",
    "flash": "Its light",
    "cross": "Cross to aim",
}
FIRST_PICTURE, BUFFERS = 108, 96  # sprites; before them twelve that are put together while playing
LAST = 0xC000  # the engine's own memory begins here
# for each enemy: hits, steps before it shoots, rest after that, speed, health a shot costs, and a touch; points in hundreds
ENEMIES = {"g": (2, 35, 60, 4, 8, 6, 2), "c": (1, 15, 35, 7, 0, 9, 1), "w": (5, 40, 50, 3, 14, 15, 5)}
BOSS_COLOR, HEAVY_COLOR = 4, 3
HARM = {"easy": 0.6, "normal": 1.0, "hard": 1.5}


def levels(spec: MazeSpec) -> list[dict[str, Any]]:
    """What each maze holds. Also used to describe the game in its design."""
    out = []
    for i, x in enumerate(spec.plan or auto_plan(spec)):
        cells = "".join(x.rows)
        out.append(
            {
                "name": x.name,
                "look": look_of(spec, x, i),
                "rows": x.rows,
                "enemies": sum(cells.count(c) for c in model.ENEMIES + model.BOSS),
                "crystals": cells.count("o"),
                "locks": [n for c, n in (("R", "red"), ("B", "blue")) if c in cells],
                "boss": spec.boss_name or "THE KEEPER" if model.BOSS in cells else "",
                "hidden": cells.count("S"),
                "blaster": model.BLASTER in cells,
                "steps": model.look(tuple(x.rows)).steps,
            }
        )
    return out


def problems(spec: MazeSpec) -> list[str]:
    """Mazes drawn by a person that can't be finished. Those made by lot were solved when they were made."""
    return [f"Maze {n}: {what}" for n, x in enumerate(spec.plan, 1) if (what := problem(x))]


def disk_files(spec: MazeSpec) -> list[tuple[str, bytes]]:
    return score_file(spec.title)


def colors(spec: MazeSpec) -> dict[str, int]:
    """The palette by name, with the colors a person chose."""
    first = (0, 1, 8, 14, 10, PALETTES[spec.palette][0])
    return dict(zip(COLORS, first, strict=True)) | spec.colors


OWNER = {"sentry": "sentry", "crawler": "crawler", "warden": "warden", "gun": "tool", "heavygun": "heavy"}


def drawings(spec: MazeSpec) -> dict[str, Any]:
    """What a person can draw again: pictures as rows of dots, and the colors."""
    first, now = assets.read_art(HERE / "art.txt", None), assets.with_own(HERE / "art.txt", None, spec.sprites)
    paint = colors(spec)
    names = ("Shared dark", "Shared light", "Sentry", "Crawler", "Warden", "What you hold")
    fixed = {"junk": 12, "gem": 13, "med": 10, "ammo": 7, "key": 10, "flash": 7, "cross": 15, "heavy": HEAVY_COLOR}
    called = {n: PICTURES[n] for n in fixed}
    return {
        "colors": [{"id": i, "label": n, "color": paint[i]} for i, n in zip(COLORS, names, strict=True)]
        + [{"id": n, "label": called[n], "color": c, "fixed": True} for n, c in fixed.items()],
        "shared": ["dark", "light"],
        "pictures": [
            {
                "id": n,
                "label": label,
                "mirror": False,
                "color": OWNER.get(n.split("_")[0], n),
                "below": None,
                "rows": now[n],
                "original": first[n],
            }
            for n, label in PICTURES.items()
        ],
        # what the page needs to show a maze from inside
        "maze": {"looks": LOOK, "walls": WALLS, "patterns": view.PATTERNS}
        | {"focus": view.FOCUS, "tall": view.TALL, "man": view.MAN},
    }


def _sprites(art: dict[str, list[str]]) -> tuple[list[bytes], dict[str, int]]:
    """All sprites, and where each picture begins."""
    empty = ["." * 12] * 21
    out: list[bytes] = []
    at: dict[str, int] = {}

    def add(name: str, made: list[bytes]) -> None:
        at[name] = FIRST_PICTURE + len(out)
        out.extend(made)

    for who in ("sentry", "warden"):
        add(who, view.man(art[f"{who}_top"], art[f"{who}_low"]))
        add(f"{who}_step", view.man(art[f"{who}_top"], art[f"{who}_step"]))
        add(f"{who}_aim", view.man(art[f"{who}_aim"], art[f"{who}_low"]))
    for name in ("crawler", "crawler_step"):
        add(name, view.man(empty, art[name]))
    for name in ("junk", "gem", "med", "ammo", "key", "heavy"):
        add(name, view.thing(art[name]))
    for name in ("gun", "heavygun", "flash", "cross"):
        add(name, [assets.sprite(art[name])])
    return out, at


def _pointers(name: str, labels: list[str]) -> str:
    half = (("lo", "<"), ("hi", ">"))
    return "".join(f"{name}{end}:\n" + "".join(f"        .byte {sign}{x}\n" for x in labels) for end, sign in half)


PLAYERS = (3, 7)  # the colors of their names; while playing only 0 to 7 are possible


def _maze(rows_: list[str]) -> list[int]:
    """256 cells, how many things there are, and the kind and the cell of each."""
    cells = "".join(rows_)
    looks = model.disguised(cells)
    things = [(model.THINGS[x], i) for i, x in enumerate(cells) if x in model.THINGS]
    seen = [model.CELLS[y] + 8 if x == "S" else model.CELLS.get(x, 0) for x, y in zip(cells, looks, strict=True)]
    return seen + [len(things), *(v for t in things for v in t)]


def generate(spec: MazeSpec, first: int = 0) -> str:
    """The whole source. ``first``: the maze a game begins with, only for trying it."""
    logo, paint, lv, grey = PALETTES[spec.palette][1], colors(spec), levels(spec), 12
    sprites, pic = _sprites(assets.with_own(HERE / "art.txt", None, spec.sprites))
    many, boss = range(len(lv)), spec.boss_name or "THE KEEPER"
    two = spec.two_players and not first  # to try a maze, one player is enough
    help_ = ["UP AND DOWN: WALK", "LEFT AND RIGHT: TURN", "FIRE: SHOOT"]
    if spec.sidestep:
        help_[2] = "FIRE: SHOOT - DOWN AND SIDE: SIDESTEP"
    if two:  # room for the choice below
        help_ = ["UP, DOWN: WALK - LEFT, RIGHT: TURN", help_[2]]
    # ---- texts: row, column (None: in the middle), color, text. While playing only the colors 0 to 7 are possible
    title = [
        (1, None, grey, spec.presents or " "),
        (8, None, logo[2], spec.tagline or " "),
        (10, 10, 1, "HIGH SCORE"),
        *((12 + 2 * i, None, 15, x) for i, x in enumerate(help_)),
        (12 + 2 * len(help_), None, grey, "WALK INTO DOORS, KEYS AND THINGS"),
        (24, None, grey, spec.author or " "),
    ]
    win = [3, 5, 7, 9][: len(spec.win_lines)]
    hud = [(20, 1, 3, "HEALTH"), (20, 9, 3, "SHOTS"), (20, 17, 3, "KEYS"), (20, 25, 3, "LIVES"), (20, 32, 3, "SCORE")]
    hud += [(21, 16, 0, "RED"), (21, 20, 0, "BLUE")]
    more: list[tuple[str, int, int | None, int, str]] = [
        ("TFIRE", 21, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        ("TFAST", 23, None, 13, "FULL SPEED"),
        ("TREADY", 8, 16, 1, "MAZE"),
        ("TGOAL", 14, None, 13, "FIND THE WAY OUT"),
        *(("THUD" if not i else "", *x) for i, x in enumerate(hud)),
        ("TGO", 0, None, 7, "FIND THE WAY OUT"),
        ("TRED", 0, None, 2, "LOCKED: IT NEEDS THE RED KEY"),
        ("TBLUE", 0, None, 6, "LOCKED: IT NEEDS THE BLUE KEY"),
        ("TGOTRED", 0, None, 2, "YOU HAVE THE RED KEY"),
        ("TGOTBLUE", 0, None, 6, "YOU HAVE THE BLUE KEY"),
        ("THIDDEN", 0, None, 7, "A HIDDEN DOOR: 500 POINTS"),
        ("THEAVY", 0, None, 3, "HEAVY BLASTER: EACH HIT COUNTS TWICE"),
        ("TBOSS", 0, None, 7, f"{boss} IS AWAKE"),
        ("TCALL", 0, None, 2, f"{boss} CALLS THE OTHERS"),
        ("TSHUT", 0, None, 7, f"SHUT UNTIL {boss} FALLS"),
        ("TFREE", 0, None, 5, "THE WAY OUT IS FREE"),
        ("TPAUSE", 0, None, 7, "PAUSE - FIRE: GO ON - DOWN: QUIT"),
        ("TOVER", 8, None, 10, "GAME OVER"),
        *(
            ("TCLEAR" if not i else "", *x)
            for i, x in enumerate(
                ((6, None, 7, "YOU ARE OUT!"), (10, 10, 15, "MACHINES"), (12, 10, 15, "CRYSTALS"), (14, 10, 15, "SCORE"))
            )
        ),
        *(("TWIN" if not i else "", win[i], None, 5 if i else 7, x or " ") for i, x in enumerate(spec.win_lines)),
        ("TSCORE", 13, 14, grey, "SCORE"),
        ("THIGH", 16, None, 7, "NEW HIGH SCORE!"),
        ("TSAVE", 18, None, grey, "SAVING"),
    ]
    if two:
        more += [
            ("TONE", 18, None, 15, "1 PLAYER - UP OR DOWN FOR 2"),
            ("TTWO", 18, None, 15, "2 TAKE TURNS - UP OR DOWN FOR 1"),
            *(("TTURN" if n == 1 else "", 5, None, PLAYERS[n - 1], f"PLAYER {n} - GET READY") for n in (1, 2)),
            *(("TTAG" if n == 1 else "", 20, 32, PLAYERS[n - 1], f"PLAYER {n}") for n in (1, 2)),
            *(("TBOTH" if n == 1 else "", 12 + n, 11, PLAYERS[n - 1], f"PLAYER {n}") for n in (1, 2)),
            ("TNEXT1", 21, None, 7, "FIRE: PLAYER 1 GOES ON"),
            ("TNEXT2", 21, None, 7, "FIRE: PLAYER 2 GOES ON"),
            ("TWON1", 21, None, 7, "PLAYER 1 WINS!"),
            ("TWON2", 21, None, 7, "PLAYER 2 WINS!"),
            ("TDRAW", 21, None, 5, "A DRAW!"),
        ]
    names = [(11, None, 7, x["name"] or f"MAZE {i}") for i, x in enumerate(lv, 1)]
    below = [(23, None, 3, x["name"] or f"MAZE {i}") for i, x in enumerate(lv, 1)]
    hints = [(17, None, 15, spec_hint(x)) for x in lv]
    texts = [*title, *(m[1:] for m in more), *names, *below, *hints]
    head = len(title) + len(more)
    harm = HARM[spec.difficulty]
    enemy = [(0,) * 7, *(ENEMIES[c] for c in model.ENEMIES)]
    size = view.SIZES
    const: dict[str, Any] = {
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "FRAMELINE": FRAMELINE,
        "MCOL1": paint["dark"],
        "MCOL2": paint["light"],
        "GUNCOL": paint["tool"],
        "NLEVELS": len(lv),
        "FIRSTLEVEL": first,
        "NLIVES": spec.lives,
        "FIRSTAMMO": spec.shots,
        "LEASTAMMO": 10,
        "LOWAMMO": 5,
        "BOSSHITS": spec.boss_hits,
        "BOSSCOL": BOSS_COLOR,
        "HEAVYCOL": HEAVY_COLOR,
        "BARAT": 24 * 40 + 20 - spec.boss_hits // 2,
        "SHOTTIME": 14,
        "TOONEAR": view._log(0.3),
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$68",
        "BASSAD": "$09",
        "BASSSR": "$49",
        "HUDROW": 21 * 40,
        "NUMAT": 8 * 40 + 22,
        "CLEARAT": 10 * 40 + 26,
        "NTITLE": len(title),
        "NHUD": len(hud),
        "NCLEAR": 4,
        "NWIN": len(spec.win_lines),
        "TFIREROW": 21,
        "TSAVEROW": 18,
        "SPBUF": BUFFERS,
        "SPGUN": pic["gun"],
        "SPHEAVY": pic["heavygun"],
        "SPFLASH": pic["flash"],
        "SPCROSS": pic["cross"],
    }
    const |= {m[0]: len(title) + i for i, m in enumerate(more) if m[0]}
    engine = source(HERE / "engine.asm", "two" if two else "one", "side" if spec.sidestep else "")
    engine = engine.replace("; <DDA>\n", view.rays()).replace("; <DRAW>\n", view.columns())
    look = [LOOK[x["look"]] for x in lv]
    songs = [music.compose(spec.music_seed, spec.mood, 8), music.compose(spec.music_seed + 1, spec.mood, 8)]
    labels = [f"tx{i}" for i in range(len(texts))]
    out = [
        engine,
        f"; {spec.title}: made from its design, see design.json\n",
        "".join(f"{k:<9} = {v}\n" for k, v in const.items()),
        "        * = $4800\n",
        rows("gamechars", view.chars(assets.charset(""))),
        "        * = $5000\n",
        rows("textchars", assets.charset(spec.title)),
        f"        * = ${view.VIEW + 64 * FIRST_PICTURE:04X}\n",
        rows("sprites", b"".join(sprites)),
        "        * = $8000\n",
        view.page_tables(),
        view.tables(),
        split("scrlo", "scrhi", [view.VIEW + 40 * r for r in range(25)]),
        rows("logocol", [logo[i] for i in (0, 1, 2, 3, 3, 2, 1, 0, 0, 1, 2)]),
        rows("hidef", FIRST_SCORE),
        rows("hsid", score_id(spec.title)),
        # ---- effects: tick, shot, nothing, hit, thing, key, their shot, hurt, door, broken, out
        rows("sflen", (5, 10, 6, 7, 12, 24, 14, 16, 16, 26, 40)),
        rows("sfstart", (0x0A, 0x38, 0x08, 0x20, 0x20, 0x18, 0x28, 0x0C, 0x06, 0x1C, 0x18)),
        rows("sfstep", (-1, -4, 0, -2, 3, 2, -1, -1, 1, -1, 1)),
        rows("sfwave", (0x80, 0x80, 0x10, 0x80, 0x10, 0x10, 0x20, 0x20, 0x20, 0x80, 0x10)),
        rows("sfad", (0x05, 0x07, 0x05, 0x06, 0x08, 0x0A, 0x08, 0x09, 0x0A, 0x0B, 0x0B)),
        rows("sfsr", (0,) * 11),
        # ---- rules
        rows("cosw", [round(spec.pace * _cos(i)) for i in range(256)]),
        rows("ehits", [e[0] for e in enemy]),
        rows("eaim", [round(e[1] / (0.7 + 0.3 * harm)) for e in enemy]),
        rows("ewait", [round(e[2] / (0.7 + 0.3 * harm)) for e in enemy]),
        rows("espeed", [e[3] for e in enemy]),
        rows("eshot", [round(e[4] * harm) for e in enemy]),
        rows("etouch", [round(e[5] * harm) for e in enemy]),
        rows("epoints", [e[6] for e in enemy]),
        # ---- pictures
        rows("wcol", [8 + c for c in WALLS]),
        rows("mapcol", [0, *WALLS[1:], *WALLS[1:5]]),
        rows("mapchr", [32, 0, 0, 0, 0, 43, 43, 43, 24, 0, 0, 0, 0]),
        rows("manpic", [0, pic["sentry"], pic["crawler"], pic["warden"]]),
        rows("runpic", [0, pic["sentry_step"], pic["crawler_step"], pic["warden_step"]]),
        rows("aimpic", [0, pic["sentry_aim"], pic["crawler_step"], pic["warden_aim"]]),
        rows("fallpic", [0, *[pic["junk"]] * 3]),
        rows("thpic", [pic["gem"], pic["med"], pic["ammo"], pic["key"], pic["key"], pic["heavy"]]),
        rows("ocol", [paint["sentry"], paint["crawler"], paint["warden"], 13, 10, 7, 10, 14, HEAVY_COLOR]),
        rows("manoff", view.MAN_AT),
        rows("two", view.MAN_TWO),
        rows("thingoff", view.THING_AT),
        rows("wide2", view.DOUBLE),
        rows("third", [8 if d else 4 for d in view.DOUBLE]),
        rows("aimw", [9, 7, 5, 4, 3, 3, 3]),
        rows("left2", [32 if d else 20 for d in view.DOUBLE]),
        rows("high21", [42 if d else 21 for *_, d in size]),
        # ---- mazes
        rows("lvstart", [model.cell_of(tuple(x["rows"]), "P") for x in lv]),
        rows("lvhead", [model.heading(tuple(x["rows"])) for x in lv]),
        rows("lvceil", [x[0] for x in look]),
        rows("lvfloor", [x[1] for x in look]),
        rows("lvshade", [x[2] for x in look]),
        rows("lvtens", [48 + (i + 1) // 10 for i in many]),
        rows("lvones", [48 + (i + 1) % 10 for i in many]),
        rows("lvname", [head + i for i in many]),
        rows("lvname2", [head + len(lv) + i for i in many]),
        rows("lvhint", [head + 2 * len(lv) + i for i in many]),
        _pointers("lvdat", [f"ld{i}" for i in many]),
        *(rows(f"ld{i}", _maze(x["rows"])) for i, x in enumerate(lv)),
        rows("songlen", [len(s[0]) for s in songs]),
        rows("songtempo", [s[2] for s in songs]),
        "so1lo:  .byte <so1a,<so1b\nso1hi:  .byte >so1a,>so1b\n",
        "so2lo:  .byte <so2a,<so2b\nso2hi:  .byte >so2a,>so2b\n",
        *(rows(f"so{v + 1}{x}", s[v]) for x, s in zip("ab", songs, strict=True) for v in (0, 1)),
        split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
        rows("txrow", [t[0] for t in texts]),
        rows("txat", [(40 - len(t[3])) // 2 if t[1] is None else t[1] for t in texts]),
        rows("txcol", [t[2] for t in texts]),
        _pointers("tx", labels),
        *(rows(n, [*assets.codes(t[3]), 0]) for n, t in zip(labels, texts, strict=True)),
    ]
    if two:
        out.append(source(HERE / "turns.asm"))
    return "".join(out)


def _cos(i: int) -> float:
    from math import cos, pi

    return cos(2 * pi * i / 256)


def spec_hint(x: dict[str, Any]) -> str:
    """One line before a maze begins."""
    if x["boss"]:
        return f"{x['boss']} KEEPS THE WAY OUT SHUT"
    if x["hidden"] and x["locks"]:
        return f"{' AND '.join(x['locks']).upper()} KEY, AND A WALL THAT IS A DOOR"
    if x["hidden"]:
        return "ONE OF THE WALLS IS A DOOR"
    if x["locks"]:
        return f"THERE {'IS A' if len(x['locks']) == 1 else 'ARE A'} {' AND A '.join(x['locks']).upper()} KEY"
    if x["blaster"]:
        return "SOMETHING STRONGER LIES IN HERE"
    return f"{x['enemies']} MACHINES ARE AWAKE" if x["enemies"] > 1 else "NOBODY IS HERE. OR IS THERE?"
