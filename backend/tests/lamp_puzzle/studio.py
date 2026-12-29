"""What a kind of game has to say about itself: its design, its words, its player for the tests, its cover and texts."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.gamestudio import assets
from app.gamestudio.engines.common.cover import Cover, start
from app.gamestudio.engines.common.words import title_of
from app.gamestudio.logic import DOWN, FIRE, LEFT, RIGHT, Machine

MOVES = (("right", "The joystick moves the pointer to the right", RIGHT, 1, True),)
AI, AI_LEVELS = "a puzzle in which lamps switch their neighbors", "A level is a board."


class Board(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field("BOARD", min_length=1, max_length=24)
    presses: list[int] = Field([12], min_length=1, max_length=25, description="lamps that are pressed on a dark board, 0 to 24")

    @field_validator("presses")
    @classmethod
    def _on_the_board(cls, v: list[int]) -> list[int]:
        if len(set(v)) != len(v) or not all(0 <= n < 25 for n in v):
            raise ValueError("each lamp at most once, 0 to 24")  # what was pressed can be pressed back: always solvable
        return v


class LampSpec(BaseModel):
    """The fields up to ``formats`` are those that build, checks and package ask of every kind of game."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("LAMPS OUT", min_length=1, max_length=21)
    tagline: str = Field("EVERY LAMP KNOWS ITS NEIGHBORS", max_length=32)
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["lamp-puzzle"] = "lamp-puzzle"
    use: Literal["personal", "commercial"] = "personal"
    joystick_port: Literal[1, 2] = 2
    music: Literal[False] = False
    mood: str = Field("calm", max_length=8)
    music_seed: int = 1
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    plan: list[Board] = Field([Board()], min_length=1, max_length=20)

    @field_validator("title", "tagline", "author")
    @classmethod
    def _letters_of_the_c64(cls, v: str) -> str:
        return assets.clean(v).strip()

    @property
    def levels(self) -> int:
        return len(self.plan)

    def changed(self, fields: dict[str, Any]) -> LampSpec:
        return LampSpec(**{**self.model_dump(), **fields})


Spec, Level = LampSpec, Board


def matches(text: str) -> int:
    return 3 * len(re.findall(r"\blamp puzzle\b|\blights?.?out\b", text, re.I))


def from_text(text: str) -> tuple[LampSpec, list[str]]:
    title = title_of(text)[0]
    return LampSpec(**({"title": title} if title else {})), []


def change(old: LampSpec, text: str) -> tuple[LampSpec, list[str]]:
    if not re.search(r"\badd a board\b", text, re.I):
        return old, ["Not understood."]
    more = {"name": f"BOARD {old.levels + 1}", "presses": [6, 18]}
    return old.changed({"plan": [*old.model_dump()["plan"], more]}), ["1 more board"]


def auto_plan(spec: LampSpec) -> list[Board]:
    return spec.plan


def level_changes(old: LampSpec, new: LampSpec) -> list[str]:
    return [] if old.plan == new.plan else [f"Boards: {old.levels} to {new.levels}"]


def short(spec: LampSpec) -> str:
    return "; ".join(f"{n}. {b.name}: {b.presses}" for n, b in enumerate(spec.plan, 1))


def levels(spec: LampSpec) -> list[dict[str, Any]]:
    return [{"number": n, "name": b.name, "presses": len(b.presses)} for n, b in enumerate(spec.plan, 1)]


def drawings(spec: LampSpec) -> dict[str, Any]:
    return {}


def logic_checks(build: Any, spec: LampSpec) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Every board, pressed back with the joystick, on both television standards."""
    out = []
    for pal in (True, False):
        m = Machine(build.prg, build.symbols, pal=pal)
        for stick in (0, 0, FIRE, 0):
            t = m.frame(stick)
        for board in spec.plan:
            x = y = 0
            for n in board.presses:
                for stick, much in ((RIGHT, n % 5 - x), (LEFT, x - n % 5), (DOWN, n // 5 - y), (1, y - n // 5)):
                    for _ in range(max(0, much)):
                        m.frame(stick)
                        m.frame(0)
                x, y = n % 5, n // 5
                m.frame(FIRE)
                t = m.frame(0)
        tv = "PAL" if pal else "NTSC"
        out.append({"id": f"solved-{tv}", "label": f"All boards can be solved ({tv})", "ok": t.state == "win", "seen": t.state})
    return out, {}


def cover(spec: LampSpec) -> bytes:
    c = Cover((10, 10, 20))
    for n in range(25):
        x, y = 165 + n % 5 * 60, 170 + n // 5 * 60
        c.box(x, y, x + 50, y + 50, 7 if n in spec.plan[0].presses else 11)
    c.logo(spec.title, (6, 14, 3, 1))
    return c.png()


def manual(spec: LampSpec) -> str:
    begin = start(spec.joystick_port)
    return f"# {spec.title}\n\n{begin}\n\n## Play\n\nFire switches a lamp and its neighbors. Put them all out.\n"


def listing(spec: LampSpec) -> dict[str, str]:
    return {"kind": "puzzle", "tags": "commodore-64, puzzle", "content": f"{spec.levels} boards"}
