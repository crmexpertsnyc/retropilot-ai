"""Amiga games in the browser: fetches the vAmiga emulator when a person asks for it.

vAmiga (GPL-3.0) and the AROS system ROM (AROS Public License) are not part of this app or its downloads. This gets four files
of vAmigaWeb's published site at one fixed version, checks their SHA-256 before anything is kept, and puts them in
``DATA_DIR/browser-play/amiga-<version>``. Nothing is fetched by itself and no other address is ever used.

No Commodore ROM is involved: AROS is a free replacement. A person's own Kickstart stays in their browser (amiga.html) and never
reaches this server.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Any

import httpx

from .browser_play import PlayerError

log = logging.getLogger("c64.amiga-play")

VERSION = "6.0.1"
SITE = "https://raw.githubusercontent.com/vAmigaWeb/vAmigaWeb.github.io/a527282d106214ee6ae4ea5641b30c70d83f5b1f/"
# (address, name here, SHA-256, size in bytes)
FILES = (
    ("vAmiga.js", "vAmiga.js", "36612a5cd238c7fbf57d2e79edad17f701c199a102cc7b6f66a4a45c14ac0075", 112_490),
    ("vAmiga.wasm", "vAmiga.wasm", "a086e4a03435666a6745af5bb236cce58071eefb43623e826e6fd0dc74973fa1", 11_534_224),
    ("roms/aros-rom-20260820.bin", "aros-rom.bin", "fe97599321ed9a665637a9f57ec7be7b21498bd17b4c7a32b8bf1a95ae9588a4", 524_288),
    ("roms/aros-ext-20260820.bin", "aros-ext.bin", "5f078fa9be00f395d4ab2fdfb35d3fce0fd7a0312767d611664635fd10c14901", 524_288),
)
SIZE = sum(f[3] for f in FILES)
ABOUT = f"""Amiga games in the browser use these programs, downloaded at your request from vAmigaWeb's site on github.com:

vAmiga {VERSION} / vAmigaWeb   GPL-3.0-or-later (core: MPL-2.0, processor: MIT)
    source: https://github.com/vAmigaWeb/vAmigaWeb and https://github.com/dirkwhoffmann/vAmiga
AROS system ROM, 2026-08-20   AROS Public License 1.1
    source: https://github.com/aros-development-team/AROS

The files are used unchanged. There is no Commodore or Amiga ROM among them.
"""


class AmigaPlay:
    def __init__(self, container) -> None:  # noqa: ANN001
        self.c = container
        self.transport: httpx.AsyncBaseTransport | None = None
        self.busy = False
        self._lock = asyncio.Lock()

    @property
    def root(self) -> Path:
        return Path(self.c.settings.DATA_DIR) / "browser-play"

    @property
    def folder(self) -> Path:
        return self.root / f"amiga-{VERSION}"

    @property
    def added(self) -> bool:
        return all((self.folder / name).is_file() for _, name, _, _ in FILES)

    def file(self, name: str) -> Path | None:
        """A file of the added emulator, for ``emulator/amiga/<name>``. Only the known names exist."""
        f = self.folder / name
        return f if name in {n for _, n, _, _ in FILES} and f.is_file() else None

    def status(self) -> dict[str, Any]:
        return {"added": self.added, "busy": self.busy, "bytes": SIZE, "version": VERSION}

    async def _get(self, http: httpx.AsyncClient, path: str, sha256: str, size: int) -> bytes:
        got = bytearray()
        async with http.stream("GET", SITE + path) as r:
            if r.status_code != 200:
                raise PlayerError(f"The Amiga emulator could not be downloaded (github.com answered {r.status_code}). "
                                  "Try again later.")
            async for part in r.aiter_bytes():
                got += part
                if len(got) > size:
                    break
        if len(got) != size or hashlib.sha256(got).hexdigest() != sha256:
            raise PlayerError("The downloaded Amiga emulator is not the expected file, so it was not added.")
        return bytes(got)

    async def add(self) -> dict[str, Any]:
        async with self._lock:
            if self.added:
                return self.status()
            self.busy = True
            try:
                async with httpx.AsyncClient(timeout=30, follow_redirects=False, transport=self.transport) as http:
                    files = [(name, await self._get(http, path, sha, size)) for path, name, sha, size in FILES]
                await asyncio.to_thread(self._install, files)
            except httpx.HTTPError as exc:
                raise PlayerError("The Amiga emulator could not be downloaded. "
                                  "Check your internet connection and try again.") from exc
            except OSError as exc:
                raise PlayerError(f"The Amiga emulator could not be saved ({exc.strerror or type(exc).__name__}). "
                                  "Try again.") from exc
            finally:
                self.busy = False
        log.info("Amiga play added (vAmiga %s)", VERSION)
        return self.status()

    def _install(self, files: list[tuple[str, bytes]]) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.root, prefix="new-", ignore_cleanup_errors=True) as tmp:
            for name, data in files:
                (Path(tmp) / name).write_bytes(data)
            (Path(tmp) / "ABOUT.txt").write_text(ABOUT, encoding="utf-8")
            shutil.rmtree(self.folder, ignore_errors=True)      # an earlier try that is missing files
            shutil.copytree(tmp, self.folder, dirs_exist_ok=True)

    async def remove(self) -> dict[str, Any]:
        """Takes out what ``add`` put there. Games and saves are somewhere else and stay."""
        async with self._lock:
            await asyncio.to_thread(shutil.rmtree, self.folder, True)
        return self.status()


def attach(container) -> AmigaPlay:  # noqa: ANN001
    return AmigaPlay(container)
