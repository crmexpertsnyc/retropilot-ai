"""✍ Proposals: what a model suggests for a game that is more than numbers, for a person to look at.

A proposal is a file beside the game, ``ai/<id>.json``. The game itself changes only when a person accepts it, as one new version
that can be taken back like any other. So a wrong answer, a stopped job or a newer version of the game never costs any work.

An engine takes part by giving a ``writer`` (see ``engines/adventure/writer.py``). This module knows nothing about its games."""

from __future__ import annotations

import asyncio
import json
import re
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from app.ai import costs
from app.gamestudio.agents import AgentStopped
from app.gamestudio.engines import studio

from .ai_json import UnusableReply, ask_json
from .ask import AskError
from .storage import StorageError

if TYPE_CHECKING:
    from app.gamestudio.spec import GameSpec

    from .gamestudio import GameStudio

TOKENS = 5000  # most tokens of one answer
KEEP = 20  # proposals of one game
MOST_CALLS = 24  # questions of one job, repairs too
OPEN = ("outlined", "question", "ready")  # waits for the person
KINDS = ("auto", "outline", "whole", "draft", "change", "explain")


def _now() -> str:
    """Finer than a second: two proposals can begin in the same one, and the newest is shown first."""
    return datetime.now(UTC).isoformat(timespec="microseconds")


