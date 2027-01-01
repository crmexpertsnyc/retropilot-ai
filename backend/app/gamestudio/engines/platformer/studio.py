"""What the studio has to know about platform games: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

from typing import Any

from ... import assets
from ...logic import LEFT, RIGHT
from ..common.cover import Cover, Scene, about_score, start
from . import HERE, LOOKS, PALETTES, THING_COLORS, THINGS, colors, drawings, levels, problems, skylines, tile_set, tiles
from .design import PlatformLevel, PlatformSpec, auto_plan, change, from_text, level_changes, matches, short, unnamed
from .pack import page
from .pilot import pilot, plan

MOVE_WORDS = {
    "slow": "Slow time: enemies and moving platforms at half speed.",
    "reveal": "Discovery: an arrow points to the nearest coin, key, heart or hidden door, and hidden doors blink.",
    "agents": "Helpers: they bring coins, keys and hearts that are near.",
}
MOST_BYTES = 0xC000 - 0x0801  # its memory begins there; the program uses the RAM behind the BASIC ROM
Spec, Level = PlatformSpec, PlatformLevel
# id, what the test says, joystick, pictures, and whether the place grows
MOVES = (
    ("right", "The joystick moves the player to the right", RIGHT, 10, True),
    ("left", "The joystick moves the player to the left", LEFT, 8, False),
)
FOLLOWS = "The player follows the joystick"
WINS = ("Coins and keys are found and give points", "found", "enemies beaten")
AI = "a platform game: the player runs and jumps through levels of up to five screens (eight when they scroll), finds the "
AI += "keys and reaches the door"
AI_LEVELS = " In a level change only name, theme, time and speed; never send rooms: the studio draws and tests those itself."


def emulator_steps() -> list[dict[str, Any]]:
    play = {"do": "play", "pilot": "plan", "count": "rtime"}
    return [
        {"do": "hold", "keys": ["right"], "ms": 260, "id": "right"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "hold", "keys": ["left"], "ms": 160, "id": "left"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {**play, "ms": 12000, "least": {"kills": 1}},
        {"do": "shot", "name": "play-1"},
        {**play, "ms": 9000, "least": {"kills": 4}, "id": "played"},
        {"do": "shot", "name": "play-2"},
    ]


def draw_room(c: Cover, room: list[str], theme: str, x: int, y: int, scale: int = 2, first: int = 0, far: int = -1) -> None:
    """A screen of a level as the game shows it, without enemies. A dot of the C64 is 2 by 1, here times ``scale``.
    ``far``: which screen of a level that scrolls it is; then what stands far behind it is there too."""
    art, (ground, one, two, own) = tiles(), LOOKS[theme]
    rows = room[first:]
    c.box(x, y, x + 320 * scale - 1, y + len(rows) * 16 * scale - 1, ground)

    def put(name: str, row: int, col: int, color: int) -> None:
        for r, line in enumerate(art[name]):
            for d, dot in enumerate(line):
                if dot != ".":
                    a, b = x + (col * 16 + d * 2) * scale, y + (row * 16 + r) * scale
                    c.box(a, b, a + 2 * scale - 1, b + scale - 1, {"1": one, "2": two, "3": color}[dot])

    if far >= 0 and theme in skylines():
        key, drawn = skylines()[theme]
        for r in range(first, 11):
            for col in range(20):
                if room[r][col] not in "#=^oKESLH" and (tile := key.get(drawn[r][(far * 20 + col) % 32])):
                    put(tile[0], r - first, col, tile[1])
    for r, line in enumerate(rows):
        for col, what in enumerate(line):
            if what == "#":
                above = room[r + first - 1][col] if r + first else "."
                put(f"{theme}{int(above == '#')}", r, col, own[0])
            elif what == "=":
                put(f"{theme}2", r, col, own[2])
            elif what in "^oKESL":
                n = "^oKESL".index(what)
                put(THINGS[n], r, col, THING_COLORS[n])
                if what == "E" and r:
                    put("doortop", r - 1, col, THING_COLORS[7])
            elif what == "H":
                put("ladder", r, col, THING_COLORS[THINGS.index("ladder")])


def cover(spec: PlatformSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    return c.png()


def logo_colors(spec: PlatformSpec) -> tuple[int, ...]:
    return PALETTES[spec.palette][2]


def scenes(spec: PlatformSpec) -> list[Scene]:
    """The first screen of each level."""
    return [
        Scene(
            f"level{i + 1}",
            x["name"].title() or f"Level {i + 1}",
            f"{x['name']} {x['theme']}",
            lambda x=x: _scene(spec, x),
            148,
        )
        for i, x in enumerate(levels(spec)[:12])
    ]


def _scene(spec: PlatformSpec, level: dict[str, Any]) -> Cover:
    paint = colors(spec)
    room, theme = level["rooms"][0], level["theme"]
    c, art = Cover((10, 10, 20)), assets.with_own(HERE / "art.txt", None, spec.sprites)
    top = 500 - 11 * 32
    draw_room(c, [x.replace("P", ".") for x in room], theme, -5, top, far=0 if spec.scroll else -1)
    who = {"w": "walker0", "j": "jumper1", "f": "flyer0", "s": "spiky0", "P": "hero1"}
    for r, line in enumerate(room):
        for col, what in enumerate(line):
            if what in who:
                own = paint["player" if what == "P" else who[what][:-1]]
                x, y = col * 32 + 16 - 24 - 5, top + (r + 1) * 32 - 42
                c.sprite(art[who[what]], x, y, 2, {"1": paint["dark"], "2": own, "3": paint["light"]})
            elif what == "B":
                shade = {"1": paint["dark"], "2": paint["boss"], "3": paint["light"]}
                for y, line in enumerate(art["boss0"]):
                    for x, dot in enumerate(line):
                        if dot != ".":
                            a, b = col * 32 - 32 + x * 8 - 5, top + (r + 1) * 32 - 84 + y * 4
                            c.box(a, b, a + 7, b + 3, shade[dot])
            elif what in "mu":  # twice as wide as the others
                shade = {"1": paint["dark"], "2": paint["lift"], "3": paint["light"]}
                for y, line in enumerate(art["lift"]):
                    for x, dot in enumerate(line):
                        if dot != ".":
                            a, b = col * 32 - 32 + x * 8 - 5, top + r * 32 + y * 2
                            c.box(a, b, a + 7, b + 1, shade[dot])
    return c


def manual(spec: PlatformSpec) -> str:
    extra = " Every 10,000 points give you one more." if spec.extra_life else ""
    cells = "".join(r for x in levels(spec) for room in x["rooms"] for r in room)
    known = {
        "w": "| Walker | goes to and fro on its ground | jump on it: 200 |",
        "j": "| Jumper | jumps high on its place, then rests | jump on it: 200 |",
        "f": "| Flyer | flies to and fro | jump on it: 200 |",
        "s": "| Spiky | goes to and fro, with a sharp back | can't be beaten, keep away |",
    }
    foes = "\n".join(v for k, v in known.items() if k in cells)
    foes = f"\n## Who is in your way\n\n| Who | What it does | Points |\n|---|---|---|\n{foes}\n" if foes else ""
    things = "- A spring throws you up high. A heart is one more life.\n" if "S" in cells or "L" in cells else ""
    if "H" in cells:
        things += "- At a ladder, up and down climb. Fire jumps off it.\n"
    if "m" in cells or "u" in cells:
        things += "- Some platforms move and take you with them. Jump up through them from below or down onto them.\n"
    if "B" in cells:
        hits = sorted({x["boss_hits"] for x in levels(spec) if x["boss"]})
        times = f"{hits[0]} times" if len(hits) == 1 else f"{hits[0]} to {hits[-1]} times"
        foes += f"""
