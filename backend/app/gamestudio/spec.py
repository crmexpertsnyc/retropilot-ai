"""The design of a game: what a person or a model may choose, with limits the engine can keep. Also: sentences to a
design, and sentences to changes. Both work without an AI; a model may only fill in the same checked fields.
"""

from __future__ import annotations

import re
import zlib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from . import assets

SCHEMA = 1
Difficulty = Literal["easy", "normal", "hard"]
Mood = Literal["heroic", "dark", "tense", "calm"]
Palette = Literal["ocean", "ember", "toxic", "violet", "ice"]
PowerUp = Literal["weapon", "shield", "ship", "bomb"]

Kind = Literal["drifter", "weaver", "hunter", "bruiser"]
Formation = Literal["scattered", "left", "middle", "right", "stairs-right", "stairs-left", "sides", "row"]
ROW = 6  # as many enemies as there are sprites for them
SKILL = {"easy": 0.8, "normal": 1.0, "hard": 1.25}
MAX_BOSSES = 10


class Wave(BaseModel):
    """Enemies that belong together. Times are in pictures (1/50 second) of a game of normal difficulty."""

    model_config = ConfigDict(extra="forbid")

    enemies: list[Kind] = Field(["drifter"], min_length=1, max_length=4, description="drawn by lot for each one")
    count: int = Field(6, ge=1, le=99)
    formation: Formation = "scattered"
    gap: int = Field(35, ge=5, le=250, description="between two enemies; a row comes all at once")
    pause: int = Field(50, ge=1, le=250, description="before the first one")
    wait: bool = Field(False, description="wait until no enemy is left; a row always does")

    @model_validator(mode="after")
    def _row(self) -> Wave:
        if self.formation == "row" and self.count > ROW:
            raise ValueError(f"a row has at most {ROW} enemies")
        return self


class Level(BaseModel):
    model_config = ConfigDict(extra="forbid")

    speed: int = Field(100, ge=40, le=200, description="percent, on top of the game's enemy speed")
    fire: int = Field(100, ge=30, le=250, description="percent, on top of the game's enemy fire")
    boss: bool = False
    waves: list[Wave] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def _length(self) -> Level:
        if sum(w.pause + (0 if w.formation == "row" else w.gap * (w.count - 1)) for w in self.waves) > 9000:
            raise ValueError("a level lasts at most 3 minutes; use fewer enemies or shorter times")
        return self


ART = Path(__file__).with_name("engines") / "space_shooter" / "art.txt"
COLORS = ("dark", "light", "ship", "drifter", "weaver", "hunter", "bruiser", "bossA", "bossB")


class GameSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = SCHEMA
    title: str = Field("STAR PATROL", min_length=1, max_length=21)
    tagline: str = Field("DEFEND THE LAST COLONY", max_length=32)
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["space-shooter"] = "space-shooter"
    use: Literal["personal", "commercial"] = "personal"
    difficulty: Difficulty = "normal"
    levels: int = Field(5, ge=1, le=20)
    bosses: int = Field(1, ge=0, le=10)
    lives: int = Field(3, ge=1, le=9)
    enemies_per_level: int = Field(16, ge=4, le=60)
    enemy_speed: int = Field(100, ge=40, le=250, description="percent")
    enemy_fire: int = Field(100, ge=20, le=250, description="percent")
    player_speed: int = Field(100, ge=60, le=180, description="percent")
    fire_rate: int = Field(100, ge=50, le=200, description="percent")
    boss_strength: int = Field(100, ge=30, le=250, description="percent")
    power_ups: list[PowerUp] = Field(["weapon", "shield", "ship", "bomb"], max_length=4)
    extra_life: bool = True
    two_players: bool = Field(False, description="on the title, one can choose two players who take turns with one joystick")
    palette: Palette = "ocean"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "heroic"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    plan: list[Level] = Field([], max_length=20, description="levels made by hand; empty: made from the numbers above")

    @field_validator("sprites")
    @classmethod
    def _drawn(cls, v: dict[str, str]) -> dict[str, str]:
        return assets.check_own(ART, (6, 21), v)

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors(COLORS, v)

    @field_validator("title", "tagline", "author")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        if not v:
            raise ValueError("the title needs letters or digits")
        return v

    @field_validator("power_ups", "formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _planned(self) -> GameSpec:
        """With levels made by hand, their number and that of the bosses follow from them."""
        if self.plan:
            bosses = sum(x.boss for x in self.plan)
            if bosses > MAX_BOSSES:
                raise ValueError(f"a game has at most {MAX_BOSSES} bosses")
            self.levels, self.bosses = len(self.plan), bosses
        return self

    def fit(self) -> GameSpec:
        """A boss at most once in a level."""
        return self.model_copy(update={"bosses": min(self.bosses, self.levels)})

    def changed(self, fields: dict[str, Any]) -> GameSpec:
        """With other values. Levels made by hand are kept: a new number of levels, bosses or enemies is worked into them."""
        old = self.model_dump()
        v = {**old, **fields}
        if not self.plan or v["plan"] != old["plan"]:
            return GameSpec(**v).fit()
        GameSpec(**{**v, "plan": []})  # checks the numbers first
        plan = v["plan"]
        if v["levels"] != self.levels:
            more = auto_plan(GameSpec(**{**v, "plan": [], "bosses": 0}))
            plan = plan[: v["levels"]] + [x.model_dump() for x in more[len(plan) :]]
        if v["bosses"] != self.bosses:
            at = boss_levels(len(plan), min(v["bosses"], len(plan)))
            plan = [{**x, "boss": i in at} for i, x in enumerate(plan)]
        if v["enemies_per_level"] != self.enemies_per_level:
            by = v["enemies_per_level"] / self.enemies_per_level
            for x in plan:
                for w in x["waves"]:
                    w["count"] = max(1, min(ROW if w["formation"] == "row" else 99, round(w["count"] * by)))
        return GameSpec(**{**v, "plan": plan})


def boss_levels(levels: int, bosses: int) -> set[int]:
    """Evenly spread, one at the end."""
    return {round((b + 1) * levels / bosses) - 1 for b in range(bosses)}


def auto_plan(spec: GameSpec) -> list[Level]:
    """The levels as the numbers of the design give them: one long wave each, faster and with harder enemies every time."""
    d, w, h, b = "drifter", "weaver", "hunter", "bruiser"
    mixes = [(d, d, d, w), (d, d, w, h), (d, w, w, h), (d, w, h, b), (w, h, h, b), (w, h, b, b)]
    bosses, out = boss_levels(spec.levels, spec.bosses), []
    for i in range(spec.levels):
        t = i / max(spec.levels - 1, 1)
        wave = Wave(
            enemies=list(mixes[min(5, int(t * 5.99))]), count=spec.enemies_per_level + i * 2, gap=round(48 - 26 * t), pause=40
        )
        out.append(Level(speed=round(55 + 85 * t), fire=round(5500 / (80 - 45 * t)), boss=i in bosses, waves=[wave]))
    return out


_WORDS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty"
)
_NUMBERS = {w: n for n, w in enumerate(_WORDS.split())} | {"a": 1, "an": 1, "single": 1, "couple": 2}
_NUM = r"(\d{1,2}|" + "|".join(sorted(_NUMBERS, key=len, reverse=True)) + r")"


def _number(word: str) -> int:
    return int(word) if word.isdigit() else _NUMBERS[word]


