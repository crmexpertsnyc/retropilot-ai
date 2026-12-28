# Open ROMs for the C64

Free replacements for the C64's BASIC, KERNAL and character ROMs, from <https://github.com/MEGA65/open-roms>.

- Copyright 2019 Paul Gardner-Stephen, 2019-2021 Roman Standzikowski (FeralChild64). License: LGPL-3.0-or-later
  (`COPYING.LESSER`, `COPYING`), people thanked in `CREDITS.md`.
- Files: `C64/basic`, `C64/kernal` and `C64/chargen` of the Debian/Ubuntu package `open-roms 0.0~git20230727.e41558c-1`, unchanged
  apart from their names. That package is built from the source at commit `e41558c`; `apt-get source open-roms` gives it.

`scripts/copy-emulator.mjs` puts them into the web pages; `scripts/c64-roms.mjs` takes the original ROMs out of the emulator core.
They run machine-code programs. They do not run most BASIC programs, and there is no free ROM for the disk drive.
