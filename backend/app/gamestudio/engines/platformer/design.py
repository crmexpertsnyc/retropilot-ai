"""The design of a platform game: levels of up to five screens, drawn as 20 by 11 blocks, one letter for each.

``from_text`` reads a wish in words, ``build.py`` beside this file makes levels from numbers. What the engine can't do is said
in the remarks. No AI is needed.
"""

from __future__ import annotations

import re
import zlib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator, model_validator

from ... import assets
from ...picture import MOST_TEXT, read
from ...spec import (
    _ABOUT,
    _LEVEL,
    _N,
    _NUM,
    MOOD_WORDS,
    OTHER_PLATFORMS,
    PALETTE_WORDS,
    Difficulty,
    Mood,
    Palette,
    Unsupported,
    Wishes,
    _by_word,
    _clauses,
    _number,
    _which,
)
from ..common.words import fits, level_names, plain, sections_of, title_of
from .layout import adorn, make, make_wide, spread, with_boss
from .model import COLS, ROWS

GENRE = "platformer"
WORDS = r"\bplatform(?:er|ers|ing|s)?\b|\bjump(?:s|ing)?\b|\brun and jump\b|\bjump and run\b|\bjump'?n'?run\b|\bspikes?\b"
WORDS += r"|\bsprings?\b|\bcoins?\b|\bkeys?\b|\bcaves?\b|\bcastles?\b|\bside.?view\b|\bladders?\b"
SURE = r"\bplatform(?:er|ers| games?)\b|\b(?:run and jump|jump and run|jump'?n'?run)\b"
MAX_LEVELS, MAX_ROOMS, MAX_FOES, MAX_COINS, MAX_KEYS = 12, 5, 6, 99, 9
MAX_WIDE = 8  # screens in a level that scrolls
TILES = ".#=^oKESLPwjfsHmuBD"
Theme = Literal["auto", "woods", "cave", "castle", "snow", "works", "city", "harbor"]
THEMES: tuple[Theme, ...] = ("woods", "cave", "castle", "snow", "works", "city", "harbor")
IN_TURN = THEMES[:5]  # what "auto" goes through
SKYLINES = ("city", "harbor")  # those with something far behind them, when the level scrolls
MOST_LOOKS = 4  # in one game, when a skyline is among them: there are only 256 characters
MOST_HEROES, MOST_SIGNS, SIGN_CELLS = 12, 24, 240
MOST_LESSON, LESSON_WIDE = 4, 38
ANSWER_WIDE = 28
MOST_SECRETS, SECRET_WIDE = 2, 36  # hidden doors in a level, and the letters in a line of what stands behind them
HERO_PICTURES = ("hero0", "hero1", "hero2", "herojump", "herodead", "heroclimb")
COPIES = {f"{p}_{n}": p for n in range(2, MOST_HEROES + 1) for p in HERO_PICTURES}  # the other heroes begin as the first one
THEME_WORDS = (
    ("harbor", r"\bharbou?rs?\b|\bferr(?:y|ies)\b|\bdocks?\b|\bpiers?\b|\bstaten island\b"),
    ("city", r"\bcit(?:y|ies)\b|\bnew york\b|\bmanhattan\b|\bskylines?\b|\bskyscrapers?\b|\brooftops?\b"),
    ("snow", r"\bsnow\w*|\bice\b|\bicy\b|\bfrozen\b|\bfrost\w*|\bwinter\b|\bglacier\b|\barctic\b"),
    ("cave", r"\bcav(?:e|es|ern|erns)\b|\bmines?\b|\bunderground\b|\btunnels?\b|\bcrystals?\b"),
    ("castle", r"\bcastles?\b|\bdungeons?\b|\btowers?\b|\bknights?\b|\bfortress\b|\btemples?\b"),
    ("works", r"\bfactor(?:y|ies)\b|\bmachines?\b|\brobots?\b|\bworks\b|\bsteel\b|\bpipes?\b|\boffices?\b|\bspace\b"),
    ("woods", r"\bwoods?\b|\bforests?\b|\bjungle\b|\bgarden\b|\bhills?\b|\bmeadows?\b|\btrees?\b"),
)
NAMES = {
    "woods": ("FIRST STEPS", "THE OLD FOREST", "GREEN HILLS"),
    "cave": ("DOWN BELOW", "CRYSTAL CAVE", "THE DEEP MINE"),
    "castle": ("THE GATE", "THE EMPTY HALLS", "THE HIGH TOWER"),
    "snow": ("FIRST SNOW", "THIN ICE", "THE COLD PEAK"),
    "works": ("THE NIGHT SHIFT", "STEEL AND STEAM", "THE LAST MACHINE"),
    "city": ("CITY LIGHTS", "ROOFTOPS", "THE TALLEST TOWER"),
    "harbor": ("THE FERRY", "PIER SEVEN", "ACROSS THE BAY"),
}
NOT_YET = (
    (r"\bropes?\b|\bvines?\b", "ropes (ladders are there)"),
    (r"\bpower.?ups?\b", "power-ups"),
    (r"\bswords?\b", "swords (the player can throw things)"),
    (r"\bwater\b|\bswim\w*", "water to swim in"),
    (r"co-?op\b|multiplayer|split.?screen|at the same time", "two players at the same time (they take turns)"),
    (r"leader.?boards?", "online leaderboards"),
)