# ------------------------------------------------------------------ sentences about single levels
_N = r"(\d{1,2}|" + "|".join(sorted(_WORDS.split()[1:], key=len, reverse=True)) + r")"
_ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")
_ORDER = {w: n for n, w in enumerate(_ORDINALS, 1)}
_LEVEL = r"(?:levels?|stages?)"
_ABOUT = (
    rf"\b(?:(?P<some>first|last) (?P<many>{_N[1:-1]}) {_LEVEL}|(?P<nth>last|final|{'|'.join(_ORDER)}) {_LEVEL}"
    rf"|(?P<all>(?:every|each|all)(?: the)? {_LEVEL})"
    rf"|{_LEVEL} (?P<list>{_N}(?:\s*(?:,|and|&|to|through|until|-)+\s*(?:{_LEVEL} )?{_N}\b)*)\b"
    r"(?P<on> (?:on\b|onwards?|and (?:up|later)))?)"
)
_KINDS = r"(drifter|weaver|hunter|bruiser)s?\b"
_SHAPES: list[tuple[Formation, str]] = [
    ("sides", r"\b(both|two|alternating) sides\b|\bleft and (the )?right\b|\bsides\b"),
    ("stairs-left", r"\b(stair\w*|diagonal\w*)\b.*\bleft\b|\bleft\b.*\b(stair\w*|diagonal\w*)\b"),
    ("stairs-right", r"\b(stair\w*|diagonal\w*)\b"),
    ("row", r"\b(rows?|lines?|side by side)\b"),
    ("left", r"\bleft\b"),
    ("right", r"\bright\b"),
    ("middle", r"\b(middle|cent(er|re)|columns?|single file|snakes?)\b"),
    ("scattered", r"\b(scattered|random\w*|all over|anywhere)\b"),
]
_IN_WORDS = {
    "scattered": "",
    "left": " in a column on the left",
    "middle": " in a column in the middle",
    "right": " in a column on the right",
    "stairs-right": " as stairs to the right",
    "stairs-left": " as stairs to the left",
    "sides": " from both sides",
    "row": " in a row",
}


def describe(level: Level) -> str:
    """The waves of a level in words, equal ones counted together."""
    out: list[tuple[str, int]] = []
    for w in level.waves:
        kinds = list(dict.fromkeys(w.enemies))
        who = "mixed enemies" if len(kinds) > 2 else " and ".join(k if w.count == 1 == len(kinds) else f"{k}s" for k in kinds)
        text = f"{w.count} {who}{_IN_WORDS[w.formation]}"
        if out and out[-1][0] == text:
            out[-1] = (text, out[-1][1] + 1)
        else:
            out.append((text, 1))
    parts = [f"{n} times {t}" if n > 1 else t for t, n in out[:3]]
    if len(out) > 3:
        parts.append("more waves")
    return ", then ".join(parts) + (", and a boss" if level.boss else "")


def level_changes(old: list[Level], new: list[Level]) -> list[str]:
    """What is different, one line for a level."""
    out = []
    for i, x in enumerate(new):
        before = old[i] if i < len(old) else None
        if x == before:
            continue
        more = []
        if before is None or (x.waves, x.boss) != (before.waves, before.boss):
            more.append(describe(x))
        if before and x.speed != before.speed:
            more.append(f"speed {before.speed} to {x.speed}")
        if before and x.fire != before.fire:
            more.append(f"fire {before.fire} to {x.fire}")
        out.append(f"Level {i + 1}: {'; '.join(more)}")
    return out if len(out) <= 6 else [*out[:5], f"and {len(out) - 5} more levels"]


def _which(m: re.Match[str], levels: int) -> list[int]:
    """The levels a text is about, from 0."""
    if m["all"]:
        return list(range(levels))
    if m["some"]:
        n = min(_number(m["many"]), levels)
        return list(range(n) if m["some"] == "first" else range(levels - n, levels))
    if m["nth"]:
        n = levels if m["nth"] in ("last", "final") else _ORDER[m["nth"]]
        found = {n}
    else:
        words = re.findall(rf"{_N}\b|(to|through|until|-)", m["list"])
        found, upto, last = set(), False, 0
        for number, dash in words:
            if dash:
                upto = True
                continue
            n = _number(number)
            found |= set(range(last, n + 1)) if upto else {n}
            last, upto = n, False
        if m["on"]:
            found |= set(range(last, levels + 1))
    if bad := sorted(n for n in found if not 1 <= n <= levels):
        raise Unsupported(f"There is no level {bad[0]}. The game has {levels} {'level' if levels == 1 else 'levels'}.")
    return [n - 1 for n in sorted(found)]


