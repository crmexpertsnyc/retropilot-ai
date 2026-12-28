"""What the studio has to know about space shooters: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

import random
import re
from typing import Any

from ... import assets
from ...logic import LEFT, RIGHT, pilot
from ...spec import SHOOTER, GameSpec, Level, auto_plan, change, from_text
from ...spec import level_changes as _level_changes
from ..common.cover import Cover, about_score, start
from . import HERE, colors, drawings, levels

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
    _, dark, light, ship, kinds, bosses, logo = colors(spec)
    c = Cover((4, 4, 12))
    rng = random.Random(spec.title)
    for _ in range(150):
        x, y, s = rng.randrange(c.width), rng.randrange(c.height), rng.choice((1, 1, 2, 3))
        c.box(x, y, x + s, y + s, rng.choice((11, 12, 15, 1)))
    art = assets.with_own(HERE / "art.txt", (6, 21), spec.sprites)

    def sprite(name: str, x: int, y: int, scale: int, color: int) -> None:
        c.sprite([half + half[::-1] for half in art[name]], x, y, scale, {"1": dark, "2": color, "3": light})

    sprite("bossA", 195, 150, 5, bosses[0])
    for x, y, name, color in ((60, 190, "drifter0", kinds[0]), (490, 170, "weaver0", kinds[1]), (90, 330, "hunter0", kinds[2])):
        sprite(name, x, y, 4, color)
    sprite("ship0", 278, 395, 4, ship)
    c.logo(spec.title, logo)
    return c.png()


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
