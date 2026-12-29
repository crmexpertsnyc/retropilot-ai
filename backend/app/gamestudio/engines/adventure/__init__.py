"""An adventure as source for the C64: the fixed engine, and behind it the world of this game as tables and chains of rules."""

from __future__ import annotations

import re
import textwrap
from pathlib import Path
from typing import Any

from ... import assets, music
from ..common import rows, source, split
from . import art, codes
from .design import AdventureSpec
from .model import Entry, Game, Rulebook
from .world import CARRIED, PLACED, SOUNDS, STEPS, VERB_NAMES, VERBS, Place, fault

HERE = Path(__file__).resolve().parent
FRAMELINE = 251
FIRST_TILE = 96
MOST_TILES = 40  # different blocks in one room, with all states of its things
MOST_VARS = 250
DATA_FROM, DATA_TO = 0x4000, 0x8800
WIDE, HIGH = 38, 6  # a page of text
PALETTES = {
    "ocean": (6, 14, 3, 1),
    "ember": (2, 8, 10, 7),
    "toxic": (11, 5, 13, 1),
    "violet": (6, 4, 14, 1),
    "ice": (11, 12, 15, 1),
}
DARK, SKIN = 9, 10
FACES = {"right": 0, "left": 1, "front": 2}
OPS = {n: i for i, n in enumerate(("end", "set", "add", "say", "talk", "go", "fin", "sound", "wait", "walk", "hint"))}
WORDS = [*VERB_NAMES, "HINT", "MENU", "WITH", "TO", "MORE", "FIRE...", "GO ON", "GIVE ME A HINT", "BEGIN AGAIN"]
WORDS += ["SHOW A CODE FOR LATER", "GO ON WITH A CODE"]
WORDS += ["YOUR CODE. WRITE IT DOWN", "ENTER YOUR CODE", "THIS CODE DOES NOT FIT", "BACK              DELETE"]
# keys of the C64 for the letters of a code, and DEL: line and bit
KEYBOARD = (("DEL",), "3WA4ZSE ", "5RD6CFTX", "7YG8BHUV", "9IJ0MKON", "+PL-.:@,")
KEYS = {k: (r, b) for r, line in enumerate(KEYBOARD) for b, k in enumerate(line)}
KEYS |= {"2": (7, 3), "Q": (7, 6)}


def pages(text: str) -> list[list[str]]:
    """A text as the C64 shows it: pages of up to 6 lines of 38 letters."""
    lines = [x for part in text.split("\n") for x in (textwrap.wrap(" ".join(assets.clean(part).split()), WIDE) or [""])]
    return [lines[i : i + HIGH] for i in range(0, len(lines), HIGH)]


def text_bytes(text: str) -> bytes:
    """Lines parted by 254, pages by 255, and 0 at the end."""

    def page(lines: list[str]) -> bytes:
        gap = b"\xfe\xfe" if len(lines) <= HIGH // 2 else b"\xfe"  # a short page has air between its lines
        return gap.join(bytes(assets.codes(x)) for x in lines)

    return b"\xff".join(page(p) for p in pages(text)) + b"\0"


def step(place: Place | tuple[int, int]) -> int:
    x, y = place if isinstance(place, tuple) else place.at
    return y * STEPS + x


