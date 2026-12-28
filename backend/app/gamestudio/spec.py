"""The design of a game: what a person or a model may choose, with limits the engine can keep. Also: sentences to a
design, and sentences to changes. Both work without an AI; a model may only fill in the same checked fields.
"""

from __future__ import annotations

import re
import zlib
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from . import assets

SCHEMA = 1
Difficulty = Literal["easy", "normal", "hard"]
Mood = Literal["heroic", "dark", "tense", "calm"]
Palette = Literal["ocean", "ember", "toxic", "violet", "ice"]
PowerUp = Literal["weapon", "shield", "ship", "bomb"]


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
    palette: Palette = "ocean"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "heroic"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)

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

    def fit(self) -> GameSpec:
        """A boss at most once in a level."""
        return self.model_copy(update={"bosses": min(self.bosses, self.levels)})


_WORDS = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen "
    "eighteen nineteen twenty"
)
_NUMBERS = {w: n for n, w in enumerate(_WORDS.split())} | {"a": 1, "an": 1, "single": 1, "couple": 2}
_NUM = r"(\d{1,2}|" + "|".join(sorted(_NUMBERS, key=len, reverse=True)) + r")"


def _number(word: str) -> int:
    return int(word) if word.isdigit() else _NUMBERS[word]


OTHER_GENRES = {
    "platformer": r"platform(er| game)|jump and run",
    "puzzle": r"puzzle|tetris|match.?3",
    "adventure": r"adventure|rpg|role.?playing|quest",
    "racing": r"racing|racer|driving",
}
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
    shooter = re.search(r"shoot|shmup|space|alien|galax|star", low)
    if not shooter:
        for genre, pattern in OTHER_GENRES.items():
            if re.search(pattern, low):
                raise Unsupported(f"There is no {genre} engine yet. The space shooter is the first one.")
    v: dict[str, Any] = {"music_seed": zlib.crc32(low.encode())}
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
    notes = []
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    if re.search(r"two.?player|2.?player|co-?op|multiplayer", low):
        notes.append("The engine is for one player. Two players are not possible yet.")
    if re.search(r"horizontal|side.?scroll", low):
        notes.append("The engine scrolls from top to bottom. Sideways is not possible yet.")
    if re.search(r"\b(crt|cartridge|tap|tape|d71|d81)\b", low):
        notes.append("Games are made as PRG and D64. Other formats are not built yet.")
    if (m := re.search(_NUM + r"[ -]+(?:\w+ )?(?:levels?|stages?)\b", low)) and _number(m[1]) > 20:
        notes.append("A game has at most 20 levels.")
    spec = GameSpec(**v)
    if spec.bosses > spec.levels:
        notes.append("There is one boss at most in each level.")
    return spec.fit(), notes


# ------------------------------------------------------------------ changes
def change(spec: GameSpec, text: str) -> tuple[GameSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    low = " ".join(text.lower().split())
    v = spec.model_dump()
    much = 40 if re.search(r"\b(much|a lot|way|far)\b", low) else 10 if re.search(r"\b(slightly|a bit|a little)\b", low) else 25
    done: list[str] = []

    def nudge(field: str, label: str, up: bool, step: int = much) -> None:
        info = GameSpec.model_fields[field]
        low_, high = (
            next(m.ge for m in info.metadata if hasattr(m, "ge")),
            next(m.le for m in info.metadata if hasattr(m, "le")),
        )
        new = max(low_, min(high, v[field] + (step if up else -step)))
        if new != v[field]:
            done.append(f"{label}: {v[field]} to {new}")
            v[field] = new

    def put(field: str, label: str, value: Any) -> None:
        if v[field] != value:
            done.append(f"{label}: {_words(v[field])} to {_words(value)}")
            v[field] = value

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
    elif re.search(r"\bmore enemies\b", low):
        nudge("enemies_per_level", "Enemies in a level", True, 6)
    elif re.search(r"\b(fewer|less) enemies\b", low):
        nudge("enemies_per_level", "Enemies in a level", False, 6)
    if re.search(r"\b(easier|too hard)\b", low):
        put("difficulty", "Difficulty", {"hard": "normal"}.get(v["difficulty"], "easy"))
    elif re.search(r"\b(harder|more difficult|too easy)\b", low):
        put("difficulty", "Difficulty", {"easy": "normal"}.get(v["difficulty"], "hard"))
    if re.search(r"\b(more|fewer|less) (shots|bullets|fire)\b|shoot (more|less)", low):
        nudge("enemy_fire", "Enemy fire", bool(re.search(r"\bmore\b", low)))
    if "boss" in low and re.search(r"\b(stronger|tougher|weaker)\b", low):
        nudge("boss_strength", "Boss strength", "weaker" not in low)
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
        put("title", "Title", GameSpec(title=m[1][:21]).title)
    if m := re.search(r"(?:tagline|subtitle|slogan) (?:to|is|:)\s*[\"“']?([^\"”]+?)[\"”']?\s*$", text.strip(), re.I):
        put("tagline", "Line under the title", GameSpec(tagline=m[1][:32]).tagline)
    if m := re.search(r"port (1|2|one|two)\b", low):
        put("joystick_port", "Joystick port", _number(m[1]))
    new = GameSpec(**v).fit() if done else spec
    if done and new.bosses < v["bosses"]:
        done.append(f"There is one boss at most in each level, so there are {new.bosses}")
    return new, done


def _words(v: Any) -> str:
    return {True: "on", False: "off"}.get(v, str(v)) if isinstance(v, bool) else str(v)
