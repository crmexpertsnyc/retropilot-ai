"""Design to files. Everything happens inside this process: the assembler only turns text into bytes, so source from a
person or a model can't run anything on this computer. The same design gives the same bytes, and that is checked."""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.library import asm6502
from app.version import VERSION

from .engines import Engine, choose, load
from .formats import disk
from .spec import GameSpec

BUILDER = f"retropilot-gamestudio/{VERSION}"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class BuildError(ValueError):
    def __init__(self, problems: list[dict[str, Any]]):
        super().__init__(problems[0]["message"] if problems else "The build failed.")
        self.problems = problems


@dataclass
class Build:
    prg: bytes
    d64: bytes | None
    source: str
    symbols: dict[str, int]
    log: list[str]
    provenance: dict[str, Any] = field(default_factory=dict)


_HINTS = (
    ("too far", "A branch reaches 127 bytes. Turn the test around and use JMP."),
    ("not defined", "Check the spelling of the name, or add the missing label."),
    ("defined twice", "Two labels have this name; capital letters make no difference."),
    ("filled twice", "Two parts of the program want the same memory: something grew too large."),
    ("not a 6502 instruction", "Only instructions of the 6502 and .byte, .word, .text and .fill are known."),
    ("does not fit", "The value is larger than the place for it."),
    ("can't be used this way", "This instruction does not know this way of addressing."),
)


def explain(problems: list[dict[str, Any]], source: str) -> list[dict[str, Any]]:
    """Each problem with the row it is in, the label above it and a hint."""
    rows = source.splitlines()
    out = []
    for p in problems[:50]:
        above = next(
            (m[1] for r in range(min(p["row"], len(rows)) - 1, -1, -1) if (m := re.match(r"([A-Za-z_]\w*):", rows[r]))), None
        )
        hint = next((h for needle, h in _HINTS if needle in p["message"]), None)
        out.append(
            {**p, "text": rows[p["row"] - 1].strip()[:120] if 0 < p["row"] <= len(rows) else "", "near": above, "hint": hint}
        )
    return out


def assemble(source: str, engine: Engine | None = None, spec: GameSpec | None = None) -> tuple[bytes, dict[str, int]]:
    got = asm6502.assemble(source, getattr(engine and engine.studio, "MOST_BYTES", asm6502.MAX_BYTES))
    if got["prg"] is None:
        advice = getattr(engine and engine.studio, "too_large", None)  # what this game could do without
        if spec and advice and "too large" in got["problems"][0]["message"] and (say := advice(spec)):
            raise BuildError([{**got["problems"][0], "message": say}])
        raise BuildError(explain(got["problems"], source))
    return got["prg"], got["symbols"]


def file_name(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "game"


def _engine_hash(engine: Engine) -> str:
    folder = Path(__file__).resolve().parent
    files = [
        *sorted((folder / "engines").glob(f"{engine.generate.__module__.rsplit('.', 1)[-1]}/*")),
        *sorted((folder / "engines" / "common").glob("*")),
        folder / "assets.py",
        folder / "music.py",
        folder / "picture.py",
    ]
    h = hashlib.sha256()
    for f in files:
        if f.is_file() and f.suffix in (".py", ".asm", ".txt", ".json"):
            h.update(f.name.encode() + b"\0" + f.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()


def trial(spec: GameSpec, level: int, **more: Any) -> bytes:
    """A program that begins at this level (from 1), to try it. Not a build: it can't be released."""
    engine = choose(spec.platform, spec.genre)
    return assemble(engine.generate(spec, first=level - 1, **more), engine, spec)[0]


def build(spec: GameSpec) -> Build:
    log, began = [], time.perf_counter()
    engine = choose(spec.platform, spec.genre)
    log.append(f"Engine: {engine.info['name']} {engine.version}")
    if wrong := getattr(engine.studio, "problems", lambda spec: [])(spec):
        raise BuildError([{"row": 0, "message": f"{w}.", "warning": False} for w in wrong[:20]])
    source = engine.generate(spec)
    log.append(f"Source: {source.count(chr(10)):,} rows")
    prg, symbols = assemble(source, engine, spec)
    log.append(f"Assembled: {len(prg) - 2:,} bytes, ${prg[0] | prg[1] << 8:04X} to ${(prg[0] | prg[1] << 8) + len(prg) - 3:04X}")
    again, _ = assemble(engine.generate(load(spec.model_dump())), engine)
    if again != prg:
        raise BuildError([{"row": 0, "message": "Building twice gave two different programs.", "warning": False}])
    log.append("Built a second time: the same bytes")
    image = disk("d64", spec.title, prg, engine.disk_files(spec)) if "d64" in spec.formats else None
    if image:
        log.append("Disk image: D64 with the program" + "".join(f" and {n}" for n, _ in engine.disk_files(spec)))
    log.append(f"Done in {time.perf_counter() - began:.1f} seconds")
    design = json.dumps(spec.model_dump(), sort_keys=True).encode()
    provenance = {
        "builder": BUILDER,
        "assembler": f"app.library.asm6502 of {VERSION}",
        "external_tools": [],
        "engine": {"id": engine.id, "version": engine.version, "license": engine.info["license"], "sha256": _engine_hash(engine)},
        "design_sha256": sha256(design),
        "source_sha256": sha256(source.encode()),
        "prg_sha256": sha256(prg),
        **({"d64_sha256": sha256(image)} if image else {}),
        "assets": [
            {"what": "Sprites and characters", "origin": "drawn for RetroPilot (art.txt, assets.py)", "license": "MIT"},
            {"what": "Title picture", "origin": "made from the title with RetroPilot's own font", "license": "MIT"},
            {
                "what": "Music",
                "origin": f"composed by rule from the number {spec.music_seed} ({spec.mood}); no other tune was used",
                "license": "MIT",
            },
            *(
                [{"what": "Logo", "origin": "from a picture of the maker of this game", "license": "not MIT, its owner's"}]
                if getattr(spec, "logo", "")
                else []
            ),
            *(
                [
                    {
                        "what": "Pictures after levels",
                        "origin": "supplied by the maker of this game; those of RetroPilot's examples: scripts/make_postcards.py",
                        "license": "its owner's; those of the examples: MIT",
                    }
                ]
                if any(getattr(x, "picture", "") for x in getattr(spec, "plan", []))
                else []
            ),
            {"what": "Sound effects", "origin": "SID settings of the engine", "license": "MIT"},
        ],
        "contains_rom": False,
    }
    return Build(prg, image, source, symbols, log, provenance)