class Tables:
    """Turns the chains of the rulebook into bytes. Every text is kept once."""

    def __init__(self, spec: AdventureSpec):
        self.spec, self.w, self.book = spec, spec.world, Rulebook(spec.world)
        self.texts: dict[bytes, str] = {}
        self.out: list[str] = []
        self.number = {t: i for i, t in enumerate(self.book.things, 1)}
        self.rooms = {r.id: i for i, r in enumerate(self.w.rooms)}
        self.endings = {e.id: i for i, e in enumerate(self.w.endings, 1)}

    def text(self, data: bytes) -> list[str]:
        name = self.texts.setdefault(data, f"s{len(self.texts)}")
        return [f"<{name}", f">{name}"]

    def script(self, then: tuple[tuple[Any, ...], ...], more: list[Any] | None = None) -> list[Any]:
        out: list[Any] = []
        for d in then:
            k = d[0]
            if k in ("set", "add"):
                out += [OPS[k], d[1], d[2] & 255]
            elif k == "say":
                out += [OPS["say"], self.number.get(d[1], 0), *self.text(text_bytes(d[2]))]
            elif k == "talk":
                out += [OPS["talk"], *self.node(d[1], d[2])]
            elif k == "go":
                out += [OPS["go"], self.rooms[d[1]], step(tuple(d[2])), FACES[d[3]]]
            elif k == "walk":
                out += [OPS["walk"], step(tuple(d[1])), FACES[d[2]]]
            elif k == "wait":
                out += [OPS["wait"], int(d[1]) * 5]
            elif k == "sound":
                out += [OPS["sound"], SOUNDS.index(d[1])]
            elif k == "end":
                e = self.w.endings[self.endings[d[1]] - 1]
                lines = [x for p in pages(e.text) for x in p]
                body = (b"\xfe\xfe" if len(lines) <= 6 else b"\xfe").join(bytes(assets.codes(x)) for x in lines[:13])
                title = bytes(assets.codes(e.title.center(WIDE)))
                out += [OPS["fin"], self.endings[d[1]], *self.text(title + b"\xff" + body + b"\0")]
        return out + (more or [OPS["end"]])

    def node(self, talk: str, node: str) -> list[str]:
        name = f"n{list(self.book.talks).index((talk, node))}"
        return [f"<{name}", f">{name}"]

    @staticmethod
    def tests(e: Entry) -> list[Any]:
        return [x for t in e.when for x in t] + [0]

    def row(self, label: str, data: list[Any]) -> None:
        lines = [", ".join(str(x) for x in data[i : i + 16]) for i in range(0, len(data), 16)]
        self.out.append(f"{label}:\n" + "".join(f"        .byte {x}\n" for x in lines))

    def chain(self, label: str, entries: list[list[Any]]) -> None:
        for e in entries:
            if len(e) > 254:
                raise ValueError(f"A rule is too long ({len(e)} of 254 bytes): use fewer effects.")
        self.row(label, [x for e in entries for x in (len(e) + 1, *e)] + [0])

    def pointers(self, name: str, labels: list[str]) -> None:
        for half, sign in (("lo", "<"), ("hi", ">")):
            self.row(f"{name}{half}", [sign + x for x in labels])


def rooms_of(spec: AdventureSpec) -> list[dict[str, Any]]:
    """For each room its blocks, what lies on top of them in which state, and all different pictures."""
    book, kit, out = Rulebook(spec.world), art.kit(spec.world), []
    for r in spec.world.rooms:
        plain = art.plain(r, kit)
        over = []
        for o in r.objects:
            for s, name in o.states.items():
                if name:
                    over.append((book.var(o.id), book.state(o.id, s), art.stamp_at(r, name, o.at, kit)))
        for i in spec.world.items:
            if i.room == r.id:
                over.append((book.var(i.id), PLACED, art.stamp_at(r, i.art, i.at, kit)))
        every = list(dict.fromkeys([*plain, *(p for _, _, cells in over for _, p in cells)]))
        out.append({"room": r, "plain": plain, "over": over, "pictures": every})
    return out


def room_blocks(spec: AdventureSpec) -> list[dict[str, Any]]:
    """How many different blocks each room needs. It asks for no rules, so it also counts while those are wrong."""
    kit, out = art.kit(spec.world), []
    for r in spec.world.rooms:
        many = set(art.plain(r, kit))
        for name, at in [(s, o.at) for o in r.objects for s in o.states.values() if s] + [
            (i.art, i.at) for i in spec.world.items if i.room == r.id
        ]:
            many |= {p for _, p in art.stamp_at(r, name, at, kit)}
        out.append({"id": r.id, "blocks": len(many), "most": MOST_TILES})
    return out


