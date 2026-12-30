"""🌐 Puts a finished browser game on the web, in the owner's own account on Vercel or itch.io, each time only on a person's word.

Vercel is asked directly. itch.io takes uploads only from its own tool, butler; that is used when it is installed, or fetched once
from itch.io. Keys are settings like other secrets: they never reach the page, a log, a project or a command line."""

from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, Any

import httpx

from app import net

from .storage import StorageError

if TYPE_CHECKING:
    from app.config import Settings

log = logging.getLogger("c64.webpublish")
VERCEL = "https://api.vercel.com"
BUTLER = "https://broth.itch.zone/butler/{}/LATEST/archive/default"
MOST_ZIP = 80_000_000
CHANNEL = "html5"


class WebPublish:
    def __init__(self, settings: Callable[[], Settings]):
        self._settings = settings
        self._lock = asyncio.Lock()
        self.transport: httpx.AsyncBaseTransport | None = None  # tests answer here
        self.wait = 2.0

    # -------------------------------------------------------------- what is where
    @property
    def _folder(self) -> Path:
        return self._settings().data_path / "gamestudio" / "web"

    def _known(self) -> dict[str, Any]:
        try:
            return json.loads((self._folder / "published.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"vercel": {}, "games": {}}

    def _remember(self, d: dict[str, Any]) -> None:
        self._folder.mkdir(parents=True, exist_ok=True)
        part = self._folder / "published.part"
        part.write_text(json.dumps(d, indent=1), encoding="utf-8")
        part.replace(self._folder / "published.json")

    def places(self) -> dict[str, Any]:
        s = self._settings()
        return {"itch": bool(s.ITCH_API_KEY), "vercel": bool(s.VERCEL_TOKEN), "games": self._known()["games"]}

    async def publish(self, place: str, game: str, target: str, page: str) -> dict[str, Any]:
        if '<script id="game"' not in page or not page.lstrip().lower().startswith("<!doctype html"):
            raise StorageError("This is not a game made here.")
        if net.offline():
            raise StorageError(net.MESSAGE)
        async with self._lock:
            done = await (self._vercel(target.strip(), page) if place == "vercel" else self._itch(target.strip(), page))
            done |= {"target": target.strip(), "at": datetime.now(UTC).isoformat(timespec="seconds")}
            d = self._known()
            d["games"].setdefault(game, {})[place] = done
            self._remember(d)
        return done

    def _http(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=60, transport=self.transport)

    # -------------------------------------------------------------- Vercel
    async def _vercel(self, name: str, page: str) -> dict[str, Any]:
        token = self._settings().VERCEL_TOKEN
        if not token:
            raise StorageError("Enter a Vercel token first.")
        if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,50}[a-z0-9])?", name) or "---" in name:
            raise StorageError("The name for Vercel has small letters, digits and single dashes, like my-game.")
        async with self._http() as http:

            async def ask(method: str, path: str, body: dict[str, Any] | None = None) -> httpx.Response:
                try:
                    r = await http.request(method, VERCEL + path, json=body, headers={"Authorization": f"Bearer {token}"})
                except httpx.HTTPError as exc:
                    raise StorageError(f"Vercel could not be reached ({net.why(exc)}). Try again later.") from None
                if r.status_code in (401, 403):
                    raise StorageError("Vercel refused the token. Make a new one there and enter it here.")
                return r

            def good(r: httpx.Response) -> dict[str, Any]:
                try:
                    d = r.json()
                except ValueError:
                    d = {}
                if r.status_code >= 400 or not isinstance(d, dict):
                    why = (d.get("error") or {}).get("message", "") if isinstance(d, dict) else ""
                    raise StorageError(f"Vercel answered with an error ({r.status_code}). {str(why)[:200]}".strip())
                return d

            known = self._known()
            project = known["vercel"].get(name)
            if project and (await ask("GET", f"/v9/projects/{project}")).status_code == 404:
                project = None  # it was deleted there
            if not project:
                r = await ask("POST", "/v11/projects", {"name": name, "framework": None, "ssoProtection": None})
                if r.status_code == 409:
                    raise StorageError(
                        f"Your Vercel account already has a project “{name}” that was not made here. Take another name."
                    )
                project = good(r)["id"]
                known["vercel"][name] = project
                self._remember(known)
            file = {"file": "index.html", "data": base64.b64encode(page.encode()).decode(), "encoding": "base64"}
            made = {
                "name": name,
                "project": project,
                "target": "production",
                "files": [file],
                "projectSettings": {"framework": None},
            }
            d = good(await ask("POST", "/v13/deployments", made))
            for _ in range(60):
                state = d.get("readyState")
                if state == "READY":
                    break
                if state in ("ERROR", "CANCELED"):
                    raise StorageError("Vercel could not finish it. Its page for this project says why.")
                await asyncio.sleep(self.wait)
                d = good(await ask("GET", f"/v13/deployments/{d['id']}"))
            else:
                raise StorageError("Vercel is still working on it. Look at the project there in a few minutes.")
        hosts = sorted((a for a in d.get("alias") or [] if isinstance(a, str)), key=len) or [d.get("url") or ""]
        if not re.fullmatch(r"[a-zA-Z0-9.-]+", hosts[0]):
            raise StorageError("The game is on Vercel, but its address was not in the answer. Look at the project there.")
        return {"url": f"https://{hosts[0]}/", "note": ""}

    # -------------------------------------------------------------- itch.io
    async def _butler(self) -> str:
        if found := shutil.which("butler"):
            return found
        name = "butler.exe" if sys.platform == "win32" else "butler"
        here = self._folder / "butler" / name
        if here.exists():
            return str(here)
        kind = {"win32": "windows", "darwin": "darwin"}.get(sys.platform, "linux")
        if platform.machine().lower() not in ("amd64", "x86_64") and kind != "darwin":
            raise StorageError("itch.io has no upload tool for this kind of computer. Upload the zip on itch.io by hand.")
        try:
            async with self._http() as http:
                r = await http.get(BUTLER.format(f"{kind}-amd64"), follow_redirects=True)
                r.raise_for_status()
            if r.url.scheme != "https" or len(r.content) > MOST_ZIP:
                raise ValueError("unexpected")
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                files = [i for i in z.infolist() if not i.is_dir()]
                if name not in [Path(i.filename).name for i in files] or sum(i.file_size for i in files) > 4 * MOST_ZIP:
                    raise ValueError("unexpected")
                part = Path(tempfile.mkdtemp(prefix="butler-", dir=self._made()))
                for i in files:  # by name only, so nothing can land in another folder
                    (part / Path(i.filename.replace("\\", "/")).name).write_bytes(z.read(i))
        except (httpx.HTTPError, ValueError, zipfile.BadZipFile, OSError) as exc:
            log.info("butler: %s", type(exc).__name__)
            raise StorageError(
                "itch.io's upload tool (butler) could not be fetched. Try again later, install it yourself, "
                "or upload the zip on itch.io by hand."
            ) from None
        (part / name).chmod(0o755)
        shutil.rmtree(here.parent, ignore_errors=True)
        part.replace(here.parent)
        return str(here)

    def _made(self) -> Path:
        self._folder.mkdir(parents=True, exist_ok=True)
        return self._folder

    async def _itch(self, target: str, page: str) -> dict[str, Any]:
        key = self._settings().ITCH_API_KEY
        if not key:
            raise StorageError("Enter an itch.io key first.")
        if m := re.fullmatch(r"(?:https?://)?([a-z0-9_-]+)\.itch\.io/([a-z0-9_-]+)/?", target.lower()):
            target = f"{m[1]}/{m[2]}"
        if not re.fullmatch(r"[a-z0-9_][a-z0-9_-]*/[a-z0-9_][a-z0-9_-]*", target):
            raise StorageError("Write the address of your page on itch.io, like yourname.itch.io/my-game.")
        tool = await self._butler()
        with tempfile.TemporaryDirectory(prefix="itch-") as folder:
            (Path(folder) / "index.html").write_text(page, encoding="utf-8")
            env = {**os.environ, "BUTLER_API_KEY": key}  # not on the command line, where other programs could read it
            quiet = {"creationflags": 0x08000000} if sys.platform == "win32" else {}
            args = [tool, "push", folder, f"{target}:{CHANNEL}"]
            work = partial(subprocess.run, args, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=300, **quiet)
            try:  # in a thread: not every event loop on Windows can start programs
                run = await asyncio.to_thread(work)
            except subprocess.TimeoutExpired:
                raise StorageError("The upload to itch.io took too long and was stopped.") from None
            except OSError:
                raise StorageError("itch.io's upload tool (butler) does not start on this computer.") from None
        if run.returncode:
            text = (run.stdout + run.stderr).decode("utf-8", "replace").replace(key, "•••")
            said = re.sub(r"\x1b\[[0-9;]*m", "", text).strip().splitlines()
            why = " ".join(x.strip() for x in said[-3:])[:300]
            raise StorageError(f"itch.io did not take it. Does the page {target} exist, and is the key right? It said: {why}")
        who, game = target.split("/")
        return {
            "url": f"https://{who}.itch.io/{game}",
            "note": "The first time: open “Edit game” on itch.io, set the kind of project to HTML, tick “This file will be "
            "played in the browser” at the file, and set 960 by 600. itch.io decides who sees the page by the setting there.",
        }
