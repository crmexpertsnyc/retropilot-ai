"""The design of a game in a maze seen from inside: mazes as 16 rows of 16 letters, and the words the studio understands.

``layout.py`` makes mazes by lot, ``model.py`` solves them. What the engine can't do is said in the remarks. No AI is needed.
"""

from __future__ import annotations

import re
import zlib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ... import assets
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
from .layout import arm, guard, hide, make
from .model import BLASTER, BOSS, ENEMIES, MOST_THINGS, SIZE, THINGS, TILES, look

GENRE = "first-person-shooter"
WORDS = r"\bfirst.person\b|\bfps\b|\b3.?d\b|\bthree.dimensional\b|\bmazes?\b|\blabyrinths?\b|\bcorridors?\b|\bfrom inside\b"
WORDS += r"|\bray.?cast\w*|\bego.?shooter\b|\bdungeons?\b|\bbunkers?\b|\bvaults?\b"
SURE = r"\bfirst.person\b|\bfps\b|\bego.?shooter\b|\bray.?cast\w*|\b3.?d (?:\w+ )?(?:shooter|shooting|maze|game|action)\b"
SURE += r"|\bdoom\b(?=.*\b(?:game|like|style|clone|shooter)\b)|\blike doom\b"
MAX_LEVELS = 8
Kind = Literal["sentry", "crawler", "warden"]
KINDS: tuple[Kind, ...] = ("sentry", "crawler", "warden")
LETTER = dict(zip(KINDS, ENEMIES, strict=True))
LookName = Literal["auto", "vault", "cellar", "station", "ruins", "lab"]
LOOKS: tuple[LookName, ...] = ("vault", "cellar", "station", "ruins", "lab")
LOOK_WORDS = (
    ("vault", r"\bvaults?\b|\bbanks?\b|\bbunkers?\b|\bserver\w*|\bdata\b"),
    ("cellar", r"\bcellars?\b|\bdungeons?\b|\bcaves?\b|\bbasements?\b|\bsewers?\b|\bcrypts?\b|\bmines?\b"),
    ("station", r"\bstations?\b|\bspace\w*|\borbit\w*|\bstarship\b|\bmoon\b|\bmars\b"),
    ("ruins", r"\bruins?\b|\btemples?\b|\bdeserts?\b|\bpyramids?\b|\bcastles?\b|\bancient\b"),
    ("lab", r"\blabs?\b|\blaborator\w+|\bfactor(?:y|ies)\b|\boffices?\b|\bhospitals?\b"),
)
KIND_WORDS = {
    "sentry": r"sentr(?:y|ies)|guards?|robots?|soldiers?|drones?",
    "crawler": r"crawlers?|spiders?|bugs?|rats?|insects?",
    "warden": r"wardens?|giants?|tanks?|brutes?|heav(?:y|ies)",
}
NAMES = {
    "vault": ("THE OUTER VAULT", "COLD STORAGE"),
    "cellar": ("UNDER THE STAIRS", "THE DEEP CELLAR"),
    "station": ("DOCKING RING", "REACTOR DECK"),
    "ruins": ("THE SUNKEN GATE", "HALL OF DUST"),
    "lab": ("CLEAN ROOM", "ASSEMBLY HALL"),
}
SIDE_WORDS = r"\bstraf(?:e|es|ing)\b|\bside.?step(?:s|ping)?\b|\bsteps? (?:to the side|aside)\b"
NOT_YET = (
    (r"co-?op\b|multiplayer|death.?match|split.?screen|at the same time", "two players at the same time (they take turns)"),
    (
        r"\bstairs?\b|\blifts?\b|\belevators?\b|\bjump(?:s|ing)?\b|\bledges?\b|\bheights?\b",
        "floors of different height, stairs and jumping",
    ),
    (
        r"\b(?:several|many|more|other|different|choose|switch|three|four|five) weapons?\b|"
        r"\brockets?\b|\bgrenades?\b|\bshotguns?\b|\bknife\b|\bswords?\b",
        "more weapons than the blaster and the heavy blaster",
    ),
    (r"\bmouse\b", "the mouse"),
    (r"\boutdoors?\b|\bopen world\b|\blandscapes?\b", "places outdoors"),
    (r"leader.?boards?", "online leaderboards"),
)


