"""What the studio has to know about puzzles: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

from typing import Any

from ... import assets, logic
from ...logic import FIRE, LEFT, RIGHT
from ..common.cover import Cover, Scene, about_score, start
from . import HERE, LOOK, PALETTES, THING_COLORS, THINGS, colors, drawings, levels, problems, tiles
from .design import Board, PuzzleSpec, auto_plan, change, from_text, level_changes, matches, short, unnamed
from .model import KINDS
from .pilot import Player, run

Spec, Level = PuzzleSpec, Board
MOVES = (
    ("right", "The joystick turns the player to the right", RIGHT, 4, True),
    ("left", "The joystick turns the player to the left", LEFT, 4, False),
)
FOLLOWS = "The player follows the joystick"
WINS = ("Boards can be solved and give points", "solved", "taken back")
WORKS = "Every board was solved in its goal, and each move did what the rules say"
AI = "a puzzle game: the player slides over ice, pushes crates onto plates, finds all gems and reaches the way out of each board"
AI_LEVELS = " A level is a board. Change only name, look and hint; never send rows: the studio makes and solves boards itself."


def player(spec: PuzzleSpec, symbols: dict[str, int], pal: bool) -> Player:
    return Player(spec, symbols)


def emulator_steps() -> list[dict[str, Any]]:
    play = {"do": "play", "pilot": "plan", "count": "rtime"}
    return [
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {"do": "hold", "keys": ["right"], "ms": 90, "id": "right"},
        {"do": "hold", "keys": [], "ms": 500},
        {"do": "hold", "keys": ["left"], "ms": 90, "id": "left"},
        {"do": "hold", "keys": [], "ms": 500},
        {"do": "shot", "name": "play-1"},
        {**play, "ms": 45000, "least": {"kills": 1}},
        {"do": "hold", "keys": [], "ms": 900},
        {"do": "shot", "name": "solved"},
        {"do": "hold", "keys": ["fire"], "ms": 140},
        {"do": "hold", "keys": [], "ms": 200},
        {"do": "until", "is": {"state": 2}, "ms": 4000},
        {**play, "ms": 45000, "least": {"kills": 2}, "id": "played"},
        {"do": "shot", "name": "play-2"},
    ]


def logic_checks(build: Any, spec: PuzzleSpec) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Starts, turns, takes back, then solves every board (NTSC: the first five) and compares each move with the rules."""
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
            for stick in (FIRE, 0, 0, 0):
                t = m.frame(stick)
            check(f"fire-{tv}", f"Fire starts a game ({tv})", t.state == "ready", t.state)
            seen = [t.x]
            for stick in (RIGHT, LEFT):
                for _ in range(3):
                    t = m.frame(stick)
                for _ in range(90):  # until everything has come to rest
                    t = m.frame()
                seen.append(t.x)
            ok = seen[1] > seen[0] and seen[2] < seen[1]
            check(f"move-{tv}", f"{FOLLOWS} ({tv})", ok, ", ".join(map(str, seen)))
            me = Player(spec, build.symbols)
            if t.state != "play":  # a first board that two moves solve
                me.finished.add((0, "clean"))
            many = spec.levels if pal else min(5, spec.levels)
            run(m, me, many - t.kills)
            t = m.report()
            good = sum(x["ok"] for x in me.trace)
            what = "Every board" if many == spec.levels else f"The first {many} boards"
            check(
                f"solved-{tv}",
                f"{what} can be solved, and each move does what the rules say ({tv})",
                t.kills == many and not me.wrong and good == len(me.trace),
                "; ".join(me.wrong) or f"{t.kills} boards, {good} moves compared, {t.score} points",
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
_TILE = dict(zip((2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 15, 16, 17, 18, 19), THINGS, strict=False))


def draw_board(c: Cover, rows: list[str], look: str, x: int, y: int, scale: int = 2) -> None:
    """A board as the game shows it at its start, without the player."""
    art, (floor, light, wall), own = tiles(), LOOK[look], dict(zip(THINGS, THING_COLORS, strict=True))
    opened = not any(k in "".join(rows) for k in "T")
    for r, line in enumerate(rows):
        for col, letter in enumerate(line):
            kind = KINDS[letter]
            if letter == " ":
                continue
            if letter == "#":
                inside = r + 1 < len(rows) and rows[r + 1][col] == "#"
                name, color = f"wall_{look}_{'top' if inside else 'front'}", wall
            elif kind >= 128:
                name, color = "crate", 5 if letter == "X" else 7
            elif kind == 0:
                name, color = f"floor_{look}", 0
            else:
                name = "gateopen" if letter == "G" and opened else _TILE[kind]
                color = own[name]
            for i, dots in enumerate(art[name]):
                for d, dot in enumerate(dots):
                    a, b = x + (col * 16 + d * 2) * scale, y + (r * 16 + i) * scale
                    c.box(a, b, a + 2 * scale - 1, b + scale - 1, {".": 0, "1": floor, "2": light, "3": color}[dot])


def logo_colors(spec: PuzzleSpec) -> tuple[int, ...]:
    return PALETTES[spec.palette][1]


def cover(spec: PuzzleSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    return c.png()


def scenes(spec: PuzzleSpec) -> list[Scene]:
    """Each board. The one with the most to see comes first."""
    lv = list(enumerate(levels(spec)))
    lv.sort(key=lambda x: (-len(set("".join(x[1]["rows"]))), x[0]))
    return [
        Scene(
            f"board{i + 1}",
            x["name"].title() or f"Board {i + 1}",
            f"{x['name']} {x['look']} puzzle",
            lambda x=x: _scene(spec, x),
            148,
        )
        for i, x in lv[:12]
    ]


def _scene(spec: PuzzleSpec, level: dict[str, Any]) -> Cover:
    """The part of the board that has something in it, as large as it fits."""
    rows, paint = level["rows"], colors(spec)
    used = [(r, c) for r, line in enumerate(rows) for c, x in enumerate(line) if x != " "]
    top, left = min(r for r, _ in used), min(c for _, c in used)
    high, wide = max(r for r, _ in used) - top + 1, max(c for _, c in used) - left + 1
    part = [line[left : left + wide] for line in rows[top : top + high]]
    scale = max(1, min(630 // (wide * 16), 352 // (high * 16)))
    c = Cover((0, 0, 0))
    x, y = (630 - wide * 16 * scale) // 2, 148 + (352 - high * 16 * scale) // 2
    draw_board(c, part, level["look"], x, y, scale)
    r, col = next((r, line.index("P")) for r, line in enumerate(part) if "P" in line)
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)["down0"]
    shade = {"1": paint["dark"], "2": paint["player"], "3": paint["light"]}
    c.sprite(art, x + (col * 16 - 4) * scale, y + (r * 16 - 5) * scale, scale, shade)
    return c


def manual(spec: PuzzleSpec) -> str:
    lv = levels(spec)
    cells = "".join("".join(x["rows"]) for x in lv)
    known = (
        ("o*", "Gem", "Walk over it. The way out stays closed until you have every one"),
        ("BbX", "Crate", "Push it, one at a time. You can't pull. On a plate it turns green"),
        ("T", "Plate", "Needs a crate. The way out opens when all of them have one"),
        ("ib*", "Ice", "You slide until something stops you, and so do crates"),
        ("O", "Hole", "You can't walk into it. A crate fills it"),
        ("x", "Cracked floor", "Holds you once, then it is a hole"),
        ("G", "Gate", "Open as long as a crate stands on every plate"),
        ("^v<>", "Arrow", "Can only be entered the way it points. Crates can't go there"),
        ("@", "Teleporter", "Step on it and you stand on the other one. Crates can't go there"),
        ("WwMm", "Enemy", "Goes one cell over floor after each of your moves, or turns round. Crates and ice stop it"),
        ("E", "Way out", "Its door is open when it shines white"),
    )
    clock = (
        "There are no lives to lose, but there is a clock at the top right. When it is at 0:00, the board begins again."
        if spec.seconds
        else "There is no time limit and there are no lives to lose."
    )
    caught = (
        "\n- When an enemy gets you, that move is taken back. You can't walk into one: it stands in the way like a wall."
        if set("WwMm") & set(cells)
        else ""
    )
    things = "\n".join(f"| {n} | {what} |" for letters, n, what in known if any(c in cells for c in letters))
    return f"""# {spec.title}

{spec.tagline.capitalize().rstrip(".")}.

{start(spec.joystick_port)}

## Play

- The joystick moves you one cell at a time.
- **Fire takes a move back.** Hold it to take back more. Nothing is ever lost.{caught}
- Find every gem, then go to the way out. {clock}
- RUN/STOP stops the game: fire goes on, up begins the board again, down goes back to the title.
- On the title, left and right choose the board you begin with. There are {spec.levels}.

At the top you see your moves, the moves to aim for (GOAL), and how many gems and plates are left.

| What | |
|---|---|
{things}

## Stars and points

| Moves | Stars | Points |
|---|---|---|
| GOAL or fewer | 3 | 3,000 |
| Up to about a quarter more | 2 | 2,000 |
| More | 1 | 1,000 |

{about_score("d64" in spec.formats)}
"""


def listing(spec: PuzzleSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    lv = levels(spec)
    cells = "".join("".join(x["rows"]) for x in lv)
    kinds = (
        *(("i*b", "ice"), ("BbX", "crates"), ("x", "cracked floor"), ("G", "gates"), ("^v<>", "arrows"), ("@", "teleporters")),
        ("WwMm", "enemies"),
        ("o*", "gems"),
    )
    things = [name for letters, name in kinds if any(c in cells for c in letters)] or ["walls"]
    moves = sorted(x["moves"] for x in lv)
    told = ", ".join(things[:-1]) + (" and " if len(things) > 1 else "") + things[-1]
    return {
        "kind": "puzzle game",
        "tags": "commodore-64, puzzle, retro, 8-bit, brain-teaser, homebrew",
        "content": f"{spec.levels} boards with {told}, solved in {moves[0]} to {moves[-1]} moves"
        + (", against the clock" if spec.seconds else ""),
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
