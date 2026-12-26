"""Tidy my games → my library: adds the picked version of games from the last report, when a person asks for it.

The files are copied into the app's own folder, so the originals stay as they are and may be tidied away later. Only files that
the report names are read, and only while they are still the same as when they were scanned.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any

from sqlalchemy import select

from app.library.formats import platform_of
from app.models.db import Game, Media

from .assembly64 import Assembly64Error
from .imports import ImportError_
from .releases import fingerprint_all
from .tidy import CLOUD_ONLY, MAX_FILE, ZIP_SEP, archive_main, exact_key

log = logging.getLogger("c64.tidy-add")


class NotNow(Exception):
    pass


def read_again(shown: str, sha: str) -> tuple[str, bytes]:
    """One file of the report, also inside a zip → (name, contents). Refused when it is not the file that was scanned."""
    outer, inside, member = shown.partition(ZIP_SEP)
    path = Path(outer)
    try:
        if getattr(path.stat(), "st_file_attributes", 0) & CLOUD_ONLY:
            raise NotNow("It is only in the cloud, not on this PC.")
        if inside:
            with zipfile.ZipFile(path) as z, z.open(member) as fh:
                data = fh.read(MAX_FILE + 1)
            name = member.replace("\\", "/").rsplit("/", 1)[-1]
        else:
            with path.open("rb") as fh:
                data = fh.read(MAX_FILE + 1)
            name = path.name
    except NotNow:
        raise
    except Exception as exc:  # noqa: BLE001 - files and zips fail in many ways
        raise NotNow(f"{path.name} can't be read any more. Scan again.") from exc
    if hashlib.sha256(data).hexdigest() != sha:
        raise NotNow(f"{name} has changed since the scan. Scan again.")
    return name, data


def archive_of(game: dict[str, Any]) -> str | None:
    outer, inside, _ = game["versions"][0]["files"][0].partition(ZIP_SEP)
    return outer if inside else None


def stamp(r: dict[str, Any]) -> str:
    """Names one state of the report. An answer makes the report again and numbers its games anew, so the scan's time is not enough."""
    return r.get("revised") or r["at"]