def limits(spec: AdventureSpec) -> list[dict[str, str]]:
    """What is too much for the C64, with counts, before anything is assembled."""
    book, rooms, out = Rulebook(spec.world), rooms_of(spec), []
    for r in rooms:
        if (n := len(r["pictures"])) > MOST_TILES:
            fix = f"Take out {n - MOST_TILES}, or use blocks again that the room has already"
            out.append(fault(f"rooms.{r['room'].id}.blocks", f"{n} different blocks, at most {MOST_TILES} fit into a room", fix))
    if (n := len({p for r in rooms for p in r["pictures"]})) > 255:
        out.append(fault("rooms", f"{n} different blocks in all rooms, at most 255 fit", f"Use {n - 255} fewer"))
    if (n := len(book.names)) > MOST_VARS:
        fix = f"Remove {n - MOST_VARS} things, flags or rules that work only once"
        out.append(fault("flags", f"The game has to remember {n} things, at most {MOST_VARS} fit", fix))
    if out:
        return out
    try:
        use = sizes(spec)
    except ValueError as exc:  # a rule that is too long
        return [fault("rules", str(exc).rstrip("."), "Make two rules of it")]
    if (over := use["bytes"] - use["most_bytes"]) > 0:
        big = max(use["parts"], key=lambda k: use["parts"][k])
        said = f"The game needs {use['bytes']:,} bytes for its data, {use['most_bytes']:,} are free"
        out.append(fault("rooms", said, f"Save {over:,} bytes. The most goes into {big}: {use['parts'][big]:,}"))
    return out


PARTS = (
    (r"tile\d|tl", "pictures"),
    (r"r\d+|rm", "rooms"),
    (r"s\d+$", "texts"),
    (r"c\d+$|n\d+|df|hint|start|far|noh", "rules"),
    (r"so[12]|song|f(pal|nts)", "music"),
)


def sizes(spec: AdventureSpec) -> dict[str, Any]:
    """What this game needs and what there is. The bytes are counted in its source, so they are those of the program."""
    book = Rulebook(spec.world)
    data = generate(spec).split(f"* = ${DATA_FROM:04X}\n", 1)[1]
    parts, label = dict.fromkeys(("pictures", "rooms", "texts", "rules", "music", "tables"), 0), ""
    for line in data.splitlines():
        name, _, rest = line.partition(".byte")
        if m := re.match(r"(\w+):", name):
            label = m[1]
        if rest:
            parts[next((k for p, k in PARTS if re.match(p, label)), "tables")] += rest.count(",") + 1
    return {
        "rooms": room_blocks(spec),
        "variables": len(book.names),
        "most_variables": MOST_VARS,
        "things": len(book.things),
        "most_things": 128,
        "code": codes.letters(book),
        "bytes": sum(parts.values()),
        "most_bytes": DATA_TO - DATA_FROM,
        "parts": parts,
    }


