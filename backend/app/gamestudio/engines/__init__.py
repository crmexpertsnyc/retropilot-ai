"""The Game Engine Registry: which engines there are, what they can do, and how to turn a design into source.

An engine is a folder with ``engine.json`` (facts), ``README.md`` (documentation), ``__init__.py`` with
``generate(spec) -> str`` (and ``disk_files(spec)`` if the game keeps files on its disk), and ``studio.py``: its kind of design,
the words it understands, a player for the tests, and the texts and cover of a release.
People and agents choose from this list instead of writing an engine again.

A studio is where a person makes a kind of game; an engine runs one set of rules. ``engine.json`` names the studio an engine
belongs to, the editor the page opens for it, how a player steers, and what the page may offer (``actions``).
"""

from __future__ import annotations

import importlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

from ..spec import OTHER_GENRES, GameSpec, Unsupported

HERE = Path(__file__).resolve().parent
# only studios that have an engine are shown; a new one is an entry here and an engine that names it
STUDIOS = {
    "adventure": ("Adventure Studio", "Explore rooms, talk to people and solve puzzles with verbs and things."),
    "arcade": ("Arcade Studio", "Fast games in levels: shoot, serve, catch, and beat the high score."),
    "maze": ("3D Studio", "Walk through a maze you see with your own eyes: shoot, find keys, get out."),
    "platform": ("Platform Studio", "Run and jump through screens that you draw block by block."),
    "puzzle": ("Puzzle Studio", "Slide, push and think: boards that the studio solves before you do."),
    "racing": ("Racing Studio", "Draw a road, choose the rivals and drive for the first place."),
}
EDITORS = {"waves", "lanes", "blocks", "world", "board", "track", "maze"}  # one component of the page each
ACTIONS = {"levels", "try", "pictures", "music", "logo", "world"}
INPUTS = {"joystick", "pointer"}


@dataclass(frozen=True)
class Engine:
    id: str
    info: dict[str, Any]
    generate: Callable[..., str]
    studio: ModuleType
    disk_files: Callable[[GameSpec], list[tuple[str, bytes]]] = lambda spec: []

    @property
    def example(self) -> dict[str, Any]:
        """The finished game that comes with the engine."""
        return json.loads(Path(str(self.studio.__file__)).with_name("example.json").read_text(encoding="utf-8"))

    @property
    def examples(self) -> dict[str, dict[str, Any]]:
        """All its finished games by their id: the one above has that of the engine, others lie in ``example-<id>.json``."""
        here = Path(str(self.studio.__file__)).parent
        more = {f.stem.removeprefix("example-"): f for f in sorted(here.glob("example-*.json"))}
        return {self.id: self.example} | {n: json.loads(f.read_text(encoding="utf-8")) for n, f in more.items()}

    @property
    def version(self) -> str:
        return self.info["version"]


class Conflict(Unsupported):
    """The text sounds like another kind of game than the chosen one. ``offers``: engines that fit it better."""

    def __init__(self, message: str, offers: list[str]):
        super().__init__(message)
        self.offers = offers


def register(engines: dict[str, Engine], engine: Engine) -> None:
    """Adds an engine to a list, and says so when it is in the way of another one instead of hiding it."""
    info = engine.info
    if engine.id in engines:
        raise ValueError(f"Two engines have the id {engine.id}.")
    for other in engines.values():
        both = {(p, g) for p in info["platforms"] for g in info["genres"]} & {
            (p, g) for p in other.info["platforms"] for g in other.info["genres"]
        }
        if both:
            raise ValueError(f"The engines {other.id} and {engine.id} both make {' and '.join(f'{g} on {p}' for p, g in both)}.")
    if info.get("studio") not in STUDIOS or info.get("editor") not in EDITORS or info.get("input") not in INPUTS:
        raise ValueError(f"The engine {engine.id} names a studio, an editor or a way to steer that does not exist.")
    if not set(info.get("actions", ())) <= ACTIONS:
        raise ValueError(f"The engine {engine.id} names an action that does not exist.")
    engines[engine.id] = engine