THROWS = r"\bweapons?\b|\bshoot\w*|\bguns?\b|\bthrow\w*|\bfire ?balls?\b"
LADDERS = r"\bladders?\b"
BOSS = r"\bboss(?:es)?\b"
SCROLL = r"\b(?:side.?)?scroll\w*"
MOVING = r"\bmoving platforms?\b|\bplatforms? that moves?\b|\belevators?\b|\blifts?\b"


class Sign(BaseModel):
    """Letters behind the level, like a neon sign. Shown in levels that scroll."""

    model_config = ConfigDict(extra="forbid")

    screen: int = Field(1, ge=1, le=MAX_WIDE)
    row: int = Field(2, ge=0, le=ROWS - 1, description="blocks from the top")
    col: int = Field(2, ge=0, le=COLS - 1, description="blocks from the left")
    text: str = Field(min_length=1, max_length=40, description="one or two lines, parted by |; a block is two letters wide")
    color: int = Field(1, ge=1, le=7)

    @field_validator("text")
    @classmethod
    def _letters(cls, v: str) -> str:
        lines = [" ".join(assets.clean(x).split()) for x in v.split("|")]
        if len(lines) > 2 or not any(lines):
            raise ValueError("a sign has one or two lines")
        return "|".join(lines)

    @model_validator(mode="after")
    def _inside(self) -> Sign:
        if self.col + self.width > COLS:
            raise ValueError(f"the sign {self.text.replace('|', ' ')} goes over the edge of its screen")
        return self

    @property
    def width(self) -> int:
        return (max(map(len, self.text.split("|"))) + 1) // 2


class Quiz(BaseModel):
    """A question after a level, about what it taught."""

    model_config = ConfigDict(extra="forbid")

    ask: list[str] = Field(min_length=1, max_length=2, description="the question, one or two lines of at most 38 letters")
    answers: list[str] = Field(min_length=2, max_length=3, description="at most 28 letters each")
    right: int = Field(0, ge=0, le=2, description="which answer is right, from 0")

    @field_validator("ask", "answers")
    @classmethod
    def _letters(cls, v: list[str], info: ValidationInfo) -> list[str]:
        most = LESSON_WIDE if info.field_name == "ask" else ANSWER_WIDE
        v = [" ".join(assets.clean(x).split()) for x in v]
        if not v[0] or info.field_name == "answers" and not all(v):
            raise ValueError("a question and each answer need letters")
        if any(len(x) > most for x in v):
            raise ValueError(f"at most {most} letters in a line")
        return v

    @model_validator(mode="after")
    def _there(self) -> Quiz:
        if self.right >= len(self.answers):
            raise ValueError("the right answer has to be one of the answers")
        return self


