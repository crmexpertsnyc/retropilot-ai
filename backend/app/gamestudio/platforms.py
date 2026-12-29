"""The Platform Adapter Registry: what a target machine is, and how its games are built, tried and delivered.

A new machine is a new entry here plus an engine for it. Only the C64 exists. The states of a target are kept apart on
purpose: a program that was built has been tested nowhere.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .formats import FORMATS

STATES = ("not tested", "emulator validated", "hardware validated", "human playtested", "failed", "unsupported")


@dataclass(frozen=True)
class Platform:
    id: str
    name: str
    processor: str
    memory: str
    toolchain: str
    formats: tuple[str, ...]  # built and tested
    formats_after: tuple[str, ...]  # made from a finished build when asked (formats.py)
    colors: str
    sprites: str
    sound: str
    controls: tuple[str, ...]
    emulator: str
    hardware: str
    targets: tuple[tuple[str, str], ...]  # id, name: one line each in the compatibility table

    def to_dict(self) -> dict[str, Any]:
        return {**asdict(self), "targets": [{"id": i, "name": n} for i, n in self.targets]}


PLATFORMS = {
    "c64": Platform(
        id="c64",
        name="Commodore 64",
        processor="6510, about 1 MHz",
        memory="64 KB; one file from $0801",
        toolchain="RetroPilot's own 6502 assembler (runs inside the app; no other program is started)",
        formats=("prg", "d64"),
        formats_after=tuple(FORMATS),
        colors="16 fixed colors; 3 for each multicolor sprite, 2 of them shared",
        sprites="8 of 24 x 21 dots",
        sound="SID: 3 voices",
        controls=("joystick port 1", "joystick port 2"),
        emulator="VICE x64sc core (EmulatorJS)",
        hardware="Commodore 64 Ultimate over its REST API",
        targets=(("vice-pal", "VICE x64sc, PAL"), ("vice-ntsc", "VICE x64sc, NTSC"), ("c64-ultimate", "Commodore 64 Ultimate")),
    ),
}