class TidyAdd:
    def __init__(self, container) -> None:  # noqa: ANN001
        self.c = container
        self.state: dict[str, Any] = {"running": False, "done": 0, "total": 0, "added": [], "failed": [], "stopped": False}
        self._task: asyncio.Task | None = None
        self._stop = False

    # ------------------------------------------------------------ what is there already
    def _library(self) -> tuple[dict[str, set[int]], dict[str, int], dict[int, str]]:
        """File contents → titles that have them; titles written alike → title; names."""
        fingerprint_all(self.c.sf)
        by_sha: dict[str, set[int]] = defaultdict(set)
        with self.c.sf() as s:
            for gid, info in s.execute(select(Media.game_id, Media.info).where(Media.missing.is_(False))):
                if sha := (info or {}).get("sha256"):
                    by_sha[sha].add(gid)
            rows = s.execute(select(Game.id, Game.title, Game.format).order_by(Game.id.desc()))
            names = {gid: title for gid, title, fmt in rows if platform_of(fmt) == "c64"}
        return by_sha, {exact_key(t): gid for gid, t in names.items() if exact_key(t)}, names

    @staticmethod
    def _match(game: dict[str, Any], by_sha: dict[str, set[int]], by_title: dict[str, int]) -> tuple[int, str] | None:
        for v in game["versions"]:
            both = set.intersection(*(by_sha.get(x, set()) for x in v["sha"]))
            if both:
                return min(both), "same"
        gid = by_title.get(exact_key(game["title"]))
        return (gid, "title") if gid else None

    def plan(self) -> dict[str, Any]:
        """Which games of the report are in the library, and which are not. ``suggested`` is False for a game that comes from the
        same zip as the game the zip is named after: that is mostly another version of it, or an extra."""
        r = self.c.tidy.report()
        if r is None:
            return {"at": None, "scanAgain": False, "inLibrary": {}, "missing": []}
        if any("sha" not in v for g in r["games"] for v in g["versions"]):      # a report from before this existed
            return {"at": stamp(r), "scanAgain": True, "inLibrary": {}, "missing": []}
        by_sha, by_title, names = self._library()
        packed: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for g in r["games"]:
            if zip_path := archive_of(g):
                packed[zip_path].append(g)
        main = {path: archive_main(Path(path).name, games) for path, games in packed.items() if len(games) > 1}
        inside, missing = {}, []
        for g in r["games"]:
            if found := self._match(g, by_sha, by_title):
                inside[g["id"]] = {"gameId": found[0], "title": names.get(found[0], g["title"]), "how": found[1]}
                continue
            if g["state"] != "ready":
                continue
            zip_path, v = archive_of(g), g["versions"][0]
            first = main.get(zip_path or "")
            other = first is not None and first["id"] != g["id"]
            missing.append({"id": g["id"], "title": g["title"], "format": v["format"], "disks": v["disks"], "size": g["size"],
                            "from": Path(zip_path or v["files"][0]).name, "suggested": not other,
                            "why": f"In the same zip as {first['title']}: probably another version of it, or an extra."
                            if other else None})
        return {"at": stamp(r), "scanAgain": False, "inLibrary": inside, "missing": missing}

    # ------------------------------------------------------------ adding
    def start(self, at: str, ids: list[int]) -> dict[str, Any]:
        r = self.c.tidy.report()
        if self.state["running"]:
            raise NotNow("Games are being added already.")
        if self.c.tidy.state["running"]:
            raise NotNow("Wait until the scan is done.")
        if r is None or stamp(r) != at:
            raise NotNow("There is a newer scan. Look at the list again.")
        by_id = {g["id"]: g for g in r["games"]}
        games = [by_id[i] for i in dict.fromkeys(ids) if i in by_id]
        if len(games) != len(set(ids)) or any("sha" not in g["versions"][0] for g in games):
            raise NotNow("Scan again first.")
        self._stop = False
        self.state = {"running": True, "done": 0, "total": len(games), "added": [], "failed": [], "stopped": False}
        self._task = asyncio.create_task(self._run(games), name="tidy-add")
        return self.state

    def cancel(self) -> None:
        self._stop = True

    async def stop(self) -> None:                       # the console is closing
        self._stop = True
        if self._task:
            await asyncio.wait({self._task}, timeout=5)

    async def _run(self, games: list[dict[str, Any]]) -> None:
        st = self.state
        try:
            by_sha, _, _ = await asyncio.to_thread(self._library)
            for g in games:
                if self._stop:
                    st["stopped"] = True
                    break
                try:
                    gid = await self._one(g, by_sha)
                    st["added"].append({"id": g["id"], "title": g["title"], "gameId": gid})
                except (NotNow, ImportError_, Assembly64Error) as exc:
                    st["failed"].append({"id": g["id"], "title": g["title"], "why": str(exc)})
                except OSError as exc:
                    st["failed"].append({"id": g["id"], "title": g["title"],
                                         "why": f"It could not be saved ({exc.strerror or type(exc).__name__})."})
                except Exception as exc:  # noqa: BLE001 - one game must not stop the others
                    log.exception("tidy: adding a game failed")
                    st["failed"].append({"id": g["id"], "title": g["title"],
                                         "why": f"It could not be added ({type(exc).__name__})."})
                st["done"] += 1
        finally:
            st["running"] = False
        for x in st["added"]:                           # after the games are there: a picture is optional
            if self._stop or self.c.imports.cover_hook is None:
                break
            try:
                await self.c.imports.cover_hook(x["gameId"])
            except Exception as exc:  # noqa: BLE001
                log.info("cover art for an added game failed: %s", exc)

    async def _one(self, g: dict[str, Any], by_sha: dict[str, set[int]]) -> int:
        v = g["versions"][0]
        there = set.intersection(*(by_sha.get(x, set()) for x in v["sha"]))
        if there:
            return min(there)
        files = []
        for shown, sha in zip(v["files"], v["sha"], strict=True):
            files.append(await asyncio.to_thread(read_again, shown, sha))
        gid = await self.c.imports.add_files(files, g["title"], "folder")
        for sha in v["sha"]:
            by_sha.setdefault(sha, set()).add(gid)
        return gid


def attach(container) -> TidyAdd:  # noqa: ANN001
    return TidyAdd(container)