def _wave_words(text: str) -> dict[str, Any]:
    """What a text says about a wave: enemies, formation, count, and how many such waves."""
    v: dict[str, Any] = {}
    kinds = list(dict.fromkeys(re.findall(_KINDS, text)))
    if re.search(r"\b(all|four|every) (four )?kinds?\b|\bmix(ed)?\b", text) and not kinds:
        kinds = ["drifter", "weaver", "hunter", "bruiser"]
    if kinds:
        main = re.search(rf"\bmostly {_KINDS}", text)
        v["enemies"] = [main[1]] * 3 + [next((k for k in kinds if k != main[1]), main[1])] if main and len(kinds) > 1 else kinds
    if shape := next((name for name, pattern in _SHAPES if re.search(pattern, text)), None):
        v["formation"] = shape
    if m := re.search(rf"\b{_N} (?:more |extra |new )?(?:\w+ )?(?:enem\w+|aliens|invaders|{_KINDS})", text) or re.search(
        rf"\b(?:rows?|lines?|waves?|columns?|groups?|stairs) (?:of|with) {_N}\b", text
    ):
        v["count"] = _number(m[1])
    if m := re.search(rf"\b{_N} (?:rows|lines|waves|columns|groups)\b", text):
        v["times"] = _number(m[1])
    return v


def _waves(words: dict[str, Any], base: dict[str, Any]) -> list[dict[str, Any]]:
    """Waves from words, the rest as in ``base``. Too many for one row become several rows."""
    v = {**base, **{k: x for k, x in words.items() if k != "times"}}
    times = words.get("times", 1)
    if v["formation"] != "row":
        return [v] * times
    if "count" not in words and "times" in words:
        v["count"] = ROW
    rows = [min(ROW, v["count"] - i) for i in range(0, v["count"], ROW)]
    return [{**v, "count": n} for n in rows] * times


def level_wish(spec: GameSpec, text: str) -> GameSpec | None:
    """A sentence about certain levels, worked into their waves. None: it is not about that."""
    low = " ".join(text.lower().split())
    m = re.search(_ABOUT, low)
    if not m:
        return None
    rest = " ".join((low[: m.start()] + " " + low[m.end() :]).split())
    much = 1.4 if re.search(r"\b(much|a lot|way|far)\b", rest) else 1.25
    if re.search(r"\b(slightly|a bit|a little)\b", rest):
        much = 1.1
    old = spec.plan or auto_plan(spec)
    plan = [x.model_dump() for x in old]
    at, done = _which(m, len(plan)), False
    if re.fullmatch(r"(please )?(remove|delete|drop)( the)?", rest) and not m["all"]:
        plan = [x for i, x in enumerate(plan) if i not in at]
        if not plan:
            raise Unsupported("A game needs at least one level.")
        return spec.changed({"plan": plan})
    boss = None
    if re.search(r"\bboss", rest) and not re.search(r"\b(stronger|tougher|weaker)\b", rest):
        boss = not re.search(r"\b(no|without|remove|delete|drop)\b[^,]*\bboss", rest)
    without = re.findall(rf"\b(?:no|without|remove)(?: the| any)? {_KINDS}", rest)
    about = re.sub(rf"\b(?:no|without|remove)(?: the| any)? {_KINDS}", " ", rest)
    parts = [w for p in re.split(r"\bthen\b|\bfollowed by\b", about) if (w := _wave_words(p))]
    add = re.search(r"\b(add|another|extra|append|plus|one more|begin|start)\b", about)
    more, less = re.search(r"\bmore (enem|aliens)", about), re.search(r"\b(fewer|less) (enem|aliens)", about)
    for i in at:
        x, new = plan[i], []
        if boss is not None:
            x["boss"], done = boss, True
        if without:
            for w in x["waves"]:
                w["enemies"], done = [k for k in w["enemies"] if k not in without] or ["drifter"], True
        if add and parts == [{"count": parts[0].get("count")}] if parts else False:  # "add 5 enemies"
            w = x["waves"][-1]
            x["waves"], done = [*x["waves"][:-1], *_waves({"count": w["count"] + parts[0]["count"]}, w)], True
        elif parts and add:
            for p in parts:
                new += _waves(p, Wave(enemies=x["waves"][-1]["enemies"]).model_dump())
            first = re.search(r"\b(begin|start|front|before)\b", about)
            x["waves"], done = [*new, *x["waves"]] if first else [*x["waves"], *new], True
        elif parts and (len(parts) > 1 or "count" in parts[0] or "times" in parts[0]):
            for p in parts:
                new += _waves(p, {**x["waves"][0], **({} if "count" in p or "times" in p else {"count": 6})})
            x["waves"], done = new, True
        elif parts:
            x["waves"], done = [v for w in x["waves"] for v in _waves(parts[0], w)], True
        elif add and re.search(r"\bwave\b", about):
            x["waves"], done = [*x["waves"], Wave(enemies=x["waves"][-1]["enemies"]).model_dump()], True
        elif more or less:
            for w in x["waves"]:
                n = round(w["count"] * (much if more else 1 / much))
                w["count"], done = max(1, min(ROW if w["formation"] == "row" else 99, n)), True

        def turn(field: str, up: bool, x: dict[str, Any] = x) -> None:
            info = Level.model_fields[field].metadata
            low_, high = next(m.ge for m in info if hasattr(m, "ge")), next(m.le for m in info if hasattr(m, "le"))
            x[field] = max(low_, min(high, round(x[field] * (much if up else 1 / much))))

        # for all levels together the game's own numbers are the better place
        up, down = r"\b(faster|quicker|harder|more difficult|tougher|too easy)\b", r"\b(slower|easier|too hard)\b"
        if not m["all"] and (way := re.search(f"{up}|{down}", about)):
            turn("speed", bool(way[1]))
            if not re.search(r"\b(faster|quicker|slower)\b", way[0]):
                turn("fire", bool(way[1]))
            done = True
        shots = r"\b(?:(more)|less|fewer) (?:shots|bullets|fire)\b|\bshoot (?:(more)|less)\b"
        if not m["all"] and (way := re.search(shots, about)):
            turn("fire", bool(way[1] or way[2]))
            done = True
        if len(x["waves"]) > 12:
            raise Unsupported(f"Level {i + 1} would get more than 12 waves.")
    return spec.changed({"plan": plan}) if done else None


