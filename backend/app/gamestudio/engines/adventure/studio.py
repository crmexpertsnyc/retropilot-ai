"""What the studio has to know about adventures: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...logic import FIRE, LEFT, RIGHT, Crash, Machine
from ..common.cover import Cover, Scene, start
from . import DARK, PALETTES, SKIN, art, codes, writer
from .design import AdventureSpec, blank, change, from_text, level_changes, matches, short, unnamed
from .model import Game, Rulebook, explore
from .pilot import Desk, Player, mistakes, route, run
from .review import review, step, wrong
from .world import Room, World

if TYPE_CHECKING:
    from ...build import Build

Spec, Level = AdventureSpec, Room
# id, what the test says, joystick, pictures, and whether the place grows
WORKS = "The rules work, every ending can be reached, and nobody gets stuck"
MOVES = (
    ("right", "The joystick moves the pointer to the right", RIGHT, 10, True),
    ("left", "The joystick moves the pointer to the left", LEFT, 8, False),
)
AI = "a point-and-click adventure: the player walks through rooms, looks at things, talks to people and uses what they find"
AI_LEVELS = ""


def auto_plan(spec: AdventureSpec) -> list[Any]:
    """Other kinds of games have levels; here the world is the plan."""
    return []


def levels(spec: AdventureSpec) -> list[dict[str, Any]]:
    return [{"number": n, "name": r.name, "id": r.id} for n, r in enumerate(spec.world.rooms, 1)]


def drawings(spec: AdventureSpec) -> dict[str, Any]:
    return art.drawings(spec.sprites, spec.world, spec.colors.get("dark", DARK), spec.colors.get("skin", SKIN))


def problems(spec: AdventureSpec) -> list[str]:
    """What has to be put right before it can be built."""
    return [f"{f['where']}: {f['message']}. {f['fix']}" for f in wrong(spec)]


def player(spec: AdventureSpec, symbols: dict[str, int], pal: bool = True) -> Player:
    """The test player for the emulator: on NTSC it goes to another ending when there is one."""
    ends = list(explore(Rulebook(spec.world))["endings"])
    return Player(spec, symbols, route(spec, ends[0 if pal else -1]) if ends else [])


def emulator_steps() -> list[dict[str, Any]]:
    play = {"do": "play", "pilot": "plan", "count": "rtime"}
    return [
        {**play, "ms": 5000, "is": {"lives": 0}},  # the first texts are read, and it waits for a command
        {"do": "until", "is": {"state": 2, "lives": 0}, "ms": 1000, "id": "ready"},
        {"do": "hold", "keys": ["right"], "ms": 260, "id": "right"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "hold", "keys": ["left"], "ms": 160, "id": "left"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "stopkey", "id": "pause"},
        {"do": "shot", "name": "menu"},
        {"do": "stopkey", "id": "resume"},
        {**play, "ms": 6000, "least": {"kills": 1}},
        {"do": "shot", "name": "play-1"},
        {**play, "ms": 12000, "least": {"kills": 5}},
        {"do": "shot", "name": "play-2"},
        {**play, "ms": 30000, "id": "played"},
        {"do": "shot", "name": "end"},
    ]


def logic_checks(build: Build, spec: AdventureSpec) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The rules on both television standards: every ending that can be reached, played with the joystick, and after each move
    the memory of the C64 against the rules."""
    out: list[dict[str, Any]] = []
    facts: dict[str, Any] = {}

    def check(ident: str, label: str, ok: bool, seen: str) -> None:
        out.append({"id": ident, "label": label, "ok": bool(ok), "seen": seen})

    found = explore(book := Rulebook(spec.world))
    slips = mistakes(book)
    for pal in (True, False):
        tv = "PAL" if pal else "NTSC"
        used: list[int] = []
        try:
            for n, (ending, way) in enumerate(found["endings"].items()):
                m = Machine(build.prg, build.symbols, pal=pal)
                for _ in range(20):
                    t = m.frame()
                if not n:
                    check(f"start-{tv}", f"Starts and shows the title ({tv})", t.state == "title" and t.pal == pal, t.state)
                for stick in (FIRE, FIRE, 0):
                    t = m.frame(stick)
                if not n:
                    check(f"fire-{tv}", f"Fire starts a game ({tv})", t.state == "play", t.state)
                who = Player(spec, build.symbols, [*(slips if not n else []), *way])
                since = len(m.used)
                run(m, who)
                used += m.used[since:]
                for _ in range(4):
                    t = m.frame()
                ok = who.done and not who.wrong and t.state == "win" and t.bosses == build_number(spec, ending)
                seen = "; ".join(who.wrong)[:200] or f"{len(who.moves)} moves, {t.state}"
                check(f"end-{ending}-{tv}", f"The ending “{ending}” can be played, and every state is right ({tv})", ok, seen)
        except Crash as exc:
            check(f"crash-{tv}", f"Runs without a crash ({tv})", False, str(exc))
            continue
        if used:
            used.sort()
            usual = used[int(len(used) * 0.99)]
            facts[tv] = {"cycles_99_percent": usual, "cycles_available": m.budget, "worst_raster_lines": t.worst_lines}
            seen = f"{usual:,} of {m.budget - 2600:,} cycles"
            check(f"time-{tv}", f"The work fits into one picture ({tv})", usual + 2600 < m.budget, seen)
    if codes.letters(book) and "gocode" in build.symbols:  # builds of older engines have no codes
        for pal in (True, False):
            ok, seen = resume(spec, build.prg, build.symbols, pal)
            tv = "PAL" if pal else "NTSC"
            check(f"codes-{tv}", f"A code brings a game back, a wrong one is refused ({tv})", ok, seen)
    if not found["endings"]:
        check("endings", "An ending can be reached", False, "none" if found["complete"] else "inconclusive")
    # a way that was found proves that way only; whether one can get stuck is another question
    looked = f"{found['states']:,} states"
    if found["complete"]:
        good = any(e.good for e in spec.world.endings if e.id in found["endings"])
        check(
            "stuck",
            "A good ending can be reached from everywhere",
            good and not found["dead"],
            f"{found['dead']} of {looked} are dead ends",
        )
    else:
        check("stuck", "No dead end was seen (inconclusive: too many states to look at all)", bool(found["endings"]), looked)
    return out, facts


