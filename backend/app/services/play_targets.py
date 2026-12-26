"""Where a game can run. Every place is a ``PlayTarget``, and every start by a person, a command or an agent goes through one.

  c64u           the C64 Ultimate (starts through services/launcher.py)
  browser-c64    the C64 emulator in the browser
  browser-amiga  the Amiga emulator in the browser

A target answers three things: can it run this game (``why_not``), is it ready now (``state``), and start it (``start``).
The browser targets start nothing here: they name the page that does. They never need the C64, so they work when it is off.
A new kind of machine is one more class in ``PlayTargets``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.library.formats import AMIGA_FORMATS, EMULATOR_FORMATS, FITS, platform_of
from app.library.repository import LibraryRepository
from app.models.db import Game

from .launcher import LaunchError, LaunchJob, pick_media

BROWSER_HINT = "You can use Play in browser instead."


class TargetNotReady(LaunchError):
    """The place can run the game, but not now. Nothing was sent."""


@dataclass(frozen=True)
class State:
    ready: str = "yes"      # yes | setup: a one-time download comes first, on the page that opens | no
    message: str = ""


@dataclass(frozen=True)
class Started:
    target: str
    job: LaunchJob | None = None    # a start that runs on a machine
    open: str | None = None         # the page of this app that plays the game


class PlayTarget(ABC):
    id: str
    name: str

    @abstractmethod
    def why_not(self, game: Game, disk: int | None = None) -> str | None:
        """Why this game can't run here, in words for the person. None: it can."""

    @abstractmethod
    def state(self) -> State: ...

    @abstractmethod
    async def start(self, game_id: int, *, disk: int | None = None, source: str = "api", **how: Any) -> Started: ...

    async def insert_disk(self, number: int, source: str = "api", **how: Any) -> dict[str, Any]:
        """Another disk for the running game, without a restart."""
        raise LaunchError("Change the disk in the game's own window: the list of disks is at the top.")


class C64Ultimate(PlayTarget):
    id, name = "c64u", "C64 Ultimate"

    def __init__(self, container) -> None:  # noqa: ANN001
        self.c = container

    def why_not(self, game: Game, disk: int | None = None) -> str | None:
        try:
            media = pick_media(game, disk)
        except LaunchError as exc:
            return str(exc)
        own_way = game.preferred_launch and game.preferred_launch != "auto"
        if media.format not in FITS["c64u"] and not own_way:
            return f"The C64 Ultimate can't start {media.format.upper()} files over the network."
        return None

    def state(self) -> State:
        problem = self.c.device.problem
        return State("no", problem) if problem else State()

    def need(self, hint: str = "") -> None:
        if problem := self.c.device.problem:
            raise TargetNotReady(f"{problem} {hint}".strip())

    async def start(self, game_id: int, *, disk: int | None = None, source: str = "api", **how: Any) -> Started:
        with self.c.sf() as s:
            game = LibraryRepository(s).get(game_id)
            elsewhere = any(t.why_not(game) is None for t in self.c.targets.browsers) if game else False
            why = self.why_not(game, disk) if game else None
        hint = BROWSER_HINT if elsewhere else ""
        if why:                                         # true whether the C64 is on or off, so it is said first
            raise LaunchError(why if "Play in browser" in why else f"{why} {hint}".strip())
        self.need(hint)
        return Started(self.id, job=await self.c.launcher.launch(game_id, disk=disk, source=source, **how))

    async def insert_disk(self, number: int, source: str = "api", **how: Any) -> dict[str, Any]:
        self.need()
        return await self.c.launcher.mount_disk(number, source, **how)


class Browser(PlayTarget):
    formats: set[str] = set()
    other = ""

    def __init__(self, container) -> None:  # noqa: ANN001
        self.c = container

    def why_not(self, game: Game, disk: int | None = None) -> str | None:
        here = [m for m in game.media if m.storage == "local" and not m.missing]
        if not here:
            return f"The app has no file of {game.title} on this computer."
        mine = [m for m in here if m.format.lower() in self.formats]
        if game.category == "music" or not mine:
            return f"The {self.name} can't play {here[0].format.upper()} files." if not mine else "Music does not play here."
        if not any(Path(m.path).is_file() for m in mine):
            return f"The file of {game.title} is not where it was. Scan the library again."
        return None

    async def start(self, game_id: int, *, disk: int | None = None, source: str = "api", **how: Any) -> Started:
        with self.c.sf() as s:
            game = LibraryRepository(s).get(game_id)
            if game is None:
                raise LaunchError(f"game {game_id} not found")
            if why := self.why_not(game, disk):
                raise LaunchError(why)
        return Started(self.id, open=f"/emulate/{game_id}")


class BrowserC64(Browser):
    id, name, formats = "browser-c64", "C64 emulator in the browser", EMULATOR_FORMATS

    def state(self) -> State:
        s = self.c.browser_play.status()
        return State() if s["included"] or s["added"] else State("setup", "The emulator needs a one-time download first.")


class BrowserAmiga(Browser):
    id, name, formats = "browser-amiga", "Amiga emulator in the browser", AMIGA_FORMATS

    def state(self) -> State:
        return State() if self.c.amiga_play.added else State("setup", "The emulator needs a one-time download first.")


class PlayTargets:
    def __init__(self, container) -> None:  # noqa: ANN001
        self.c64u = C64Ultimate(container)
        self.browsers: list[Browser] = [BrowserC64(container), BrowserAmiga(container)]

    def browser_for(self, game: Game) -> Browser:
        amiga = platform_of(game.format) == "amiga"
        return next(t for t in self.browsers if (t.id == "browser-amiga") == amiga)

    def for_game(self, game: Game) -> dict[str, Any]:
        """Each place with an honest answer, and the one to offer first: the C64 when it can start the game now."""
        out = []
        for t in (self.c64u, self.browser_for(game)):
            why, state = t.why_not(game), t.state()
            out.append({"id": t.id, "name": t.name, "runs": why is None, "ready": state.ready if why is None else "no",
                        "message": why or state.message})
        able = [t for t in out if t["ready"] != "no"]
        return {"targets": out, "best": able[0]["id"] if able else None}
