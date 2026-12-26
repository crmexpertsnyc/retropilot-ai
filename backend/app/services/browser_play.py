"""Play in browser for the Windows app: fetches the emulator when a person asks for it.

The installer leaves the emulator out: EmulatorJS and VICE are GPL programs, and the VICE file has the C64's system ROMs
inside. This gets the same two npm packages a normal install builds with, in the one version this app was made for, checks
their SHA-512 before anything is unpacked, and keeps only the files the player needs, in ``DATA_DIR/browser-play/<version>``.
Nothing is fetched by itself and no other address is ever used. A build that has the emulator inside doesn't need any of this.
"""

from __future__ import annotations

import asyncio
import base64
import gzip
import hashlib
import io
import json
import logging
import re
import shutil
import tarfile
import tempfile
from pathlib import Path
from typing import Any

import httpx

log = logging.getLogger("c64.browser-play")

VERSION = "4.2.3"
REGISTRY = "https://registry.npmjs.org/@emulatorjs/"
# (address, SHA-512 as in frontend/package-lock.json, size in bytes)
PACKAGES = (
    (f"emulatorjs/-/emulatorjs-{VERSION}.tgz",
     "7z3qaA4LwyurhuGvdMUDF9xJpEbxC3SNy9+E9tSaOsRo8FCS2QXam/0k/lc9kqHWRFIlLKWahNjPAStyL0rFnw==", 548792),
    (f"core-vice_x64sc/-/core-vice_x64sc-{VERSION}.tgz",
     "gNnVRa/aXmzMXp1+7WXdlW7nIx21O2lS2j4eFt5dun8U6XnSKsqSpsyguJiotlKxzEGtzuE0BZRdSnh/YJQdFA==", 6232699),
)
SIZE = sum(p[2] for p in PACKAGES)
UNPACKED = 40_000_000
# package path -> path under emulator/data. Threaded cores are left out: they need headers the app doesn't send.
KEEP = ((re.compile(r"package/data/((?:src|compression|localization)/[\w.-]+|[\w.-]+)"), "{}"),
        (re.compile(r"package/(vice_x64sc(?:-legacy)?-wasm\.data)"), "cores/{}"),
        (re.compile(r"package/(reports/[\w.-]+)"), "cores/{}"),
        (re.compile(r"package/(LICENSE)"), "{}"))
NEEDED = ("loader.js", "emulator.css", "src/emulator.js",
          "cores/vice_x64sc-wasm.data", "cores/reports/vice_x64sc.json", "LICENSE")
ABOUT = f"""Play in browser uses these programs, downloaded at your request from registry.npmjs.org:

EmulatorJS {VERSION}   GPL-3.0 (see LICENSE)   https://github.com/EmulatorJS/EmulatorJS
VICE (vice_x64sc)  GPL-2.0-or-later        https://github.com/EmulatorJS/vice-libretro

RetroPilot AI changes a few lines in src/ (marked "c64-console fix").
"""


class PlayerError(RuntimeError):
    pass


def unpack(data: bytes, sha512: str, into: Path) -> None:
    """The files the player needs from one package. Checked first; names outside KEEP are never written."""
    if base64.b64encode(hashlib.sha512(data).digest()).decode() != sha512:
        raise PlayerError("The downloaded emulator is not the expected file, so it was not added.")
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as gz:
        raw = gz.read(UNPACKED + 1)
    if len(raw) > UNPACKED:
        raise PlayerError("The downloaded emulator is too big, so it was not added.")
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
        for m in tar:
            if not m.isfile():
                continue
            for pattern, name in KEEP:
                if hit := pattern.fullmatch(m.name):
                    to = into / name.format(hit[1])
                    to.parent.mkdir(parents=True, exist_ok=True)
                    to.write_bytes(tar.extractfile(m).read())
                    break


