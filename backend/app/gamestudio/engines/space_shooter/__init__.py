"""A design as source for the space shooter: the fixed engine, and behind it the settings and data of this game."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ... import assets, music
from ...spec import COLORS, ROW, SKILL, GameSpec, Wave, auto_plan
from ..common import FIRST_SCORE, score_file, score_id, source
from ..common import rows as _bytes
from ..common import split as _split
from ..common import within as _within

HERE = Path(__file__).resolve().parent
KINDS = ("drifter", "weaver", "hunter", "bruiser")
ANYWHERE = 0x80  # a step that no formation has
# border, shared dark, shared light, ship, four kinds of enemies, two bosses, logo colors (dark to light)
PALETTES = {
    "ocean": (0, 6, 1, 14, (3, 13, 10, 8), (14, 10), (6, 14, 3, 1)),
    "ember": (0, 9, 7, 10, (8, 7, 4, 13), (2, 8), (2, 8, 10, 7)),
    "toxic": (0, 11, 1, 13, (5, 7, 3, 10), (5, 4), (11, 5, 13, 1)),
    "violet": (0, 6, 1, 4, (14, 10, 3, 7), (4, 14), (6, 4, 14, 1)),
    "ice": (0, 11, 1, 15, (3, 14, 12, 10), (3, 15), (11, 12, 15, 1)),
}


def colors(spec: GameSpec) -> tuple[Any, ...]:
    """The palette with the colors a person chose."""
    border, dark, light, ship, kinds, bosses, logo = PALETTES[spec.palette]
    own = spec.colors
    return (
        border,
        own.get("dark", dark),
        own.get("light", light),
        own.get("ship", ship),
        tuple(own.get(k, c) for k, c in zip(KINDS, kinds, strict=True)),
        tuple(own.get(k, c) for k, c in zip(("bossA", "bossB"), bosses, strict=True)),
        logo,
    )


def drawings(spec: GameSpec) -> dict[str, Any]:
    """What a person can draw again: pictures as rows of dots, and the colors."""
    _, dark, light, ship, kinds, bosses, _ = colors(spec)
    names = ("Shared dark", "Shared light", "Your ship", *(k.capitalize() for k in KINDS), "Boss 1", "Boss 2")
    values = (dark, light, ship, *kinds, *bosses)
    first = assets.read_art(HERE / "art.txt")
    now = assets.with_own(HERE / "art.txt", (6, 21), spec.sprites)
    label = {"ship": "Your ship", "bang": "Explosion", "bossA": "Boss 1", "bossB": "Boss 2"}
    out = []
    for name, rows in now.items():
        stem = name.rstrip("0123456789")
        count = f", picture {int(name[len(stem) :]) + 1}" if stem != name else ""
        color = stem if stem in COLORS else "light"
        about = {"id": name, "label": label.get(stem, stem.capitalize()) + count, "mirror": True, "color": color}
        out.append({**about, "rows": rows, "original": first[name]})
    return {
        "colors": [{"id": i, "label": n, "color": v} for i, n, v in zip(COLORS, names, values, strict=True)],
        "shared": ["dark", "light"],
        "pictures": out,
    }


POWER = {"weapon": 0, "shield": 1, "ship": 2, "bomb": 3}


def _course(wave: Wave) -> tuple[int, int, int, int]:
    """Start and step to the side for a formation, and the rims. In steps of 2 dots, as the engine counts."""
    lo, hi = (54, 117) if "weaver" in wave.enemies else (22, 149)  # weavers swing far to both sides
    mid, step = (lo + hi) // 2, (hi - lo) // 5
    start, step = {
        "scattered": (mid, ANYWHERE),
        "left": (lo, 0),
        "middle": (mid, 0),
        "right": (hi, 0),
        "stairs-right": (lo, step),
        "stairs-left": (hi, -step),
        "sides": (lo, hi - lo),
        "row": (mid - step * (wave.count - 1) // 2, step),
    }[wave.formation]
    return start, step, lo, hi


def levels(spec: GameSpec) -> list[dict[str, Any]]:
    """What each level asks of the player. Also used to describe the game in its design."""
    skill, boss, out = SKILL[spec.difficulty], 0, []
    for level in spec.plan or auto_plan(spec):
        boss += level.boss
        speed = _within(256 * skill * spec.enemy_speed / 100 * level.speed / 100, 40, 900)
        fire = _within(5500 / (skill * spec.enemy_fire / 100 * level.fire / 100), 12, 250)
        hard = max(0.0, min(1.0, (80 - 5500 / level.fire) / 45)) * skill
        waves, time, there = [], 0.0, 221 * 256 / speed  # pictures from the top to the bottom
        for w in level.waves:
            start, step, lo, hi = _course(w)
            row = w.formation == "row"
            pause, gap = _within(w.pause / skill, 1, 250), 0 if row else _within(w.gap / skill, 3, 250)
            kinds = [KINDS.index(w.enemies[n % len(w.enemies)]) for n in range(4)]
            waves.append(
                {"count": w.count, "wait": w.wait or row, "gap": gap, "pause": pause, "mix": kinds}
                | {"x": start, "step": step, "lo": lo, "hi": hi}
            )
            # at most six at once: if nobody shoots them, the next one waits until one has left at the bottom
            time += pause + (there if w.wait or row else 0) + max(gap * (w.count - 1), (w.count - 1) // ROW * there)
        out.append(
            {
                "enemies": sum(w.count for w in level.waves),
                "speed": speed,
                "fire": fire,
                "shots": 3 if hard < 0.3 else 2 if hard < 0.95 else 1,
                "boss": boss if level.boss else 0,
                "waves": waves,
                "longest": round(time + there),
            }
        )
    return out


def _bosses(spec: GameSpec) -> list[dict[str, int]]:
    skill, out = SKILL[spec.difficulty], []
    for n in range(max(spec.bosses, 1)):
        hp = _within((26 + 12 * n) * skill * spec.boss_strength / 100, 6, 240)
        out.append(
            {
                "hp": hp,
                "step": -(-hp // 20),
                "rate": _within((62 - 4 * n) / (skill * spec.enemy_fire / 100), 16, 200),
                "style": n % 2,
                "turn": min(3, 1 + n // 3),
                "look": n % 2,
            }
        )
    return out


def _sine(size: int) -> list[int]:
    from math import pi, sin

    return [round(size * sin(2 * pi * i / 256)) for i in range(256)]


def disk_files(spec: GameSpec) -> list[tuple[str, bytes]]:
    return score_file(spec.title)


def generate(spec: GameSpec, first: int = 0) -> str:
    """The whole source. ``first``: the level a game begins with, only for trying it."""
    border, dark, light, ship, kinds, boss_colors, logo = colors(spec)
    skill = SKILL[spec.difficulty]
    lv, bo = levels(spec), _bosses(spec)
    # ---- sprites at $2800: numbers from 160
    art = assets.with_own(HERE / "art.txt", (6, 21), spec.sprites)
    pictures: list[bytes] = []
    number: dict[str, int] = {}
    for name in (
        "ship0",
        "ship1",
        "drifter0",
        "drifter1",
        "weaver0",
        "weaver1",
        "hunter0",
        "hunter1",
        "bruiser0",
        "bruiser1",
        "bang0",
        "bang1",
        "bang2",
        "bang3",
    ):
        number[name] = 160 + len(pictures)
        pictures += assets.sprites(art[name])
    number["power"] = 160 + len(pictures)
    pictures += [assets.letter_box(c) for c in "WSLB"]
    for name in ("bossA", "bossB"):
        number[name] = 160 + len(pictures)
        pictures += assets.sprites(art[name])
    # ---- texts: row, column (None: in the middle), color, text
    title = [
        (9, None, logo[2], spec.tagline or " "),
        (12, 15, kinds[0], "DRIFTER    50 POINTS"),
        (15, 15, kinds[1], "WEAVER    100 POINTS"),
        (18, 15, kinds[2], "HUNTER    200 POINTS"),
        (20, 10, 1, "HIGH SCORE"),
        (24, None, 11 if spec.palette != "ice" else 12, spec.author or " "),
    ]
    more = [
        ("THUD", 0, 0, 12, "SCORE"),
        ("THUD2", 0, 13, 12, "HI"),
        ("THUD3", 0, 24, 12, "LV"),
        ("TREADY", 11, 16, 7, "LEVEL"),
        ("TREADY2", 13, None, 1, "GET READY"),
        ("TCLEAR", 11, None, 13, "LEVEL CLEAR"),
        ("TWARN", 11, None, 10, "WARNING! BOSS AHEAD"),
        ("TOVER", 11, None, 10, "GAME OVER"),
        ("THIGH", 13, None, 7, "NEW HIGH SCORE!"),
        ("TPAUSE", 11, None, 15, "PAUSE - FIRE TO GO ON"),
        ("TFIRE", 22, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        ("TSAVE", 15, None, 12, "SAVING"),
        ("TWIN", 10, None, 7, "MISSION COMPLETE!"),
        ("TWIN2", 12, None, 13, "THE STARS ARE SAFE AGAIN"),
    ]
    two = spec.two_players and not first
    second = 13 if ship == 7 else 7  # the ship of player 2
    if two:
        more += [
            ("THUDP1", 0, 0, ship, "PLR 1"),
            ("THUDP2", 0, 0, second, "PLR 2"),
            ("TPLAY1", 13, None, ship, "PLAYER 1 - GET READY"),
            ("TPLAY2", 13, None, second, "PLAYER 2 - GET READY"),
            ("TONE", 23, None, 15, "1 PLAYER - LEFT OR RIGHT FOR 2"),
            ("TTWO", 23, None, 15, "2 PLAYERS TAKE TURNS - LEFT OR RIGHT"),
            ("TBOTH", 19, 4, ship, "PLAYER 1"),
            ("TBOTH2", 19, 23, second, "PLAYER 2"),
            ("TNEXT1", 21, None, 7, "FIRE: PLAYER 1 GOES ON"),
            ("TNEXT2", 21, None, 7, "FIRE: PLAYER 2 GOES ON"),
            ("TWON1", 21, None, 7, "PLAYER 1 WINS!"),
            ("TWON2", 21, None, 7, "PLAYER 2 WINS!"),
            ("TDRAW", 21, None, 13, "A DRAW!"),
        ]
    texts = title + [m[1:] for m in more]
    const = {
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "BGCOL": 0,
        "BORDER": border,
        "MCOL1": dark,
        "MCOL2": light,
        "SHIPCOL": ship,
        **({"SHIPCOL2": second} if two else {}),
        "SHOTCOL": 7,
        "ESHOTCOL": 10 if spec.palette != "ember" else 1,
        "NLIVES": spec.lives,
        "NLEVELS": spec.levels,
        "FIRSTLEVEL": first,
        "FIRERATE": _within(9 * 100 / spec.fire_rate, 4, 20),
        "DROPEVERY": 255 if not spec.power_ups else _within(7 * skill, 5, 14),
        "MAXWEAPON": 3,
        "EXTRALIFE": int(spec.extra_life),
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$68",
        "BASSAD": "$09",
        "BASSSR": "$49",
        "NTITLE": len(title),
        "TFIREROW": 22,
        "TSAVEROW": 15,
        "SPSHIP": number["ship0"],
        "SPBANG": number["bang0"],
        "SPPOW": number["power"],
    }
    across, down = round(320 * spec.player_speed / 100), round(460 * spec.player_speed / 100)
    const |= {"PHLO": across & 255, "PHHI": across >> 8, "PVLO": down & 255, "PVHI": down >> 8}
    const |= {m[0]: len(title) + i for i, m in enumerate(more)}
    out = [
        source(HERE / "engine.asm", "two" if two else "one"),
        f"; {spec.title}: made from its design, see design.json\n",
        "".join(f"{k:<9} = {v}\n" for k, v in const.items()),
    ]
    # ---- levels
    out += [
        _split("lvsplo", "lvsphi", [x["speed"] for x in lv]),
        _bytes("lvfire", [x["fire"] for x in lv]),
        _bytes("lvesd", [x["shots"] for x in lv]),
        _bytes("lvboss", [x["boss"] for x in lv]),
        _bytes("lvtens", [48 + (i + 1) // 10 for i in range(spec.levels)]),
        _bytes("lvones", [48 + (i + 1) % 10 for i in range(spec.levels)]),
    ]
    # ---- kinds of enemies: drifter, weaver, hunter, bruiser
    pointers = [number[k] for k in ("drifter0", "weaver0", "hunter0", "bruiser0")]
    out += [
        _bytes("typtr", pointers),
        _bytes("tycol", kinds),
        _bytes("tyhp", (1, 1, 1, 3 if skill >= 1 else 2)),
        _bytes("tymove", (0, 1, 2, 0)),
        _bytes("tyturn", (3, 2, 0, 2)),
        _bytes("tyrand", (0x7F, 0x3F, 0x7F, 0x7F)),
        _bytes("tybase", (22, 54, 22, 22)),
        _bytes("tysplo", (0, 0, 140, 0)),
        _bytes("tysphi", (0, 0, 0, 0)),
        _bytes("tyscore", (5, 1, 2, 3)),
        _bytes("tyspos", (4, 3, 3, 3)),
        _bytes("ttype", (0, 0, 1, 2)),
        _bytes("titlex", (0, 52, 52, 52)),
        _bytes("titley", (0, 139, 163, 187)),
    ]
    # ---- bosses
    out += [
        _bytes("bohp", [b["hp"] for b in bo]),
        _bytes("bostep", [b["step"] for b in bo]),
        _bytes("borate", [b["rate"] for b in bo]),
        _bytes("bostyle", [b["style"] for b in bo]),
        _bytes("boturn", [b["turn"] for b in bo]),
        _bytes("boptr", [number["bossB" if b["look"] else "bossA"] for b in bo]),
        _bytes("bocol", [boss_colors[b["look"]] for b in bo]),
    ]
    # ---- power-ups: a table to draw from; ships and bombs are rare
    wish = [POWER[p] for p in ("weapon", "shield", "weapon", "shield", "weapon", "bomb", "shield", "ship") if p in spec.power_ups]
    out += [_bytes("putab", [wish[i % len(wish)] for i in range(8)] if wish else [0] * 8), _bytes("pucol", (8, 14, 5, 2))]
    # ---- stars, screen rows, waves
    speed = [0 if i < 5 else 1 if i < 12 else 3 for i in range(20)]
    out += [
        _bytes("stmask", speed),
        _bytes("stcol", [{0: 1, 1: 12, 3: 11}[s] for s in speed]),
        _split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
        _bytes("sinsmall", _sine(16)),
        _bytes("sinwide", _sine(40)),
        _bytes("logocol", [logo[i] for i in (0, 1, 2, 3, 3, 2, 1, 0, 0, 1, 2)]),
        _bytes("hidef", FIRST_SCORE),
        _bytes("hsid", score_id(spec.title)),
    ]
    # ---- texts
    at = [(40 - len(t[3])) // 2 if t[1] is None else t[1] for t in texts]
    names = [f"tx{i}" for i in range(len(texts))]
    out += [
        _bytes("txrow", [t[0] for t in texts]),
        _bytes("txat", at),
        _bytes("txcol", [t[2] for t in texts]),
        "txlo:   .byte " + ",".join(f"<{n}" for n in names) + "\n",
        "txhi:   .byte " + ",".join(f">{n}" for n in names) + "\n",
    ]
    out += [_bytes(n, [*assets.codes(t[3]), 0]) for n, t in zip(names, texts, strict=True)]
    # ---- effects: tick, shot, enemy shot, hit, bang, found something, big bang
    out += [
        _bytes("sflen", (2, 8, 7, 5, 18, 24, 45)),
        _bytes("sfstart", (0xF0, 0x48, 0x1C, 0x20, 0x24, 0x10, 0x30)),
        _bytes("sfstep", (0, -7, -2, 6, -1, 2, -1)),
        _bytes("sfwave", (0x80, 0x20, 0x10, 0x40, 0x80, 0x10, 0x80)),
        _bytes("sfad", (0x00, 0x08, 0x08, 0x06, 0x09, 0x00, 0x0B)),
        _bytes("sfsr", (0x00, 0x00, 0x00, 0x00, 0x00, 0xA8, 0x00)),
    ]
    # ---- characters and sprites have fixed places, the tunes come behind them
    out += [
        "        * = $2000\n",
        _bytes("chars", assets.charset(spec.title)),
        "        * = $2800\n",
        _bytes("pics", b"".join(pictures)),
    ]
    songs = [
        music.compose(spec.music_seed, spec.mood, 8),
        music.compose(spec.music_seed + 1, spec.mood, 8),
        music.compose(spec.music_seed + 2, "tense", 4),
    ]
    out += [
        _bytes("songlen", [len(s[0]) for s in songs]),
        _bytes("songtempo", [s[2] for s in songs]),
        "so1lo:  .byte <so1a,<so1b,<so1c\nso1hi:  .byte >so1a,>so1b,>so1c\n",
        "so2lo:  .byte <so2a,<so2b,<so2c\nso2hi:  .byte >so2a,>so2b,>so2c\n",
    ]
    for x, s in zip("abc", songs, strict=True):
        out += [_bytes(f"so1{x}", s[0]), _bytes(f"so2{x}", s[1])]
    out += [
        _split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        _split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
    ]
    # ---- waves: they can be many, so they stand at the very end
    wv = [w for x in lv for w in x["waves"]]
    first = [sum(len(x["waves"]) for x in lv[:i]) for i in range(len(lv) + 1)]
    out += [
        _bytes("lvfirst", first),
        _bytes("wvcount", [w["count"] | (0x80 if w["wait"] else 0) for w in wv]),
        _bytes("wvwait", [w["pause"] for w in wv]),
        _bytes("wvgap", [w["gap"] for w in wv]),
        _bytes("wvmix", [sum(k << 2 * n for n, k in enumerate(w["mix"])) for w in wv]),
        _bytes("wvx", [w["x"] for w in wv]),
        _bytes("wvstep", [w["step"] for w in wv]),
        _bytes("wvlo", [w["lo"] for w in wv]),
        _bytes("wvhi", [w["hi"] for w in wv]),
    ]
    if two:
        out.append(source(HERE / "turns.asm"))
    return "".join(out)
