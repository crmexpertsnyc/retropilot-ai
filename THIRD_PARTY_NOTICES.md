# Third-party software and assets

The console's own code is MIT licensed (see `LICENSE`). It uses, bundles at build time, or downloads on request
the following, each under its own license.

## Bundled in builds and releases

| Component | Where | License |
|---|---|---|
| [xterm.js](https://xtermjs.org/) (`@xterm/xterm`) | BBS ANSI terminal | MIT |
| [Unscii](http://viznut.fi/unscii/) 8×8 font (`frontend/public/fonts/unscii-8.woff`) | BBS PETSCII terminal | Public domain (viznut) |
| React, React Router, Vite and other npm packages | web UI | see `frontend/package.json` (MIT and similar) |
| FastAPI, SQLAlchemy, httpx, Pillow and other Python packages | backend | see `backend/pyproject.toml` (MIT, BSD, Apache-2.0, HPND) |

## Downloaded only when you ask for it

| Component | When | License / notes |
|---|---|---|
| [EmulatorJS](https://github.com/EmulatorJS/EmulatorJS) player (`@emulatorjs/emulatorjs`), with its archive extractors (incl. unRAR) | Play in browser → "Download and add", from registry.npmjs.org (checksum-pinned) | GPL-3.0; unRAR has its own license that forbids recreating the RAR compressor |
| [VICE](https://vice-emu.sourceforge.io/) C64 core for EmulatorJS (`@emulatorjs/core-vice_x64sc`, [source](https://github.com/EmulatorJS/vice-libretro)) | same | GPL-2.0-or-later; it contains the C64 system ROMs as distributed with VICE |
| [vAmiga](https://github.com/dirkwhoffmann/vAmiga) as [vAmigaWeb](https://github.com/vAmigaWeb/vAmigaWeb) 6.0.1 | An Amiga game → "Download and add" | GPL-3.0 (core MPL-2.0, processor MIT) |
| [AROS](https://github.com/aros-development-team/AROS) system ROM (2026-08-20), a free replacement for Kickstart | same | AROS Public License 1.1 |
| [CCGMS Future](https://github.com/mist64/ccgmsterm) v0.2 (`ccgms.prg`) | BBS → On your C64 → "Add CCGMS" (checksum-pinned) | continuation of Craig Smith's freeware CCGMS terminal; see the project |
| Game files, SID tunes, magazine scans, cover art | when you import, play or browse them | owned by their authors; fetched from the sources shown in the app (CSDb, Assembly64/HVSC, Internet Archive, libretro thumbnails) |
| BBS lists | monthly, from sources you enable | each list's own terms, shown in BBS → Manage |

Releases and the Windows installer contain neither EmulatorJS nor VICE, vAmiga or AROS. If you build the web UI yourself, npm downloads both, and
`frontend/scripts/copy-emulator.mjs` copies them into your build; the exact versions are pinned in `frontend/package-lock.json`.

## Data

The PETSCII → Unicode mapping follows Unicode's "Symbols for Legacy Computing" block. The C64 colour palette is
Pepto's. Product names (Commodore, C64 Ultimate, etc.) are trademarks of their owners; this project isn't
affiliated with them.