def apply_fixes(folder: Path, fixes: list[dict[str, Any]]) -> None:
    """The same fixes a normal build makes (frontend/public/emulator/fixes.json)."""
    for f in fixes:
        path = folder / "src" / f["file"]
        text = path.read_text(encoding="utf-8")
        for old, new in f["edits"]:
            if old not in text:
                raise PlayerError(f"The emulator could not be prepared ({f['what']}).")
            text = text.replace(old, new, 1)
        path.write_text(text, encoding="utf-8", newline="\n")


class BrowserPlay:
    def __init__(self, container) -> None:  # noqa: ANN001
        self.c = container
        self.dist: Path | None = None           # set by main._mount_frontend
        self.transport: httpx.AsyncBaseTransport | None = None
        self.busy = False
        self._lock = asyncio.Lock()

    @property
    def root(self) -> Path:
        return Path(self.c.settings.DATA_DIR) / "browser-play"

    @property
    def folder(self) -> Path:
        return self.root / VERSION

    @property
    def included(self) -> bool:
        return self.dist is not None and (self.dist / "emulator" / "data" / "loader.js").is_file()

    @property
    def added(self) -> bool:
        return all((self.folder / n).is_file() for n in NEEDED)

    def file(self, path: str) -> Path | None:
        """A file of the added emulator, for ``emulator/data/<path>``."""
        base = self.folder.resolve()
        f = (base / path).resolve()
        return f if base in f.parents and f.is_file() else None

    def status(self) -> dict[str, Any]:
        return {"included": self.included, "added": self.added, "busy": self.busy, "bytes": SIZE, "version": VERSION}

    async def _get(self, http: httpx.AsyncClient, path: str, size: int) -> bytes:
        got = bytearray()
        async with http.stream("GET", REGISTRY + path) as r:
            if r.status_code != 200:
                raise PlayerError(f"The emulator could not be downloaded (registry.npmjs.org answered {r.status_code}). "
                                  "Try again later.")
            async for part in r.aiter_bytes():
                got += part
                if len(got) > size:
                    raise PlayerError("The downloaded emulator is not the expected file, so it was not added.")
        return bytes(got)

    async def add(self) -> dict[str, Any]:
        async with self._lock:
            if self.included or self.added:
                return self.status()
            if self.dist is None:
                raise PlayerError("The web pages of this app are missing, so there is nothing to play in.")
            self.busy = True
            try:
                try:
                    async with httpx.AsyncClient(timeout=30, follow_redirects=False, transport=self.transport) as http:
                        files = [await self._get(http, path, size) for path, _, size in PACKAGES]
                except httpx.HTTPError as exc:
                    raise PlayerError("The emulator could not be downloaded. "
                                      "Check your internet connection and try again.") from exc
                try:
                    await asyncio.to_thread(self._install, files)
                except OSError as exc:
                    raise PlayerError(f"The emulator could not be saved ({exc.strerror or type(exc).__name__}). "
                                      "Try again.") from exc
            finally:
                self.busy = False
        log.info("browser play added (EmulatorJS %s)", VERSION)
        return self.status()

    def _install(self, files: list[bytes]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.root, prefix="new-", ignore_cleanup_errors=True) as tmp:
            new = Path(tmp) / VERSION
            for data, (_, sha512, _) in zip(files, PACKAGES, strict=True):
                unpack(data, sha512, new)
            apply_fixes(new, json.loads((self.dist / "emulator" / "fixes.json").read_text(encoding="utf-8")))
            (new / "ABOUT.txt").write_text(ABOUT, encoding="utf-8")
            if not all((new / n).is_file() for n in NEEDED):
                raise PlayerError("The downloaded emulator is incomplete, so it was not added.")
            shutil.rmtree(self.folder, ignore_errors=True)      # an earlier try that is missing files
            shutil.copytree(new, self.folder, dirs_exist_ok=True)

    async def remove(self) -> dict[str, Any]:
        """Takes out what ``add`` put there. Games and saves are somewhere else and stay."""
        async with self._lock:
            await asyncio.to_thread(shutil.rmtree, self.folder, True)
        return self.status()


def attach(container) -> BrowserPlay:  # noqa: ANN001
    return BrowserPlay(container)