def _clauses(text: str) -> list[str]:
    one = rf"(?:and |but |make |in |the |let )*(?:{_LEVEL} \w|(?:last|final|first) {_LEVEL})"
    parts = re.split(rf"[.;!?\n]+(?:\s|$)|,\s*(?={one})", text, flags=re.I)
    return [p.strip() for p in parts if p and p.strip()]


OTHER_GENRES = {
    "text adventure": r"text adventure|interactive fiction",
    "falling-block": r"tetris|falling.?blocks?|match.?3",
    "role-playing": r"rpg|role.?playing|quest",
}
SHOOTER = r"shoot|shmup|\bspace|\baliens?\b|galax|\bstar(s|ship|ships)?\b"
KINDS_OF_GAMES = (
    "The studio can make space shooters, platform games, lane games where you serve customers at counters, puzzles, races, "
    "first-person shooters in a maze, and point-and-click adventures. Use words like “space shooter”, "
    "“platform game with 5 levels”, “serve customers in four lanes”, “puzzle with ice and crates”, "
    "“racing game with 5 tracks”, “first-person shooter” or “adventure game”."
)
OTHER_PLATFORMS = r"\b(amiga|nes|nintendo|game ?boy|atari|ms-?dos|genesis|mega ?drive|mega65|zx|spectrum|snes)\b"
PALETTE_WORDS = {
    "ocean": "blue ocean sea water navy",
    "ember": "red fire ember lava orange hot mars",
    "toxic": "green toxic alien slime acid",
    "violet": "purple violet pink magenta neon",
    "ice": "white ice frozen cold grey gray silver",
}
MOOD_WORDS = {
    "heroic": "heroic happy upbeat epic adventurous",
    "dark": "dark gloomy sinister moody scary",
    "tense": "tense fast nervous aggressive driving",
    "calm": "calm relaxed dreamy ambient slow",
}