class Maze(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field("", max_length=24, description="shown before the maze, for example COLD STORAGE")
    look: LookName = Field("auto", description="colors of floor, ceiling and shade")
    rows: list[str] = Field(
        min_length=SIZE,
        max_length=SIZE,
        description="16 rows of 16 letters, seen from above. # 2 3 4 walls of four colors, . free, + door, R and B doors that "
        "need the red or the blue key, r and b these keys, S a hidden door that looks like the wall beside it, "
        "E the way out (in place of a wall), P the start, g sentry, c crawler, "
        "w warden, K the boss, at most one, who keeps the way out shut, "
        "o crystal, h health, a charge, H heavy blaster. The outside has to be closed.",
    )

    @field_validator("name")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("rows")
    @classmethod
    def _drawn(cls, v: list[str]) -> list[str]:
        if any(len(x) != SIZE for x in v):
            raise ValueError(f"a maze is {SIZE} cells wide")
        cells = "".join(v)
        if set(cells) - set(TILES):
            raise ValueError("a maze has letters that mean nothing")
        if sum(c in THINGS for c in cells) > MOST_THINGS:
            raise ValueError(f"a maze has at most {MOST_THINGS} enemies and things")
        return v


ART = Path(__file__).with_name("art.txt")
COLORS = ("dark", "light", "sentry", "crawler", "warden", "tool")


class MazeSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("NIGHT CIRCUIT", min_length=1, max_length=21)
    tagline: str = Field("THE MACHINES ARE AWAKE", max_length=32)
    presents: str = Field("", max_length=38, description="a line above the title")
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["first-person-shooter"] = GENRE
    use: Literal["personal", "commercial"] = "personal"
    difficulty: Difficulty = "normal"
    levels: int = Field(5, ge=1, le=MAX_LEVELS, description="how many mazes")
    lives: int = Field(3, ge=1, le=9)
    shots: int = Field(25, ge=5, le=90, description="shots at the beginning")
    pace: int = Field(13, ge=8, le=18, description="how fast the player walks")
    sidestep: bool = Field(False, description="joystick down with left or right steps to that side instead of turning")
    two_players: bool = Field(False, description="on the title, one can choose two players who take turns with one joystick")
    enemies: list[Kind] = Field(list(KINDS), min_length=1, max_length=3, description="who is in mazes made by the studio")
    locks: bool = Field(True, description="locked doors and their keys in mazes made by the studio")
    hidden: bool = Field(False, description="rooms behind hidden doors in mazes made by the studio")
    blaster: bool = Field(False, description="a heavy blaster, whose hits count twice, in the middle maze made by the studio")
    boss: bool = Field(False, description="a boss before the way out of the last maze made by the studio")
    boss_name: str = Field("THE KEEPER", max_length=16, description="what the boss is called")
    boss_hits: int = Field(12, ge=4, le=20, description="shots the boss takes")
    look: LookName = Field("auto", description="colors of floor, ceiling and shade; auto: others each time")
    palette: Palette = "ocean"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "dark"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    layout_seed: int = Field(1, ge=0, le=0xFFFFFFFF, description="another number makes other mazes")
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    win_lines: list[str] = Field(["IT IS QUIET AGAIN", "YOU FOUND EVERY WAY OUT"], min_length=1, max_length=4)
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    plan: list[Maze] = Field([], max_length=MAX_LEVELS, description="mazes made by hand; empty: from the numbers above")

    @field_validator("title", "tagline", "presents", "author", "boss_name")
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

    @field_validator("sprites")
    @classmethod
    def _own(cls, v: dict[str, str]) -> dict[str, str]:
        return assets.check_own(ART, None, v)

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors(COLORS, v)

    @field_validator("enemies")
    @classmethod
    def _in_order(cls, v: list[str]) -> list[str]:
        return [k for k in KINDS if k in v]

    @field_validator("formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _planned(self) -> MazeSpec:
        if self.plan:
            self.levels = len(self.plan)
        return self

    def changed(self, fields: dict[str, Any]) -> MazeSpec:
        """With other values. Mazes made by hand are kept: the look and a new number of mazes are worked into them.
        Enemies, locks, difficulty and another layout only count for mazes made after that."""
        old = self.model_dump()
        v = {**old, **fields}
        if not self.plan or v["plan"] != old["plan"]:
            return MazeSpec(**v)
        fresh = MazeSpec(**{**v, "plan": []})  # checks the numbers first
        plan = v["plan"]
        if v["look"] != old["look"]:
            for x in plan:
                x["look"] = v["look"]
        if v["levels"] != self.levels:
            plan = plan[: v["levels"]] + [x.model_dump() for x in auto_plan(fresh)[len(plan) :]]
        return MazeSpec(**{**v, "plan": plan})


def look_of(spec: MazeSpec, maze: Maze, i: int) -> str:
    """The colors of a maze: the chosen ones, else some that fit its name, else the game's, else others each time."""
    if maze.look != "auto":
        return maze.look
    return _look(maze.name) or (LOOKS[i % len(LOOKS)] if spec.look == "auto" else spec.look)


def auto_maze(spec: MazeSpec, i: int, seed: int | None = None, harder: float = 0) -> Maze:
    """Maze ``i`` from the numbers of the design: every one with a longer way and more enemies."""
    t = i / max(spec.levels - 1, 1)
    hard = {"easy": 0.0, "normal": 0.15, "hard": 0.35}[spec.difficulty] + 0.55 * t + harder
    hard = round(min(1, max(0, hard)), 2)
    name = LOOKS[i % len(LOOKS)] if spec.look == "auto" else spec.look
    turn = i // len(LOOKS) if spec.look == "auto" else i
    who = "".join(LETTER[k] for k in spec.enemies)
    rows = make(spec.layout_seed if seed is None else seed, i, hard, who, spec.locks, spec.hidden)
    if spec.boss and i == spec.levels - 1:
        rows = guard(rows)
    if spec.blaster and i == (spec.levels - 1) // 2:
        rows = arm(rows)
    return Maze(name=NAMES[name][turn] if turn < 2 else "", look=name, rows=list(rows))


def auto_plan(spec: MazeSpec) -> list[Maze]:
    return [auto_maze(spec, i) for i in range(spec.levels)]


def problem(x: Maze) -> str:
    """Why a maze can't be finished, or nothing."""
    wrong = look(tuple(x.rows)).wrong
    return "; ".join(wrong[:3]) + (f"; and {len(wrong) - 3} more" if len(wrong) > 3 else "")


# ------------------------------------------------------------------ words
def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    found = len({m.lower().rstrip("s") for m in re.findall(WORDS, text, re.I)})
    return found + (4 if re.search(SURE, text, re.I | re.S) else 0)


def _look(text: str) -> str | None:
    found = [(m.start(), n) for n, p in LOOK_WORDS if (m := re.search(p, text, re.I))]
    return min(found)[1] if found else None


def _levels(text: str) -> str:
    """People call them mazes, floors or missions; the shared words know levels."""
    text = re.sub(r"\b(mazes|labyrinths|floors|missions|maps)\b", "levels", text, flags=re.I)
    one = rf"\b(?:maze|labyrinth|floor|mission|map)(?= {_N}\b)|(?<=last )maze\b|(?<=first )maze\b|(?<=a )maze(?= (?:more|less)\b)"
    return re.sub(one, "level", text, flags=re.I)


def _kinds(low: str) -> list[str]:
    """Who a sentence wants in its mazes. Everybody, if it names nobody."""
    gone = [k for k, w in KIND_WORDS.items() if re.search(rf"\b(?:no|without)(?: any| the)? (?:{w})\b", low)]
    named = [k for k, w in KIND_WORDS.items() if re.search(rf"\b(?:{w})\b", low) and k not in gone]
    return named or [k for k in KINDS if k not in gone] or list(KINDS)


def from_text(text: str) -> tuple[MazeSpec, list[str]]:
    """A design from a sentence or a long description, and remarks about what was left out."""
    text = plain(text)
    low = " ".join(_levels(text).lower().split())
    long = len(text) > 600 or len(sections_of(text)) > 1
    if not long and (m := re.search(OTHER_PLATFORMS, low)):
        raise Unsupported(f"Games for the {m[1]} can't be made yet. The Commodore 64 is the first platform.")
    notes: list[str] = []
    seed = zlib.crc32(low.encode())
    v: dict[str, Any] = {"music_seed": seed, "layout_seed": seed, "hidden": not re.search(_NO_HIDDEN, low)}
    v["blaster"] = not re.search(_NO_BLASTER, low)
    if re.search(_BOSS, low) and not re.search(_NO_BOSS, low):
        v["boss"] = True
        if m := re.search(_BOSS_NAME, text, re.I):
            v["boss_name"] = fits(m[1], 16) or v.get("boss_name", "THE KEEPER")
    title, full = title_of(re.sub(_BOSS_NAME, "boss", text, flags=re.I))
    if title:
        v["title"] = title
        if title != full:
            v["tagline"] = full if len(full) <= 32 else MazeSpec.model_fields["tagline"].default
            notes.append(f"A title has at most 21 letters, so “{full}” became “{title}”. You can change it under All fields.")
    if m := re.search(r"(?mi)\b(?:tagline|slogan|subtitle)\s*(?:is|:)\s*[\"“]?([^\"”\n]+)", text):
        v["tagline"] = fits(m[1], 32) or v.get("tagline", MazeSpec.model_fields["tagline"].default)
    if m := re.search(r"(?i)\bpresented by ([A-Z][^\n.,;]{2,36})", text):
        v["presents"] = fits("PRESENTED BY " + m[1], 38)
    names = level_names(re.sub(r"(?mi)^(#*\s*)(?:maze|floor|mission|map)(?=\s+\d)", r"\1level", text), MAX_LEVELS)
    if names:
        v["levels"] = max(names)
    elif m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,3}}(?:levels?|stages?)\b", low):
        v["levels"] = max(1, min(MAX_LEVELS, _number(m[1])))
        if _number(m[1]) > MAX_LEVELS:
            notes.append(f"A game seen from inside has at most {MAX_LEVELS} mazes.")
    if m := re.search(rf"\b{_NUM} lives\b", low):
        v["lives"] = max(1, min(9, _number(m[1])))
    if m := re.search(rf"\b{_NUM} (?:shots|bullets|charges)\b", low):
        v["shots"] = max(5, min(90, _number(m[1])))
    if m := re.search(r"\b(easy|hard|difficult)\b" if not long else r"\b(easy|hard|difficult) (?:game|difficulty)\b", low):
        v["difficulty"] = "easy" if m[1] == "easy" else "hard"
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
    if re.search(rf"\b(?:no|without)(?: any)? {_LOCKS}", low):
        v["locks"] = False
    alone = r"\b(?:no|without)(?: an?y?)? (?:two|2)[- ]player|\b(?:single|one|1)[- ]player only\b|\bonly (?:one|1) player\b"
    v["two_players"] = not re.search(alone, low)
    v["sidestep"] = not re.search(rf"\b(?:no|without)(?: any)? (?:{SIDE_WORDS})", low)
    about = re.sub(r"[\"“][^\"”]*[\"”]", " ", low)
    if not long:
        v["enemies"] = _kinds(about)
        if not re.search(_ABOUT, about) and (look := _look(about)):
            v["look"] = look
        if x := _by_word(low, PALETTE_WORDS):
            v["palette"] = x
        if x := _by_word(low, MOOD_WORDS):
            v["mood"] = x
    if re.search(r"\b(for sale|sell (it|the game))\b", low):
        v["use"] = "commercial"
    spec = MazeSpec(**v)
    if names:
        plan = [x.model_dump() for x in auto_plan(spec)]
        for n, name in names.items():
            plan[n - 1] |= {"name": name, "look": _look(name) or plan[n - 1]["look"]}
        spec = spec.changed({"plan": plan})
    if not long:
        for part in _clauses(text):
            part = _levels(part)
            m = re.search(_ABOUT, part, re.I)
            if m and not m["all"] and not re.search(rf"\b{_N} (?:\w+ )?{_LEVEL}\b", part[: m.start()], re.I):
                new = level_wish(spec, part)
                if new is None:
                    notes.append(f"Not understood: “{part[:80]}”. Mazes can be changed later.")
                spec = new or spec
    if missing := [
        what for p, what in NOT_YET if re.search(p, low) and not re.search(rf"\b(?:no|without)(?: any| an?)? (?:{p})", low)
    ]:
        notes.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    if re.search(r"\bdoom\b|\bwolfenstein\b|\bquake\b", low):
        notes.append("Nothing of a known game is used: name, mazes, pictures and music are RetroPilot's own.")
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    return spec, notes


