"""What the studio has to know about lane games: words, a test player, the cover and the texts of the package."""

from __future__ import annotations

from typing import Any

from ... import assets, picture
from ...logic import DOWN, UP
from ..common.cover import Cover, Scene, about_score, start
from . import HERE, PALETTES, POINTS, THEMES, colors, drawings, effects, in_use, levels
from .design import BASE, LaneLevel, LaneSpec, auto_plan, change, from_text, level_changes, matches, short
from .pilot import pilot

Spec, Level = LaneSpec, LaneLevel
# id, what the test says, joystick, pictures, and whether the lane's number grows
MOVES = (("down", "The joystick goes to the next lane", DOWN, 5, True), ("up", "The joystick goes back a lane", UP, 5, False))
FOLLOWS = "The player follows the joystick"
WINS = ("People are served and give points", "served", "caught")
AI = "a lane game: guests come closer at counters, the player serves them and catches what comes back"
AI_LEVELS = ""
SYMBOLS = ("lane", "nlanes", "level", "cst", "cx", "cty", "cneed", "ist", "ix", "spdlo", "spdhi", "lvgtlo", "lvgthi")
SYMBOLS += ("lvsplo", "lvsphi")  # for builds from before engine 1.3.0


def emulator_steps() -> list[dict[str, Any]]:
    play = {"do": "play", "pilot": "lanes", "symbols": SYMBOLS}
    return [
        {"do": "hold", "keys": ["down"], "ms": 120, "id": "down"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "hold", "keys": ["up"], "ms": 120, "id": "up"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {**play, "ms": 11000, "least": {"kills": 2}},
        {"do": "shot", "name": "play-1"},
        {**play, "ms": 8000, "least": {"kills": 5}, "id": "played"},
        {"do": "shot", "name": "play-2"},
    ]


def logo_colors(spec: LaneSpec) -> tuple[int, ...]:
    return PALETTES[spec.palette][4]


def scenes(spec: LaneSpec) -> list[Scene]:
    """The counters in the colors of each level."""
    who = " ".join((*spec.guest_names, spec.guest, "counter serve people"))
    return [
        Scene(f"level{i + 1}", x["name"].title() or f"Level {i + 1}", f"{x['name']} {who}", lambda i=i: _scene(spec, i))
        for i, x in enumerate(levels(spec)[: len(THEMES)])
    ]


def _scene(spec: LaneSpec, level: int) -> Cover:
    paint = colors(spec)
    dark, player, skin = paint["dark"], paint["player"], paint["skin"]
    counter, front, _, _ = THEMES[level]
    c, art = Cover((10, 10, 20)), assets.with_own(HERE / "art.txt", None, spec.sprites)
    for lane, y in enumerate((230, 366)):
        c.box(0, y + 84, c.width, y + 95, counter)
        c.box(0, y + 100, c.width, y + 122, front)
        who = ("easy", "demanding") if lane else ("hurried", "vip")
        for n, x in enumerate((330, 490)):
            color = paint[who[n]]
            c.sprite(art[who[n]] + art[f"legs{n}"], x, y, 4, {"1": dark, "2": color, "3": skin})
    c.sprite(art["throw"] + art["playerlegs"], 40, 230, 4, {"1": dark, "2": player, "3": skin})
    c.sprite(art["give"], 180, 226, 4, {"1": dark, "2": paint["give"], "3": skin})
    c.sprite(art["get0"], 130, 366, 4, {"1": dark, "2": paint["get"], "3": skin})
    return c


def cover(spec: LaneSpec) -> bytes:
    c = scenes(spec)[0].draw()
    c.logo(spec.title, logo_colors(spec))
    if spec.logo:
        own = picture.read(spec.logo)
        wide, tall = own.wide * 8, own.tall * 8
        x, y = c.width - wide - 14, c.height - tall - 14
        c.box(x - 6, y - 6, x + wide + 5, y + tall + 5, own.ground)
        own.draw(c.img, x, y, 1)
    return c.png()


def _many(word: str) -> str:
    return word.lower() + "s"


HAZARD_TEXT = (
    "one lane stands still, and nothing can be sent there",
    "the things you send are slow",
    "everybody walks faster and pays half the cash; the points stay the same",
    "two more people come",
    "the one farthest away goes elsewhere; that costs no life",
    "everybody who is still far away wants one thing more",
    "nothing comes back for a moment, and then all of it",
    "whoever leaves comes in again",
)


ROUND_TEXT = {
    "catch": "catch 20 things in all lanes, 500 points for each",
    "hit": "hit 20 targets before they are gone, 500 points for each",
    "find": "four stand there and one is not like the others. Hit that one, ten times, 1,000 points for each",
    "order": "watch the counters light up, then go to them in the same order and press fire. It begins with two "
    "and ends with six; 500 points for each right one",
}

GUEST_TEXT = (
    "slow",
    "fast",
    "wants two things, one after the other",
    "rare and in a hurry",
    "fast, and walks away when it takes too long; that costs no life",
    f"comes back for more after being served, then for {POINTS[9]:,} points",
    "can't be seen on parts of the way",
    "slow, but wants three things",
    "gives you nothing at first; pays on the way out, from the door",
)


def manual(spec: LaneSpec) -> str:
    extra = " Every 100,000 points give you one more." if spec.extra_life else ""
    named = [*spec.guest_names, *spec.extra_names]
    here = [*range(len(BASE)), *(k for k in in_use(spec) if k >= len(BASE))]
    guests = "\n".join(f"| {named[k].capitalize()} | {POINTS[k]:,} | {GUEST_TEXT[k]} |" for k in here)
    gives, gets, guest = spec.gives.lower(), spec.gets.lower(), spec.guest.lower()
    boosts = "\n".join(f"- **{n.title()}**: {d[0].lower()}." for n, d in zip(spec.boost_names, effects(spec), strict=True))
    boosts = f"\n## Power-ups\n\nNow and then one comes down a lane. Catch it in its lane; missing one is free.\n\n{boosts}\n"
    called = [*spec.hazard_names, *(spec.extra_hazards if spec.more_hazards else [])]
    hazards = "\n".join(f"- **{n.title()}**: {what}." for n, what in zip(called, HAZARD_TEXT, strict=False))
    hazards = (
        "\n## What can go wrong\n\nFrom time to time something goes wrong for a few seconds. "
        "A warning tells you a moment before.\n\n"
        f"{hazards.replace('things you send', gives + 's')}\n"
    )
    rounds = "\n".join(
        f"- **{(x.bonus_name or 'Bonus round').title()}**: {ROUND_TEXT[x.bonus]}."
        for x in (spec.plan or auto_plan(spec))[:-1]
        if x.bonus != "none"
    ).replace("things", gets + "s")
    bonus = f"\n## Bonus rounds\n\nBetween some levels, with nothing to lose.\n\n{rounds}\n"
    boss = (
        f"\n## {spec.boss_name.title()}\n\nIt waits in the last level and goes from lane to lane. Send {gives}s to it, "
        "and look after the others who come.\n"
    )
    if spec.boss_tricks:
        copy, mix, bill = (n.title() for n in spec.trick_names)
        boss += (
            f"\nEach time it goes to another lane it leaves a problem where it was, in turn. **{copy}**: one more "
            f"{spec.guest.lower()} comes. **{mix}**: all who come turn into another kind. **{bill}**: a {gets} comes back, and "
            "you have to catch it. While a hazard or a power-up works it leaves nothing.\n"
        )
    endless = (
        "\n## Without end\n\nWhen you have won the last level, press fire to play on. The levels begin again and "
        "everybody is an eighth faster in each round, up to the sixth. You keep your points and lives. "
        "The highest score is 999,999.\n"
    )
    demo = "\nLeave the title alone for a while and the game shows how it is played. Fire starts a real game at any time.\n"
    parts = ((boosts, spec.boosts), (hazards, spec.hazards), (bonus, rounds), (boss, spec.boss))
    two = (
        "\n## Two players\n\nOn the title page, push the joystick left or right to choose two players. You take turns with "
        "the same joystick: after a lost life and after each level it is the other one's turn. Everybody has lives, a level "
        "and points of their own, and a level goes on with those who were not served yet. When one is out, the other plays "
        "on alone.\n"
    )
    parts += ((endless, spec.endless), (two, spec.two_players), (demo, spec.demo))
    more = "".join(text for text, there in parts if there)
    return f"""# {spec.title}

{spec.tagline.capitalize().rstrip(".")}.

{start(spec.joystick_port)}

## Play

- Up and down change the lane. Right walks along the counter to catch something sooner, left walks back.
- Fire sends one {gives} down the lane. Holding fire does nothing more.
- Whoever was served sends a {gets} back. Be in that lane when it arrives.
- RUN/STOP stops the game. Fire or RUN/STOP goes on.
- There are {spec.levels} levels. You have {spec.lives} {"life" if spec.lives == 1 else "lives"}.{extra}

You lose a life when a {guest} reaches the end of the counter, when nobody was there for the {gives} you sent, and when a
{gets} comes back and you are in another lane.

| Who | Points | |
|---|---|---|
{guests}
| A {gets} caught | 500 | |

Points count two times after 5 successes in a row, three times after 10, four times after 20 and five times after 30. One
mistake ends the row. A level without a mistake gives 5,000 points.
{more}
{about_score("d64" in spec.formats)}
"""


def listing(spec: LaneSpec) -> dict[str, str]:
    """The parts of a store page that depend on the kind of game."""
    boosts = "five power-ups, " if spec.boosts else ""
    hazards = "hazards, " if spec.hazards else ""
    boss = "a boss, " if spec.boss else ""
    endless = ", endless play after the win" if spec.endless else ""
    count = ("four", "five", "six", "seven", "eight", "nine")[sum(k >= len(BASE) for k in in_use(spec))]
    return {
        "kind": "arcade game",
        "tags": "commodore-64, arcade, retro, 8-bit, management, homebrew",
        "content": f"{spec.levels} levels, {count} kinds of {_many(spec.guest)}, {boosts}{hazards}{boss}combos{endless}",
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
    "short",
]