class Proposals:
    def __init__(self, games: GameStudio):
        self.g = games
        self._tasks: dict[str, asyncio.Task] = {}  # by the id of the proposal

    @staticmethod
    def writer(spec: GameSpec) -> Any:
        return getattr(studio(spec), "writer", None)

    def allowed(self, spent: float) -> None:
        """Whether a job may begin at all: a model, the permission, some money, and agents that are switched on."""
        self.g.agents.check("design")
        self.g.may_ask(spent, 30_000, TOKENS)

    # -------------------------------------------------------------- files
    def _folder(self, pid: str) -> Path:
        return self.g._folder(pid) / "ai"

    def _save(self, pid: str, p: dict[str, Any]) -> None:
        folder = self._folder(pid)
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / f"{p['id']}.part"
        part.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
        part.replace(folder / f"{p['id']}.json")
        for old in sorted(folder.glob("*.json"), key=lambda f: f.stat().st_mtime)[:-KEEP]:
            old.unlink(missing_ok=True)

    def _read(self, pid: str, ident: str) -> dict[str, Any]:
        if not re.fullmatch(r"[a-f0-9]{8}", ident):
            raise StorageError("There is no such proposal.")
        working = ident in self._tasks  # before the file is read: a job writes its end first and then leaves this list
        try:
            p = json.loads((self._folder(pid) / f"{ident}.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise StorageError("There is no such proposal.") from None
        if p["state"] == "working" and not working:
            p |= {"state": "stopped", "why": "RetroPilot was restarted while it worked."}
        return p

    def one(self, pid: str, ident: str) -> dict[str, Any]:
        d = self.g._load(pid)
        p = self._read(pid, ident)
        return {**p, "stale": p["state"] in OPEN and p["base"] != d["version"]}

    def all(self, pid: str) -> list[dict[str, Any]]:
        """The newest first, without their content."""
        self.g._load(pid)
        out = []
        for f in self._folder(pid).glob("*.json"):
            try:
                p = self._read(pid, f.stem)
            except StorageError:
                continue
            out.append({k: p[k] for k in ("id", "at", "kind", "state", "text", "base", "usd")})
        return sorted(out, key=lambda p: p["at"], reverse=True)

    # -------------------------------------------------------------- a job
    def start(
        self, pid: str, text: str, kind: str = "auto", outline: dict[str, Any] | None = None, after: str = ""
    ) -> dict[str, Any]:
        """Begins a job and comes back at once. ``draft`` needs the plan, ``after`` is a proposal that asked something."""
        d = self.g._load(pid)
        spec = self.g._spec(d)
        if (w := self.writer(spec)) is None:
            raise StorageError("This kind of game has no such part.")
        if kind not in KINDS:
            raise StorageError("There is no such job.")
        if any(p["state"] == "working" for p in self.all(pid)):
            raise StorageError("The AI is still working on this game. Wait for it, or stop it first.")
        before: list[dict[str, str]] = []
        if after:
            asked = self._read(pid, after)
            before = [*asked["before"], {"text": asked["text"], "question": asked.get("question") or ""}][-4:]
        if kind == "auto":
            kind = "explain" if w.is_question(text) else "change"
        if kind == "draft":
            try:
                outline = w.planned(outline or {})
            except w.Wrong as exc:
                raise StorageError(f"The outline does not fit yet: {'; '.join(exc.problems[:4])}") from None
        self.allowed(d["usd"])
        about = self.g.c.ask.provider.describe()
        p: dict[str, Any] = {
            "id": secrets.token_hex(4),
            "at": _now(),
            "kind": kind,
            "state": "working",
            "text": text,
            "before": before,
            "base": d["version"],
            "by": {k: about[k] for k in ("provider", "model", "local")},
            "steps": [],
            "usd": 0.0,
            "notes": [],
            "why": "",
        }
        if outline:
            p["outline"] = outline
        self._save(pid, p)
        task = asyncio.create_task(self._work(pid, p, spec, w))
        self._tasks[p["id"]] = task
        task.add_done_callback(lambda _: self._tasks.pop(p["id"], None))
        if after:
            self._close(pid, after, "answered")
        return self.one(pid, p["id"])

    async def _work(self, pid: str, p: dict[str, Any], spec: GameSpec, w: Any) -> None:
        async def ask(system: str, user: str, what: str) -> dict[str, Any]:
            return await self._ask(pid, p, w, system, user, what)

        async def told(new: GameSpec, notes: list[str]) -> None:
            """The draft so far. It stays when the job stops here."""
            p.update(design=new.model_dump(), notes=notes)
            self._save(pid, p)

        try:
            if p["kind"] in ("outline", "whole"):
                p["outline"], p["notes"] = await w.plan(ask, p["text"])
                p["state"] = "outlined"
                self._save(pid, p)
            if p["kind"] in ("whole", "draft"):
                p["state"] = "working"
                smaller = p["notes"] or p["outline"]["smaller"]
                new, notes = await w.draft(ask, p["outline"], told)
                p.update(design=new.model_dump(), notes=[*smaller, *notes])
                p["effect"] = await asyncio.to_thread(w.effect, spec, new)
                p["state"] = "ready"
            elif p["kind"] == "explain":
                p["answer"] = await w.explain(ask, spec, p["text"])
                p["state"] = "answered"
            elif p["kind"] == "change":
                out = await w.revise(ask, spec, p["text"], p["before"])
                p.update(out)
                if "question" in out:
                    p["state"] = "question"
                elif not out["ops"]:
                    p["state"] = "answered"
                else:
                    await asyncio.to_thread(self._describe, p, spec, w)
                    p["state"] = "ready"
        except asyncio.CancelledError:
            p.update(state="stopped", why="It was stopped. The game was not changed.")
        except AgentStopped as exc:
            p.update(state="stopped", why=str(exc))
        except (AskError, StorageError, w.NotUsable, w.Wrong) as exc:
            p.update(state="failed", why=str(exc)[:500])
        except Exception as exc:  # noqa: BLE001 - a job must never stay "working"
            p.update(state="failed", why=f"Something went wrong here: {type(exc).__name__}")
        self._save(pid, p)

    @staticmethod
    def _describe(p: dict[str, Any], spec: GameSpec, w: Any) -> None:
        p["changes"] = w.cards(spec, p["ops"])
        p["effect"] = w.effect(spec, w.made(spec, p["ops"]))

    async def _ask(self, pid: str, p: dict[str, Any], w: Any, system: str, user: str, what: str) -> dict[str, Any]:
        """One question, as one run of the design agent: with its time limit, the spending limit and a line in the record."""
        if len(p["steps"]) >= MOST_CALLS:
            raise StorageError("The AI needed too many tries. Make the wish smaller.")
        self.g.may_ask(self.g._load(pid)["usd"], len(system + user), TOKENS)
        step = {"at": _now(), "what": what, "state": "working"}
        p["steps"].append(step)
        self._save(pid, p)
        spent: list[costs.Meter] = []
        runs: list[dict[str, Any]] = []

        async def work() -> dict[str, Any]:
            with costs.meter() as m:
                spent.append(m)
                data, _ = await ask_json(self.g.c.ask, system, user, max_tokens=TOKENS, timeout=170, what=what)
                return data

        try:
            data = await self.g.agents.run("design", work, runs.append)
            step["state"] = "done"
            return data
        except UnusableReply as exc:
            step["state"] = "not usable"
            raise w.BadReply(str(exc)) from None
        except BaseException as exc:
            step["state"] = "failed" if isinstance(exc, AskError) else "stopped"
            raise
        finally:
            usd = sum((m.to_dict() or {}).get("usd", 0.0) for m in spent)
            p["usd"] = round(p["usd"] + usd, 6)
            self._save(pid, p)
            async with self.g._locks[pid]:  # money that was spent counts, whatever became of the answer
                d = self.g._load(pid)
                d["usd"] += usd
                d["runs"] = [*d["runs"], *({**r, "version": d["version"], "what": what} for r in runs)][-300:]
                self.g._store(d)

    async def stop(self, pid: str, ident: str) -> dict[str, Any]:
        self._read(pid, ident)
        if task := self._tasks.get(ident):
            task.cancel()
            await asyncio.wait([task], timeout=5)
        return self.one(pid, ident)

    # -------------------------------------------------------------- the person decides
    def _close(self, pid: str, ident: str, state: str) -> dict[str, Any]:
        p = self._read(pid, ident)
        if p["state"] == "working":
            raise StorageError("The AI is still working on this.")
        p["state"] = state
        self._save(pid, p)
        return p

    def reject(self, pid: str, ident: str) -> dict[str, Any]:
        self._close(pid, ident, "rejected")
        return self.one(pid, ident)

    def _result(self, p: dict[str, Any], spec: GameSpec, pick: list[int] | None) -> GameSpec:
        """The design with the chosen changes. """
        w = self.writer(spec)
        if "ops" in p:
            try:
                return w.made(spec, w.chosen(p["ops"], w.needs(spec, p["ops"]), pick))
            except w.Wrong as exc:
                raise StorageError(f"These changes don't fit together: {'; '.join(exc.problems[:4])}") from None
        if "design" not in p:
            raise StorageError("There is nothing to accept here.")
        return self.g._with(spec, w.adopted(spec, p["design"]))

    async def look(self, pid: str, ident: str, pick: list[int] | None) -> dict[str, Any]:
        """What some of the changes would do, and the game with them, for trying it. Nothing is stored."""
        d, p = self.g._load(pid), self._read(pid, ident)
        base = self.g._spec(d, p["base"])
        new = self._result(p, base, pick)
        return {"effect": await asyncio.to_thread(self.writer(base).effect, base, new), "design": new.model_dump()}

    async def accept(self, pid: str, ident: str, pick: list[int] | None) -> dict[str, Any]:
        """The chosen changes as one new version. When the game has a newer version, nothing is overwritten."""
        from .gamestudio import _differences  # noqa: PLC0415 - that module begins with this one

        async with self.g._locks[pid]:
            d, p = self.g._load(pid), self._read(pid, ident)
            if p["state"] not in ("ready", "stopped", "failed"):
                raise StorageError("There is nothing to accept here.")
            if p["base"] != d["version"]:
                raise StorageError(
                    f"This proposal was made for version {p['base']}, and the game is version {d['version']} now. Nothing was "
                    "overwritten. Fit the proposal to the new version first."
                )
            old = self.g._spec(d)
            new = self._result(p, old, pick)
            if bad := getattr(studio(new), "problems", lambda _: [])(new):
                raise StorageError(f"The game can't be built with this: {bad[0]}")
            if new != old:
                self.g._add(d, new, p["text"], _differences(old, new), "ai")
                self.g._store(d)
            p |= {"state": "accepted", "version": d["version"]}
            self._save(pid, p)
            return self.g.get(pid)

    async def fit(self, pid: str, ident: str) -> dict[str, Any]:
        """The same changes for the newest version, without asking a model. What was changed by hand meanwhile stays."""
        async with self.g._locks[pid]:
            d, p = self.g._load(pid), self._read(pid, ident)
            old, now = self.g._spec(d, p["base"]), self.g._spec(d)
            w = self.writer(now)
            if p["state"] != "ready":
                raise StorageError("There is nothing to fit here.")
            if "ops" not in p:  # a whole draft replaces the story; the person sees again what it would do
                new = {**p, "base": d["version"], "effect": await asyncio.to_thread(w.effect, now, self._result(p, now, None))}
                self._save(pid, new)
                return self.one(pid, ident)
            ops, conflicts = w.rebased(old, now, p["ops"])
            if not ops:
                raise StorageError(f"Nothing of this proposal fits the newer version: {'; '.join(conflicts[:4])}")
            new = {
                **p,
                "id": secrets.token_hex(4),
                "at": _now(),
                "base": d["version"],
                "ops": ops,
                "notes": [],
                "steps": [],
                "usd": 0.0,
            }
            new["notes"] = [f"Left out: {c}." for c in conflicts]
            try:
                await asyncio.to_thread(self._describe, new, now, w)
            except w.Wrong as exc:
                raise StorageError(f"The changes don't fit the newer version: {'; '.join(exc.problems[:3])}") from None
            self._save(pid, new)  # the first one stays as it was, to compare
            return self.one(pid, new["id"])


__all__ = ["Proposals"]
