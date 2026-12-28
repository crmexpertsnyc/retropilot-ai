"""The Game Engine Registry: which engines there are, what they can do, and how to turn a design into source.

An engine is a folder with ``engine.json`` (facts), ``README.md`` (documentation) and ``__init__.py`` with
``generate(spec) -> str``, and with ``disk_files(spec)`` if the game keeps files on its disk.
People and agents choose from this list instead of writing an engine again.
"""

from __future__ import annotations

import importlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..spec import GameSpec

HERE = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Engine:
    id: str
    info: dict[str, Any]
    generate: Callable[[GameSpec], str]
    disk_files: Callable[[GameSpec], list[tuple[str, bytes]]] = lambda spec: []

    @property
    def version(self) -> str:
        return self.info["version"]


def _load() -> dict[str, Engine]:
    out = {}
    for f in sorted(HERE.glob("*/engine.json")):
        info = json.loads(f.read_text(encoding="utf-8"))
        module = importlib.import_module(f"{__name__}.{f.parent.name}")
        out[info["id"]] = Engine(info["id"], info, module.generate, getattr(module, "disk_files", lambda spec: []))
    return out


ENGINES = _load()


def choose(platform: str, genre: str) -> Engine:
    for e in ENGINES.values():
        if platform in e.info["platforms"] and genre in e.info["genres"]:
            return e
    raise LookupError(f"There is no engine for {genre} on {platform} yet.")
