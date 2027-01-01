"""What the studio has to know about mazes seen from inside: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

from math import cos, pi, sin
from typing import Any

from ... import assets, logic
from ...logic import FIRE, LEFT, RIGHT
from ..common.cover import Cover, Scene, about_score, start
from . import BOSS_COLOR, ENEMIES, HEAVY_COLOR, HERE, LOOK, PALETTES, WALLS, colors, drawings, levels, problems, view
from .design import LETTER, Maze, MazeSpec, auto_plan, change, from_text, level_changes, matches, short, unnamed
from .model import CELLS, SIZE, THINGS, WAYS, cell_of, disguised, heading
from .pilot import Player, run

Spec, Level = MazeSpec, Maze
MOVES = (
    ("right", "The joystick turns to the right", RIGHT, 8, True),
    ("left", "The joystick turns to the left", LEFT, 14, False),
)
WINS = ("A maze can be finished, and gives points", "machines shot", "")
MOST_BYTES = 0xC000 - 0x0801  # its memory begins there; the program uses the RAM behind the BASIC ROM
WORKS = "Every maze was solved on paper, and the first was walked through to its way out on the program itself"
AI = (
    "a shooter in a maze seen from inside, through the eyes of the player: walls in perspective, machines that shoot, "
    "locked doors and their keys"
)
AI_LEVELS = (
    " A level is a maze. Change only name and look; never send rows: the studio makes and solves mazes itself."
)


def player(spec: MazeSpec, symbols: dict[str, int], pal: bool) -> Player:
    return Player(spec, symbols)


def emulator_steps() -> list[dict[str, Any]]:
    play = {"do": "play", "pilot": "plan", "count": "frame"}
    return [
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {"do": "hold", "keys": ["right"], "ms": 250, "id": "right"},
        {"do": "hold", "keys": ["left"], "ms": 450, "id": "left"},
        {"do": "hold", "keys": [], "ms": 100},
        {**play, "ms": 5000},
        {"do": "shot", "name": "play-1"},
        {**play, "ms": 5000},
        {"do": "shot", "name": "play-2"},
        {**play, "ms": 20000, "is": {"state": 3}, "id": "played"},
        {"do": "hold", "keys": [], "ms": 400},
        {"do": "shot", "name": "result"},
    ]


def logic_checks(build: Any, spec: MazeSpec) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Starts, turns, and walks through the first maze to its way out; on NTSC it only walks for a while."""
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
            check(f"fire-{tv}", f"Fire starts a game ({tv})", t.state == "ready" and t.lives == spec.lives, t.state)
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
            check(f"move-{tv}", f"The joystick turns the player ({tv})", all(right), ", ".join(map(str, seen)))
            me, mem, y = Player(spec, build.symbols), m.memory, build.symbols
            was = mem[y["pcell"]]
            for _ in range(3 if pal else 1):  # somebody who loses a life tries again
                run(m, me, 1, 4000 if pal else 250)
                if mem[y["done"]] or me.wrong or not pal:
                    break
            t = m.report()
            told = "; ".join([*me.wrong, f"{mem[y['kills']]} machines shot, {t.score} points, {mem[y['lives']]} lives left"])
            if pal:
                label = "The first maze can be walked through to its way out, and walls and locked doors hold"
                check("raced-PAL", f"{label} (PAL)", mem[y["done"]] >= 1 and not me.wrong, told)
            else:
                moved = mem[y["pcell"]] != was or mem[y["done"]] > 0
                check("raced-NTSC", "The player gets on, and walls hold (NTSC)", moved and not me.wrong, told)
            used = sorted(me.used) or [0]
            usual = used[int(len(used) * 0.99)]
            rate = (m.budget - 2600) * (50 if pal else 60) / max(1, used[len(used) // 2])
            facts[tv] = {
                "cycles_99_percent": usual,
                "cycles_available": (m.budget - 2600) * 5,
                "pictures_a_second": round(rate, 1),
                "worst_raster_lines": t.worst_lines,
            }
            check(
                f"time-{tv}",
                f"A new picture at least ten times a second ({tv})",
                usual < (m.budget - 2600) * 5,  # the VIC takes about 2,600 cycles of each picture of the television
                f"{usual:,} of {(m.budget - 2600) * 5:,} cycles, usually {rate:.0f} pictures a second",
            )
        except logic.Crash as exc:
            check(f"crash-{tv}", f"Runs without a crash ({tv})", False, str(exc))
    return out, facts


# ------------------------------------------------------------------ pictures and texts
def logo_colors(spec: MazeSpec) -> tuple[int, ...]:
    return PALETTES[spec.palette][1]


def cover(spec: MazeSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    return c.png()


def scenes(spec: MazeSpec) -> list[Scene]:
    """For each maze the place from which most is to be seen, and the start."""
    out = []
    for i, x in enumerate(levels(spec)):
        rows, name = x["rows"], x["name"].title() or f"Maze {i + 1}"
        at, way = _best(rows)
        who = [k for k, c in LETTER.items() if c in "".join(rows)]
        words = f"{x['name']} {x['look']} maze corridor machines {' '.join(who)}"
        out.append(Scene(f"view{i + 1}", name, words, lambda x=x, a=at, w=way: _scene(spec, x, a, w), 0))
        begin, ahead = cell_of(tuple(rows), "P"), heading(tuple(rows))
        out.append(
            Scene(f"start{i + 1}", f"{name}, the start", words, lambda x=x, b=begin, w=ahead: _scene(spec, x, b, w), 0)
        )
    return sorted(out, key=lambda s: s.id.startswith("start"))


def _best(rows: list[str]) -> tuple[int, int]:
    """Where enemies stand two to five cells ahead, with room around: the cell and the way one looks, in 256 steps."""
    cells = "".join(rows)
    best = (-1, cell_of(tuple(rows), "P"), heading(tuple(rows)))
    for i, c in enumerate(cells):
        if c in CELLS or c in "gcwK":
            continue
        for d, way in zip(WAYS, (0, 128, 64, 192), strict=True):
            worth, at, side = 0, i, SIZE if abs(d) == 1 else 1
            for far in range(1, 7):
                at += d
                if cells[at] in CELLS:
                    worth += min(far, 5)
                    break
                for s in (0, -side, side):
                    x = cells[at + s] if 0 <= at + s < SIZE * SIZE else "#"
                    if x in THINGS and far > 1:
                        worth += (12 if x == "K" else 9 if x in "gcw" else 3) - far
                    worth += x in "RB+"
            if worth > best[0]:
                best = (worth, i, way)
    return best[1], best[2]


def ray(cells: str, x: float, y: float, t: float) -> tuple[float, str, bool]:
    """How far the wall is, which one, and whether its side looks along x."""
    dx, dy = cos(t) or 1e-9, sin(t) or 1e-9
    cx, cy = int(x), int(y)
    sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    ax, ay = ((cx + (dx > 0)) - x) / dx, ((cy + (dy > 0)) - y) / dy
    while True:
        if ax < ay:
            cx, far, side, ax = cx + sx, ax, True, ax + abs(1 / dx)
        else:
            cy, far, side, ay = cy + sy, ay, False, ay + abs(1 / dy)
        if cells[cy * SIZE + cx] in CELLS:
            return far, cells[cy * SIZE + cx], side


def _scene(spec: MazeSpec, level: dict[str, Any], cell: int, way: int) -> Cover:
    """The view as the C64 draws it, in its characters and sprites, four times as large."""
    cells, paint = disguised("".join(level["rows"])), colors(spec)
    ceiling, floor, shade = LOOK[level["look"]]
    px, py, look = cell % SIZE + 0.5, cell // SIZE + 0.5, way * 2 * pi / 256
    c, scale, horizon = Cover((0, 0, 0)), 4, 310
    left = (c.width - 160 * scale) // 2
    c.box(0, 0, c.width, horizon - 1, ceiling)
    c.box(0, horizon, c.width, c.height, floor)
    depth = []
    for col, a in enumerate(view.ANGLES):
        turn = a * 2 * pi / view.TURN
        far, wall, side = ray(cells, px, py, look + turn)
        flat = far * cos(turn)
        depth.append(flat)
        half = round(view.TALL / 2 / max(flat, 0.1))
        kind = 3 if wall in "+RB" else 4 if wall == "E" else (0 if side else 1) + (half < 14)
        ink = {0: ceiling, 1: floor, 2: shade, 3: WALLS[CELLS[wall]]}
        for r in range(-min(half, 80), min(half, 48)):
            line = view.PATTERNS[kind][r % 8]
            for d in range(4):
                x = left + (col * 4 + d) * scale
                c.box(x, horizon + r * 2, x + scale - 1, horizon + r * 2 + 1, ink[line >> (6 - 2 * d) & 3])
    art = assets.with_own(HERE / "art.txt", None, spec.sprites)
    own = {"g": ("sentry", paint["sentry"]), "c": ("crawler", paint["crawler"])}
    own |= {"w": ("warden", paint["warden"]), "K": ("warden", BOSS_COLOR)}
    own |= {"o": ("gem", 13), "h": ("med", 10), "a": ("ammo", 7), "r": ("key", 10), "b": ("key", 14), "H": ("heavy", HEAVY_COLOR)}
    seen = []
    for i, x in enumerate(cells):
        if x in own and i != cell:
            dx, dy = i % SIZE + 0.5 - px, i // SIZE + 0.5 - py
            ahead, beside = dx * cos(look) + dy * sin(look), dy * cos(look) - dx * sin(look)
            if ahead > 0.9:
                seen.append((ahead, beside / ahead * view.FOCUS, x))
    for ahead, off, x in sorted(seen, reverse=True):
        name, color = own[x]
        lines = art[name] if name in art else art[f"{name}_top"] + art[f"{name}_low"]
        tall = view.MAN * view.TALL / ahead * len(lines) / 42
        ink2 = {"1": paint["dark"], "2": color, "3": paint["light"]}
        unit, feet = tall / len(lines) * 2, horizon + view.TALL / 2 / ahead * 2
        for r, line in enumerate(lines):
            for d, dot in enumerate(line):
                a = left + 2 * (160 + off) + (d - 6) * 2 * unit
                col = int((a - left) // 16)
                if dot != "." and 0 <= col < 40 and depth[col] > ahead:
                    b = feet - (len(lines) - r) * unit
                    right, low = round(a + 2 * unit) - 1, round(b + unit) - 1
                    c.box(round(a), round(b), max(right, round(a)), max(low, round(b)), ink2[dot])
    gun = {"1": paint["dark"], "2": paint["tool"], "3": paint["light"]}
    c.sprite(art["gun"], c.width // 2 - 48, c.height - 21 * 5, 4, gun)
    return c


def manual(spec: MazeSpec) -> str:
    lv = levels(spec)
    cells = "".join("".join(x["rows"]) for x in lv)
    about = {
        "g": ("Sentry", "Stops to aim, then shoots. Move on before it does"),
        "c": ("Crawler", "Fast. It has to touch you to hurt you"),
        "w": ("Warden", "Slow and heavy. Its shots hurt most"),
    }
    foes = "\n".join(
        f"| {n} | {ENEMIES[c][0]} | {ENEMIES[c][6] * 100} | {what} |" for c, (n, what) in about.items() if c in cells
    )
    boss = ""
    if any(x["boss"] for x in lv):
        name = spec.boss_name.title() or "The Keeper"
        foes += f"\n| {name} | {spec.boss_hits} | 2000 | Keeps the way out shut until it falls |"
        boss = "- One machine keeps the way out shut. The stars in the last line are the shots it still takes.\n"
    known = (
        ("o", "Crystal", "250 points"),
        ("h", "Health", "25 more, up to 100. It stays where it is as long as you need none"),
        ("a", "Charge", "10 more shots"),
        ("H", "Heavy blaster", "Each of your hits counts twice until you lose a life. And 10 more shots"),
        ("rb", "Red and blue keys", "Each opens the doors of its color in this maze"),
    )
    things = "\n".join(f"| {n} | {what} |" for letters, n, what in known if any(c in cells for c in letters))
    mazes = "\n".join(
        f"| {i} | {x['name'].title() or '-'} | {x['enemies']} | {x['crystals']} | {' and '.join(x['locks']) or '-'} |"
        for i, x in enumerate(lv, 1)
    )
    secret = ""
    if "S" in cells:
        secret = (
            "- Some walls are doors that nobody can see. Walk against them: behind each is a room,\n"
            "  and finding it gives 500 points.\n"
        )
    two = (
        "\n## Two players\n\nOn the title, push the joystick up or down to choose two players. You take turns with the same "
        "joystick: after a lost life and after each maze. Everybody has lives, a maze, shots and points of their own. When one "
        "is out, the other goes on alone.\n"
        if spec.two_players
        else ""
    )
    aside = "- **Down together with left or right** steps to that side without turning.\n" if spec.sidestep else ""
    return f"""# {spec.title}

{spec.tagline.capitalize().rstrip(".")}.

{start(spec.joystick_port)}

## Play

- **Up and down** walk, **left and right** turn. Turning begins slowly, so you can aim with short pushes.
{aside}- **Fire** shoots at what is in the middle. The small cross turns red when a shot would hit.
- You begin with {spec.shots} shots. When fewer than five are left, new ones come back slowly.
- Walk into a door to open it. Locked doors need the key of their color.
{secret}{boss}- Find the way out: a wall with a bright pattern. You have 100 points of health
  and {spec.lives} lives; who loses one begins the maze again.
- **RUN/STOP** stops the game and shows the map with walls and doors in their colors. Fire goes on,
  down goes back to the title.

**C64 Ultimate:** the picture gets smoother when programs may choose the speed. In its menu, under U64 Specific
Settings, set Turbo Control to U64 Turbo Registers. The title then says FULL SPEED. The game itself is as fast as before.

Below the picture you see health, shots, keys, lives and score.

| Machine | Hits it takes | Points | |
|---|---|---|---|
{foes or "| None | - | - | - |"}

| Thing | |
|---|---|
{things or "| None | - |"}

| Maze | Name | Machines | Crystals | Locked doors |
|---|---|---|---|---|
{mazes}

A maze gives 1,000 points, and 10 more for each point of health you have left.
{two}
{about_score("d64" in spec.formats)}
"""


def listing(spec: MazeSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    lv = levels(spec)
    foes = sum(x["enemies"] for x in lv)
    return {
        "kind": "first-person shooter",
        "tags": "commodore-64, first-person, shooter, maze, retro, 8-bit, homebrew",
        "content": f"{spec.levels} maze{'' if spec.levels == 1 else 's'} with {foes} machine{'' if foes == 1 else 's'} in them",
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
