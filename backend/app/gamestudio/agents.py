"""The agents of the studio: who does which step, with which limits. An agent here is a named step with a contract, not
a free-running model. Only the design agent may ask a model, and only for a design that is checked field by field.

Rules that hold for all: a time limit, a number of tries, a cost limit, a record of each run, a switch for each agent and
one for all, and no agent may start another one.
"""

from __future__ import annotations

import asyncio
import contextvars
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    does: str
    takes: str
    gives: str
    tools: tuple[str, ...]
    seconds: int
    tries: int = 1
    usd: float = 0.0  # most money for one run
    approval: str = ""  # what a person has to say yes to
    version: str = "1.0.0"
    ready: bool = True  # False: described in the plan, not built


AGENTS = {
    a.id: a
    for a in (
        Agent(
            "design",
            "Game design",
            "Turns a sentence into a design, and a wish into a changed design",
            "text, GameSpec",
            "GameSpec, notes",
            ("rules", "model (only when allowed)"),
            200,
            1,
            0.25,
            "The design, before it is built",
        ),
        Agent(
            "programming",
            "Programming, art and sound",
            "Turns the design into source with an engine from the registry",
            "GameSpec",
            "6502 source",
            ("engine registry", "asset maker", "composer"),
            30,
        ),
        Agent(
            "build",
            "Build",
            "Assembles twice, compares, makes the disk image and the record of origin",
            "6502 source",
            "PRG, D64, provenance",
            ("assembler",),
            60,
        ),
        Agent(
            "qa",
            "Rules test",
            "Plays the game without an emulator and measures the time for each picture",
            "PRG",
            "test report",
            ("logic check",),
            180,
        ),
        Agent(
            "emulator",
            "Emulator test",
            "Starts the build in VICE, moves, fires, pauses, takes pictures",
            "PRG",
            "test report, pictures",
            ("VICE core",),
            280,  # a long adventure is played to its end; other games take about a minute
            2,
        ),
        Agent(
            "hardware",
            "Hardware test",
            "Sends the build to the C64 and reads the game's own report from its memory",
            "PRG",
            "hardware report",
            ("Ultimate REST: run_prg, readmem",),
            60,
            1,
            0.0,
            "Each start on the C64",
        ),
        Agent(
            "publishing",
            "Release package",
            "Makes the package and a draft for the store page",
            "build, evidence",
            "ZIP",
            ("files",),
            60,
            1,
            0.0,
            "The release; publishing is always done by a person",
        ),
        Agent("market", "Market research", "Looks for genres that are missing", "", "", (), 0, ready=False),
        Agent("revenue", "Revenue", "Reads sales and costs", "", "", (), 0, ready=False),
        Agent("improvement", "Improvement", "Finds defects that come back", "", "", (), 0, ready=False),
    )
}


class AgentStopped(RuntimeError):
    """The agent is switched off, or was started by another one."""


_inside: contextvars.ContextVar[str | None] = contextvars.ContextVar("studio_agent", default=None)


class Runner:
    def __init__(self, folder: Callable[[], Path]):
        self._folder = folder
        self._tasks: dict[int, asyncio.Task] = {}
        self._last: dict[str, dict[str, Any]] = {}

    @property
    def _file(self) -> Path:
        return self._folder() / "control.json"

    def control(self) -> dict[str, Any]:
        if not self._file.exists():
            return {"stopped": False, "off": []}
        try:
            d = json.loads(self._file.read_text(encoding="utf-8"))
            return {"stopped": bool(d["stopped"]), "off": [a for a in d["off"] if a in AGENTS]}
        except (OSError, ValueError, KeyError, TypeError):
            return {"stopped": True, "off": []}  # a damaged switch counts as pulled

    def set_control(self, stopped: bool | None = None, agent: str | None = None, on: bool = True) -> dict[str, Any]:
        d = self.control()
        if stopped is not None:
            d["stopped"] = stopped
        if agent is not None:
            if agent not in AGENTS:
                raise ValueError("There is no such agent.")
            d["off"] = sorted({*d["off"], agent} if not on else set(d["off"]) - {agent})
        self._file.parent.mkdir(parents=True, exist_ok=True)
        part = self._file.with_suffix(".part")
        part.write_text(json.dumps(d), encoding="utf-8")
        part.replace(self._file)
        if d["stopped"]:
            for t in list(self._tasks.values()):
                t.cancel()
        return d

    def _allowed(self, agent: Agent) -> None:
        d = self.control()
        if d["stopped"]:
            raise AgentStopped("All agents are stopped. Switch them on again in the Game Studio.")
        if agent.id in d["off"]:
            raise AgentStopped(f"The agent “{agent.name}” is switched off.")
        if not agent.ready:
            raise AgentStopped(f"The agent “{agent.name}” is not built yet.")

    def check(self, ident: str) -> None:
        """Refuses early, before anything is prepared for a step that may not run."""
        self._allowed(AGENTS[ident])

    def describe(self) -> dict[str, Any]:
        d = self.control()
        return {
            "stopped": d["stopped"],
            "agents": [
                {
                    **asdict(a),
                    "on": a.id not in d["off"],
                    "last": self._last.get(a.id),
                    "health": "not built"
                    if not a.ready
                    else "off"
                    if d["stopped"] or a.id in d["off"]
                    else "failing"
                    if (self._last.get(a.id) or {}).get("state") in ("failed", "timed out")
                    else "ready",
                }
                for a in AGENTS.values()
            ],
        }

    async def run(self, ident: str, work: Callable[[], Awaitable[Any]], record: Callable[[dict[str, Any]], None]) -> Any:
        """Runs one step inside its limits. ``record`` gets one entry for the run, also when it fails."""
        agent = AGENTS[ident]
        if _inside.get():
            raise AgentStopped("An agent can't start another agent.")
        self._allowed(agent)
        entry: dict[str, Any] = {
            "agent": ident,
            "version": agent.version,
            "at": datetime.now(UTC).isoformat(timespec="seconds"),
            "tries": 0,
        }
        began = time.perf_counter()

        async def inside() -> Any:
            _inside.set(ident)
            return await work()

        try:
            while True:
                entry["tries"] += 1
                task = asyncio.create_task(inside())
                self._tasks[id(task)] = task
                try:
                    out = await asyncio.wait_for(asyncio.shield(task), agent.seconds)
                    entry["state"] = "done"
                    entry.pop("why", None)
                    return out
                except TimeoutError:
                    entry.update(state="timed out", why=f"It took longer than {agent.seconds} seconds.")
                    raise AgentStopped(f"{agent.name}: {entry['why']}") from None
                except asyncio.CancelledError:
                    entry.update(state="stopped", why="It was stopped.")
                    if task.cancelled() and self.control()["stopped"]:
                        raise AgentStopped(f"{agent.name} was stopped.") from None
                    raise
                except Exception as exc:
                    entry.update(state="failed", why=str(exc)[:300])
                    # a wrong input stays wrong; only trouble around it is worth another try
                    if entry["tries"] >= agent.tries or isinstance(exc, ValueError):
                        raise
                    self._allowed(agent)
                finally:
                    if not task.done():
                        task.cancel()
                    self._tasks.pop(id(task), None)
        finally:
            entry["seconds"] = round(time.perf_counter() - began, 2)
            self._last[ident] = entry
            record(entry)
