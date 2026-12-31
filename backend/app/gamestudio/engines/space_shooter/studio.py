"""What the studio has to know about space shooters: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

import random
import re
from typing import Any

from ... import assets
from ...logic import LEFT, RIGHT, pilot
from ...spec import SHOOTER, GameSpec, Level, auto_plan, change, from_text
from ...spec import level_changes as _level_changes
from ..common.cover import Cover, Scene, about_score, start
from . import HERE, KINDS, colors, drawings, levels

Spec = GameSpec
# id, what the test says, joystick, pictures, and whether x grows
MOVES = (
    ("left", "The joystick moves the ship left", LEFT, 20, False),
    ("right", "The joystick moves the ship right", RIGHT, 20, True),
)
FOLLOWS = "The ship follows the joystick"
WINS = ("Shots hit enemies and give points", "hits", "bosses")
AI = "a small space shooter"
AI_LEVELS = ' "waves" replaces all waves of that level.'


def emulator_steps() -> list[dict[str, Any]]:
    """What the emulator test does once the game has begun."""
    return [
        {"do": "hold", "keys": ["left"], "ms": 500, "id": "left"},
        {"do": "hold", "keys": ["right"], "ms": 500, "id": "right"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {"do": "play", "ms": 9000, "least": {"kills": 2}},
        {"do": "shot", "name": "play-1"},
        {"do": "play", "ms": 6000, "least": {"kills": 7}, "id": "played"},
        {"do": "shot", "name": "play-2"},
    ]


def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    return len({m[0].lower() for m in re.finditer(SHOOTER + r"|\bwaves? of enem|\binvaders?\b", text, re.I)})


def level_changes(old: GameSpec, new: GameSpec) -> list[str]:
    return _level_changes(old.plan or auto_plan(old), new.plan or auto_plan(new))


def short(spec: GameSpec) -> str:
    """The levels in few words for a model."""
    return "; ".join(
        f"{n}: speed {x.speed}, fire {x.fire}{', boss' if x.boss else ''}, waves "
        + " | ".join(
            f"{w.count} {'+'.join(w.enemies)} {w.formation} gap {w.gap} pause {w.pause}{' wait' if w.wait else ''}"
            for w in x.waves
        )
        for n, x in enumerate(spec.plan or auto_plan(spec), 1)
    )


def cover(spec: GameSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    return c.png()


def logo_colors(spec: GameSpec) -> tuple[int, ...]:
    return colors(spec)[-1]


def scenes(spec: GameSpec) -> list[Scene]:
    """The bosses the game has, then its enemies."""
    lv = levels(spec)
    looks = sorted({1 - x["boss"] % 2 for x in lv if x["boss"]})
    kinds = sorted({k for x in lv for w in x["waves"] for k in w["mix"]})
    words = "boss space ship war giant"
    out = [Scene(f"boss{n + 1}", f"Boss {n + 1}", words, lambda n=n: _scene(spec, n, kinds)) for n in looks]
    fleet = " ".join(KINDS[k] for k in kinds)
    words = f"enemies fleet attack swarm invasion {fleet}"
    return [*out, Scene("fleet", "The enemies", words, lambda: _scene(spec, None, kinds))]


def _scene(spec: GameSpec, boss: int | None, there: list[int]) -> Cover:
    _, dark, light, ship, kinds, bosses, _ = colors(spec)
    c = Cover((4, 4, 12))
    rng = random.Random(spec.title)
    for _ in range(150):
        x, y, s = rng.randrange(c.width), rng.randrange(c.height), rng.choice((1, 1, 2, 3))
        c.box(x, y, x + s, y + s, rng.choice((11, 12, 15, 1)))
    art = assets.with_own(HERE / "art.txt", (6, 21), spec.sprites)

    def sprite(name: str, x: int, y: int, scale: int, color: int) -> None:
        c.sprite([half + half[::-1] for half in art[name]], x, y, scale, {"1": dark, "2": color, "3": light})

    if boss is None:
        for n in range(8):
            k = there[(n + n // 4) % len(there)]
            sprite(f"{KINDS[k]}{n % 2}", 75 + n % 4 * 130 + n // 4 * 25, 165 + n // 4 * 105, 4, kinds[k])
    else:
        sprite(("bossA", "bossB")[boss], 195, 150, 5, bosses[boss])
        for n, (x, y) in enumerate(((60, 190), (490, 170), (90, 330))):
            k = there[n % len(there)]
            sprite(f"{KINDS[k]}0", x, y, 4, kinds[k])
    sprite("ship0", 278, 395, 4, ship)
    return c


def manual(spec: GameSpec) -> str:
    extra = " Every 10,000 points give you one more." if spec.extra_life else ""
    lv = levels(spec)
    boss = [i + 1 for i, x in enumerate(lv) if x["boss"]]
    power = {
        "weapon": "**W** makes your weapon stronger: one, two, then three shots.",
        "shield": "**S** is a shield. It takes one hit.",
        "ship": "**L** is an extra ship.",
        "bomb": "**B** destroys everything on the screen except a boss.",
    }
    two = (
        "\n## Two players\n\nOn the title page, push the joystick left or right to choose two players. You take turns with the "
        "same joystick: after a lost ship and after each level it is the other one's turn. Everybody has ships, a level, a "
        "weapon and points of their own. A level goes on with the enemies that were left, and a boss keeps the hits he took. "
        "When one is out, the other plays on alone.\n"
        if spec.two_players
        else ""
    )
    end = f"A boss waits at the end of level {', '.join(map(str, boss))}." if boss else "There is no boss."
    return f"""# {spec.title}

{spec.tagline.capitalize()}.

{start(spec.joystick_port)}

## Play

- Move with the joystick and hold fire to shoot.
- RUN/STOP stops the game. Fire or RUN/STOP goes on.
- You have {spec.lives} {"ship" if spec.lives == 1 else "ships"}.{extra}
- There are {spec.levels} levels. {end}

| Enemy | Points | What it does |
|---|---|---|
| Drifter | 50 | Comes down slowly |
| Weaver | 100 | Swings far to both sides |
| Hunter | 200 | Fast, and comes for you |
| Bruiser | 300 | Takes several hits |
| Boss | 5,000 | Has a bar that shows its strength |

{"## Things to catch" if spec.power_ups else ""}

{chr(10).join("- " + power[p] for p in spec.power_ups)}

{two}
{about_score("d64" in spec.formats)}
"""


def listing(spec: GameSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    kinds = f"{spec.levels} levels, {spec.bosses} {'boss' if spec.bosses == 1 else 'bosses'}"
    return {
        "kind": "space shooter",
        "tags": "commodore-64, shoot-em-up, retro, 8-bit, space, arcade, homebrew",
        "content": kinds + (", things to catch" if spec.power_ups else ""),
    }


__all__ = ["Level", "Spec", "auto_plan", "change", "drawings", "from_text", "levels", "pilot"]
