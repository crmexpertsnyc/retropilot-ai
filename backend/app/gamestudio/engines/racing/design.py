"""The design of a racing game: tracks as rows of 20 letters, and the words the studio understands.

``layout.py`` makes tracks by lot, ``model.py`` drives them. What the engine can't do is said in the remarks. No AI is needed.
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
from .layout import FEWEST_TANK, MOST_TANK, PIECES, make, with_fuel
from .model import COLS, MOST_RIVALS, TILES, line_of, race

GENRE = "racing"
WORDS = r"\brac(?:e|es|ing|ers?)\b|\bcars?\b|\bdriv(?:e|es|ing|ers?)\b|\blaps?\b|\btracks?\b|\brivals?\b|\broads?\b|\bcircuits?\b"
WORDS += r"|\brally\b|\boil\b|\bfinish line\b|\bgrand prix\b|\bspeedway\b"
SURE = r"\brac(?:ing|e|er) (?:game|with|on|around|against|car|track)\b|\b(?:a|car|road|street) (?:rac(?:e|er|ing))\b"
SURE += r"|\bdriving game\b|\bgrand prix\b"
MAX_LEVELS, FEWEST_ROWS, MOST_ROWS, ALL_ROWS, MAX_LAPS = 8, 60, 160, 1200, 5
Look = Literal["auto", "country", "desert", "snow", "city", "coast"]
LOOKS: tuple[Look, ...] = ("country", "desert", "snow", "city", "coast")
Piece = Literal["oil", "boosts", "ice", "water", "islands"]
LOOK_WORDS = (
    ("snow", r"\bsnow\w*|\bwinter\b|\bfrozen\b|\barctic\b|\balps?\b|\bglaciers?\b"),
    ("desert", r"\bdeserts?\b|\bcanyons?\b|\bcactus\b|\bdunes?\b|\bwestern\b"),
    ("city", r"\bcit(?:y|ies)\b|\bstreets?\b|\bdowntown\b|\bnight\b|\bneon\b|\bnew york\b"),
    ("coast", r"\bcoast\w*|\bbeach(?:es)?\b|\bislands?\b|\bsea(?:side)?\b|\bpalms?\b|\btropical\b"),
    ("country", r"\bcountry\w*|\bforests?\b|\bwoods?\b|\bfields?\b|\bmeadows?\b|\bhills?\b|\bgreen\b"),
)
PIECE_WORDS = {
    "oil": r"\boil\b",
    "boosts": r"\bboosts?\b|\bturbos?\b|\bnitro\b|\bspeed.?ups?\b",
    "ice": r"\bice\b|\bicy\b|\bslipper\w+|\bpuddles?\b|\bwet\b",
    "water": r"\bwater\b|\blakes?\b|\bponds?\b|\brivers?\b",
    "islands": r"\btraffic islands?\b|\bforks?\b|\bsplit(?:s|ting)?\b|\btwo ways\b",
}
LABELS = {"oil": "Oil", "boosts": "Boosts", "ice": "Slippery road", "water": "Water", "islands": "Islands in the road"}
NAMES = {
    "country": ("GREEN VALLEY", "OLD MILL ROAD"),
    "desert": ("DUST BOWL", "RED CANYON"),
    "snow": ("WHITE PASS", "COLD CORNERS"),
    "city": ("MIDNIGHT MILE", "NEON LOOP"),
    "coast": ("PALM BAY", "LOW TIDE RUN"),
}
SHOT_WORDS = r"(?:shoot\w*|shots?|weapons?|guns?|missiles?|cannons?)\b"
MOST_SHOTS, USUAL_SHOTS = 9, 3
FUEL_WORDS = r"(?:fuel|petrol|gasoline|refuel\w*|pit.?stops?)\b"
NOT_YET = (
    (r"co-?op\b|multiplayer|split.?screen|at the same time", "two players at the same time (they take turns)"),
    (r"\b3d\b|\bthree.dimensional\b|\bbehind the car\b|\bfirst.person\b|\bcockpit\b", "a view from behind the car"),
    (r"\b(?:rivals?|cars|opponents?) (?:can |that |which |who )*(?:also )?shoot\w*", "rivals that shoot"),
    (r"\bupgrades?\b|\bgarage\b|\bbuy\b|\btuning\b", "buying parts for the car"),
    (r"\bpit.?stops?\b", "stopping in the pits (the tank is filled while driving over the pumps)"),
    (r"\bgears?\b|\bgear.?box\b", "changing gears"),
    (r"leader.?boards?", "online leaderboards"),
)


class Track(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field("", max_length=24, description="shown before the race, for example RED CANYON")
    look: Look = Field("auto", description="the landscape")
    laps: int = Field(3, ge=1, le=MAX_LAPS)
    rivals: int = Field(5, ge=1, le=MOST_RIVALS, description="other cars")
    pace: int = Field(4, ge=1, le=9, description="how fast the rivals are")
    goal: int = Field(3, ge=1, le=MOST_RIVALS, description="the last place that goes on to the next track")
    tank: int = Field(0, ge=0, le=MOST_TANK, description="how many rows a full tank lasts; 0: the car needs no fuel")
    rows: list[str] = Field(
        min_length=FEWEST_ROWS,
        max_length=MOST_ROWS,
        description="the track as rows of 20 letters. The first row is the starting line, the cars drive to the next ones, "
        "and after the last row comes the first one again. - road, . ground that makes the car slow, i slippery road, o oil, "
        "+ boost, f fuel, T tree and H house, which stop the car, w water. The road has to be three cells wide everywhere.",
    )

    @field_validator("name")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("rows")
    @classmethod
    def _drawn(cls, v: list[str]) -> list[str]:
        if any(len(x) != COLS for x in v):
            raise ValueError(f"a track is {COLS} cells wide")
        if set("".join(v)) - set(TILES):
            raise ValueError("a track has letters that mean nothing")
        return v

    @model_validator(mode="after")
    def _possible(self) -> Track:
        self.goal = min(self.goal, self.rivals)  # with more, nobody could miss it
        return self


ART = Path(__file__).with_name("art.txt")
COLORS = ("dark", "light", "player")


class RacingSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("ROAD RUSH HOUR", min_length=1, max_length=21)
    tagline: str = Field("LATE ON THE BRAKES", max_length=32)
    presents: str = Field("", max_length=38, description="a line above the title")
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["racing"] = GENRE
    use: Literal["personal", "commercial"] = "personal"
    difficulty: Difficulty = "normal"
    levels: int = Field(5, ge=1, le=MAX_LEVELS, description="how many tracks")
    laps: int = Field(3, ge=1, le=MAX_LAPS, description="laps of each track")
    rivals: int = Field(5, ge=1, le=MOST_RIVALS, description="other cars on each track")
    tries: int = Field(3, ge=1, le=5, description="races that can be lost before the game is over")
    two_players: bool = Field(False, description="on the title, one can choose two players who take turns with one joystick")
    fuel: bool = Field(False, description="the car has a tank that is filled on the road; rivals need no fuel")
    shots: int = Field(0, ge=0, le=MOST_SHOTS, description="for each race, fired with the button; 0: none, the button is gas")
    pieces: list[Piece] = Field(list(PIECES), max_length=5, description="what tracks made by the studio are built from")
    look: Look = Field("auto", description="the landscape; auto: another one each time")
    palette: Palette = "ember"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "tense"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    layout_seed: int = Field(1, ge=0, le=0xFFFFFFFF, description="another number makes other tracks")
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    win_lines: list[str] = Field(["CHAMPION!", "YOU FINISHED EVERY TRACK"], min_length=1, max_length=4)
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    plan: list[Track] = Field([], max_length=MAX_LEVELS, description="tracks made by hand; empty: from the numbers above")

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

    @field_validator("sprites")
    @classmethod
    def _own(cls, v: dict[str, str]) -> dict[str, str]:
        return assets.check_own(ART, None, v)

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors(COLORS, v)

    @field_validator("pieces")
    @classmethod
    def _in_order(cls, v: list[str]) -> list[str]:
        return [p for p in PIECES if p in v]

    @field_validator("formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _planned(self) -> RacingSpec:
        if self.plan:
            self.levels = len(self.plan)
            if sum(len(x.rows) for x in self.plan) > ALL_ROWS:
                raise ValueError(f"all tracks together have at most {ALL_ROWS} rows")
        return self

    def changed(self, fields: dict[str, Any]) -> RacingSpec:
        """With other values. Tracks made by hand are kept: look, laps, rivals and a new number of tracks are worked into them.
        Pieces, difficulty and another layout only count for tracks made after that."""
        old = self.model_dump()
        v = {**old, **fields}
        if not self.plan or v["plan"] != old["plan"]:
            return RacingSpec(**v)
        fresh = RacingSpec(**{**v, "plan": []})  # checks the numbers first
        plan = v["plan"]
        for field in ("look", "laps", "rivals"):
            if v[field] != old[field]:
                for x in plan:
                    x[field] = v[field]
        if v["fuel"] != old["fuel"]:
            for x in plan:
                if v["fuel"]:
                    x |= fueled(Track(**x)).model_dump()
                else:
                    x |= {"tank": 0, "rows": [r.replace("f", "-") for r in x["rows"]]}
        if v["levels"] != self.levels:
            plan = plan[: v["levels"]] + [x.model_dump() for x in auto_plan(fresh)[len(plan) :]]
        return RacingSpec(**{**v, "plan": plan})


def look_of(spec: RacingSpec, track: Track, i: int) -> str:
    """The landscape of a track: the chosen one, else one that fits its name, else the game's, else another one each time."""
    if track.look != "auto":
        return track.look
    return _look(track.name) or (LOOKS[i % len(LOOKS)] if spec.look == "auto" else spec.look)


