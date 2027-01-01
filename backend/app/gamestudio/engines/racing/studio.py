"""What the studio has to know about racing: words, a test driver, the cover and the texts of the package."""

from __future__ import annotations

from typing import Any

from ... import assets, logic
from ...logic import FIRE, LEFT, RIGHT, UP
from ..common.cover import Cover, Scene, about_score, start
from . import HERE, LOOK, PALETTES, POINTS, colors, drawings, levels, problems, rival_colors
from .design import RacingSpec, Track, auto_plan, change, clock, from_text, level_changes, matches, short, unnamed
from .ground import key, picture
from .model import line_of
from .pilot import Player, run

Spec, Level = RacingSpec, Track
MOVES = (
    ("right", "The joystick steers to the right", RIGHT | UP, 30, True),
    ("left", "The joystick steers to the left", LEFT | UP, 50, False),
)
FOLLOWS = "The car follows the joystick"
WINS = ("A race can be finished well enough for the next track, and gives points", "track(s) finished", "crashes")
MOST_BYTES = 0xCC00 - 0x0801  # its memory begins there; the program uses the RAM behind the BASIC ROM
WORKS = "Every track was raced to a place that goes on, and all cars drove as the rules say"
AI = "a racing game seen from above: laps on winding roads against up to six rivals, with oil, ice, boosts, trees and water"
AI_LEVELS = (
    " A level is a track. Change only name, look, laps, rivals, pace, goal and tank; never send rows: the studio makes and "
    "drives tracks itself."
)


def player(spec: RacingSpec, symbols: dict[str, int], pal: bool) -> Player:
    return Player(spec, symbols)


def emulator_steps() -> list[dict[str, Any]]:
    play = {"do": "play", "pilot": "plan", "count": "rtime"}
    return [
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {"do": "hold", "keys": ["right", "up"], "ms": 700, "id": "right"},
        {"do": "hold", "keys": ["left", "up"], "ms": 900, "id": "left"},
        {"do": "hold", "keys": [], "ms": 100},
        {**play, "ms": 9000},
        {"do": "shot", "name": "play-1"},
        {**play, "ms": 9000},
        {"do": "shot", "name": "play-2"},
        {**play, "ms": 25000, "least": {"kills": 1}, "id": "played"},
        {"do": "hold", "keys": [], "ms": 3200},
        {"do": "shot", "name": "result"},
    ]


