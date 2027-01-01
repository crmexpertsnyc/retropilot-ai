"""A design as source for the racing game: the fixed engine, and behind it the settings and data of this game."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ... import assets, music
from ..common import FIRST_SCORE, rows, score_file, score_id, source, split
from . import model, roll
from .design import COLORS, RacingSpec, auto_plan, look_of, problem
from .ground import FIRST, MOST, Ground, art
from .model import COLS, line_of, race, rival_speeds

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
# the ground, the road, shade (and water), and light, which can only be one of the colors 1 to 7
LOOK = {"country": (5, 11, 6, 1), "desert": (8, 11, 9, 1), "snow": (1, 12, 14, 2), "city": (11, 0, 6, 7), "coast": (7, 12, 14, 1)}
PICTURES = {
    "car": "You",
    "tilt": "You, steering to the right",
    "side": "You, seen when the car spins",
    "rival": "Rival",
    "rival2": "Another rival",
    "smoke0": "Smoke",
    "smoke1": "Smoke, a moment later",
    "splash": "In the water",
    "flame": "Boost",
    "shot": "A shot",
}
RIVAL_COLORS = (2, 7, 5, 4, 3, 8, 10)
HIT, FLY = 80, 5  # how many steps a car stands that was hit, and how much faster than the player a shot is
POINTS = (30, 20, 10, 5, 5, 5, 5)  # hundreds for each place
PLACES = ("1ST", "2ND", "3RD", "4TH", "5TH", "6TH", "7TH")
LAST = 0xCC00  # the engine's own memory begins here


def rival_colors(spec: RacingSpec) -> list[int]:
    """Six colors that are not that of the player."""
    return [c for c in RIVAL_COLORS if c != colors(spec)["player"]][:6]


def second_color(spec: RacingSpec) -> int:
    """The car of player 2: not like that of player 1, and not like a rival's."""
    taken = {colors(spec)["player"], *rival_colors(spec)}
    return next(c for c in (14, 13, 15, 6) if c not in taken)


def levels(spec: RacingSpec) -> list[dict[str, Any]]:
    """What each track asks of the player. Also used to describe the game in its design."""
    out = []
    for i, x in enumerate(spec.plan or auto_plan(spec)):
        r = race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank)
        out.append(
            {
                "name": x.name,
                "look": look_of(spec, x, i),
                "laps": x.laps,
                "rivals": x.rivals,
                "pace": x.pace,
                "goal": x.goal,
                "tank": x.tank,
                "rows": x.rows,
                "steps": r.steps,
                "place": r.place,
            }
        )
    return out


def _ground(spec: RacingSpec) -> Ground:
    g = Ground()
    for i, x in enumerate(spec.plan or auto_plan(spec)):
        g.add(tuple(x.rows), look_of(spec, x, i))
    return g


def problems(spec: RacingSpec) -> list[str]:
    """Tracks drawn by a person that can't be raced. Those made by lot were driven when they were made."""
    out = [f"Track {n} {what}" for n, x in enumerate(spec.plan, 1) if (what := problem(x))]
    if not _ground(spec).fits:
        out.append(f"The tracks need more than {MOST} different characters. Fewer landscapes in one game help")
    return out


def disk_files(spec: RacingSpec) -> list[tuple[str, bytes]]:
    return score_file(spec.title)


def colors(spec: RacingSpec) -> dict[str, int]:
    """The palette by name, with the colors a person chose."""
    return dict(zip(COLORS, (0, 1, PALETTES[spec.palette][0]), strict=True)) | spec.colors


def drawings(spec: RacingSpec) -> dict[str, Any]:
    """What a person can draw again: pictures as rows of dots, and the colors. And the ground, so the page shows a track as
    the game does."""
    first, now = assets.read_art(HERE / "art.txt", None), assets.with_own(HERE / "art.txt", None, spec.sprites)
    paint = colors(spec)
    return {
        "colors": [
            {"id": i, "label": n, "color": paint[i]} for i, n in zip(COLORS, ("Shared dark", "Shared light", "You"), strict=True)
        ],
        "shared": ["dark", "light"],
        "tiles": art(),
        "looks": {k: {"ground": g, "one": road, "two": shade, "own": [light]} for k, (g, road, shade, light) in LOOK.items()},
        "pictures": [
            {
                "id": n,
                "label": label,
                "mirror": False,
                "color": "player",
                "below": None,
                "rows": now[n],
                "original": first[n],
            }
            for n, label in PICTURES.items()
        ],
    }