def with_pace(x: Track, pace: int) -> Track:
    """The track with rivals of this speed, or as fast as the studio's driver still beats with a place to spare."""
    for p in range(max(1, min(9, pace)), 1, -1):
        if race(tuple(x.rows), x.laps, x.rivals, p, x.tank).place <= max(1, x.goal - 1):
            return x.model_copy(update={"pace": p})
    return x.model_copy(update={"pace": 1})


def fueled(x: Track) -> Track:
    """The track with fuel on the road, and a tank the studio's driver gets along with."""
    rows, tank = with_fuel(x.rows)
    new = x.model_copy(update={"rows": rows, "tank": tank})
    for more in range(tank, MOST_TANK + 1, 10):
        new.tank = more
        if line_of(tuple(rows)).bad or not race(tuple(rows), x.laps, x.rivals, x.pace, more).dry and not problem(new):
            break
    return with_pace(new, x.pace) if problem(new) else new


def auto_track(spec: RacingSpec, i: int, seed: int | None = None, harder: float = 0, rows: int = 0) -> Track:
    """Track ``i`` from the numbers of the design: every one a little longer, narrower and with faster rivals."""
    t = i / max(spec.levels - 1, 1)
    hard = {"easy": 0.0, "normal": 0.15, "hard": 0.35}[spec.difficulty] + 0.5 * t + harder
    hard = round(min(1, max(0, hard)), 2)
    use = spec.pieces[: i + 2] if spec.levels > 2 else spec.pieces
    look = LOOKS[i % len(LOOKS)] if spec.look == "auto" else spec.look
    turn = i // len(LOOKS) if spec.look == "auto" else i
    size = rows or min(MOST_ROWS, 100 + round(48 * t))
    track = Track(
        name=NAMES[look][turn] if turn < 2 else "",
        look=look,
        laps=spec.laps,
        rivals=spec.rivals,
        goal=max(1, round(spec.rivals * 0.6)),
        rows=list(make(spec.layout_seed if seed is None else seed, i, hard, size, tuple(use))),
    )
    track = with_pace(track, round(1 + 8 * hard))
    return fueled(track) if spec.fuel else track