def _load() -> dict[str, Engine]:
    out: dict[str, Engine] = {}
    for f in sorted(HERE.glob("*/engine.json")):
        info = json.loads(f.read_text(encoding="utf-8"))
        module = importlib.import_module(f"{__name__}.{f.parent.name}")
        studio = importlib.import_module(f"{module.__name__}.studio")
        register(out, Engine(info["id"], info, module.generate, studio, getattr(module, "disk_files", lambda spec: [])))
    return out


ENGINES = _load()


def choose(platform: str, genre: str) -> Engine:
    for e in ENGINES.values():
        if platform in e.info["platforms"] and genre in e.info["genres"]:
            return e
    raise LookupError(f"There is no engine for {genre} on {platform} yet.")


def load(design: dict[str, Any]) -> GameSpec:
    """A saved design, as the kind of design its engine has."""
    kind = choose(design.get("platform", "c64"), design.get("genre", "space-shooter")).studio.Spec
    return kind(**design)


def studio(spec: GameSpec) -> ModuleType:
    return choose(spec.platform, spec.genre).studio


def catalog() -> list[dict[str, Any]]:
    """The studios that can make something now, each with its engines."""
    return [
        {"id": i, "name": name, "summary": summary, "engines": [e.id for e in ENGINES.values() if e.info["studio"] == i]}
        for i, (name, summary) in STUDIOS.items()
        if any(e.info["studio"] == i for e in ENGINES.values())
    ]


def fitting(text: str) -> list[tuple[str, int]]:
    """Engines this text sounds like, the likeliest first."""
    counts = [(i, e.studio.matches(text)) for i, e in ENGINES.items()]
    return sorted([c for c in counts if c[1]], key=lambda c: (-c[1], c[0] != "c64-space-shooter", c[0]))


def _chosen(text: str, among: list[str], sure: bool) -> tuple[GameSpec, list[str]]:
    """With an engine or a studio that a person chose. That choice wins; a text about something else is said first."""
    likely = fitting(text)
    here = [i for i, _ in likely if i in among]
    if not here and likely and not sure:
        names = " or ".join(f"{ENGINES[i].info['ask']} ({STUDIOS[ENGINES[i].info['studio']][0]})" for i, _ in likely[:2])
        raise Conflict(f"This sounds like a {names}, not like what you chose.", [i for i, _ in likely])
    if not here and len(among) > 1:
        kinds = " or ".join(f"a {ENGINES[i].info['ask']}" for i in among)
        raise Conflict(f"Which kind of game should it be: {kinds}?", among)
    engine = ENGINES[here[0] if here else among[0]]
    try:
        return engine.studio.from_text(text)
    except Unsupported:  # it may only miss the word for the kind of game, which was chosen
        return engine.studio.from_text(f"{text.rstrip().rstrip('.')}. A {engine.info['ask']}.")


def from_text(text: str, studio: str = "", engine: str = "", sure: bool = False) -> tuple[GameSpec, list[str]]:
    """A design from words: by the engine whose kind of game they describe, or by the one a person chose. Says so when no
    engine fits. ``sure``: the person has seen that the text sounds like another kind of game."""
    if engine or studio:
        among = [e.id for e in ENGINES.values() if e.id == engine or not engine and e.info["studio"] == studio]
        if not among:
            raise Unsupported("There is no such studio.")
        return _chosen(text, among, sure)
    counts = {i: e.studio.matches(text) for i, e in ENGINES.items()}
    best = max(counts, key=lambda i: (counts[i], i == "c64-space-shooter"))
    other = len(text) < 600 and counts[best] < 2 and any(re.search(p, text, re.I) for p in OTHER_GENRES.values())
    if not counts[best] or other and not counts["c64-space-shooter"]:
        best = "c64-space-shooter"  # it knows what to say about other kinds of games and other computers
    return ENGINES[best].studio.from_text(text)