def _sprites(drawn: dict[str, list[str]]) -> dict[str, list[str]]:
    """All pictures of the game: those that are drawn, and the same car turned and mirrored."""

    def left(x: list[str]) -> list[str]:
        return [r[::-1] for r in x]

    return {
        **{n: drawn[n] for n in PICTURES},
        "tiltl": left(drawn["tilt"]),
        "sidel": left(drawn["side"]),
        "down": drawn["car"][::-1],
        "downr": drawn["tilt"][::-1],
        "downl": left(drawn["tilt"])[::-1],
    }


TURNS = ("car", "tilt", "side", "downr", "down", "downl", "sidel", "tiltl")


def generate(spec: RacingSpec, first: int = 0) -> str:
    """The whole source. ``first``: the track a game begins with, only for trying it."""
    logo = PALETTES[spec.palette][1]
    paint, lv, grey = colors(spec), levels(spec), 12
    pictures = _sprites(assets.with_own(HERE / "art.txt", None, spec.sprites))
    pic = {n: 160 + i for i, n in enumerate(pictures)}
    # ---- texts: row, column (None: in the middle), color, text
    title = [
        (1, None, grey, spec.presents or " "),
        (8, None, logo[2], spec.tagline or " "),
        (10, 10, 1, "HIGH SCORE"),
        (12, None, 15, "UP: GAS - DOWN: BRAKE - FIRE: SHOOT" if spec.shots else "UP OR FIRE: GAS - DOWN: BRAKE"),
        (14, 10, 7, "BEGIN TRACK"),
        (20, None, 11, "LEFT, RIGHT: ANOTHER TRACK"),
        (24, None, grey, spec.author or " "),
    ]
    win = [2, 4, 6, 8] if len(spec.win_lines) > 3 else [3, 5, 7]
    more = [
        *((f"TPLACE{i or ''}", 6, None, 7 if i < 3 else 1, f"YOU CAME {x}") for i, x in enumerate(PLACES)),
        ("TTIME", 14, 12, grey, "TIME"),
        ("TSCORE", 16, 12, grey, "SCORE"),
        ("TGOOD", 18, None, 5, "GOOD ENOUGH FOR THE NEXT TRACK" if len(lv) > 1 else "GOOD ENOUGH"),
        ("TAGAIN", 20, None, 7, "TRY AGAIN"),
        ("TLOST", 20, None, 10, "THAT WAS THE LAST TRY"),
        ("TOVER", 6, None, 10, "GAME OVER"),
        ("THIGH", 18, None, 7, "NEW HIGH SCORE!"),
        ("TFIRE", 22, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        ("TSAVE", 20, None, grey, "SAVING"),
        *((f"TWIN{i or ''}", win[i], None, 5 if i else 7, x or " ") for i, x in enumerate(spec.win_lines)),
    ]
    if two := spec.two_players and not first:  # to try a track, one player is enough
        more += [
            ("TONE", 16, None, 15, "1 PLAYER - UP OR DOWN FOR 2"),
            ("TTWO", 16, None, 15, "2 PLAYERS TAKE TURNS - UP OR DOWN"),
            ("TBOTH", 14, 12, paint["player"], "PLAYER 1"),
            ("TBOTH2", 16, 12, second_color(spec), "PLAYER 2"),
            ("TNEXT1", 22, None, 7, "FIRE: PLAYER 1 GOES ON"),
            ("TNEXT2", 22, None, 7, "FIRE: PLAYER 2 GOES ON"),
            ("TWON1", 22, None, 7, "PLAYER 1 WINS!"),
            ("TWON2", 22, None, 7, "PLAYER 2 WINS!"),
            ("TDRAW", 22, None, 13, "A DRAW!"),
        ]
    fuel = any(x["tank"] for x in lv)
    names = [(3, None, 1, x["name"] or f"TRACK {i}") for i, x in enumerate(lv, 1)]
    needs = [(18, None, 10, "ONLY THE WINNER GOES ON" if x["goal"] == 1 else f"THE FIRST {x['goal']} GO ON") for x in lv]
    texts = [*title, *(m[1:] for m in more), *names, *needs]
    says = [
        *(("MPLACE" if not i else "", f"YOU CAME {x}!") for i, x in enumerate(PLACES)),
        *(("M3", "3"), ("", "2"), ("", "1"), ("MGO", "GO!")),
        *(("MLAST", "THE LAST LAP!"), ("MPAUSE", "PAUSE - FIRE: GO ON - DOWN: QUIT")),
        *((("MTURN1", "PLAYER 1 - GET READY"), ("", "PLAYER 2 - GET READY")) if two else ()),
        *((("MLOW", "FUEL IS LOW!"), ("MDRY", "OUT OF FUEL")) if fuel else ()),
        *(("", f"{x['name'] or f'TRACK {i}'}: {x['goal']} OF {x['rivals'] + 1} GO ON") for i, x in enumerate(lv, 1)),
    ]
    shooting = {"PSHOTS": "panel+917", "NSHOTS": spec.shots, "SPSHOT": pic["shot"], "NHIT": HIT, "NFLY": FLY}
    const = {
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "FRAMELINE": FRAMELINE,
        "MCOL1": paint["dark"],
        "MCOL2": paint["light"],
        "PCOL": paint["player"],
        **({"PCOL2": second_color(spec)} if two else {}),
        "PTRIES": f"panel+{940 if fuel else 943}",
        "PSPEED": f"panel+{957 if fuel else 955}",
        **({"PFUEL": "panel+947"} if fuel else {}),
        "PPLACE": f"panel+{887 if spec.shots else 888}",
        "PLAP": f"panel+{895 if spec.shots else 899}",
        "PTIME": f"panel+{904 if spec.shots else 911}",
        **(shooting if spec.shots else {}),
        "RIVALCOL": rival_colors(spec)[0],
        "INK": 1,
        "NLEVELS": len(lv),
        "FIRSTLEVEL": first,
        "TRIES": spec.tries,
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$68",
        "BASSAD": "$09",
        "BASSSR": "$49",
        "NTITLE": len(title),
        "NWIN": len(spec.win_lines),
        "TFIREROW": 22,
        "TSAVEROW": 20,
        "SPCAR": pic["car"],
        "SPTILT": pic["tilt"],
        "SPTILTL": pic["tiltl"],
        "SPSIDE": pic["side"],
        "SPSMOKE": pic["smoke0"],
        "SPSPLASH": pic["splash"],
        "SPFLAME": pic["flame"],
        "NKNOCKM": 65536 - model.KNOCK,
        **{
            f"N{n}": getattr(model, n)
            for n in ("TOP", "FAST", "SLOW", "ACC", "PUSH", "LESS", "BRAKE", "DRAG", "GRIP", "SLIP", "CRASH", "SAFE", "SPIN")
        },
        **{f"N{n}": getattr(model, n) for n in ("BOOST", "WAIT", "LOW", "HIGH", "KNOCK", "REST")},
    }
    const |= {m[0]: len(title) + i for i, m in enumerate(more)}
    const |= {m[0]: i for i, m in enumerate(says) if m[0]}
    ground = Ground()
    cells = [ground.add(tuple(x["rows"]), x["look"]) for x in lv]
    tiles = list(ground.tiles)
    if not ground.fits:
        raise ValueError("The tracks need too many different characters.")
    look = [LOOK[x["look"]] for x in lv]
    base = [rival_speeds(x["pace"], 1)[0] for x in lv]
    head = len(title) + len(more)
    out = [
        source(HERE / "engine.asm", "two" if two else "one", "fuel" if fuel else "", "shots" if spec.shots else ""),
        f"; {spec.title}: made from its design, see design.json\n",
        "".join(f"{k:<9} = {v}\n" for k, v in const.items()),
        split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
        rows("logocol", [logo[i] for i in (0, 1, 2, 3, 3, 2, 1, 0, 0, 1, 2)]),
        rows("hidef", FIRST_SCORE),
        rows("hsid", score_id(spec.title)),
        # ---- effects: bump, oil, boost, crash, go, finish, countdown, a shot
        *(
            rows(n, x if spec.shots else x[:7])
            for n, x in (
                ("sflen", (5, 30, 24, 34, 24, 40, 8, 12)),
                ("sfstart", (0x0A, 0x28, 0x10, 0x20, 0x30, 0x20, 0x18, 0x40)),
                ("sfstep", (-1, -1, 2, -1, 0, 1, 0, -4)),
                ("sfwave", (0x80, 0x10, 0x20, 0x80, 0x10, 0x10, 0x10, 0x20)),
                ("sfad", (0x05, 0x0A, 0x09, 0x0B, 0x0A, 0x0B, 0x06, 0x08)),
                ("sfsr", (0x00,) * 8),
            )
        ),
        # ---- rules
        rows("sidel", [x & 255 for x in model.SIDE]),
        rows("sideh", [x >> 8 for x in model.SIDE]),
        rows("rvcol", rival_colors(spec)),
        rows("rvpic", [pic["rival2" if i % 2 else "rival"] for i in range(6)]),
        rows("turns", [pic[n] for n in TURNS]),
        rows("points", POINTS),
        # ---- tracks
        rows("lvrows", [len(x["rows"]) for x in lv]),
        rows("lvlaps", [x["laps"] for x in lv]),
        rows("lvriv", [x["rivals"] for x in lv]),
        rows("lvgoal", [x["goal"] for x in lv]),
        rows("lvtank", [x["tank"] for x in lv]) if fuel else "",
        split("lvspl", "lvsph", base),
        rows("lvback", [x[0] for x in look]),
        rows("lvroad", [x[1] for x in look]),
        rows("lvshade", [x[2] for x in look]),
        rows("lvlight", [8 + x[3] for x in look]),
        rows("lvtens", [48 + (i + 1) // 10 for i in range(len(lv))]),
        rows("lvones", [48 + (i + 1) % 10 for i in range(len(lv))]),
        rows("lvname", [len(says) - len(lv) + i for i in range(len(lv))]),
        rows("lvtitle", [head + i for i in range(len(lv))]),
        rows("lvneed", [head + len(lv) + i for i in range(len(lv))]),
        # characters and sprites have fixed places; the road's loops, tracks, tunes and texts come behind them
        "        * = $2000\n",
    ]
    # on the panel letters are holes in black, so a car can be hidden behind it. The last character stays empty
    chars = bytearray(b ^ 0xFF for b in assets.charset("")[: 64 * 8]) + bytes([0xAA] * 8)
    chars += bytes(FIRST * 8 - len(chars)) + b"".join(ground.chars)
    chars += bytes(2048 - len(chars))
    songs = [music.compose(spec.music_seed, spec.mood, 8), music.compose(spec.music_seed + 1, spec.mood, 8)]
    out += [
        rows("chars", assets.charset(spec.title)),
        "        * = $2800\n",
        rows("pics", b"".join(assets.sprite(x) for x in pictures.values())),
        "        * = $3800\n",
        rows("playchars", chars),
        "        * = $4000\n",
        roll.code(),
        rows("tkind", [t[0] for t in tiles]),
        *(rows(n, [t[k] for t in tiles]) for n, k in (("tupl", 1), ("tupr", 2), ("tlol", 3), ("tlor", 4))),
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

    def row(text: str) -> list[int]:
        return assets.codes(text.center(40))

    many = range(len(lv))
    panel = [64] * 40
    below = " SCORE 000000 TRIES 3 FUEL 000 SPEED 000" if fuel else " SCORE 000000    TRIES 3     SPEED 000"
    above = " PLACE 1/6 LAP 1/3 TIME 0:00.0 SHOTS 3" if spec.shots else "  PLACE 1/6    LAP 1/3    TIME 0:00.0"
    for line in (above, below):  # where the engine writes
        panel += assets.codes(line.ljust(40))
    labels = [f"tx{i}" for i in range(len(texts))]
    out += [
        split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
        rows("panels", panel),
        pointers("msg", [f"ms{i}" for i in range(len(says))]),
        *(rows(f"ms{i}", row(x[:40])) for i, (_, x) in enumerate(says)),
        pointers("lvmap", [f"ld{i}" for i in many]),
        pointers("lvend", [f"le{i}" for i in many]),
        pointers("lvln", [f"ln{i}" for i in many]),
        *(rows(f"ld{i}", x[: -2 * COLS]) + rows(f"le{i}", x[-2 * COLS :]) for i, x in enumerate(cells)),
        *(rows(f"ln{i}", line_of(tuple(x["rows"])).at) for i, x in enumerate(lv)),
        rows("txrow", [t[0] for t in texts]),
        rows("txat", [(40 - len(t[3])) // 2 if t[1] is None else t[1] for t in texts]),
        rows("txcol", [t[2] for t in texts]),
        pointers("tx", labels),
        *(rows(n, [*assets.codes(t[3]), 0]) for n, t in zip(labels, texts, strict=True)),
    ]
    if two:
        out.append(source(HERE / "turns.asm"))
    return "".join(out)