def auto_plan(spec: RacingSpec) -> list[Track]:
    return [auto_track(spec, i) for i in range(spec.levels)]


def problem(x: Track) -> str:
    """Why a track can't be raced, or nothing."""
    if bad := line_of(tuple(x.rows)).bad:
        at = ", ".join(str(n + 1) for n in bad[:4]) + (" and more" if len(bad) > 4 else "")
        return f"has no road of three cells all the way around: look at row {at}"
    r = race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank)
    if r.place > x.goal and r.dry:
        seen = f"the studio's own driver ran out of fuel at row {r.dry}"
        return f"is too hard: {seen}. A larger tank or more fuel on the road helps"
    if r.place > x.goal:
        seen = f"the studio's own driver came in {r.place} of {x.rivals + 1}, and place {x.goal} is needed"
        return f"is too hard: {seen}. Slower rivals help"
    return ""


# ------------------------------------------------------------------ words
def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    found = len({m.lower().rstrip("s") for m in re.findall(WORDS, text, re.I)})
    return found + (3 if re.search(SURE, text, re.I) else 0)


def _look(text: str) -> str | None:
    found = [(m.start(), n) for n, p in LOOK_WORDS if (m := re.search(p, text, re.I))]
    return min(found)[1] if found else None


def _most(field: str) -> int:
    return {"laps": MAX_LAPS, "rivals": MOST_RIVALS, "tries": 5}[field]