def generate(spec: AdventureSpec, first: int = 0, given: dict[str, int] | None = None) -> str:
    """``first`` and ``given`` are only for trying: the room to begin in, and what is different there from a new game."""
    w, t = spec.world, Tables(spec)
    book, rooms = t.book, rooms_of(spec)
    logo = PALETTES[spec.palette]
    # ---- the title
    title = [
        (1, None, 12, spec.presents or " "),
        (9, None, logo[2], spec.tagline or " "),
        (19, None, 15, "JOYSTICK POINTS, FIRE CHOOSES"),
        (21, None, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        (24, None, 12, spec.author or " "),
    ]
    texts = [*title, (23, None, 7, "PRESS FIRE")]
    pics, tops, bottoms = art.sprites(w, spec.sprites)
    pic = 160
    cast = [w.hero, *w.actors[:2]]
    saved, long = codes.fields(book), codes.letters(book)
    trial = bool(first or given is not None)
    const = {
        "NSAVE": len(saved) + 1,
        "NCODE": long or 1,
        "CODESEED": codes.seed(book, spec.title) ^ trial,  # what was set for a test never becomes a code of the game
        "MENUN": 5 if long else 3,
        "MENUGAP": int(not long),
        "VCODE": 21,
        "JOYPORT": "$DC00" if spec.joystick_port == 2 else "$DC01",
        "FRAMELINE": FRAMELINE,
        "MCOL1": spec.colors.get("dark", DARK),
        "MCOL2": spec.colors.get("skin", SKIN),
        "MUSICON": int(spec.music),
        "SOUNDON": int(spec.sound_effects),
        "LEADAD": "$09",
        "LEADSR": "$48",
        "BASSAD": "$09",
        "BASSSR": "$29",
        "NTITLE": len(title),
        "NTHINGS": len(book.things),
        "NVARS": len(book.names),
        "FIRSTTILE": FIRST_TILE,
        "SPFIRST": pic,
        "VWITH": 12,
        "VMORE": 14,
        "VFIRE": 15,
        "VMENU1": 16,
        "BACKDROPSIZE": MOST_TILES * 32,
    } | {f"LOGO{i}": f"#{c}" for i, c in enumerate(logo)}
    head = "".join(f"{k:<9} = {v}\n" for k, v in const.items() if not k.startswith("LOGO"))
    engine = source(HERE / "engine.asm")
    for i, c in enumerate(logo):
        engine = engine.replace(f"LDA LOGO{i}\n", f"LDA #{c}\n")
    out = [
        engine,
        f"; {spec.title}: made from its design, see design.json\n",
        head,
        split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
        rows("titleon", [int(i < len(cast)) for i in range(3)]),
        rows("titlex", [80, 40, 120]),
        rows("titletop", [pic + tops[cast[i].hair] if i < len(cast) else 0 for i in range(3)]),
        rows("titlebot", [pic + bottoms[cast[i].body] if i < len(cast) else 0 for i in range(3)]),
        rows("titlec1", [cast[i].top if i < len(cast) else 0 for i in range(3)]),
        rows("titlec2", [cast[i].bottom if i < len(cast) else 0 for i in range(3)]),
        rows("herotop", [pic + tops[w.hero.hair]]),
        rows("herobot", [pic + bottoms[w.hero.body]]),
        rows("heroc1", [w.hero.top]),
        rows("heroc2", [w.hero.bottom]),
        # ---- effects: step and tick, pick up, door, machine, good, bad
        rows("sflen", (2, 9, 14, 26, 24, 16)),
        rows("sfstart", (0xF0, 0x30, 0x0C, 0x08, 0x28, 0x18)),
        rows("sfstep", (0, 4, -1, 1, 3, -1)),
        rows("sfwave", (0x80, 0x10, 0x80, 0x20, 0x10, 0x20)),
        rows("sfad", (0x00, 0x08, 0x09, 0x09, 0x0A, 0x09)),
        rows("sfsr", (0x00,) * 6),
        "        * = $2000\n",
        rows("chars", assets.charset(spec.title)),
        "        * = $2800\n",
        rows("pics", pics),
        "        * = $3800\n",
        rows("playchars", assets.charset("")[: FIRST_TILE * 8]),
        f"        * = ${DATA_FROM:04X}\n",
        rows("logochr", range(128, 256)),
        rows("cellx", [i % STEPS for i in range(240)]),
        rows("celly", [i // STEPS for i in range(240)]),
    ]
    songs = [music.compose(spec.music_seed, spec.mood, 8), music.compose(spec.music_seed + 1, "calm", 8)]
    out += [
        rows("songlen", [len(s[0]) for s in songs]),
        rows("songtempo", [s[2] + 2 * i for i, s in enumerate(songs)]),
        "so1lo:  .byte <so1a,<so1b\nso1hi:  .byte >so1a,>so1b\n",
        "so2lo:  .byte <so2a,<so2b\nso2hi:  .byte >so2a,>so2b\n",
    ]
    for x, s in zip("ab", songs, strict=True):
        out += [rows(f"so1{x}", s[0]), rows(f"so2{x}", s[1])]
    out += [
        split("fpallo", "fpalhi", music.frequencies(music.PAL_HZ)),
        split("fntslo", "fntshi", music.frequencies(music.NTSC_HZ)),
        rows("varinit", book.given(given or {})),
    ]
    # ---- things
    kind = {**dict.fromkeys(book.items, 1), **dict.fromkeys(book.objects, 2), **dict.fromkeys(book.actors, 3)}
    thing = {**book.items, **book.objects, **book.actors}
    stands = []
    for n in book.things:
        place = thing[n].stand or (_beside(w, thing[n]) if kind[n] == 3 else None)
        stands.append((step(place), FACES[place.face]) if place else (255, 0))
    t.row("thtype", [0, *(kind[n] for n in book.things)])
    t.row("thvar", [0, *(book.var(n) for n in book.things)])
    t.row("thdef", [0, *(VERBS.index("walk" if getattr(thing[n], "to", "") else thing[n].default) for n in book.things)])
    t.row("thalone", [0, *(int(getattr(thing[n], "alone", False)) for n in book.things)])
    t.row("thstand", [0, *(s for s, _ in stands)])
    t.row("thface", [0, *(f for _, f in stands)])
    t.pointers("thnm", [t.text(bytes(assets.codes(x)) + b"\0")[0][1:] for x in ["", *(thing[n].name for n in book.things)]])
    t.pointers("thru", ["nochain", *(f"c{i}" for i in range(len(book.things)))])
    t.row("nochain", [0])
    for i, n in enumerate(book.things):
        t.chain(
            f"c{i}", [[VERBS.index(e.verb), t.number.get(e.other, 0), *t.tests(e), *t.script(e.then)] for e in book.chains[n]]
        )
    t.pointers("vnm", [t.text(bytes(assets.codes(x)) + b"\0")[0][1:] for x in WORDS])
    t.pointers("df", [f"df{v}" for v in VERBS])
    for v in VERBS:
        t.row(f"df{v}", t.script((("say", "", book.lines[v]),)))
    t.row("farscr", t.script((("say", "", "I can't reach that."),)))
    t.row("endscr", [0])
    t.row("nohint", t.script((("say", "", "You are on your own now."),)))
    start = (*((("say", "", w.intro),) if w.intro else ()), ("go", w.room, w.place.at, w.place.face))
    if first or given is not None:  # to try a room: in it at once, where one usually comes in
        there = w.rooms[first]
        place = codes.entrance(w, there)
        start = (("go", there.id, place.at, place.face),)
    t.row("startscr", t.script(start))
    hints = []
    for n, (tests, lines) in enumerate(book.hints):
        said = [x for line in lines for x in t.text(text_bytes(line))]
        hints.append([*(x for c in tests for x in c), 0, OPS["hint"], n, len(lines), *said])
    t.chain("hintscr", hints)
    # ---- conversations
    for (talk, node), n in book.talks.items():
        me = f"n{list(book.talks).index((talk, node))}"
        said = t.text(text_bytes(n.say)) if n.say else [0, 0]
        t.row(
            me,
            [
                t.number.get(n.who, 0),
                *said,
                len(n.choices),
                *(x for k in range(len(n.choices)) for x in (f"<{me}c{k}", f">{me}c{k}")),
            ],
        )
        for k, (c, e) in enumerate(zip(n.choices, book.answers[(talk, node)], strict=True)):
            more = [OPS["talk"], *t.node(talk, c.to)] if c.to else None
            t.row(f"{me}c{k}", [*t.tests(e), *t.text(bytes(assets.codes(c.say)) + b"\0"), *t.script(e.then, more)])
    # ---- rooms
    every: dict[Any, int] = {}
    for r in rooms:
        if len(r["pictures"]) > MOST_TILES:
            raise ValueError(f"The room {r['room'].id} uses {len(r['pictures'])} different blocks, at most {MOST_TILES} fit.")
        for p in r["pictures"]:
            every.setdefault(p, len(every))
    if len(every) > 255:
        raise ValueError(f"The rooms use {len(every)} different blocks, at most 255 fit.")
    t.row("rmc1", [r["room"].colors[0] for r in rooms])
    t.row("rmc2", [r["room"].colors[1] for r in rooms])
    come = [codes.entrance(w, r["room"]) for r in rooms]
    t.row("rmcome", [step(p) for p in come])
    t.row("rmface", [FACES[p.face] for p in come])
    most = [len(rooms) - 1, *(m for _, m in saved)]
    t.row("savvar", [0, *(n for n, _ in saved)])
    t.row("savbits", [m.bit_length() for m in most])
    t.row("savmost", most)
    keys = [KEYS[c] for c in (*codes.ALPHABET, "DEL")]
    t.row("alpha", assets.codes(codes.ALPHABET))
    t.row("alrow", [255 - (1 << r) for r, _ in keys])
    t.row("albit", [1 << b for _, b in keys])
    t.row("rmseen", [book.var(r["room"].id) for r in rooms])
    for name in ("til", "wk", "map", "ov", "hit", "act", "ent"):
        t.pointers(f"rm{name}", [f"r{i}{name}" for i in range(len(rooms))])
    for i, r in enumerate(rooms):
        room, local = r["room"], {p: n for n, p in enumerate(r["pictures"])}
        t.row(f"r{i}til", [len(local), *(every[p] for p in r["pictures"])])
        floor = [".#+".index(c) for line in room.floor for c in line]
        t.row(f"r{i}wk", [a << 6 | b << 4 | c << 2 | d for a, b, c, d in zip(*(iter(floor),) * 4, strict=True)])
        t.row(f"r{i}map", [local[p] for p in r["plain"]])
        t.row(
            f"r{i}ov",
            [x for v, s, cells in r["over"] for x in (v, s, len(cells), *(y for at, p in cells for y in (at, local[p])))] + [255],
        )
        boxes = [(it.id, it.at, (1, 1)) for it in w.items if it.room == room.id]
        boxes += [(o.id, o.at, o.size) for o in sorted(room.objects, key=lambda o: o.size[0] * o.size[1])]
        t.row(f"r{i}hit", [x for n, (a, b), (c, d) in boxes for x in (t.number[n], a * 2, b * 2, (a + c) * 2, (b + d) * 2)] + [0])
        people = [a for a in w.actors if a.room == room.id]
        who = [
            (t.number[a.id], step(a.place), FACES[a.place.face], pic + tops[a.hair], pic + bottoms[a.body], a.top, a.bottom)
            for a in people
        ]
        t.row(f"r{i}act", [x for p in who for x in p] + [0])
        t.chain(f"r{i}ent", [[*t.tests(e), *t.script(e.then)] for e in book.enter[room.id]])
    t.pointers("tl", [f"tile{i}" for i in range(len(every))])
    for p, i in every.items():
        t.row(f"tile{i}", list(art.packed(p)))
    out += t.out
    out += [rows(name, data) for data, name in t.texts.items()]
    out += [
        rows("txrow", [x[0] for x in texts]),
        rows("txat", [max(0, (40 - len(x[3])) // 2) if x[1] is None else x[1] for x in texts]),
        rows("txcol", [x[2] for x in texts]),
        "txlo:\n" + "".join(f"        .byte <tx{i}\n" for i in range(len(texts))),
        "txhi:\n" + "".join(f"        .byte >tx{i}\n" for i in range(len(texts))),
        *(rows(f"tx{i}", [*assets.codes(x[3]), 0]) for i, x in enumerate(texts)),
    ]
    return "".join(out)


def _beside(w: Any, a: Any) -> Place:
    """Where one stands to talk to somebody: the nearest free step two steps to a side."""
    room = next(r for r in w.rooms if r.id == a.room)
    free = [(x, y) for y, line in enumerate(room.floor) for x, c in enumerate(line) if c != "." and (x, y) != a.place.at]
    x, y = min(free, key=lambda p: (abs(abs(p[0] - a.place.at[0]) - 2) + 2 * abs(p[1] - a.place.at[1]), p[0] < a.place.at[0]))
    return Place(at=(x, y), face="left" if x > a.place.at[0] else "right")


__all__ = ["CARRIED", "Game", "generate", "limits", "pages", "sizes"]