class PlatformLevel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field("", max_length=24, description="shown above the level, for example THE OLD FOREST")
    theme: Theme = Field("auto", description="how it looks")
    time: int = Field(150, ge=30, le=250, description="seconds")
    speed: int = Field(100, ge=40, le=220, description="percent, on top of the game's enemy speed")
    boss_hits: int = Field(3, ge=1, le=6, description="how often a boss (B) has to be jumped on")
    signs: list[Sign] = Field([], max_length=MOST_SIGNS, description="letters behind the level, in games that scroll")
    lesson: list[str] = Field([], max_length=MOST_LESSON, description="what the player learns, shown when the level is done")
    secrets: list[list[str]] = Field(
        [], max_length=MOST_SECRETS, description="what stands in the secret rooms behind the hidden doors (D), from left to right"
    )
    picture: str = Field("", max_length=MOST_TEXT, description="shown after the level: made by the studio from an image")
    quiz: Quiz | None = Field(None, description="a question about what the player learned, asked after the level")
    rooms: list[list[str]] = Field(
        min_length=1,
        max_length=MAX_WIDE,
        description="screens from left to right, each 11 rows of 20 letters: . nothing, # ground, = platform to jump through "
        "from below, ^ spikes, o coin, K key, E door (last screen), S spring, L life, P start (first screen), "
        "w walker, j jumper, f flyer, s spiky, H ladder, m platform that moves to the sides, u platform that moves up and down, "
        "B boss, at most one, in the last screen, with ground below it, D hidden door to a secret room, at most two, only "
        "in games that scroll",
    )

    @field_validator("name")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("lesson")
    @classmethod
    def _told(cls, v: list[str]) -> list[str]:
        v = [" ".join(assets.clean(x).split()) for x in v]
        if any(len(x) > LESSON_WIDE for x in v):
            raise ValueError(f"a line of what the player learns has at most {LESSON_WIDE} letters")
        return v if any(v) else []

    @field_validator("picture")
    @classmethod
    def _shown(cls, v: str) -> str:
        if v and read(v).ground:
            raise ValueError("the picture after a level stands on black")
        return v

    @field_validator("secrets")
    @classmethod
    def _cards(cls, v: list[list[str]]) -> list[list[str]]:
        v = [[" ".join(assets.clean(x).split()) for x in card] for card in v]
        if any(len(card) > MOST_LESSON or any(len(x) > SECRET_WIDE for x in card) for card in v):
            raise ValueError(f"a secret room has at most {MOST_LESSON} lines of {SECRET_WIDE} letters")
        return v

    @field_validator("rooms")
    @classmethod
    def _drawn(cls, v: list[list[str]]) -> list[list[str]]:
        for n, room in enumerate(v, 1):
            if len(room) != ROWS or any(len(x) != COLS for x in room):
                raise ValueError(f"screen {n} is not {COLS} by {ROWS} blocks")
            if set("".join(room)) - set(TILES):
                raise ValueError(f"screen {n} has letters that mean nothing")
            if sum(x in "wjfsmu" for x in "".join(room)) > MAX_FOES:
                raise ValueError(f"screen {n} has more than {MAX_FOES} enemies and moving platforms")
            for line in room:
                for c, x in enumerate(line):
                    if x in "mu" and (not 0 < c < COLS - 1 or line[c - 1] in "#=H" or line[c + 1] in "#=H"):
                        raise ValueError(f"screen {n}: a moving platform is 3 blocks wide and needs a free block at both sides")
        everything = ["".join(x) for x in v]
        if [x.count("P") for x in everything] != [1] + [0] * (len(v) - 1):
            raise ValueError("a level needs one start, in its first screen")
        if [x.count("E") for x in everything] != [0] * (len(v) - 1) + [1]:
            raise ValueError("a level needs one door, in its last screen")
        if sum(x.count("D") for x in everything) > MOST_SECRETS:
            raise ValueError(f"a level has at most {MOST_SECRETS} hidden doors")
        if any("B" in x for x in everything[:-1]) or everything[-1].count("B") > 1:
            raise ValueError("a level has at most one boss, in its last screen")
        for r, line in enumerate(v[-1]):
            if (c := line.find("B")) >= 0 and not (
                3 < r < ROWS - 1 and 0 < c < COLS - 1 and all(x in "#=H" for x in v[-1][r + 1][c - 1 : c + 2])
            ):
                raise ValueError("a boss is 3 blocks wide: it needs ground below all of it, and 4 rows above it")
        if sum(x.count("K") for x in everything) > MAX_KEYS:
            raise ValueError(f"a level has at most {MAX_KEYS} keys")
        if sum(x.count("o") for x in everything) > MAX_COINS:
            raise ValueError(f"a level has at most {MAX_COINS} coins")
        return v


ART = Path(__file__).with_name("art.txt")
COLORS = ("dark", "light", "player", "walker", "jumper", "flyer", "spiky", "lift", "boss", "throw")
MOVES = ("none", "slow", "reveal", "agents")  # enemies at half speed, where things are, helpers bring things
Move = Literal["none", "slow", "reveal", "agents"]
HERO_COLORS = ("player", *(f"player_{n}" for n in range(2, MOST_HEROES + 1)))


class PlatformSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("KEY QUEST", min_length=1, max_length=24)
    tagline: str = Field("RUN, JUMP, FIND THE KEYS", max_length=32)
    presents: str = Field("", max_length=38, description="a line above the title")
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["platformer"] = GENRE
    use: Literal["personal", "commercial"] = "personal"
    difficulty: Difficulty = "normal"
    levels: int = Field(5, ge=1, le=MAX_LEVELS)
    screens_per_level: int = Field(3, ge=1, le=MAX_ROOMS)
    lives: int = Field(4, ge=1, le=9)
    enemies: int = Field(100, ge=0, le=200, description="percent; 0: none")
    enemy_speed: int = Field(100, ge=40, le=250, description="percent")
    theme: Theme = Field("auto", description="how the levels look; auto: another one each time")
    ladders: bool = Field(False, description="ladders in levels made by the studio")
    moving_platforms: bool = Field(False, description="moving platforms in levels made by the studio")
    scroll: bool = Field(False, description="the picture follows the player instead of changing at its side")
    two_players: bool = Field(False, description="on the title, one can choose two players who take turns with one joystick")
    throwing: bool = Field(False, description="the player throws something at enemies: joystick down, away from ladders")
    heroes: list[str] = Field([], max_length=MOST_HEROES, description="names to choose from on the title; empty: one player")
    moves: list[Move] = Field(
        [], max_length=MOST_HEROES, description="what each hero can do with down and fire, in their order; only when it scrolls"
    )
    boss: bool = Field(False, description="a boss at the end of the last level the studio makes")
    extra_life: bool = True
    palette: Palette = "ocean"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "heroic"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    layout_seed: int = Field(1, ge=0, le=0xFFFFFFFF, description="another number makes other levels")
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    win_lines: list[str] = Field(["WELL DONE!", "EVERY DOOR IS OPEN"], min_length=1, max_length=4)
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    plan: list[PlatformLevel] = Field([], max_length=MAX_LEVELS, description="levels made by hand; empty: from the numbers above")

    @field_validator("title", "tagline", "presents", "author")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("title")
    @classmethod
    def _some(cls, v: str) -> str:
        if not v:
            raise ValueError("this needs letters or digits")
        return v

    @field_validator("win_lines")
    @classmethod
    def _list(cls, v: list[str]) -> list[str]:
        v = [" ".join(assets.clean(x).split()) for x in v]
        if any(len(x) > 38 for x in v):
            raise ValueError("at most 38 letters each")
        return v

    @field_validator("heroes")
    @classmethod
    def _names(cls, v: list[str]) -> list[str]:
        v = [" ".join(assets.clean(x).split()) for x in v]
        if any(not 1 <= len(x) <= 12 for x in v):
            raise ValueError("the name of a hero has 1 to 12 letters")
        return v

    @field_validator("sprites")
    @classmethod
    def _own(cls, v: dict[str, str]) -> dict[str, str]:
        return assets.check_own(ART, None, v, COPIES)

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors((*COLORS, *HERO_COLORS[1:]), v)

    @field_validator("formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _planned(self) -> PlatformSpec:
        if self.plan:
            self.levels = len(self.plan)
        if self.scroll:
            looks = {theme_of(self, x, i) for i, x in enumerate(self.plan)}
            if looks & set(SKYLINES) and len(looks) > MOST_LOOKS:
                raise ValueError(f"a game with the city or the harbor can have at most {MOST_LOOKS} different looks")
            if len(sign_cells(self.plan)) + 2 * any(doors_of(x.rooms) for x in self.plan) > SIGN_CELLS:
                raise ValueError("the signs of this game have too many letters")
        for n, level in enumerate(self.plan, 1):
            if not self.scroll and len(level.rooms) > MAX_ROOMS:
                raise ValueError(f"level {n} has more than {MAX_ROOMS} screens: only a game that scrolls can have {MAX_WIDE}")
            foes = [sum(x in "wjfsmu" for x in "".join(room)) for room in level.rooms]
            if self.scroll and any(a + b > MAX_FOES for a, b in zip(foes, foes[1:], strict=False)):
                raise ValueError(f"level {n}: when it scrolls, two neighboring screens have at most {MAX_FOES} enemies and lifts")
        return self

    def changed(self, fields: dict[str, Any]) -> PlatformSpec:
        """With other values. Levels made by hand are kept: a new look, a new number of levels and fewer enemies are worked
        into them. Screens in a level, more enemies and another layout only count for levels made after that."""
        old = self.model_dump()
        v = {**old, **fields}
        if not self.plan or v["plan"] != old["plan"]:
            return PlatformSpec(**v)
        fresh = PlatformSpec(**{**v, "plan": []})  # checks the numbers first
        plan = v["plan"]
        if v["levels"] != self.levels:
            plan = plan[: v["levels"]] + [x.model_dump() for x in auto_plan(fresh)[len(plan) :]]
        if v["theme"] != self.theme:
            for x in plan:
                x["theme"] = v["theme"]
        if v["enemies"] < self.enemies:
            for x in plan:
                x["rooms"] = _fewer(x["rooms"], v["enemies"] / self.enemies)
        return PlatformSpec(**{**v, "plan": plan})


def doors_of(rooms: list[list[str]]) -> list[list[int]]:
    """The hidden doors of a level from left to right: screen, from 0, column and row."""
    cells = ((n, c, r, x) for n, room in enumerate(rooms) for r, line in enumerate(room) for c, x in enumerate(line))
    return sorted(at for *at, x in cells if x == "D")


def sign_cells(plan: list[PlatformLevel]) -> dict[tuple[str, int], int]:
    """The parts the signs are made of, two by two letters each with their color, and the number of each."""
    parts: dict[tuple[str, int], int] = {}
    for level in plan:
        for sign in level.signs:
            for _, what in cells_of_sign(sign):
                parts.setdefault((what, sign.color), len(parts))
    return parts


def cells_of_sign(sign: Sign) -> list[tuple[int, str]]:
    """Its blocks from left to right, with their four letters."""
    above, below = (x.center(sign.width * 2) for x in [*sign.text.split("|"), ""][:2])
    return [(sign.col + i, above[2 * i : 2 * i + 2] + below[2 * i : 2 * i + 2]) for i in range(sign.width)]


def _fewer(rooms: list[list[str]], part: float) -> list[list[str]]:
    """The same screens with only this part of their enemies, evenly taken out."""
    seen = 0

    def keep(m: re.Match[str]) -> str:
        nonlocal seen
        seen += 1
        return m[0] if int(seen * part) > int((seen - 1) * part) else "."

    return [[re.sub("[wjfs]", keep, line) for line in room] for room in rooms]


def theme_of(spec: PlatformSpec, level: PlatformLevel, i: int) -> str:
    """The look of a level: the chosen one, else one that fits its name, else the game's, else another one each time."""
    if level.theme != "auto":
        return level.theme
    if x := next((n for n, p in THEME_WORDS if re.search(p, level.name, re.I)), None):
        return x
    return IN_TURN[i % len(IN_TURN)] if spec.theme == "auto" else spec.theme


def auto_level(spec: PlatformSpec, i: int, seed: int | None = None) -> PlatformLevel:
    """Level ``i`` from the numbers of the design: every one a little harder."""
    t = i / max(spec.levels - 1, 1)
    theme = IN_TURN[i % len(IN_TURN)] if spec.theme == "auto" else spec.theme
    turn = i // len(IN_TURN) if spec.theme == "auto" else i
    hard = {"easy": 0.0, "normal": 0.15, "hard": 0.35}[spec.difficulty] + 0.65 * t
    seed = spec.layout_seed if seed is None else seed
    maker = make_wide if spec.scroll else make
    rooms = maker(seed, i, spec.screens_per_level, round(hard, 2), spec.enemies, spec.ladders, spec.moving_platforms)
    if spec.boss and i == spec.levels - 1:
        rooms = with_boss(rooms, seed, more=False)
    return PlatformLevel(
        name=NAMES[theme][turn] if turn < 3 else "",
        theme=theme,
        time=min(250, 60 + 30 * spec.screens_per_level),
        speed=round(85 + 45 * t),
        rooms=[list(x) for x in rooms],
    )


def auto_plan(spec: PlatformSpec) -> list[PlatformLevel]:
    return [auto_level(spec, i) for i in range(spec.levels)]


# ------------------------------------------------------------------ words
def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    found = len({m.lower().rstrip("s") for m in re.findall(WORDS, text, re.I)})
    return found + (3 if re.search(SURE, text, re.I) else 0)


def _theme(text: str) -> str | None:
    found = [(m.start(), n) for n, p in THEME_WORDS if (m := re.search(p, text, re.I))]
    return min(found)[1] if found else None


def from_text(text: str) -> tuple[PlatformSpec, list[str]]:
    """A design from a sentence or a long description, and remarks about what was left out."""
    text = plain(text)
    low = " ".join(text.lower().split())
    long = len(text) > 600 or len(sections_of(text)) > 1
    if not long and (m := re.search(OTHER_PLATFORMS, low)):
        raise Unsupported(f"Games for the {m[1]} can't be made yet. The Commodore 64 is the first platform.")
    notes: list[str] = []
    seed = zlib.crc32(low.encode())
    v: dict[str, Any] = {"music_seed": seed, "layout_seed": seed}
    title, full = title_of(text)
    if title:
        v["title"] = title
        if title != full:
            v["tagline"] = full if len(full) <= 32 else PlatformSpec.model_fields["tagline"].default
            notes.append(f"A title has at most 21 letters, so “{full}” became “{title}”. You can change it under All fields.")
    if m := re.search(r"(?mi)\b(?:tagline|slogan|subtitle)\s*(?:is|:)\s*[\"“]?([^\"”\n]+)", text):
        v["tagline"] = fits(m[1], 32) or v.get("tagline", PlatformSpec.model_fields["tagline"].default)
    if m := re.search(r"(?i)\bpresented by ([A-Z][^\n.,;]{2,36})", text):
        v["presents"] = fits("PRESENTED BY " + m[1], 38)
    names = level_names(text, MAX_LEVELS)
    if names:
        v["levels"] = max(names)
    elif m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,3}}(?:levels?|stages?|worlds?)\b", low):
        v["levels"] = max(1, min(MAX_LEVELS, _number(m[1])))
        if _number(m[1]) > MAX_LEVELS:
            notes.append(f"A platform game has at most {MAX_LEVELS} levels.")
    if m := re.search(rf"\b{_NUM}[ -]+(?:screens?|rooms?)\b", low):
        v["screens_per_level"] = max(1, min(MAX_ROOMS, _number(m[1])))
        if _number(m[1]) > MAX_ROOMS:
            notes.append(f"A level has at most {MAX_ROOMS} screens.")
    if m := re.search((r"\b(?:starts?|begins?|has|have|with) (?:with )?" if long else "") + _NUM + r"[ -]+(?:lives|life)\b", low):
        v["lives"] = max(1, min(9, _number(m[1])))
    if m := re.search(r"\b(easy|hard|difficult)\b" if not long else r"\b(easy|hard|difficult) (?:game|difficulty)\b", low):
        v["difficulty"] = "easy" if m[1] == "easy" else "hard"
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
    if re.search(r"\b(no|without)( any)? (enem\w+|monsters?|baddies)\b", low):
        v["enemies"] = 0
    for name, what in (("ladders", LADDERS), ("moving_platforms", MOVING), ("boss", BOSS)):
        v[name] = not re.search(rf"\b(?:no|without)(?: any)? (?:{what})", low)
    v["scroll"] = bool(re.search(SCROLL, low)) and not re.search(rf"\b(?:no|without)(?: any)? (?:{SCROLL})", low)
    v["boss"] = v["boss"] and bool(re.search(BOSS, low))  # only when it is asked for
    v["throwing"] = bool(re.search(THROWS, low)) and not re.search(rf"\b(?:no|without)(?: any| an?)? (?:{THROWS})", low)
    if v["throwing"]:
        notes.append("The player throws one thing at a time, straight ahead: pull the joystick down. Fire still jumps.")
    alone = r"\b(?:no|without)(?: an?y?)? (?:two|2)[- ]player|\b(?:single|one|1)[- ]player only\b|\bonly (?:one|1) player\b"
    v["two_players"] = not re.search(alone, low)
    if not long:
        # one look for all levels only when the text is not about single ones
        about = re.sub(r"[\"“][^\"”]*[\"”]", " ", low)
        single = re.search(_ABOUT, about)
        if not single and (theme := _theme(about)):
            v["theme"] = theme
        if x := _by_word(low, PALETTE_WORDS):
            v["palette"] = x
        if x := _by_word(low, MOOD_WORDS):
            v["mood"] = x
    if re.search(r"\b(for sale|sell (it|the game))\b", low):
        v["use"] = "commercial"
    spec = PlatformSpec(**v)
    if names:
        plan = [x.model_dump() for x in auto_plan(spec)]
        for n, name in names.items():
            plan[n - 1] |= {"name": name, "theme": _theme(name) or plan[n - 1]["theme"]}
        spec = spec.changed({"plan": plan})
    if spec.boss and re.search(rf"{BOSS} (?:\w+ ){{0,4}}(?:every|each|all)\b|\b(?:every|each|all) (?:\w+ ){{0,5}}boss", low):
        plan = [x.model_dump() for x in spec.plan or auto_plan(spec)]
        for i, x in enumerate(plan):
            x["rooms"] = with_boss(x["rooms"], spec.layout_seed + i, more=False)
        spec = spec.changed({"plan": plan})
    if not long:
        for part in _clauses(text):
            about = re.search(_ABOUT, part, re.I)
            if about and not about["all"] and not re.search(rf"\b{_N} (?:\w+ )?{_LEVEL}\b", part[: about.start()], re.I):
                new = level_wish(spec, part)
                if new is None:
                    notes.append(f"Not understood: “{part[:80]}”. Levels can be changed later.")
                spec = new or spec
    if missing := [
        what for p, what in NOT_YET if re.search(p, low) and not re.search(rf"\b(?:no|without)(?: any| an?)? (?:{p})", low)
    ]:
        notes.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    return spec, notes