def _levels(text: str) -> str:
    """People call them tracks, races or courses; the shared words know levels."""
    text = re.sub(r"\b(tracks|races|courses|circuits)\b", "levels", text, flags=re.I)
    one = rf"\b(?:track|race|course|circuit)(?= {_N}\b)|(?<=last )track\b|(?<=first )track\b|(?<=a )track\b"
    return re.sub(one, "level", text, flags=re.I)


def _pieces(low: str) -> list[str]:
    """What a sentence wants its tracks to be made of. Everything, if it names nothing."""
    gone = [p for p, w in PIECE_WORDS.items() if re.search(rf"\b(?:no|without)(?: any| the)? (?:{w})", low)]
    named = [p for p, w in PIECE_WORDS.items() if re.search(w, low) and p not in gone]
    return named or [p for p in PIECES if p not in gone]


def wants_fuel(low: str) -> bool | None:
    """Whether a sentence asks for fuel, or asks to leave it out. None: it says nothing about it."""
    if not re.search(rf"\b{FUEL_WORDS}", low):
        return None
    return not re.search(rf"\b(?:no|without|remove|drop)(?: any| the| all| need for| need to)* {FUEL_WORDS}", low)


def wants_shots(low: str, now: int = 0) -> int | None:
    """How many shots a race has in a sentence. None: it says nothing about them."""
    if not re.search(rf"\b{SHOT_WORDS}", low):
        return None
    if re.search(rf"\b(?:no|without|remove|drop)(?: any| the| all| more)* {SHOT_WORDS}", low):
        return 0
    if m := re.search(rf"\b{_NUM} (?:more )?{SHOT_WORDS}", low):
        return min(MOST_SHOTS, _number(m[1]) + (now if " more " in m[0] else 0))
    if m := re.search(rf"\b(more|fewer|less) {SHOT_WORDS}", low):
        return max(1, min(MOST_SHOTS, now + 1 if m[1] == "more" else now - 1)) if now else USUAL_SHOTS
    return now or USUAL_SHOTS


