# Dependencies and licenses

**Checked** means that it was seen in the source named here on 2026-12-28. itch.io, theweb.dk and the Ultimate documentation could not be
opened from the development environment, so those rows need a look by a person.

## Used

| Part | License | Use | Checked |
|---|---|---|---|
| RetroPilot's 6502 assembler | MIT | Builds every game | This repository |
| Space shooter and service lanes engines, art, music rules | MIT, original | In every game; its notice is in each package | This repository |
| Logo and product names of CRM Experts Online in the example "CRM: THE GAME" | **Not MIT.** Trademarks of their owner, used with their permission | `engines/service_lanes/example.json` | Replace them before you make a game of your own from the example |
| EmulatorJS, VICE x64sc core | GPL | Browser Play and VICE tests; never in a game package | `THIRD_PARTY_NOTICES.md` |
| Playwright, Chromium | Apache-2.0, BSD | Only for VICE tests, only on the studio's computer; not shipped | From general knowledge |
| 64tass | GPL | Optional, compares bytes in a test; not shipped | From general knowledge |

## Looked at and not used

| Tool | Finding | Decision |
|---|---|---|
| Kick Assembler | Terms not found | Not needed. Ask its author before any commercial use |
| ACME, ca65/cc65, 64tass | Installable from Ubuntu's packages | Not needed: own assembler gives the same bytes |
| Oscar64 | GPL-3.0; release 1.32.273 (seen on GitHub) | A candidate if an engine in C is ever wanted |
| C64Debugger, SpritePad, CharPad, SID trackers | Not examined | Useful for people; no import is built |
| butler (itch.io) | Upload tool of itch.io; `--userversion` is documented | Named in the store draft; not called by the app |

## Open questions for the owner

1. **C64 system ROMs: decided on 2026-12-28, free replacements.** The web pages no longer hold the original ROMs. The build empties
   all 22 of them in the VICE core and stops if it does not find exactly those; MEGA65 Open ROMs (LGPL-3.0-or-later) take their
   place. What that costs is in [browser-play-roms.md](browser-play-roms.md). The npm package on the computer that builds still
   holds the originals, and so do pages and images built before this change.
2. **Generative AI on itch.io.** Since November 2024 it asks makers of assets to say whether generative AI was used, according to
   press reports. Whether games must answer too was not clear. The store draft tells you to answer truthfully.
3. **Ultimate `readmem`.** The app and its tests use it. The official page with its limits for each device was not readable.

## Game packages

They hold no ROM, no emulator and nothing from another game. `PROVENANCE.json` names the engine, its checksum, the origin of all art
and music, and checksums of source and program.
