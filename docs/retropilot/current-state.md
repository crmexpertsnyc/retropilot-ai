# Current state

An audit of RetroPilot AI 0.8.0, before the Game Studio was added.

## What RetroPilot is

A program for one household. It runs on a PC or in Docker, is used in a browser on the home network, and controls a Commodore 64
Ultimate. It is not a hosted service: there are no customer accounts, no payments, no subscriptions and no separation of customers.

| Part | Technology |
|---|---|
| Server | Python, FastAPI, SQLAlchemy, SQLite in `DATA_DIR` |
| Pages | React 19, TypeScript, Vite |
| C64 | Ultimate REST, FTP and UDP streams; a simulator for tests; TeensyROM through TeensyROM-Web |
| Emulator | EmulatorJS with the VICE x64sc core, in the browser |
| AI | None, Claude, OpenAI, vLLM, Ollama or OpenWebUI; costs are recorded per day |
| Agents | MCP server with 51 tools; risky requests wait for a person |
| Sign-in | Optional password; without one, everybody on the home network can use the app |
| Delivery | Docker, Windows installer; the workflow runs on version tags only |

## Baseline checks

Server tests: 1,054 passed, 4 skipped. One failed only because the web pages had not been built. 43 page tests, lint, types and the
web build passed.

## Not in this repository

- The public RetroPilot website. Its wording, look and navigation can't be changed or checked from here.
- A Command Center or CEOS, or a description of its API.
- Accounts at itch.io, payment services or producers of cartridges.

## Weak points seen

- Much of the hardware support was tried on the simulator only; `docs/milestones.md` and `docs/unified-platform` say what.
- There is no automatic test run for pull requests.
- Browser Play has free C64 ROMs only, so it cannot read disks without the owner's drive ROM ([browser-play-roms.md](browser-play-roms.md)).