def from_text(text: str) -> tuple[RacingSpec, list[str]]:
    """A design from a sentence or a long description, and remarks about what was left out."""
    text = plain(text)
    low = " ".join(_levels(text).lower().split())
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
            v["tagline"] = full if len(full) <= 32 else RacingSpec.model_fields["tagline"].default
            notes.append(f"A title has at most 21 letters, so “{full}” became “{title}”. You can change it under All fields.")
    if m := re.search(r"(?mi)\b(?:tagline|slogan|subtitle)\s*(?:is|:)\s*[\"“]?([^\"”\n]+)", text):
        v["tagline"] = fits(m[1], 32) or v.get("tagline", RacingSpec.model_fields["tagline"].default)
    if m := re.search(r"(?i)\bpresented by ([A-Z][^\n.,;]{2,36})", text):
        v["presents"] = fits("PRESENTED BY " + m[1], 38)
    names = level_names(re.sub(r"(?mi)^(#*\s*)(?:track|race|course|circuit)(?=\s+\d)", r"\1level", text), MAX_LEVELS)
    if names:
        v["levels"] = max(names)
    elif m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,3}}(?:levels?|stages?)\b", low):
        v["levels"] = max(1, min(MAX_LEVELS, _number(m[1])))
        if _number(m[1]) > MAX_LEVELS:
            notes.append(f"A racing game has at most {MAX_LEVELS} tracks.")
    cars = "(?:rivals?|opponents?|other cars|cars|racers|drivers)"
    for field, word in (("laps", "laps?"), ("rivals", cars), ("tries", "(?:tries|lives)")):
        if m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,2}}?{word}\b", low):
            v[field] = max(1, min(_most(field), _number(m[1])))
            if _number(m[1]) > _most(field):
                notes.append(f"There are at most {_most(field)} {field}.")
    if m := re.search(r"\b(easy|hard|difficult)\b" if not long else r"\b(easy|hard|difficult) (?:game|difficulty)\b", low):
        v["difficulty"] = "easy" if m[1] == "easy" else "hard"
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
    alone = r"\b(?:no|without)(?: an?y?)? (?:two|2)[- ]player|\b(?:single|one|1)[- ]player only\b|\bonly (?:one|1) player\b"
    v["two_players"] = not re.search(alone, low)
    about = re.sub(r"[\"“][^\"”]*[\"”]", " ", low)
    v["fuel"] = bool(wants_fuel(about))
    v["shots"] = wants_shots(about) or 0
    v["pieces"] = _pieces(about) if not long else list(PIECES)
    if not long:
        if not re.search(_ABOUT, about) and (look := _look(about)):
            v["look"] = look
        if x := _by_word(low, PALETTE_WORDS):
            v["palette"] = x
        if x := _by_word(low, MOOD_WORDS):
            v["mood"] = x
    if re.search(r"\b(for sale|sell (it|the game))\b", low):
        v["use"] = "commercial"
    spec = RacingSpec(**v)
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
                    notes.append(f"Not understood: “{part[:80]}”. Tracks can be changed later.")
                spec = new or spec
    if missing := [
        what for p, what in NOT_YET if re.search(p, low) and not re.search(rf"\b(?:no|without)(?: any| an?)? (?:{p})", low)
    ]:
        notes.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    return spec, notes


# ------------------------------------------------------------------ tracks in words
def _s(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def clock(steps: int) -> str:
    return f"{steps // 3000}:{steps // 50 % 60:02d}"


def describe(x: Track) -> str:
    r = race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank)
    return f"{_s(x.laps, 'lap')} of {len(x.rows)} rows, {_s(x.rivals, 'rival')} of speed {x.pace}, about {clock(r.steps)}" + (
        f", fuel for {x.tank} rows" if x.tank else ""
    )