# ------------------------------------------------------------------ levels in words
def _s(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def describe(x: PlatformLevel) -> str:
    cells = "".join("".join(r) for r in x.rooms)
    foes, lifts = (sum(cells.count(c) for c in x) for x in ("wjfs", "mu"))
    ladders = sum(
        b == "H" and a != "H" for room in x.rooms for a, b in zip("." * COLS + "".join(room), "".join(room), strict=False)
    )
    more = (f", {_s(ladders, 'ladder')}" if ladders else "") + (f", {_s(lifts, 'moving platform')}" if lifts else "")
    more += ", a boss" if "B" in cells else ""
    more += f", {_s(cells.count('D'), 'hidden door')}" if "D" in cells else ""
    return f"{_s(len(x.rooms), 'screen')}, {_s(cells.count('K'), 'key')}, {_s(cells.count('o'), 'coin')}{more}, " + (
        "no enemies" if not foes else f"{foes} enemies" if foes > 1 else "1 enemy"
    )


def level_changes(old: PlatformSpec, new: PlatformSpec) -> list[str]:
    a, b, out = old.plan or auto_plan(old), new.plan or auto_plan(new), []
    if len(b) < len(a):
        return [f"Levels: {len(a)} to {len(b)}"]
    for i, x in enumerate(b):
        before, more = a[i] if i < len(a) else None, []
        if x == before:
            continue
        if before is None or x.rooms != before.rooms:
            more.append(describe(x))
        if before and x.signs != before.signs:
            more.append(_s(len(x.signs), "sign"))
        if before and x.lesson != before.lesson:
            more.append("another lesson")
        if before and x.picture != before.picture:
            more.append("another picture after it" if x.picture else "no picture after it")
        if before and x.secrets != before.secrets:
            more.append("something else in the secret rooms")
        if before and x.quiz != before.quiz:
            more.append("another question" if x.quiz else "no question")
        if x.name and (before is None or x.name != before.name):
            more.append(f"called {x.name}")
        if before and x.theme != before.theme:
            more.append(f"looks like {x.theme}")
        if before and x.time != before.time:
            more.append(f"time {before.time} to {x.time}")
        if before and x.boss_hits != before.boss_hits:
            more.append(f"hits of the boss {before.boss_hits} to {x.boss_hits}")
        if before and x.speed != before.speed:
            more.append(f"enemy speed {before.speed} to {x.speed}")
        out.append(f"Level {i + 1}: {'; '.join(more) or 'changed'}")
    return out if len(out) <= 6 else [*out[:5], f"and {len(out) - 5} more levels"]


def unnamed(spec: PlatformSpec) -> dict[str, Any]:
    """For a game that begins as a copy of this one: no names of heroes, no signs, no lessons, questions or secrets."""
    none = {"signs": [], "lesson": [], "quiz": None, "secrets": [], "picture": ""}
    plan = [{**x.model_dump(), "name": f"LEVEL {n}", **none} for n, x in enumerate(spec.plan, 1)]
    return {"heroes": [f"HERO {n}" for n in range(1, len(spec.heroes) + 1)], "plan": plan}


def short(spec: PlatformSpec) -> str:
    """The levels in few words for a model."""
    return "; ".join(
        f"{n}: {x.name or 'no name'}, theme {x.theme}, time {x.time}, speed {x.speed}, {describe(x)}"
        for n, x in enumerate(spec.plan or auto_plan(spec), 1)
    )


def _more(text: str) -> str:
    """Which of them a wish adds: H, M, B, more than one or none."""
    if not re.search(r"\b(?:add|with|more|put|give|have|want|include)\b", text):
        return ""
    return "".join(
        k
        for k, p in (("H", LADDERS), ("M", MOVING), ("B", BOSS))
        if re.search(p, text) and not re.search(rf"\b(?:no|without)(?: any| an?| the)? (?:{p})", text)
    )


def _adorned(rooms: list[list[str]], what: str, who: str) -> list[list[str]]:
    seed = zlib.crc32(repr(rooms).encode())
    new = adorn(rooms, seed, "H" in what, "M" in what)
    if "B" in what:
        new = with_boss(new, seed, more=True) or rooms
    if new == rooms:
        raise Unsupported(f"{who} has no room for that. You can draw it in the level editor.")
    return new


def level_wish(spec: PlatformSpec, text: str) -> PlatformSpec | None:  # noqa: C901
    """A sentence about certain levels. None: it is not about that."""
    low = " ".join(text.lower().split())
    m = re.search(_ABOUT, low)
    if not m:
        return None
    rest = " ".join((low[: m.start()] + " " + low[m.end() :]).split())
    plan = [x.model_dump() for x in spec.plan or auto_plan(spec)]
    at, done = _which(m, len(plan)), False
    if re.fullmatch(r"(please )?(remove|delete|drop)( the)?", rest) and not m["all"]:
        plan = [x for i, x in enumerate(plan) if i not in at]
        if not plan:
            raise Unsupported("A game needs at least one level.")
        return spec.changed({"plan": plan})
    name = re.search(r"\b(?:called|named|rename(?:d)?(?: it)? to|name it|call(?: it)?)\s+[\"“']?([^\"”]+?)[\"”']?$", rest)
    about = rest[: name.start()] if name else rest
    lot = 1.4 if re.search(r"\b(much|a lot|way|far)\b", about) else 1.2
    for i in at:
        x = plan[i]
        if name:
            x["name"], done = fits(name[1], 24) or name[1][:24], True
        if theme := _theme(about):
            x["theme"], done = theme, True
        if more := _more(about):
            x["rooms"], done = _adorned(x["rooms"], more, f"Level {i + 1}"), True
        if re.search(rf"\b(?:no|without|remove)\b.*{BOSS}", about):
            x["rooms"], done = [[r.replace("B", ".") for r in room] for room in x["rooms"]], True
        elif hits := re.search(rf"{BOSS}.*?\b{_NUM} (?:hits?|times)\b|\b{_NUM} hits?\b.*{BOSS}", about):
            x["boss_hits"], done = max(1, min(6, _number(hits[1] or hits[2]))), True
        if re.search(r"\b(no|without|remove)\b.*\b(enem\w+|monsters?)\b", about):
            x["rooms"], done = [[re.sub("[wjfs]", ".", r) for r in room] for room in x["rooms"]], True
        elif re.search(r"\b(new|another|different|other|redesign|change)\b(?! (?:name|color))", about) and not name and not theme:
            seed = zlib.crc32(repr(x["rooms"]).encode())
            x["rooms"], done = auto_level(spec, i, seed).rooms, True
        if c := re.search(r"\b(more|less) time\b", about):
            x["time"], done = max(30, min(250, x["time"] + (30 if c[1] == "more" else -30))), True
        elif c := re.search(r"\b(\d{2,3}) seconds\b", about):
            x["time"], done = max(30, min(250, int(c[1]))), True
        elif c := re.search(r"\b(faster|quicker|harder|tougher|too easy)\b|\b(slower|easier|too hard)\b", about):
            x["speed"], done = max(40, min(220, round(x["speed"] * (lot if c[1] else 1 / lot)))), True
            if c[0] in ("harder", "tougher", "too easy", "easier", "too hard"):
                x["time"] = max(30, min(250, x["time"] + (-20 if c[1] else 20)))
    return spec.changed({"plan": plan}) if done else None


def change(spec: PlatformSpec, text: str) -> tuple[PlatformSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    now, rest = spec, []
    for part in _clauses(text):
        new = level_wish(now, part)
        if new is None:
            rest.append(part)
        now = new or now
    if now != spec:
        after, more = change(now, ". ".join(rest)) if rest else (now, [])
        return after, [*level_changes(spec, now), *more]
    low = " ".join(text.lower().split())
    v = spec.model_dump(exclude={"plan"})
    w = Wishes(PlatformSpec, v, low)
    who = r"(?:enem\w+|monsters?|baddies)"
    if way := re.search(r"\b(faster|quicker|speed up)\b|\b(slower|slow down)\b", low):
        w.nudge("enemy_speed", "Enemy speed", bool(way[1]))
    if re.search(rf"\b(no|without|remove)( the| all| any)* {who}\b", low):
        w.put("enemies", "Enemies", 0)
    elif m := re.search(rf"\b(more|fewer|less) {who}\b", low):
        w.nudge("enemies", "Enemies", m[1] == "more", 50)
    unit = r"(levels?|stages?|li[fv]es?|screens?|rooms?)"
    fields = {"l": ("levels", "Levels"), "i": ("lives", "Lives"), "r": ("screens_per_level", "Screens in a level")}

    def field(word: str) -> tuple[str, str]:
        return fields["i" if word.startswith("li") else "r" if re.match("scr|roo", word) else "l"]

    if m := re.search(rf"\b(add|remove|drop)\s+{_NUM}\s+(?:more |extra )?(?:new )?{unit}\b", low):
        w.nudge(*field(m[3]), m[1] == "add", _number(m[2]))
    elif m := re.search(rf"\b(?:to|have|make it|set|use|with)\b.*?{_NUM}\s+{unit}", low):
        name = field(m[2])
        most = {"levels": MAX_LEVELS, "lives": 9, "screens_per_level": MAX_ROOMS}[name[0]]
        w.put(*name, max(1, min(most, _number(m[1]))))
    if re.search(r"\b(new|other|different|another) (?:set of )?(layouts?|levels|maps?|screens)\b", low):
        v["layout_seed"], v["plan"] = (v["layout_seed"] * 1103515245 + 12345) & 0xFFFFFFFF, []
        w.done.append("All levels were made anew")
    if re.search(rf"\b(?:no|without|remove)(?: the| all| any| an?)* (?:{BOSS})", low):
        v["boss"] = False
        if any("B" in r for x in spec.plan for r in x.rooms[-1]):
            v["own"] = [{**x.model_dump(), "rooms": [[r.replace("B", ".") for r in q] for q in x.rooms]} for x in spec.plan]
        if spec.boss or "own" in v:
            w.done.append("The boss was taken out")
    elif "B" in _more(low):
        if spec.plan and "plan" not in v:
            old = [x.model_dump() for x in spec.plan]
            rooms = with_boss(old[-1]["rooms"], spec.layout_seed, more=True)
            if rooms is None:
                raise Unsupported("The last level has no room for a boss. You can draw it in the level editor.")
            if rooms != old[-1]["rooms"]:
                v["own"], v["boss"] = [*old[:-1], {**old[-1], "rooms": rooms}], True
                w.done.append("A boss waits at the end of the last level")
        else:
            w.put("boss", "Boss at the end", True)
    for name, label, what, k in (("ladders", "Ladders", LADDERS, "H"), ("moving_platforms", "Moving platforms", MOVING, "M")):
        if re.search(rf"\b(?:no|without|remove)(?: the| all| any)* (?:{what})", low):
            w.put(name, label, False)
        elif k in _more(low):
            if spec.plan and "plan" not in v:
                old = v.get("own") or [x.model_dump() for x in spec.plan]
                new = [{**x, "rooms": adorn(x["rooms"], zlib.crc32(repr(x["rooms"]).encode()), k == "H", k == "M")} for x in old]
                if new == old:
                    raise Unsupported("There is no room for that in these levels. You can draw it in the level editor.")
                v["own"], v[name] = new, True
                w.done.append(f"{label} were added")
            else:
                w.put(name, label, True)
    if m := re.search(rf"\b(no|without|stop|remove)?(?: the| any)* ?(?:{SCROLL})", low):
        want = not m[1]
        own = [x.model_dump() for x in spec.plan]
        if want and own and "own" not in v:
            v["own"] = [{**x, "rooms": spread(x["rooms"])} for x in own]
        w.put("scroll", "Scrolling", want)
    if m := re.search(r"\b(no|without|remove)?(?: the| a| an)* ?(?:two|2|second)[- ]players?\b", low):
        w.put("two_players", "Two players who take turns", not m[1])
    if re.search(rf"\b(?:no|without|remove|stop)(?: the| all| any| an?)* (?:{THROWS})", low):
        w.put("throwing", "The player can throw", False)
    elif re.search(THROWS, low):
        w.put("throwing", "The player can throw", True)
    if own := v.pop("own", None):
        v["plan"] = own
    named = re.search(r"\b(?:rename|call it|title|tagline|subtitle|slogan)\b", low)
    if not named and (theme := _theme(low)):
        w.put("theme", "Look of the levels", theme)
    if (
        spec.plan
        and "plan" not in v
        and (v["screens_per_level"], max(v["enemies"], spec.enemies), v["ladders"], v["moving_platforms"])
        != (spec.screens_per_level, spec.enemies, spec.ladders, spec.moving_platforms)
    ):
        w.done.append("The levels you have stay as they are; this counts for new ones")
    w.basics(text)
    return (spec.changed(v) if w.done else spec), w.done


__all__ = ["GENRE", "PlatformLevel", "PlatformSpec", "auto_plan", "change", "from_text", "matches"]