def _by_word(text: str, table: dict[str, str]) -> str | None:
    words = re.findall(r"[a-z]+", text)
    return next((k for w in words for k, v in table.items() if w in v.split()), None)


class Unsupported(ValueError):
    """Asked for something no engine can do yet. The text says what, for the person who asked."""


def from_text(text: str) -> tuple[GameSpec, list[str]]:
    """A design from a sentence, and remarks about what was left out. Rules only: the same text gives the same design."""
    low = " ".join(text.lower().split())
    if m := re.search(OTHER_PLATFORMS, low):
        raise Unsupported(f"Games for the {m[1]} can't be made yet. The Commodore 64 is the first platform.")
    shooter = re.search(SHOOTER, low)
    if not shooter:
        for genre, pattern in OTHER_GENRES.items():
            if re.search(pattern, low):
                raise Unsupported(f"There is no {genre} engine yet. {KINDS_OF_GAMES}")
        raise Unsupported(f"It is not clear what kind of game this is. {KINDS_OF_GAMES}")
    v: dict[str, Any] = {"music_seed": zlib.crc32(low.encode())}
    single: list[str] = []  # what is said about single levels; the rest is about the whole game
    whole: list[str] = []
    for part in _clauses(text):
        about = re.search(_ABOUT, part, re.I)
        if not about or about["all"]:
            whole.append(part)
            continue
        own = not re.search(rf"\b{_N} (?:\w+ )?{_LEVEL}\b", part[: about.start()], re.I)
        whole += [] if own else [part[: about.start()]]
        single.append(part if own else part[about.start() :])
    low = " ".join(". ".join(whole).lower().split())
    if m := (
        re.search(r"(?:called|named|titled|title is|title:)\s+[\"“”'‘]([^\"“”]+?)[\"“”'’](?=[\s,.;!?]|$)", text, re.I)
        or re.search(r"(?:called|named|titled|title is|title:)\s+((?:[A-Z0-9][\w'-]*\s?){1,4})", text)
        or re.search(r"[\"“]([^\"“”]{2,40})[\"”]", text)
    ):
        v["title"] = m[1].strip()[:21]
    if m := re.search(_NUM + r"[ -]+(?:\w+ )?(?:levels?|stages?|worlds?)\b", low):
        v["levels"] = max(1, min(20, _number(m[1])))
    if re.search(r"\b(no|without)( any)? boss", low):
        v["bosses"] = 0
    elif m := re.search(_NUM + r"[ -]+(?:\w+ )?boss", low):
        v["bosses"] = min(10, _number(m[1]))
    if m := re.search(_NUM + r"[ -]+(?:lives|life|ships)\b", low):
        v["lives"] = max(1, min(9, _number(m[1])))
    if re.search(r"\b(easy|beginner|kids|children|relaxed)\b", low):
        v["difficulty"] = "easy"
    elif re.search(r"\b(hard|difficult|brutal|challenging|tough|insane)\b", low):
        v["difficulty"] = "hard"
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
    if re.search(r"\b(no|without)( any)? power.?ups?", low):
        v["power_ups"] = []
    if x := _by_word(low, PALETTE_WORDS):
        v["palette"] = x
    if x := _by_word(low, MOOD_WORDS):
        v["mood"] = x
    if re.search(r"\b(commercial|sell|for sale)\b", low):
        v["use"] = "commercial"
    alone = r"\b(?:no|without)(?: an?y?)? (?:two|2)[- ]player|\b(?:single|one|1)[- ]player only\b|\bonly (?:one|1) player\b"
    v["two_players"] = not re.search(alone, low)
    notes = []
    if not re.search(r"shoot|shmup", low) and (other := next((g for g, p in OTHER_GENRES.items() if re.search(p, low)), None)):
        notes.append(f"There is no {other} engine yet. This became a space shooter.")
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    if re.search(r"co-?op\b|multiplayer|split.?screen|at the same time", low):
        notes.append("Two players can't fly at the same time. They take turns.")
    if re.search(r"horizontal|side.?scroll", low):
        notes.append("The engine scrolls from top to bottom. Sideways is not possible yet.")
    if re.search(r"\b(crt|cartridge|tap|tape|d71|d81)\b", low):
        notes.append("The build is a PRG and a D64. D71, D81, T64, TAP and CRT are under More formats beside the build.")
    if (m := re.search(_NUM + r"[ -]+(?:\w+ )?(?:levels?|stages?)\b", low)) and _number(m[1]) > 20:
        notes.append("A game has at most 20 levels.")
    spec = GameSpec(**v)
    if spec.bosses > spec.levels:
        notes.append("There is one boss at most in each level.")
    spec = spec.fit()
    for part in single:
        new = level_wish(spec, part)
        if new is None:
            notes.append(f"Not understood: “{part[:80]}”. Levels can be changed later.")
        spec = new or spec
    return spec, notes