def level_changes(old: RacingSpec, new: RacingSpec) -> list[str]:
    a, b, out = old.plan or auto_plan(old), new.plan or auto_plan(new), []
    if len(b) < len(a):
        return [f"Tracks: {len(a)} to {len(b)}"]
    for i, x in enumerate(b):
        before, more = a[i] if i < len(a) else None, []
        if x == before:
            continue
        if before is None or x.rows != before.rows:
            more.append(describe(x))
        else:
            more += [
                f"{label}: {getattr(before, k)} to {getattr(x, k)}"
                for k, label in (
                    ("laps", "laps"),
                    ("rivals", "rivals"),
                    ("pace", "speed of rivals"),
                    ("goal", "place needed"),
                    ("tank", "rows a tank lasts"),
                )
                if getattr(before, k) != getattr(x, k)
            ]
        if x.name and (before is None or x.name != before.name):
            more.append(f"called {x.name}")
        if before and x.look != before.look:
            more.append(f"looks like {x.look}")
        out.append(f"Track {i + 1}: {'; '.join(more) or 'changed'}")
    return out if len(out) <= 6 else [*out[:5], f"and {len(out) - 5} more tracks"]


def unnamed(spec: RacingSpec) -> dict[str, Any]:
    """For a game that begins as a copy of this one."""
    return {"plan": [{**x.model_dump(), "name": f"TRACK {n}"} for n, x in enumerate(spec.plan, 1)]}


def short(spec: RacingSpec) -> str:
    """The tracks in few words for a model."""
    return "; ".join(
        f"{n}: {x.name or 'no name'}, look {x.look}, {describe(x)}, place {x.goal} needed"
        for n, x in enumerate(spec.plan or auto_plan(spec), 1)
    )


def level_wish(spec: RacingSpec, text: str) -> RacingSpec | None:
    """A sentence about certain tracks. None: it is not about that."""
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
            raise Unsupported("A game needs at least one track.")
        return spec.changed({"plan": plan})
    name = re.search(r"\b(?:called|named|rename(?:d)?(?: it)? to|name it|call(?: it)?)\s+[\"“']?([^\"”]+?)[\"”']?$", rest)
    about = rest[: name.start()] if name else rest
    for i in at:
        x = plan[i]
        if name:
            x["name"], done = fits(name[1], 24) or name[1][:24], True
        if look := _look(about):
            x["look"], done = look, True
        for field, word in (("laps", "laps?"), ("rivals", "(?:rivals?|opponents?|other cars|cars)")):
            if n := re.search(rf"\b{_NUM} (?:\w+ )?{word}\b", about):
                x[field], done = max(1, min(_most(field), _number(n[1]))), True
        if (fuel := wants_fuel(about)) is not None:
            x |= fueled(Track(**x)).model_dump() if fuel else {"tank": 0, "rows": [r.replace("f", "-") for r in x["rows"]]}
            done = True
        size = re.search(r"\b(?:(bigger|larger)|smaller)\b", about)
        if x["tank"] and size and re.search(r"\btank\b", about):
            x["tank"], done = max(FEWEST_TANK, min(MOST_TANK, x["tank"] + (20 if size[1] else -20))), True
        harder = re.search(r"\b(harder|tougher|faster|too easy)\b|\b(easier|slower|too hard)\b", about)
        length = re.search(r"\b(longer|too short)\b|\b(shorter|too long)\b", about)
        fresh = re.search(r"\b(new|another|different|other|redesign|change)\b(?! (?:name|color|look))", about)
        if length or fresh and not name and not look and not harder:
            size = len(x["rows"]) + ((30 if length[1] else -30) if length else 0)
            others = sum(len(y["rows"]) for y in plan) - len(x["rows"])
            size = max(FEWEST_ROWS, min(MOST_ROWS, ALL_ROWS - others, size))
            like = spec.model_copy(update={"fuel": bool(x["tank"])})
            new = auto_track(like, i, zlib.crc32(repr(x["rows"]).encode()), rows=size)
            x |= {"rows": new.rows, "pace": new.pace, "tank": new.tank}
            done = True
        elif harder:
            _speed(x, i, 1 if harder[1] else -1)
            done = True
    return spec.changed({"plan": plan}) if done else None


