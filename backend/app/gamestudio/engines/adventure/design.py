"""The design of an adventure: what all games have (title, music, colors), and the world of ``world.py``.

``from_text`` reads what it can from a wish and begins with the small starter world; it says so, because rules of words can't
invent a story. No AI is needed."""

from __future__ import annotations

import json
import re
import zlib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ... import assets
from ...spec import (
    _NUM,
    MOOD_WORDS,
    OTHER_PLATFORMS,
    PALETTE_WORDS,
    Mood,
    Palette,
    Unsupported,
    Wishes,
    _by_word,
    _number,
)
from ..common.words import fits, plain, title_of
from . import art
from .world import LINES, MAX, World

GENRE = "point-and-click-adventure"
SURE = r"\bpoint.?(?:and|&|n).?click\b|\b(?:graphic(?:al)? )?adventure games?\b|\bgraphic adventure\b|\bverb.?(?:and|&).?object\b"
WORDS = (
    r"\badventures?\b|\binventory\b|\bdialog(?:ue)?s?\b|\bconversations?\b|\btalk(?:s|ing)? to\b|\bpuzzles?\b|\bmyster(?:y|ies)\b"
)
WORDS += r"|\bdetectives?\b|\bclues?\b|\bverbs?\b|\brooms?\b|\bstory\b"
# "a platform adventure" is a platform game: the bare word "adventure" is on many boxes
ACTION = r"\bplatform(?:er|ers|ing| games?| adventures?)\b|\bjump|\bshoot|\bshmup\b|\bcounters\b|\blanes?\b"
NOT_THIS = r"\btext adventures?\b|\binteractive fiction\b|\brpg\b|\brole.?playing\b"
NOT_YET = (
    (r"\bscroll\w*", "rooms wider than the screen"),
    (r"\bspeech\b|\bvoices?\b|\bvoice.?acting\b", "spoken words"),
    (r"\bfight\w*|\bcombat\b|\bshoot\w*", "fights"),
    (r"two.?player|2.?player|co-?op\b|multiplayer", "two players"),
    (r"\bsave(?:s|d)? games?\b|\bsaving\b", "saving a game in progress"),
    (r"\breal.?time\b|\bcountdown\b|\btime limit\b", "a clock that runs while you play"),
)
COLORS = ("dark", "skin")
EXAMPLE = Path(__file__).with_name("example.json")


class AdventureSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("NIGHT AT THE ARCHIVE", min_length=1, max_length=21)
    tagline: str = Field("A SMALL ADVENTURE", max_length=32)
    presents: str = Field("", max_length=38, description="a line above the title")
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["point-and-click-adventure"] = GENRE
    use: Literal["personal", "commercial"] = "personal"
    palette: Palette = "violet"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "calm"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    world: World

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

    @field_validator("sprites")
    @classmethod
    def _own(cls, v: dict[str, str]) -> dict[str, str]:
        first = art.drawn({})
        for k, text in v.items():
            lines = text.split("/")
            if k not in art.ART:
                raise ValueError(f"there is no picture called {k}")
            if len(lines) != 21 or any(len(x) != 12 or set(x) - set(".123") for x in lines):
                raise ValueError(f"{k} is not 12 by 21 dots of . 1 2 3")
        return {k: x for k, x in v.items() if x.split("/") != first[k]}

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors(COLORS, v)

    @field_validator("formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @property
    def levels(self) -> int:
        """Rooms: what other kinds of games call levels."""
        return len(self.world.rooms)

    def changed(self, fields: dict[str, Any]) -> AdventureSpec:
        new = {**self.model_dump(), **fields}
        paint = dict(new["colors"])
        if clothes := {k: paint.pop(k) for k in ("top", "bottom") if k in paint}:
            # the picture editor paints the player; their colors live with the player and nowhere else
            world = World.model_validate(new["world"]).model_dump()
            new |= {"colors": paint, "world": {**world, "hero": {**world["hero"], **clothes}}}
        return AdventureSpec(**new)


def starter() -> World:
    """The world every new adventure begins with: two rooms, a guard, a pass and a locked door."""
    return World(**json.loads(EXAMPLE.read_text(encoding="utf-8"))["world"])


def blank() -> AdventureSpec:
    """Two empty rooms joined by a way, and an ending nobody can reach yet."""
    wall = ["(" * 20, *("&" * 20 for _ in range(3)), ")" * 20, *("/" * 20 for _ in range(3))]
    floor = ["." * 20] * 6 + ["#" * 20] * 6

    def room(n: int, x: int, other: int, there: int) -> dict[str, Any]:
        door = {"id": f"way_{n}", "name": "Way out", "at": (x, 1), "size": (2, 3), "states": {"normal": "door open"}}
        door |= {"stand": {"at": (x, 6)}, "to": f"room_{other}", "arrive": {"at": (there, 6)}}
        return {"id": f"room_{n}", "name": f"Room {n}", "colors": (9, 8), "blocks": wall, "floor": floor, "objects": [door]}

    world = {
        "room": "room_1",
        "place": {"at": (9, 8)},
        "rooms": [room(1, 16, 2, 3), room(2, 2, 1, 17)],
        "endings": [{"id": "the_end", "title": "The end"}],
    }
    return AdventureSpec(title="MY ADVENTURE", tagline="", world=World(**world))


def unnamed(spec: AdventureSpec) -> dict[str, Any]:
    """For a template: rooms, things, pictures and rules stay, every sentence of the story goes."""
    w = spec.world.model_dump()

    def deeds(many: list[dict[str, Any]]) -> None:
        for d in many:
            if d["do"] == "say":
                d["text"] = "(What is said here?)"

    things = [*w["items"], *w["actors"], *(o for r in w["rooms"] for o in r["objects"])]
    for t in things:
        t |= {"look": "", "replies": {}}
        if t.get("blocked"):
            t["blocked"] = "(Why is it closed?)"
    for n, r in enumerate(w["rooms"], 1):
        r["name"] = f"Room {n}"
    for rule in (*w["rules"], *(x for r in w["rooms"] for x in r["enter"])):
        deeds(rule["then"])
    for t in w["talks"]:
        for node in t["nodes"]:
            node["say"] = "(What is said here?)" if node["say"] else ""
            for n, c in enumerate(node["choices"], 1):
                c["say"] = f"Answer {n}"
                deeds(c["then"])
    for n, e in enumerate(w["endings"], 1):
        e |= {"title": f"Ending {n}", "text": ""}
    return {"world": w | {"intro": "", "hints": [], "lines": {}}}


# ------------------------------------------------------------------ words
def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    if re.search(NOT_THIS, text, re.I) and not re.search(SURE, text, re.I):
        return 0
    found = {m.lower().rstrip("s") for m in re.findall(WORDS, text, re.I)}
    sure = bool(re.search(SURE, text, re.I))
    if not sure and re.search(ACTION, text, re.I):
        return 0
    if not sure and not any(re.match(r"adventure|myster|detective", m) for m in found):
        return 0  # rooms, stories and talks are in other games too
    return len(found) + (4 if sure else 1)


def from_text(text: str) -> tuple[AdventureSpec, list[str]]:
    """The starter world with the title, colors and music of the wish, and remarks about what was not understood."""
    text = plain(text)
    low = " ".join(text.lower().split())
    if len(text) <= 600 and (m := re.search(OTHER_PLATFORMS, low)):
        raise Unsupported(f"Games for the {m[1]} can't be made yet. The Commodore 64 is the first platform.")
    v: dict[str, Any] = {"music_seed": zlib.crc32(low.encode()), "world": starter()}
    notes = [
        "The studio's own rules can't invent a story, so the game begins with a small starter: two rooms, a guard, a pass and a "
        "locked door. Change everything in the editor, or describe the story to an AI model if one is set up."
    ]
    known: list[str] = []
    title, full = title_of(text)
    if title:
        v["title"] = title
        known.append(f"title {title}")
        if title != full:
            notes.append(f"A title has at most 21 letters, so “{full}” became “{title}”.")
    if m := re.search(r"(?mi)\b(?:tagline|slogan|subtitle)\s*(?:is|:)\s*[\"“]?([^\"”\n]+)", text):
        v["tagline"] = fits(m[1], 32)
        known.append(f"line below the title “{v['tagline']}”")
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
        known.append(f"joystick port {v['joystick_port']}")
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
        known.append("no music")
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
        known.append("no sound effects")
    if x := _by_word(low, PALETTE_WORDS):
        v["palette"] = x
        known.append(f"colors “{x}”")
    if x := _by_word(low, MOOD_WORDS):
        v["mood"] = x
        known.append(f"{x} music")
    if re.search(r"\b(for sale|sell (it|the game))\b", low):
        v["use"] = "commercial"
        known.append("to be sold")
    if (m := re.search(rf"\b{_NUM}[ -]+(?:\w+ )?(?:rooms?|scenes?|locations?)\b", low)) and _number(m[1]) != len(
        v["world"].rooms
    ):
        most = f" An adventure has at most {MAX['rooms']}." if _number(m[1]) > MAX["rooms"] else ""
        notes.append(
            f"You asked for {_number(m[1])} rooms; the starter has {len(v['world'].rooms)}. Add rooms in the editor.{most}"
        )
    if missing := [what for p, what in NOT_YET if re.search(p, low)]:
        notes.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    if known:
        notes.insert(0, f"Understood from your text: {', '.join(known)}.")
    return AdventureSpec(**v), notes


def change(spec: AdventureSpec, text: str) -> tuple[AdventureSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    low = " ".join(text.lower().split())
    w = Wishes(AdventureSpec, spec.model_dump() | {"difficulty": "normal"}, low)
    w.basics(re.sub(r"(?i)\b(?:harder|easier|more difficult|too easy|too hard)\b", "", text))
    w.v.pop("difficulty")
    w.done = [x for x in w.done if not x.startswith("Difficulty")]
    return (AdventureSpec(**w.v) if w.done else spec), w.done


def short(spec: AdventureSpec) -> str:
    """The world in few words for a model."""
    w = spec.world
    rooms = "; ".join(f"{r.id} ({r.name}): {', '.join(o.id for o in r.objects) or 'nothing'}" for r in w.rooms)
    return f"rooms {rooms}. Items {', '.join(i.id for i in w.items)}. People {', '.join(a.id for a in w.actors) or 'none'}."


def _named(world: World) -> dict[str, dict[str, Any]]:
    d = world.model_dump()
    out = {k: {x["id"]: x for x in d[k]} for k in ("rooms", "items", "actors", "talks", "endings")}
    return out | {"rules": {str(n): x for n, x in enumerate(d["rules"], 1)}}


def level_changes(old: AdventureSpec, new: AdventureSpec) -> list[str]:
    """What is different between two worlds, for the history."""
    a, b, out = _named(old.world), _named(new.world), []
    words = {"rooms": "Room", "items": "Item", "actors": "Person", "talks": "Conversation", "endings": "Ending", "rules": "Rule"}
    for kind, word in words.items():
        for x in [*b[kind], *(x for x in a[kind] if x not in b[kind])]:
            if x not in a[kind]:
                out.append(f"{word} {x} is new")
            elif x not in b[kind]:
                out.append(f"{word} {x} was taken out")
            elif a[kind][x] != b[kind][x]:
                parts = [k for k in b[kind][x] if a[kind][x].get(k) != b[kind][x][k]]
                out.append(f"{word} {x}: {', '.join(parts)} changed")
    rest = [
        k
        for k in ("hero", "room", "place", "intro", "flags", "counters", "hints", "lines", "own")
        if getattr(old.world, k) != getattr(new.world, k)
    ]
    if rest:
        out.append(f"World: {', '.join(rest)} changed")
    return out if len(out) <= 8 else [*out[:7], f"and {len(out) - 7} more changes"]


__all__ = [
    "GENRE",
    "LINES",
    "AdventureSpec",
    "blank",
    "change",
    "from_text",
    "level_changes",
    "matches",
    "short",
    "starter",
    "unnamed",
]
