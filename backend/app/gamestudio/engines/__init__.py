"""The Game Engine Registry: which engines there are, what they can do, and how to turn a design into source.

An engine is a folder with ``engine.json`` (facts), ``README.md`` (documentation), ``__init__.py`` with
``generate(spec) -> str`` (and ``disk_files(spec)`` if the game keeps files on its disk), and ``studio.py``: its kind of design,
the words it understands, a player for the tests, and the texts and cover of a release.
People and agents choose from this list instead of writing an engine again.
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

from ..spec import OTHER_GENRES, GameSpec

HERE = Path(__file__).resolve().parent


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
    def version(self) -> str:
        return self.info["version"]


def _load() -> dict[str, Engine]:
    out = {}
    for f in sorted(HERE.glob("*/engine.json")):
        info = json.loads(f.read_text(encoding="utf-8"))
        module = importlib.import_module(f"{__name__}.{f.parent.name}")
        studio = importlib.import_module(f"{module.__name__}.studio")
        out[info["id"]] = Engine(info["id"], info, module.generate, studio, getattr(module, "disk_files", lambda spec: []))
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


def from_text(text: str) -> tuple[GameSpec, list[str]]:
    """A design from words: by the engine whose kind of game they describe. Says so when no engine fits."""
    counts = {i: e.studio.matches(text) for i, e in ENGINES.items()}
    best = max(counts, key=lambda i: (counts[i], i == "c64-space-shooter"))
    other = len(text) < 600 and counts[best] < 2 and any(re.search(p, text, re.I) for p in OTHER_GENRES.values())
    if not counts[best] or other and not counts["c64-space-shooter"]:
        best = "c64-space-shooter"  # it knows what to say about other kinds of games and other computers
    return ENGINES[best].studio.from_text(text)