def _speed(x: dict[str, Any], i: int, way: int) -> None:
    """Faster or slower rivals, as long as the track can be won."""
    new = x["pace"] + way
    if not 1 <= new <= 9 or way > 0 and problem(Track(**{**x, "pace": new})):
        what = "faster and still leave a chance" if way > 0 else "slower"
        raise Unsupported(f"The rivals on track {i + 1} can't get {what}. A new track or another number of laps may help.")
    x["pace"] = new


def change(spec: RacingSpec, text: str) -> tuple[RacingSpec, list[str]]:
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
    w = Wishes(RacingSpec, v, low)
    if m := re.search(rf"\b(add|remove|drop)\s+(?:{_NUM}|a|an|one)\s+(?:more |extra )?(?:new )?levels?\b", low):
        w.nudge("levels", "Tracks", m[1] == "add", _number(m[2]) if m[2] else 1)
    elif m := re.search(rf"\b(?:to|have|make it|set|use|with)\b.*?{_NUM}\s+levels?", low):
        w.put("levels", "Tracks", max(1, min(MAX_LEVELS, _number(m[1]))))
    for field, label, word in (
        ("laps", "Laps", "laps?"),
        ("rivals", "Rivals", "(?:rivals?|opponents?|other cars|cars)"),
        ("tries", "Tries", "(?:tries|lives)"),
    ):
        if m := re.search(rf"\b(more|fewer|less) {word}\b", low):
            w.nudge(field, label, m[1] == "more", 1)
        elif m := re.search(rf"\b{_NUM} (?:\w+ )?{word}\b", low):
            w.put(field, label, max(1, min(_most(field), _number(m[1]))))
    if re.search(r"\b(new|other|different|another) (?:set of )?(layouts?|levels)\b", low):
        v["layout_seed"], v["plan"] = (v["layout_seed"] * 1103515245 + 12345) & 0xFFFFFFFF, []
        w.done.append("All tracks were made anew")
    named = re.search(r"\b(?:rename|call it|title|tagline|subtitle|slogan)\b", low)
    pieces = list(v["pieces"])
    for p, what in PIECE_WORDS.items():
        if named:
            break
        if re.search(rf"\b(?:no|without|remove)(?: the| all| any| more)* (?:{what})", low):
            pieces = [x for x in pieces if x != p]
        elif re.search(rf"\b(?:add|with|more|put|give|have|want|include)\b.*(?:{what})", low) and p not in pieces:
            pieces.append(p)
    if (pieces := [p for p in PIECES if p in pieces]) != v["pieces"]:
        w.done.append(f"Tracks are made with: {', '.join(LABELS[p].lower() for p in pieces) or 'road and trees only'}")
        v["pieces"] = pieces
        if spec.plan and "plan" not in v:
            w.done.append("The tracks you have stay as they are; this counts for new ones")
    if m := re.search(r"\b(no|without|remove)?(?: the| a| an)* ?(?:two|2|second)[- ]players?\b", low):
        w.put("two_players", "Two players who take turns", not m[1])
    if not named and (fuel := wants_fuel(low)) is not None:
        w.put("fuel", "Fuel", fuel)
    if not named and (shots := wants_shots(low, spec.shots)) is not None:
        w.put("shots", "Shots for each race (0: none)", shots)
    if not named and (look := _look(low)):
        w.put("look", "Landscape", look)
        w.low = re.sub(r"\blooks?\b", "", w.low)  # else "look" would mean the colors too
    w.basics(text)
    if spec.plan and "plan" not in v and v["difficulty"] != spec.difficulty:
        w.done.append("The tracks you have stay as they are; this counts for new ones")
    return (spec.changed(v) if w.done else spec), w.done


__all__ = ["GENRE", "Track", "RacingSpec", "auto_plan", "change", "from_text", "matches"]
