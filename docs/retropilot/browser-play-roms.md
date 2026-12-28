# Browser Play and the C64's system ROMs

The web pages come with free ROMs ([Open ROMs](https://github.com/MEGA65/open-roms)) in place of Commodore's. A real C64 is not
affected.

| Title | Free ROMs only | With your own ROM files |
|---|---|---|
| Machine-code program (PRG, P00), such as every Game Studio game | Runs | Runs |
| Disk (D64, G64, X64, D71, D81) | Does not start: no free ROM for the disk drive was found. The page says so | Runs with the drive's ROM |
| BASIC program | Most stop with an error: `FOR` and number variables are missing | Runs with `basic.bin` and `kernal.bin` |
| Tape, cartridge | Not tested | Not tested |

A program that uses undocumented parts of the original KERNAL or BASIC can fail with the free ones.

## Use your own ROM files

Copy files from machines you own to the folder `c64-roms` in the console's data folder (`backend/data`, or `/data` in Docker). No
restart is needed.

| File | Bytes |
|---|---|
| `basic.bin` and `kernal.bin` (used only together) | 8192 each |
| `chargen.bin` | 4096 |
| `dos1541.bin` (D64, G64, X64) | 16384 |
| `dos1571.bin` (D71), `dos1581.bin` (D81) | 32768 each |

A file with another name or size is ignored. The files are not part of the console's backups. The console hands them to the browsers
of everyone who may use it, so do not put them on a console that is open to the public.

Emulator saves made with the original ROMs were not tested with the free ones.

## How it works

`frontend/scripts/copy-emulator.mjs` unpacks the VICE core, `c64-roms.mjs` empties the ROMs and notes their addresses, and the player
writes ROMs to those addresses before the C64 is switched on. If a new version of the core has other ROMs, the build stops.