def logic_checks(build: Any, spec: RacingSpec) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Starts, steers, then races on every track (NTSC: the first) and compares each step of all cars with the rules."""
    out: list[dict[str, Any]] = []
    facts: dict[str, Any] = {}

    def check(ident: str, label: str, ok: bool, seen: str) -> None:
        out.append({"id": ident, "label": label, "ok": bool(ok), "seen": seen})

    for pal in (True, False):
        tv = "PAL" if pal else "NTSC"
        try:
            m = logic.Machine(build.prg, build.symbols, pal=pal)
            for _ in range(20):
                t = m.frame()
            check(f"start-{tv}", f"Starts and shows the title ({tv})", t.state == "title" and t.pal == pal, t.state)
            m.frame(FIRE)
            t = m.frame()
            check(f"fire-{tv}", f"Fire starts a game ({tv})", t.state == "ready" and t.lives == spec.tries, t.state)
            for _ in range(300):
                if t.state == "play":
                    break
                t = m.frame()
            seen, right = [t.x], []
            for _, _, stick, pictures, grows in MOVES:
                for _ in range(pictures):
                    t = m.frame(stick)
                right.append(t.x > seen[-1] if grows else t.x < seen[-1])
                seen.append(t.x)
            check(f"move-{tv}", f"{FOLLOWS} ({tv})", all(right), ", ".join(map(str, seen)))
            me = Player(spec, build.symbols)
            many = spec.levels if pal else 1
            run(m, me, many)
            t = m.report()
            what = "Every track" if many == spec.levels else "The first track"
            check(
                f"raced-{tv}",
                f"{what} can be finished well enough, and all cars drive as the rules say ({tv})",
                t.kills >= many and not me.wrong,
                "; ".join([*me.wrong, f"{t.kills} tracks, {t.bosses} crashes, {t.score} points", *(x["what"] for x in me.trace)]),
            )
            play = sorted(me.used) or [0]
            usual = play[int(len(play) * 0.99)]
            facts[tv] = {"cycles_99_percent": usual, "cycles_available": m.budget, "worst_raster_lines": t.worst_lines}
            check(
                f"time-{tv}",
                f"The work fits into one picture ({tv})",
                usual + 2600 < m.budget,  # the VIC takes about 2,600 cycles for text rows and sprites
                f"{usual:,} of {m.budget - 2600:,} cycles",
            )
        except logic.Crash as exc:
            check(f"crash-{tv}", f"Runs without a crash ({tv})", False, str(exc))
    return out, facts


# ------------------------------------------------------------------ pictures and texts
def logo_colors(spec: RacingSpec) -> tuple[int, ...]:
    return PALETTES[spec.palette][1]


def cover(spec: RacingSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    return c.png()


def scenes(spec: RacingSpec) -> list[Scene]:
    """Two places of each track: where most is to be seen, and the start."""
    out = []
    for i, x in enumerate(levels(spec)):
        name = x["name"].title() or f"Track {i + 1}"
        rows, n = x["rows"], len(x["rows"])

        def much(at: int, rows: list[str] = rows, n: int = n) -> int:
            here = "".join(rows[(at + k) % n] for k in range(SEEN))
            bends = len({rows[(at + k) % n].find("-") for k in range(SEEN)})
            return 8 * len(set(here)) + 3 * bends + sum(here.count(c) for c in "THw+o")

        best = max(range(4, n - SEEN), key=much)
        for ident, where, what in (("bend", best, "bends"), ("start", 0, "the start")):
            words = f"{x['name']} {x['look']} race {what}"
            out.append(Scene(f"{ident}{i + 1}", f"{name}, {what}", words, lambda x=x, w=where: _scene(spec, x, w), 0))
    return sorted(out, key=lambda s: s.id.startswith("start"))


SEEN = 16


def draw_track(c: Cover, rows: list[str], look: str, first: int, x: int, y: int, scale: int) -> None:
    """Sixteen rows of a track from ``first`` on, the first one lowest."""
    paint = dict(zip(".123", LOOK[look], strict=True))
    for k in range(SEEN):
        for col in range(20):
            for r, line in enumerate(picture(*key(tuple(rows), look, (first + k) % len(rows), col))):
                for d, dot in enumerate(line):
                    a, b = x + (col * 16 + d * 2) * scale, y + ((SEEN - 1 - k) * 16 + r) * scale
                    if a < c.width and -scale < b < c.height:
                        c.box(a, b, a + 2 * scale - 1, b + scale - 1, paint[dot])


def _scene(spec: RacingSpec, level: dict[str, Any], first: int) -> Cover:
    rows, paint, scale = level["rows"], colors(spec), 2
    c = Cover((0, 0, 0))
    draw_track(c, rows, level["look"], first, -5, -12, scale)
    line, art = line_of(tuple(rows)).at, assets.with_own(HERE / "art.txt", None, spec.sprites)
    cars = [(3, 0, "car", paint["player"])]
    cars += [(k, 8 if i % 2 else -8, "rival2" if i % 2 else "rival", rival_colors(spec)[i]) for i, k in enumerate((5, 7, 9))]
    for k, lane, name, color in cars[: level["rivals"] + 1]:
        at = line[(first + k) % len(rows)] + lane
        shade = {"1": paint["dark"], "2": color, "3": paint["light"]}
        c.sprite(art[name], -5 + (at * 2 - 12) * scale, -12 + ((SEEN - 1 - k) * 16 - 2) * scale, scale, shade)
    return c


def manual(spec: RacingSpec) -> str:
    lv = levels(spec)
    cells = "".join("".join(x["rows"]) for x in lv)
    known = (
        ("+", "Arrows on the road", "Drive over them for a moment of extra speed"),
        ("o", "Oil", "The car spins and can't be steered until it stops"),
        ("f", "Pumps on the road", "Drive over them to fill the tank"),
        ("i", "Slippery road", "The car answers the joystick late. Steer early"),
        (".", "Beside the road", "You can drive there, but slowly"),
        ("TH", "Trees and houses", "The car crashes and is put back on the road"),
        ("w", "Water", "The same, only wetter"),
    )
    things = "\n".join(f"| {n} | {what} |" for letters, n, what in known if any(c in cells for c in letters))
    tracks = "\n".join(
        f"| {i} | {x['name'].title() or '-'} | {x['laps']} | {x['rivals']} | {x['goal']} |" for i, x in enumerate(lv, 1)
    )
    fuel = (
        "- On some tracks the car needs fuel. The number below the road is what the tank still holds. Pumps on "
        "the road fill it while you drive over them. With an empty tank the car only crawls, but it can still "
        "reach the next pump.\n"
        if any(x["tank"] for x in lv)
        else ""
    )
    gas = "**Up**" if spec.shots else "**Up or fire**"
    shots = (
        f"- **Fire** shoots straight ahead, {spec.shots} time{'' if spec.shots == 1 else 's'} in each race. A car that is hit "
        "spins and stands still for a moment. You can't shoot while you spin yourself. Nobody shoots at you.\n"
        if spec.shots
        else ""
    )
    points = "\n".join(f"| {i} | {p * 100:,} |" for i, p in enumerate(POINTS[:4], 1))
    two = (
        "\n## Two players\n\nOn the title, push the joystick up or down to choose two players. You take turns with the same "
        "joystick, one race each. Everybody has tries, a track, points and a color of their own. When one is out, the other "
        "goes on alone.\n"
        if spec.two_players
        else ""
    )
    return f"""# {spec.title}

{spec.tagline.capitalize().rstrip(".")}.

{start(spec.joystick_port)}

## Play

- {gas} is the gas, **down** the brake. Left and right steer. The faster you are, the wider the bend: brake in time.
- You start last. Finish well enough and you go on to the next track; if not, you lose one of {spec.tries} tries and race again.
- Touching a car in front of you costs speed and pushes you aside. One that comes from behind has to wait.
{shots}{fuel}- RUN/STOP stops the game: fire goes on, down goes back to the title.
- On the title, left and right choose the track you begin with. There are {spec.levels}.

Below the road you see your place, the lap, the time, your score, the tries you have left, and your speed.

| What | |
|---|---|
{things}

| Track | Name | Laps | Rivals | Last place that goes on |
|---|---|---|---|---|
{tracks}

| Place | Points |
|---|---|
{points}
| later | 500 |
{two}
{about_score("d64" in spec.formats)}
"""


def listing(spec: RacingSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    lv = levels(spec)
    most = max(x["rivals"] for x in lv)
    times = sorted(clock(x["steps"]) for x in lv)
    many = f"{spec.levels} track{'' if spec.levels == 1 else 's'}"
    return {
        "kind": "racing game",
        "tags": "commodore-64, racing, retro, 8-bit, top-down, homebrew",
        "content": f"{many} against up to {most} rival{'' if most == 1 else 's'}, races of {times[0]} to {times[-1]} minutes",
    }


__all__ = [
    "Level",
    "Spec",
    "auto_plan",
    "change",
    "drawings",
    "from_text",
    "level_changes",
    "levels",
    "matches",
    "problems",
    "short",
    "unnamed",
]