## The boss

It guards the door, which stays closed until the boss is beaten and all keys are found. It walks, then stands and blinks,
then leaps: run away or under it. Jump on it from above {times.replace("1 times", "once")}. After each hit it does nothing for
a moment, and then it is faster. The hearts at the top show how many hits it still takes. Each hit gives 500 points, the last
one 2,000 more. Hits count even when you lose a life.
"""
    way = "- Walk out at the side to reach the next screen of the level. You can go back too."
    if spec.scroll:
        way = "- The picture goes with you through the level. You can go back too."
    if len(spec.heroes) > 1:
        names = [x.capitalize() if len(x) > 2 else x for x in spec.heroes]
        who = f"{', '.join(names[:-1])} or {names[-1]}"
        same = "" if spec.scroll and any(x != "none" for x in spec.moves) else " All can do the same."
        way = f"- Choose who plays on the title, with left and right: {who}.{same}\n{way}"
    if spec.scroll and (used := [x for x in MOVE_WORDS if x in spec.moves[: max(1, len(spec.heroes))]]):
        way += (
            "\n- When there is a star beside the name of the level, pull down and press fire for the special move. It lasts "
            "5 seconds and is ready again after 15.\n" + "\n".join(f"  - {MOVE_WORDS[x]}" for x in used)
        )
    if spec.throwing:
        way = f"- Pull the joystick down to throw something straight ahead, one at a time. At a ladder, down climbs.\n{way}"
        foes = foes.replace("can't be beaten, keep away |", "don't jump on it, throw: 100 |")
        foes = foes.replace("jump on it: 200", "jump on it: 200, throw: 100")
        foes = foes.replace("Jump on it from above", "Jump on it from above, or throw something at it,")
    two = (
        "\n## Two players\n\nOn the title page, push the joystick up or down to choose two players. You take turns with the same "
        "joystick: after a lost life and after each level. Everybody has lives, points and levels of their own, and what you "
        "found stays found until it is your turn again. When one is out, the other plays on alone.\n"
        if spec.two_players
        else ""
    )
    back = "first stood in the screen of the level you had reached" if spec.scroll else "came into the screen"
    return f"""# {spec.title}

