"""⬆ Update channel: is a newer version of the console available?

* Release installs: the latest GitHub release of UPDATE_REPO ("owner/name") compared with this version.
* Git checkouts: `git fetch`, then how many commits the branch is behind its upstream.
Checked daily by the scheduler (and on demand). "Update now" (Windows, from the console's own computer or an admin
session) starts scripts/update.ps1 in the background; it pulls the new version, installs it and restarts the console.
Nothing is downloaded or changed by the check itself.
"""

from __future__ import annotations

import asyncio
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from app import net
from app.version import PACKAGED

ROOT = Path(__file__).resolve().parents[3]          # project root (backend/app/services → ../../..)

ASKED = "update asked for"
NO_ANSWER = 45                                       # seconds until the script has to have written its first line
NOT_STARTED = "Windows did not start the update script. An antivirus program or a company policy may block it."
STUCK = 15 * 60                                      # seconds without a new line in its log


def _version_tuple(v: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", v or "")
    return tuple(int(n) for n in nums[:3]) or (0,)


class AppUpdate:
    def __init__(self, settings_provider, version: str):  # noqa: ANN001
        self._settings = settings_provider
        self.version = version
        self.state: dict[str, Any] = {"checkedAt": None, "newer": False, "latest": None, "url": None, "notes": None,
                                      "source": None, "error": None, "behind": None}
        self.http: httpx.AsyncClient | None = None    # tests inject a mock

    @property
    def repo(self) -> str:
        r = (self._settings().UPDATE_REPO or "").strip()
        return r if re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", r) else ""

    @property
    def is_git(self) -> bool:
        return (ROOT / ".git").exists()

    def can_apply(self) -> bool:
        return not PACKAGED and sys.platform == "win32" and (ROOT / "scripts" / "update.ps1").is_file()

    @property
    def log(self) -> Path:
        return ROOT / "backend" / "data" / "logs" / "update.log"          # where update.ps1 writes

    def last_run(self) -> dict[str, Any] | None:
        """How the last "Update now" goes or went, from its log: running, finished or failed, and its last line."""
        try:
            with self.log.open("rb") as f:
                f.seek(max(0, self.log.stat().st_size - 8000))
                lines = f.read().decode("utf-8", "replace").replace("\ufeff", "").splitlines()
        except OSError:
            return None
        found = [m for x in lines if (m := re.match(r"\[(\d{4}-\d\d-\d\dT[\d:]+)\] (.+)", x.strip()))]
        begin = max((i for i, m in enumerate(found) if m[2] == ASKED or m[2].startswith("update started")), default=None)
        if begin is None:
            return None
        at, text = found[-1][1], found[-1][2]
        state = "finished" if text.startswith("update finished") else "failed" if text.startswith("FAILED: ") else "running"
        age = (datetime.now() - datetime.fromisoformat(at)).total_seconds()  # noqa: DTZ005 - the script writes local time
        if text == ASKED and age > NO_ANSWER:
            state, text = "failed", NOT_STARTED
        elif state == "running" and age > STUCK:
            state, text = "failed", f"The update stopped at: {text}"
        return {"state": state, "text": text.removeprefix("FAILED: ")[:400], "at": at}

    def status(self) -> dict[str, Any]:
        how = (r"powershell -ExecutionPolicy Bypass -File scripts\update.ps1" if sys.platform == "win32"
               else "bash scripts/update.sh")
        return {"version": self.version, **self.state, "repo": self.repo, "git": self.is_git,
                "canApply": self.can_apply(), "command": how, "packaged": PACKAGED, "run": self.last_run()}

    async def _git(self, *args: str) -> str:
        proc = await asyncio.create_subprocess_exec("git", *args, cwd=str(ROOT), stdout=asyncio.subprocess.PIPE,
                                                    stderr=asyncio.subprocess.PIPE)
        out, err = await asyncio.wait_for(proc.communicate(), 60)
        if proc.returncode != 0:
            raise RuntimeError((err or out).decode("utf-8", "replace").strip()[:200] or "git failed")
        return out.decode("utf-8", "replace").strip()

    async def check(self) -> dict[str, Any]:
        st: dict[str, Any] = {"checkedAt": datetime.now(UTC).isoformat(), "newer": False, "latest": None, "url": None,
                              "notes": None, "source": None, "error": None, "behind": None}
        if PACKAGED:                   # updates come as a new installer, never from the open-source releases
            self.state = st
            return self.status()
        try:
            net.need_internet()
            if self.repo:
                st["source"] = "release"
                client = self.http or httpx.AsyncClient(timeout=20, headers={"User-Agent": "c64-console-update-check"})
                try:
                    r = await client.get(f"https://api.github.com/repos/{self.repo}/releases/latest",
                                         follow_redirects=True)      # GitHub answers a renamed project with a redirect
                    if r.status_code == 404:
                        raise RuntimeError(f"{self.repo} has no published releases yet (or the repository is private)")
                    r.raise_for_status()
                    rel = r.json()
                finally:
                    if self.http is None:
                        await client.aclose()
                st["latest"] = rel.get("tag_name")
                st["url"] = rel.get("html_url")
                st["notes"] = (rel.get("body") or "")[:2000] or None
                st["newer"] = _version_tuple(st["latest"]) > _version_tuple(self.version)
            elif self.is_git:
                st["source"] = "git"
                try:
                    await self._git("rev-parse", "--abbrev-ref", "@{u}")
                except RuntimeError as exc:
                    raise RuntimeError("this copy has no upstream branch to update from — set UPDATE_REPO "
                                       "(owner/name on GitHub) in Settings") from exc
                await self._git("fetch", "--quiet")
                behind = int(await self._git("rev-list", "--count", "HEAD..@{u}") or 0)
                st["behind"] = behind
                st["newer"] = behind > 0
                st["latest"] = f"{behind} new change{'s' if behind != 1 else ''}" if behind else "up to date"
            else:
                st["error"] = "no update source — set UPDATE_REPO (owner/name on GitHub) in Settings"
        except (TimeoutError, httpx.HTTPError, RuntimeError, ValueError, OSError) as exc:
            st["error"] = str(exc)[:200] or type(exc).__name__
        self.state = st
        return self.status()

    def apply(self) -> dict[str, Any]:
        """Start scripts/update.ps1 detached; it restarts the console when done (Windows installs only)."""
        if not self.can_apply():
            raise RuntimeError(f"Update from a terminal: {self.status()['command']}")
        if net.offline():
            raise RuntimeError(net.MESSAGE)
        if (self.last_run() or {}).get("state") == "running":
            raise RuntimeError("An update is being installed already.")
        script = ROOT / "scripts" / "update.ps1"
        flags = 0x08000000 | 0x00000200          # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP (DETACHED_PROCESS: never runs)
        env = {**os.environ, **({"C64_CONSOLE_REPO": self.repo} if self.repo else {})}
        env.pop("PSModulePath", None)            # from PowerShell 7 it would hide the modules of Windows PowerShell
        shell = Path(os.environ.get("SYSTEMROOT", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        self.log.parent.mkdir(parents=True, exist_ok=True)
        with self.log.open("a", encoding="utf-8") as f:
            f.write(f"[{datetime.now().isoformat(timespec='seconds')}] {ASKED}\n")  # noqa: DTZ005 - like the script
        exe = str(shell) if shell.is_file() else "powershell.exe"
        subprocess.Popen([exe, "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass",  # noqa: S603
                          "-File", str(script)], cwd=str(ROOT), env=env, creationflags=flags, close_fds=True)
        return {"started": True, "log": "backend/data/logs/update.log"}