def resume(spec: AdventureSpec, prg: bytes, symbols: dict[str, int], pal: bool) -> tuple[bool, str]:
    """The code after half of the longest way: shown, entered into another C64 with a mistake, and put right."""
    book = Rulebook(spec.world)
    way = max(explore(book)["endings"].values(), key=len, default=[])
    g, free = Game(book), []
    for move in way:  # a code can be had whenever nobody waits for an answer
        if not g.node:
            free.append(g.copy())
        g.play(move)
    if not free:
        return True, "there is no moment for a code"
    g = free[len(free) // 2]
    code = codes.make(g, spec.title)
    one, two = Desk(spec, prg, symbols, pal), Desk(spec, prg, symbols, pal)
    one.set(g)
    if (shown := one.shown()) != code:
        return False, f"the C64 shows {shown}, not {code}"
    fresh = two.game().key
    two.enter(code[:-1] + codes.ALPHABET[(codes.ALPHABET.index(code[-1]) + 1) % 32])
    if two["state"] != two.ENTER or two.game().key != fresh:
        return False, "a wrong code was taken"
    two.click(24, 24)
    two.type(code[-1])
    return two["state"] == two.PLAY and two.game().key == g.key, f"{len(code)} signs"


def build_number(spec: AdventureSpec, ending: str) -> int:
    return [e.id for e in spec.world.endings].index(ending) + 1


def draw_room(c: Cover, w: World, room: Room, x: int, y: int, scale: int = 2) -> None:
    """A room as the game shows it at the beginning. A dot of the C64 is 2 by 1, here times ``scale``."""
    kit = art.kit(w)
    pics = art.plain(room, kit)
    for o in room.objects:
        if name := o.states.get(o.state):
            for at, pic in art.stamp_at(room, name, o.at, kit):
                pics[at] = pic
    for i in w.items:
        if i.room == room.id and not i.carried:
            for at, pic in art.stamp_at(room, i.art, i.at, kit):
                pics[at] = pic
    for n, (colors, dots) in enumerate(pics):
        left, top = x + n % 20 * 16 * scale, y + n // 20 * 16 * scale
        for r, line in enumerate(dots):
            for d, dot in enumerate(line):
                if dot != ".":
                    color = colors[r // 8 * 2 + d // 4] if dot == "3" else room.colors[int(dot) - 1]
                    a, b = left + d * 2 * scale, top + r * scale
                    c.box(a, b, a + 2 * scale - 1, b + scale - 1, color)


def draw_person(c: Cover, spec: AdventureSpec, who: Any, at: tuple[int, int], face: str, x: int, y: int, scale: int = 2) -> None:
    pics = art.drawn(spec.sprites)
    view = "front" if face == "front" else "side"
    parts = (pics[f"head {who.hair} {view}"], pics[f"legs {who.body} {'front' if face == 'front' else 'stand'}"])
    px, py = x + (at[0] * 16 + 8 - 12) * scale, y + (at[1] * 8 + 40 - 42) * scale
    for lines, own, down in zip(parts, (who.top, who.bottom), (0, 21), strict=True):
        shade = {"1": spec.colors.get("dark", DARK), "2": own, "3": spec.colors.get("skin", SKIN)}
        c.sprite([r[::-1] for r in lines] if face == "left" else lines, px, py + down * scale, scale, shade)


def cover(spec: AdventureSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    return c.png()


def logo_colors(spec: AdventureSpec) -> tuple[int, ...]:
    return PALETTES[spec.palette]


def scenes(spec: AdventureSpec) -> list[Scene]:
    """Rooms as they are when a game begins, the first one first."""
    w = spec.world
    out = []
    for r in sorted(w.rooms, key=lambda r: r.id != w.room)[:12]:
        there = " ".join([o.name for o in r.objects] + [a.name for a in w.actors if a.room == r.id and a.present])
        out.append(Scene(f"room-{r.id}", r.name.title(), f"{r.name} {there}", lambda r=r: _scene(spec, r), 244))
    return out


def _scene(spec: AdventureSpec, room: Room) -> Cover:
    w = spec.world
    c, top = Cover((10, 10, 20)), 500 - 256
    draw_room(c, w, room, -5, top)
    people = [(a, a.place) for a in w.actors if a.room == room.id and a.present]
    people += [(w.hero, w.place)] if room.id == w.room else []
    for who, place in sorted(people, key=lambda p: p[1].at[1]):
        draw_person(c, spec, who, place.at, place.face, -5, top)
    return c


def manual(spec: AdventureSpec) -> str:
    """How to play. It tells nothing about the puzzles."""
    w = spec.world
    ends = len(w.endings)
    talk = "- TALK TO somebody, then point at an answer and press fire.\n" if w.actors else ""
    n = codes.letters(Rulebook(w))
    later = "- A game in progress is not saved.\n"
    if n:
        later = f"""- To go on another day: MENU, SHOW A CODE FOR LATER, and write down the {n} signs. Then begin a game, choose
  MENU and GO ON WITH A CODE, and enter them by pointing or on the keyboard. DELETE takes the last one back, BACK leaves without a
  change. What you did and what you carry is as it was; you stand at the entrance of the room. Nothing is written to the
  disk. A code fits only this game, and it may not fit a newer version of it.
"""
    return f"""# {spec.title}

{spec.tagline.capitalize().rstrip(".")}.

{start(spec.joystick_port)}

## Play

- The joystick moves the pointer. Hold it to go faster. Fire chooses what is below the pointer.
- Choose a verb at the lower left, then a thing in the picture or in the list of what you carry at the lower right. The line in
  the middle shows what you are about to do.
- Without a verb you do what is usual: look at things, pick up what can be carried, talk to people, walk through doors.
- Fire on the floor: go there. Another choice on the way changes your mind.
- USE something you carry, then choose what to use it with. GIVE works the same way. The same thing again leaves it.
{talk}- Fire turns the page when somebody speaks.
- HINT helps, a little more each time. It never costs anything.
- RUN/STOP or MENU: go on, a hint, or begin again.
{later}
Keys for the verbs: L look at, P pick up, U use, T talk to, O open, C close, G give, S push, Y pull, W walk to, H hint, M menu.

## Good to know

- The game needs no second drive, no memory expansion and no network, and it writes nothing to a disk.
- One player. The keyboard works beside the joystick. A mouse or a finger works in the studio's Browser Play.

There {"is one ending" if ends == 1 else f"are {ends} endings"}. There is no time limit.
"""


def listing(spec: AdventureSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    w, n = spec.world, len(spec.world.rooms)
    parts = [f"{n} room{'' if n == 1 else 's'}"]
    if w.actors:
        parts.append(f"{len(w.actors)} character{'' if len(w.actors) == 1 else 's'} to talk to")
    parts.append(f"{len(w.items)} thing{'' if len(w.items) == 1 else 's'} to find and use")
    parts.append("one ending" if len(w.endings) == 1 else f"{len(w.endings)} endings")
    return {
        "kind": "point-and-click adventure",
        "tags": "commodore-64, adventure, point-and-click, retro, 8-bit, story, homebrew",
        "content": f"{', '.join(parts[:-1])} and {parts[-1]}",
    }


__all__ = [
    "Level",
    "Spec",
    "auto_plan",
    "blank",
    "change",
    "from_text",
    "level_changes",
    "matches",
    "review",
    "short",
    "step",
    "unnamed",
    "writer",
]