# ------------------------------------------------------------------ changes
def change(spec: GameSpec, text: str) -> tuple[GameSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    now, rest = spec, []
    for part in _clauses(text):
        new = level_wish(now, part)
        if new is None:
            rest.append(part)
        now = new or now
    if now is not spec:
        told = level_changes(spec.plan or auto_plan(spec), now.plan)
        if now.levels < spec.levels:
            told = [f"Levels: {spec.levels} to {now.levels}"]
        after, more = change(now, ". ".join(rest)) if rest else (now, [])
        return after, [*told, *more]
    low = " ".join(text.lower().split())
    v = spec.model_dump(exclude={"plan"})
    w = Wishes(GameSpec, v, low)
    done, nudge, put = w.done, w.nudge, w.put
    more, less = r"\b(faster|quicker|speed up)\b", r"\b(slower|slow down)\b"
    who_enemy = re.search(r"\b(enem\w+|aliens?|invaders?)\b", low)
    who_player = re.search(r"\b(player|ship|my|joystick|controls?|movement|responsive\w*)\b", low)
    if re.search(more, low) or re.search(less, low):
        up = bool(re.search(more, low))
        if who_enemy or not who_player:
            nudge("enemy_speed", "Enemy speed", up)
        else:
            nudge("player_speed", "Ship speed", up)
    elif re.search(r"responsive|sluggish", low):
        nudge("player_speed", "Ship speed", True, 20)
        nudge("fire_rate", "Fire rate", True, 20)
    if m := re.search(
        rf"\b(add|remove|drop)\s+{_NUM}\s+(?:more |extra )?(?:new )?(levels?|stages?|boss\w*|li[fv]es?|enem\w+)", low
    ):
        sign = 1 if m[1] == "add" else -1
        field, label, step = (
            ("levels", "Levels", 1)
            if m[3][0] == "l" and m[3].startswith("lev") or m[3].startswith("stage")
            else ("bosses", "Bosses", 1)
            if m[3].startswith("boss")
            else ("enemies_per_level", "Enemies in a level", 1)
            if m[3].startswith("enem")
            else ("lives", "Lives", 1)
        )
        nudge(field, label, sign > 0, step * _number(m[2]))
    elif m := re.search(rf"\b(?:to|have|make it|set|use|with)\b.*?{_NUM}\s+(levels?|stages?|boss\w*|lives)", low):
        field, label = (
            ("bosses", "Bosses") if m[2].startswith("boss") else ("lives", "Lives") if m[2] == "lives" else ("levels", "Levels")
        )
        put(field, label, _number(m[1]))
    elif m := re.search(rf"\blevels to {_NUM}\b", low):
        put("levels", "Levels", _number(m[1]))
    elif re.search(r"\bmore enemies\b", low):
        nudge("enemies_per_level", "Enemies in a level", True, 6)
    elif re.search(r"\b(fewer|less) enemies\b", low):
        nudge("enemies_per_level", "Enemies in a level", False, 6)
    if re.search(r"\b(more|fewer|less) (shots|bullets|fire)\b|shoot (more|less)", low):
        nudge("enemy_fire", "Enemy fire", bool(re.search(r"\bmore\b", low)))
    if "boss" in low and re.search(r"\b(stronger|tougher|weaker)\b", low):
        nudge("boss_strength", "Boss strength", "weaker" not in low)
    if m := re.search(r"\b(no|without|remove)?(?: the| a| an)* ?(?:two|2|second)[- ]players?\b", low):
        put("two_players", "Two players who take turns", not m[1])
    w.basics(text)
    new = spec.changed(v) if done else spec
    if done and new.bosses < v["bosses"]:
        done.append(f"There is one boss at most in each level, so there are {new.bosses}")
    return new, done


class Wishes:
    """Collects what a sentence changes in the numbers of a design, for every kind of game."""

    def __init__(self, model: type[BaseModel], values: dict[str, Any], low: str):
        self.model, self.v, self.low, self.done = model, values, low, []
        lot, bit = re.search(r"\b(much|a lot|way|far)\b", low), re.search(r"\b(slightly|a bit|a little)\b", low)
        self.much = 40 if lot else 10 if bit else 25

    def nudge(self, field: str, label: str, up: bool, step: int | None = None) -> None:
        info = self.model.model_fields[field].metadata
        low, high = next(m.ge for m in info if hasattr(m, "ge")), next(m.le for m in info if hasattr(m, "le"))
        step = self.much if step is None else step
        new = max(low, min(high, self.v[field] + (step if up else -step)))
        if new != self.v[field]:
            self.done.append(f"{label}: {self.v[field]} to {new}")
            self.v[field] = new

    def put(self, field: str, label: str, value: Any) -> None:
        if self.v[field] != value:
            self.done.append(f"{label}: {_words(self.v[field])} to {_words(value)}")
            self.v[field] = value

    def basics(self, text: str) -> None:
        """Difficulty, colors, music, effects, title, joystick port."""
        low, v, put, done = self.low, self.v, self.put, self.done
        if re.search(r"\b(easier|too hard)\b", low):
            put("difficulty", "Difficulty", {"hard": "normal"}.get(v["difficulty"], "easy"))
        elif re.search(r"\b(harder|more difficult|too easy)\b", low):
            put("difficulty", "Difficulty", {"easy": "normal"}.get(v["difficulty"], "hard"))
        if re.search(r"\b(colou?rs?|palette|look)\b", low) or re.search(r"\bmake it (blue|red|green|purple|white)\b", low):
            order = list(PALETTE_WORDS)
            put("palette", "Colors", _by_word(low, PALETTE_WORDS) or order[(order.index(v["palette"]) + 1) % len(order)])
        if re.search(r"\b(remove|no|without|turn off|switch off)( the)? (background )?music", low):
            put("music", "Music", False)
        elif re.search(r"\b(music|soundtrack|tune|melody)\b", low):
            if not v["music"]:
                put("music", "Music", True)
            if x := _by_word(low, MOOD_WORDS):
                put("mood", "Mood of the music", x)
            if re.search(r"\b(new|another|different|change|other)\b", low):
                v["music_seed"] = (v["music_seed"] * 1103515245 + 12345) & 0xFFFFFFFF
                done.append("A new tune was made")
        if re.search(r"\b(remove|no|without|turn off)( the)? (sound|sfx|effects)", low):
            put("sound_effects", "Sound effects", False)
        if m := re.search(
            r"(?:rename(?: it)? to|call it|change the title to|title to)\s+[\"“']?([^\"”]+?)[\"”']?\s*$", text.strip(), re.I
        ):
            put("title", "Title", " ".join(assets.clean(m[1][:21]).split()) or v["title"])
        if m := re.search(r"(?:tagline|subtitle|slogan) (?:to|is|:)\s*[\"“']?([^\"”]+?)[\"”']?\s*$", text.strip(), re.I):
            put("tagline", "Line under the title", " ".join(assets.clean(m[1][:32]).split()))
        if m := re.search(r"port (1|2|one|two)\b", low):
            put("joystick_port", "Joystick port", _number(m[1]))


def _words(v: Any) -> str:
    return {True: "on", False: "off"}.get(v, str(v)) if isinstance(v, bool) else str(v)