{spec.tagline.capitalize().rstrip(".")}.

{start(spec.joystick_port)}

## Play

- Left and right walk. Fire or up jumps; hold it longer to jump higher.
- Find all keys of a level, then stand in front of the door. The number of keys still missing is at the top.
{way}
- Thin platforms can be jumped through from below.
{things}- RUN/STOP stops the game. Fire or RUN/STOP goes on.
- There are {spec.levels} levels. You have {spec.lives} {"life" if spec.lives == 1 else "lives"}.{extra}

You lose a life when you touch spikes or an enemy, when you fall into a hole, and when the time is over. You go on where
you {back}; what you found stays found. When the time is over you begin the level at its start, with the full time.

| What | Points |
|---|---|
| A coin | 100 |
| A key | 500 |
| Each second left at the door | 10 |
| All coins of a level | 5,000 |
{foes}{two}
{about_score("d64" in spec.formats)}
"""


def listing(spec: PlatformSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    lv = levels(spec)
    screens = sum(len(x["rooms"]) for x in lv)
    kinds = sum(any(k in r for x in lv for room in x["rooms"] for r in room) for k in "wjfs")
    foes = f", {['', 'one kind', 'two kinds', 'three kinds', 'four kinds'][kinds]} of enemies" if kinds else ""
    cells = "".join(r for x in lv for room in x["rooms"] for r in room)
    more = (("S", "springs"), ("H", "ladders"), ("mu", "moving platforms"), ("B", "a boss"))
    things = ["keys", "coins", *(name for letters, name in more if any(x in cells for x in letters))]
    if spec.throwing:
        things.append("things to throw")
    if spec.scroll and any(x != "none" for x in spec.moves):
        things.append("special moves")
    return {
        "kind": "platform game",
        "tags": "commodore-64, platformer, retro, 8-bit, arcade, homebrew",
        "content": f"{spec.levels} levels with {screens} screens{foes}, {', '.join(things[:-1])} and {things[-1]}",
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
    "pilot",
    "plan",
    "problems",
    "short",
    "tile_set",
    "unnamed",
]


def too_large(spec: PlatformSpec) -> str:
    """What to do when a game does not fit any more: the pictures are what can take most and is missed least."""
    need = {n: len(page(x.picture)[1]) for n, x in enumerate(spec.plan, 1) if x.picture}
    if not need:
        return ""
    return (
        f"The game does not fit into the C64's memory. Its pictures after levels need {sum(need.values()):,} bytes, "
        f"most of them the one after level {max(need, key=need.get)}. Take one out, or use simpler ones."
    )
