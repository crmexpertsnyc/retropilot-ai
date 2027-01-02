# Third-party software and assets

The console's own code is MIT licensed (see `LICENSE`). It uses, bundles at build time, or downloads on request
the following, each under its own license.

## Bundled in builds and releases

| Component | Where | License |
|---|---|---|
| [EmulatorJS](https://github.com/EmulatorJS/EmulatorJS) player (`@emulatorjs/emulatorjs`) | copied into `frontend/public/emulator/data` at build time by `frontend/scripts/copy-emulator.mjs` (not stored in this repository) | GPL-3.0 |
| [VICE](https://vice-emu.sourceforge.io/) C64 core for EmulatorJS (`@emulatorjs/core-vice_x64sc`) | same | GPL-2.0-or-later. Changed at build time: `frontend/scripts/c64-roms.mjs` empties the C64 system ROMs that come in it |
| [Open ROMs](https://github.com/MEGA65/open-roms) for the C64 (BASIC, KERNAL, characters) | `frontend/vendor/open-roms`, copied to `emulator/data/roms` | LGPL-3.0-or-later; version and source in its `README.md` |
| EmulatorJS's archive extractors (incl. unRAR) | same | see their files in the EmulatorJS package (unRAR has its own license that forbids recreating the RAR compressor) |
| [xterm.js](https://xtermjs.org/) (`@xterm/xterm`) | BBS ANSI terminal | MIT |
| [IBM Plex Sans](https://github.com/IBM/plex) font (`frontend/public/fonts/ibm-plex-sans-*.woff2`, from `@fontsource-variable/ibm-plex-sans` 6.0.1) | text of the web UI | OFL-1.1, see `ibm-plex-sans-LICENSE.txt` beside it |
| [Jersey 10](https://github.com/scfried/soft-type-jersey) font (`frontend/public/fonts/jersey-10-*.woff2`, from `@fontsource/jersey-10`) | buttons, menu and card titles | OFL-1.1, see `jersey-10-LICENSE.txt` beside it |
| [Press Start 2P](https://fonts.google.com/specimen/Press+Start+2P) font (`frontend/public/fonts/press-start-2p-*.woff2`, from `@fontsource/press-start-2p` 6.0.0) | a font to choose in Settings, Look | OFL-1.1, see `press-start-2p-LICENSE.txt` beside it |
| [VT323](https://fonts.google.com/specimen/VT323) font (`frontend/public/fonts/vt323-*.woff2`, from `@fontsource/vt323` 6.0.1) | a font to choose in Settings, Look | OFL-1.1, see `vt323-LICENSE.txt` beside it |
| [Silkscreen](https://github.com/googlefonts/silkscreen) font (`frontend/public/fonts/silkscreen-*.woff2`, from `@fontsource/silkscreen` 6.0.0) | a font to choose in Settings, Look | OFL-1.1, see `silkscreen-LICENSE.txt` beside it |
| [Courier Prime](https://github.com/quoteunquoteapps/CourierPrime) font (`frontend/public/fonts/courier-prime-*.woff2`, from `@fontsource/courier-prime` 6.0.0) | a font to choose in Settings, Look | OFL-1.1, see `courier-prime-LICENSE.txt` beside it |
| [Unscii](http://viznut.fi/unscii/) 8×8 font (`frontend/public/fonts/unscii-8.woff`) | titles, the command screen, BBS PETSCII terminal | Public domain (viznut) |
| React, React Router, Vite and other npm packages | web UI | see `frontend/package.json` (MIT and similar) |
| FastAPI, SQLAlchemy, httpx, Pillow and other Python packages | backend | see `backend/pyproject.toml` (MIT, BSD, Apache-2.0, HPND) |

## Downloaded only when you ask for it

| Component | When | License / notes |
|---|---|---|
| [EmulatorJS](https://github.com/EmulatorJS/EmulatorJS) player (`@emulatorjs/emulatorjs`), with its archive extractors (incl. unRAR) | Play in browser → "Download and add", from registry.npmjs.org (checksum-pinned) | GPL-3.0; unRAR has its own license that forbids recreating the RAR compressor |
| [VICE](https://vice-emu.sourceforge.io/) C64 core for EmulatorJS (`@emulatorjs/core-vice_x64sc`, [source](https://github.com/EmulatorJS/vice-libretro)) | same | GPL-2.0-or-later; this download, unlike the copy in a build, contains the C64 system ROMs as distributed with VICE |
| [vAmiga](https://github.com/dirkwhoffmann/vAmiga) as [vAmigaWeb](https://github.com/vAmigaWeb/vAmigaWeb) 6.0.1 | An Amiga game → "Download and add" | GPL-3.0 (core MPL-2.0, processor MIT) |
| [AROS](https://github.com/aros-development-team/AROS) system ROM (2026-08-20), a free replacement for Kickstart | same | AROS Public License 1.1 |
| [CCGMS Future](https://github.com/mist64/ccgmsterm) v0.2 (`ccgms.prg`) | BBS → On your C64 → "Add CCGMS" (checksum-pinned) | continuation of Craig Smith's freeware CCGMS terminal; see the project |
| Game files, SID tunes, magazine scans, cover art | when you import, play or browse them | owned by their authors; fetched from the sources shown in the app (CSDb, Assembly64/HVSC, Internet Archive, libretro thumbnails) |
| BBS lists | monthly, from sources you enable | each list's own terms, shown in BBS → Manage |

The Windows installer contains neither EmulatorJS nor VICE, and nothing that is published contains vAmiga or AROS. In a build of the web UI,
EmulatorJS and VICE come from npm; their sources are at the projects linked above, and the exact versions are pinned in `frontend/package-lock.json`.

## Data

The PETSCII → Unicode mapping follows Unicode's "Symbols for Legacy Computing" block. The C64 colour palette is
Pepto's. Product names (Commodore, C64 Ultimate, etc.) are trademarks of their owners; this project isn't
affiliated with them.