_LOCKS = r"(?:keys?|locks?|locked doors?)\b"
_BOSS = r"\bboss(?:es)?\b"
_NO_BOSS = rf"\b(?:no|without|remove|delete)(?: the| all| any| a)* {_BOSS}"
_BOSS_NAME = r"\bboss(?:,? (?:is |who is |that is )?(?:called|named)) "
_BOSS_NAME += r"[\"“']?([A-Za-z][\w '-]{0,40}?)[\"”']?(?=[.,;!\n]|$| and | with | in )"
_BLASTER = r"(?:(?:second|stronger|better|bigger|heavy|heavier|extra) (?:weapons?|guns?|blasters?)|blasters?)\b"
_NO_BLASTER = rf"\b(?:no|without|remove|delete)(?: the| all| any| a)* {_BLASTER}"
_HIDDEN = r"(?:hidden|secret) (?:doors?|rooms?|walls?)\b"
_NO_HIDDEN = rf"\b(?:no|without|remove|delete)(?: the| all| any)* {_HIDDEN}"


# ------------------------------------------------------------------ mazes in words
def _s(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def _hidden(rows: list[str], want: bool) -> list[str]:
    """With a room behind a hidden door, if the maze has one that suits; or with usual doors instead."""
    return list(hide(tuple(rows))) if want else [r.replace("S", "+") for r in rows]


def describe(x: Maze) -> str:
    cells = "".join(x.rows)
    who = [_s(cells.count(c), {"sentry": "sentr"}.get(k, k)) for k, c in LETTER.items() if c in cells]
    who = [re.sub(r"^1 sentr$", "1 sentry", re.sub(r"sentrs$", "sentries", w)) for w in who]
    locks = " and ".join(n for c, n in (("R", "red"), ("B", "blue")) if c in cells)
    hidden = (", a hidden door" if "S" in cells else "") + (", the boss" if BOSS in cells else "")
    hidden += ", a heavy blaster" if BLASTER in cells else ""
    parts = [", ".join(who) or "no enemies", f"{look(tuple(x.rows)).steps} steps to the way out"]
    return ", ".join(parts) + (f", a locked {locks} door" if locks else "") + hidden


def level_changes(old: MazeSpec, new: MazeSpec) -> list[str]:
    a, b, out = old.plan or auto_plan(old), new.plan or auto_plan(new), []
    if len(b) < len(a):
        return [f"Mazes: {len(a)} to {len(b)}"]
    for i, x in enumerate(b):
        before, more = a[i] if i < len(a) else None, []
        if x == before:
            continue
        if before is None or x.rows != before.rows:
            more.append(describe(x))
        if x.name and (before is None or x.name != before.name):
            more.append(f"called {x.name}")
        if before and x.look != before.look:
            more.append(f"looks like {x.look}")
        out.append(f"Maze {i + 1}: {'; '.join(more) or 'changed'}")
    return out if len(out) <= 6 else [*out[:5], f"and {len(out) - 5} more mazes"]


def unnamed(spec: MazeSpec) -> dict[str, Any]:
    """For a game that begins as a copy of this one."""
    return {"plan": [{**x.model_dump(), "name": f"MAZE {n}"} for n, x in enumerate(spec.plan, 1)]}


def short(spec: MazeSpec) -> str:
    """The mazes in few words for a model."""
    return "; ".join(
        f"{n}: {x.name or 'no name'}, look {x.look}, {describe(x)}" for n, x in enumerate(spec.plan or auto_plan(spec), 1)
    )


def level_wish(spec: MazeSpec, text: str) -> MazeSpec | None:
    """A sentence about certain mazes. None: it is not about that."""
    low = " ".join(text.lower().split())
    m = re.search(_ABOUT, low)
    if not m:
        return None
    rest = " ".join((re.sub(r"\bthe\s*$", "", low[: m.start()]) + " " + low[m.end() :]).split())
    plan = [x.model_dump() for x in spec.plan or auto_plan(spec)]
    at, done = _which(m, len(plan)), False
    if re.fullmatch(r"(please )?(remove|delete|drop)( the)?", rest) and not m["all"]:
        plan = [x for i, x in enumerate(plan) if i not in at]
        if not plan:
            raise Unsupported("A game needs at least one maze.")
        return spec.changed({"plan": plan})
    name = re.search(r"\b(?:called|named|rename(?:d)?(?: it)? to|name it|call(?: it)?)\s+[\"“']?([^\"”]+?)[\"”']?$", rest)
    about = rest[: name.start()] if name else rest
    for i in at:
        x = plan[i]
        if name:
            x["name"], done = fits(name[1], 24) or name[1][:24], True
        if look := _look(about):
            x["look"], done = look, True
        if re.search(_BOSS, about):
            had = x["rows"]
            x["rows"] = [r.replace(BOSS, "w") for r in had] if re.search(_NO_BOSS, about) else list(guard(tuple(had)))
            done = True
            continue
        if re.search(rf"\b{_BLASTER}", about):
            had = x["rows"]
            x["rows"] = [r.replace(BLASTER, "a") for r in had] if re.search(_NO_BLASTER, about) else list(arm(tuple(had)))
            done = True
            continue
        up = r"\b(harder|tougher|longer|more enemies|too easy|too short)\b"
        down = r"\b(easier|shorter|fewer enemies|too hard|too long)\b"
        harder = re.search(f"{up}|{down}", about)
        fresh = re.search(r"\b(new|another|different|other|redesign|change)\b(?! (?:name|color|look))", about)
        if harder or fresh and not name and not look:
            seed = zlib.crc32(repr(x["rows"]).encode())
            x["rows"] = auto_maze(spec, i, seed, harder=(0.25 if harder[1] else -0.25) if harder else 0).rows
            done = True
    return spec.changed({"plan": plan}) if done else None


def change(spec: MazeSpec, text: str) -> tuple[MazeSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    now, rest = spec, []
    for part in _clauses(text):
        new = level_wish(now, _levels(part))
        if new is None:
            rest.append(part)
        now = new or now
    if now != spec:
        after, more = change(now, ". ".join(rest)) if rest else (now, [])
        return after, [*level_changes(spec, now), *more]
    low = " ".join(_levels(text).lower().split())
    v = spec.model_dump(exclude={"plan"})
    w = Wishes(MazeSpec, v, low)
    if m := re.search(rf"\b(add|remove|drop)\s+(?:{_NUM}|a|an|one)\s+(?:more |extra )?(?:new )?levels?\b", low):
        w.nudge("levels", "Mazes", m[1] == "add", _number(m[2]) if m[2] else 1)
    elif m := re.search(rf"\b(?:to|have|make it|set|use|with)\b.*?{_NUM}\s+levels?", low):
        w.put("levels", "Mazes", max(1, min(MAX_LEVELS, _number(m[1]))))
    for field, word, most, step in (("lives", "lives", 9, 1), ("shots", "(?:shots|bullets|charges)", 90, 10)):
        label = field.capitalize()
        if m := re.search(rf"\b(more|fewer|less) {word}\b", low):
            w.nudge(field, label, m[1] == "more", step)
        elif m := re.search(rf"\b{_NUM} {word}\b", low):
            w.put(field, label, max(5 if field == "shots" else 1, min(most, _number(m[1]))))
    if m := re.search(r"\bwalk(?:s|ing)? (?:much )?(faster|slower)\b|\b(faster|slower) (?:player|walking)\b", low):
        w.nudge("pace", "Walking speed", "faster" in m[0], 2)
        w.low = re.sub(r"\b(?:faster|slower)\b", "", w.low)
    if re.search(r"\b(new|other|different|another) (?:set of )?(layouts?|levels)\b", low):
        v["layout_seed"], v["plan"] = (v["layout_seed"] * 1103515245 + 12345) & 0xFFFFFFFF, []
        w.done.append("All mazes were made anew")
    named = re.search(r"\b(?:rename|call it|title|tagline|subtitle|slogan)\b", low)
    kept = spec.plan and "plan" not in v
    enemies = list(v["enemies"])
    for k, what in KIND_WORDS.items():
        if named:
            break
        if re.search(rf"\b(?:no|without|remove)(?: the| all| any| more)* (?:{what})\b", low):
            enemies = [x for x in enemies if x != k]
        elif re.search(rf"\b(?:add|with|more|put|give|have|want|include)\b.*\b(?:{what})\b", low) and k not in enemies:
            enemies.append(k)
    if enemies and (enemies := [k for k in KINDS if k in enemies]) != v["enemies"]:
        w.done.append(f"In the mazes: {', '.join(enemies)}")
        v["enemies"] = enemies
    if m := re.search(rf"\b(no|without|remove)?(?: the| all| any)* ?{_LOCKS}", low):
        w.put("locks", "Locked doors", not m[1])
    if re.search(_BOSS, low):
        want = not re.search(_NO_BOSS, low)
        if m := re.search(_BOSS_NAME, text, re.I):
            w.put("boss_name", "The boss", fits(m[1], 16) or spec.boss_name)
        if m := re.search(rf"\bboss\b.*?\b{_NUM} (?:hits|shots)\b", low):
            w.put("boss_hits", "Shots the boss takes", max(4, min(20, _number(m[1]))))
        if spec.plan and (not want or not any(BOSS in r for x in spec.plan for r in x.rows)):
            plan = [x.model_dump() for x in spec.plan]
            if want:
                plan[-1]["rows"] = list(guard(tuple(plan[-1]["rows"])))
            else:
                plan = [{**x, "rows": [r.replace(BOSS, "w") for r in x["rows"]]} for x in plan]
            if any(a["rows"] != b.rows for a, b in zip(plan, spec.plan, strict=True)):
                v["plan"] = plan
                w.done.append("A boss keeps the last way out shut" if want else "The boss was taken out")
        w.put("boss", "Boss in the last maze", want)
    if m := re.search(r"\b(no|without|remove)?(?: the| a| an)* ?(?:two|2|second)[- ]players?\b", low):
        w.put("two_players", "Two players who take turns", not m[1])
    if re.search(SIDE_WORDS, low):
        none = re.search(rf"\b(?:no|without|remove|drop)(?: any| the)? (?:{SIDE_WORDS})", low)
        w.put("sidestep", "Steps to the side", not none)
    if not named and re.search(rf"\b{_BLASTER}", low):
        want = not re.search(_NO_BLASTER, low)
        plan = v.get("plan") or [x.model_dump() for x in spec.plan]
        there = any(BLASTER in r for x in plan for r in x["rows"])
        if plan and there != want:
            if want:
                middle = plan[(len(plan) - 1) // 2]
                middle["rows"] = list(arm(tuple(middle["rows"])))
            else:
                plan = [{**x, "rows": [r.replace(BLASTER, "a") for r in x["rows"]]} for x in plan]
            v["plan"] = plan
            w.done.append("A heavy blaster lies in the middle maze" if want else "The heavy blaster was taken out")
        w.put("blaster", "Heavy blaster", want)
    if not named and re.search(_HIDDEN, low):
        want = not re.search(_NO_HIDDEN, low)
        plan = [{**x, "rows": _hidden(x["rows"], want)} for x in v.get("plan") or [x.model_dump() for x in spec.plan]]
        if many := sum(a["rows"] != b.rows for a, b in zip(plan, spec.plan, strict=True)):
            v["plan"] = plan
            w.done.append(f"{_s(many, 'maze')} {'got' if want else 'lost'} {'a hidden door' if many == 1 else 'hidden doors'}")
        w.put("hidden", "Hidden doors", want)
    if not named and (look := _look(low)):
        w.put("look", "Colors of the mazes", look)
        w.low = re.sub(r"\blooks?\b", "", w.low)  # else "look" would mean the colors of the title too
    w.basics(text)
    if kept and any(v[k] != getattr(spec, k) for k in ("difficulty", "enemies", "locks")):
        w.done.append("The mazes you have stay as they are; this counts for new ones")
    return (spec.changed(v) if w.done else spec), w.done


__all__ = ["GENRE", "Maze", "MazeSpec", "auto_plan", "change", "from_text", "matches"]
