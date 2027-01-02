# RetroPilot AI

**Make C64 games with AI. Find and play the best ones. Use your Commodore 64 Ultimate from any browser or phone.**

RetroPilot is a free, open-source, AI-powered game studio for the Commodore 64. Write what you want in a sentence, change the levels, pictures
and music in the browser, let it test the result, and start it on the C64 Ultimate in your home network with one button.

It is also the easiest way to enjoy the C64 Ultimate you have:

* **Your C64 on any screen.** See, hear and control it live in a browser on your computer, tablet or phone. No separate monitor or TV needed, so it saves
  the money and the desk space.
* **New and popular games, one click away.** What's New and the rest of **Discover** show what the C64 world is releasing and playing. Play a title
  on your real C64 or right in the browser, and it is in your library from then on.

![Eight games made with RetroPilot's Game Studio, all playing](docs/images/screens/games.gif)

*Eight C64 games that come with RetroPilot, played by its own test player. Open any of them and make it yours.*

[What is new](#new-in-0420) · [Install](#install-one-command) · [Make a game](#from-a-sentence-to-your-c64) · [What you can make](#what-you-can-make) ·
[How the AI works](#how-the-ai-works) ·
[Your C64 on any screen](#your-c64-ultimate-on-any-screen) · [Discover](#discover-find-it-play-it-keep-it) · [What is tested](#what-is-tested-and-what-is-not)

Runs on Windows, Linux and macOS, on your own computer. No account. No C64 yet? It has a simulated one, and the games play in the browser.
Not affiliated with Commodore. *Formerly C64 Ultimate AI Console.*

## New in 0.42.0

* **Amiga games in the browser.** Disk images (.adf, and zips with several disks) play in an emulator you add with one button. It starts with the
  free AROS ROM; your own Kickstart file works too and never leaves your computer.
* **Know what you may play.** Every title says whether it is yours, free to have, for sale or a link only, and the play buttons say where a game can
  run now and why not.
* **Two computers, one C64.** Connected copies of RetroPilot show the same C64's screen and play its sound at the same time.
* **Tidy my games** asks you when it isn't sure, remembers your answers, and adds the versions you pick to your library.
* **More covers, steadier news, a fuller backup.** Games without a cover are looked for again by themselves, a check that missed a site tries again
  soon, and the nightly backup includes the games you made.

The Amiga player and the new play buttons were tested with simulated machines, not yet on a real C64 Ultimate.

## New in 0.41.0

| | |
|---|---|
| ![The keeper of the last gate is hit by a shot in a 3D maze, with stars for the hits it still takes](docs/images/screens/new-3d-boss.png) | ![A car in FIVE ROADS HOME shoots at the cars in front of it](docs/images/screens/new-racing.png) |
| **3D Studio: a boss at the way out**, hidden doors, a heavy blaster, steps to the side, and two players who take turns. | **Racing: shots that make a rival spin**, and fuel with filling stations on the road. |
| ![The puzzle board THE SHORT CUT with two teleporters](docs/images/screens/new-puzzle.png) | **Ask for it in a sentence.** "A first-person shooter with a boss, hidden doors and strafing", "a race with 5 shots and fuel", "a puzzle with teleporters and enemies". Games you saved before stay as they are until you ask for more. |
| **Puzzles: teleporters, enemies that move when you move**, and a time limit if you want one. | |

The pictures are from the VICE emulator; the 3D one shows a small room made for it. [All releases](https://github.com/crmexpertsnyc/retropilot-ai/releases)

## From a sentence to your C64

### 1. Describe it

> A hard first-person shooter called "Iron Cellar" with 4 mazes in a dungeon, 5 lives and dark music.

You get a design you can read and change: in words ("make maze 2 harder"), field by field, or by going back to an older version.
Paste a long description with headings, and the studio lists what it left out.

![The box for describing a new game, and the finished examples](docs/images/screens/describe.png)

### 2. Draw it

Each kind of game has its own editor. The editors check your work: the maze and the puzzle board are solved while you draw, and the studio names
what a player could never reach.

| | |
|---|---|
| ![Maze editor with the way out shown](docs/images/screens/maze-editor.png) | ![Adventure editor with a room](docs/images/screens/adventure-editor.png) |
| **Mazes**, with the way out shown. You can walk through them in 3D on the page. | **Adventures**: map, rooms, conversations, and what happens when. |
| ![Level editor for platform games](docs/images/screens/level-editor.png) | ![Picture editor](docs/images/screens/picture-editor.png) |
| **Levels**, block by block, with enemies, lifts and bosses. | **Characters and colors**, within what the C64 can show. |

### 3. Build and test it

RetroPilot turns the design into 6502 machine code with its own assembler. A test player plays the game by its rules, and the studio can run it in the
VICE emulator as a European (PAL) and an American (NTSC) C64 and keep the pictures as evidence (for VICE the computer needs Node.js and Playwright).

![A build with its tests and the pictures from VICE](docs/images/screens/build-and-test.png)

### 4. Send it to your Commodore 64 Ultimate

* **Start on my C64** sends the program over your home network and runs it. No cable, no stick, no firmware change.
* **Copy to my C64** puts it on the USB stick in the Ultimate, reads it back and compares it. It never replaces or deletes a file.
* **Other ways out:** PRG, D64, D71, D81, T64, TAP and CRT files, or one web page that plays the game on a computer or phone.
* **Ready to publish:** cover art made from the game's own pictures, a manual, a store text, and a package. Nothing is uploaded without you.

| | |
|---|---|
| ![The dialog before a copy to the C64](docs/images/screens/copy-to-c64.png) | ![Cover suggestions for a game](docs/images/screens/covers.png) |

## What you can make

![The studios: adventure, arcade, 3D, platform, puzzle and racing](docs/images/screens/game-studio.png)

| Kind of game | What is in it | Example you can open |
|---|---|---|
| **First-person shooter** | mazes in perspective, three kinds of machines, a boss, keys, hidden doors, a second weapon, a map, two players in turns | NIGHT CIRCUIT |
| **Platform game** | scrolling levels, ladders, lifts, hidden doors, throwing, bosses, two players in turns | CAVERN KEYS, CRM QUEST: PIPELINE RUN |
| **Point-and-click adventure** | up to 12 rooms, verbs, an inventory, conversations, several endings, hints | NIGHT AT THE ARCHIVE, LAST FERRY AT MIDNIGHT |
| **Space shooter** | waves, power-ups, bosses, two players in turns | STAR PATROL |
| **Racing** | tracks you draw, rivals, laps, fuel, shots, seen from above | FIVE ROADS HOME |
| **Board puzzle** | crates, ice, gates, arrows, teleporters, enemies, a time limit; each board is proven solvable | THE QUIET DEPOT |
| **Lane game** | serve customers at counters, bonus rounds, a boss that leaves trouble behind | CRM: THE GAME |

All of these are real C64 programs with SID music, not pictures of them. Art, music, text and engine code are original, and each package says where everything
comes from. There is also Super CRM Brothers, a larger platform game for the browser that you can turn into your own.

## How the AI works

AI is a helper here, not a requirement.

* **Without AI** the studio's own rules read your sentence, make the design, the levels and the music, and build the game. Free, and without internet.
* **With AI** a model can design a game from a longer idea, and write whole adventures: story, rooms, people and puzzles. You see each
  suggestion before it changes your game, and can take it back.
* **The AI never writes machine code that runs.** It fills in a design, which is checked field by field; RetroPilot's engines do the rest.
* **Your choice of model:** Claude with your own API key, or a model on your own computer (Ollama, vLLM, OpenWebUI, any OpenAI-compatible server).
* **Your limits:** sending game text to a model on the internet is off until you allow it, and each game has a spending limit ($1 unless you change it).
* **Agents:** programs like Claude Code can use RetroPilot through [MCP](docs/mcp.md), with 60 tools to play, look at the screen and manage disks and files.
  Writing to the C64's storage waits for your yes.

AI also answers questions about the C64, understands commands such as "put disk 2 in", and helps with programs in Byte School.

## Your C64 Ultimate on any screen

The C64 Ultimate can stand on a shelf without a monitor. RetroPilot brings it to the screen you are looking at, over your home network.

![RetroPilot on a phone: home, Game Studio and the joystick](docs/images/screens/phone.png)

* **Live picture and sound** in the browser. On a real C64 Ultimate over a wired network we measured all 50 pictures a second, about 4 thousandths of a
  second from a finished picture to the page (drawing it comes on top).
* **Play from where you sit:** touch joystick, game controller, or your own keyboard and mouse. The joystick over the network needs C64 Ultimate firmware 1.2.0
  or newer; older firmware needs a small [joystick bridge](docs/joystick-bridge.md).
* **Nothing to plug in:** start games, change disks, type, open the Ultimate's menu and restart from the phone.
* **Full screen:** TV mode for the sofa, Desktop mode for GEOS and paint programs.
* **Keep and share it:** screenshots, recordings, and live streaming to Twitch or YouTube.
* **C64 switched off?** Play in the browser with the built-in emulator instead.

## Discover: find it, play it, keep it

| | |
|---|---|
| **What's New** | New games, demos, music, videos and news from the C64 world, checked every 30 minutes, sorted by newest, **most popular** or **trending**. Releases on CSDb start with one click, **on your C64** or **in the browser**. Games on itch.io open on their page, and on RetroPilot's own computer the finished download goes into your library by itself. |
| **Web directory** | More than 300 C64 and Amiga sites, communities, channels and archives. Includes the Internet Archive's most downloaded C64 titles, and a search across several archives: pick one, play it. |
| **Game Store** | New games from publishers around the world in one list. You buy on the seller's own site. |
| **Magazines** | Zzap!64, Compute!'s Gazette, Commodore Format and more: read the scans and search the pages. |
| **BBS** | Public bulletin boards, with a terminal in the browser, or dialed from the real C64. |
| **Events** | Expos, demoparties and meetups around the world, for your own calendar. |
| **C64 handbook** | BASIC commands, POKEs, keys, colors, history and a quiz. |

Under **More games** there is also the online catalog (Assembly64: CSDb, Gamebase64, OneLoad64 and others), a wish list that downloads by itself, and playlists
for game nights. Titles you start this way are downloaded once, into your library.

RetroPilot contains no commercial games. Many classics are still under copyright: check that you may use a title before you download it.

## The rest of RetroPilot

| | |
|---|---|
| ![Home](docs/images/screens/home.png) | ![Arcade](docs/images/screens/arcade.png) |

* **Game library** with cover art, disk sets, years, favorites and search, for games on your computer and on the C64's USB stick.
* **Jukebox:** SID music on the real chip.
* **Byte School:** learn BASIC and 6502 assembly in 30 short lessons, and run your programs.
* **Arcade and toys:** twelve small browser games, a tune maker, a drawing pad.
* **Offline mode:** one switch keeps the whole app off the internet.

The full list is in [docs/features.md](docs/features.md). The screenshots were taken with the simulated C64, so they show "simulated" at the top.

## What is tested, and what is not

* **Games:** the included examples pass RetroPilot's own checks, and games have been run in VICE. **Game Studio's "Start on my C64" and "Copy to my C64" are built and were tried on the
  simulated C64 only.** If you try them on a real Ultimate, please [tell us](https://github.com/crmexpertsnyc/retropilot-ai/issues) how it went.
* **Remote control** uses the Ultimate's documented network interfaces and was used with a real C64 Ultimate; see
  [what was seen on which firmware](docs/firmware-compatibility.md).
* **AI adventures and publishing on itch.io or Vercel** are built and tested with stand-ins, not yet with a real model or a real upload.
* RetroPilot **never** flashes firmware or touches FPGA images, and never deletes or renames your files on the C64.

Details: [feature list with states](docs/retropilot/feature-inventory.md), [hardware](docs/retropilot/hardware-compatibility.md).

---

## Install (one command)

**Windows 10/11** (PowerShell):

```powershell
irm https://raw.githubusercontent.com/crmexpertsnyc/retropilot-ai/main/scripts/install.ps1 | iex
```

**Linux / macOS**:

```bash
curl -fsSL https://raw.githubusercontent.com/crmexpertsnyc/retropilot-ai/main/scripts/install.sh | bash
```

Both download the latest release (the web UI comes pre-built, so only Python 3.11+ is needed), install it,
start it at sign-in, and open `http://localhost:8064`. From a copy of this project run `scripts/install.ps1` or
`scripts/install.sh` instead. **Updates:** Settings → About & updates shows when a newer version is out
(checked daily); "Update now" on Windows (on the computer RetroPilot runs on, at
`http://localhost:8064`; other devices need the password), or `scripts/update.ps1` / `scripts/update.sh`. Your settings,
library and saves (`backend/data`) are kept. Releases are built by `.github/workflows/release.yml` when a
new version number (`backend/app/version.py`) reaches `main`, or a `v*` tag is pushed.

**Then make a game:** open **Game Studio** in the menu and press **Switch on** (it starts switched off because it is new).

## Quick start (Docker)

```bash
cp .env.example .env        # set C64_ULTIMATE_HOST, LIBRARY_HOST_PATH
docker compose up -d --build
```

Open `http://<this-machine>:8064`. The **Setup Wizard** finds the Ultimate on your network (or asks
for its IP; in Docker’s bridge network it can’t search your home network), asks whether a network password is set, tests the connection, shows firmware and capabilities, then scans your games.

* Games: `LIBRARY_HOST_PATH` (host folder) is mounted **read-only** at `/games`; add `/games` in the wizard.
* Data (SQLite DB, `settings.json`, downloads) persists in `./data`.
* Streaming: set `STREAM_TARGET_HOST` to the Docker host’s LAN IP (or use `network_mode: host` on Linux).
* MCP server for agents: `docker compose --profile mcp up -d` (streamable HTTP on `:8065/mcp`).

## Quick start (no Docker)

Requirements: Python 3.11+ and Node 20+.

```bash
# Backend
cd backend
python -m venv .venv
. .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e ".[dev,mcp]"
cd ../frontend && npm ci && npm run build && cd ../backend
uvicorn app.main:app --host 0.0.0.0 --port 8064
```

The backend serves the built UI from `frontend/dist`. For UI development run `npm run dev` in `frontend/`
(Vite on :5173 proxies `/api` and `/ws` to :8064), or use `scripts/dev.sh` / `scripts/dev.ps1`.

### Try it without hardware

```bash
SIMULATE_C64=true uvicorn app.main:app --host 0.0.0.0 --port 8064            # modern firmware
SIMULATE_C64=true SIMULATE_PROFILE=legacy uvicorn app.main:app --host 0.0.0.0 --port 8064  # Commodore 1.1.0 / Spiffy behaviour
```

Or pick **Try simulation mode** in the wizard. The simulator implements the REST routes, a small BASIC
screen editor (LOAD/RUN/SYS, READY.), drives, runners and an Ultimate‑style menu.

> **Windows note:** if the project lives under a very long path (> ~200 characters), compiled Python
> extensions may fail to load (`DLL load failed … filename or extension is too long`). Keep the project in
> a short path such as `C:\dev\c64-ai-console`.

## Configuration

All settings live in `.env` (see [.env.example](.env.example)) and can be edited in **Settings**.
UI edits are stored in `DATA_DIR/settings.json` (created with owner‑only permissions) and override `.env`.

| Setting | Purpose |
|---|---|
| `C64_ULTIMATE_HOST` / `_PORT` / `_PROTOCOL` | Device address (port 80 by default) |
| `C64_ULTIMATE_PASSWORD` | Network password → `X-Password` header; redacted from logs, UI and audit |
| `SIMULATE_C64`, `SIMULATE_PROFILE` | Simulation mode (`modern` / `legacy`) |
| `LIBRARY_PATHS` | Game folders (`;`‑separated); local paths, mounted shares or UNC paths |
| `AI_PROVIDER`, `AI_BASE_URL`, `AI_MODEL`, `AI_API_KEY` | Claude by default (needs an API key; `none` = AI off) |
| `OFFLINE_MODE` | `true` keeps the whole app off the internet; the home network keeps working |
| `STREAM_TARGET_HOST` | Where the Ultimate sends UDP video/audio (auto‑detected) |
| `VISION_ENABLED` + limits | Experimental AI vision control (off) |
| `DATABASE_URL` | SQLite by default; PostgreSQL via `postgresql+psycopg://…` + `pip install ".[postgres]"` |

## Developer API & MCP

OpenAPI docs: `http://<host>:8064/docs` (Swagger) and `/redoc`. Highlights:

```
GET  /api/device                GET  /api/capabilities         GET  /api/library?q=…
GET  /api/games/{id}            POST /api/games/{id}/play      POST /api/device/reset
POST /api/device/menu           POST /api/device/input         POST /api/device/type
POST /api/device/joystick       POST /api/session/disk/{n}     POST /api/command
POST /api/intent                GET  /api/current-session      WS   /ws  (live events)
```

Send `X-C64-Source: <ui|api|mcp>` to label audit entries. See [docs/api.md](docs/api.md).

**AI agents (MCP):** the console serves an MCP endpoint at `http://<host>:8064/mcp` with 60 tools
(play, search, see the screen, disks, record, files, BASIC projects…). Anything that writes to the C64's storage
waits for a person to approve it. **Settings → Connect AI agents** gives copy‑ready setup for
Claude Code, Claude Desktop, VS Code, Cursor and MCP Inspector; full guide in [docs/mcp.md](docs/mcp.md).

## Quality gates

```bash
scripts/check.sh      # ruff + pytest (backend), tsc + eslint + vite build (frontend)
```

## Documentation

* [docs/features.md](docs/features.md) — everything besides the Game Studio, and the commands it understands
* [docs/architecture.md](docs/architecture.md) — layers, safety model, data flow
* [docs/firmware-compatibility.md](docs/firmware-compatibility.md) — capability probing, legacy mode
* [docs/api.md](docs/api.md) — developer API
* [docs/streaming.md](docs/streaming.md) — video/audio stream adapter
* [docs/assembly64.md](docs/assembly64.md) — Spiffy `server.json`, Home Assembly 64
* [docs/mcp.md](docs/mcp.md) — MCP server
* [docs/joystick-bridge.md](docs/joystick-bridge.md) — ESP32 joystick bridge: play games from the PC/phone/gamepad on any firmware
* [docs/ai.md](docs/ai.md) — AI providers and vision mode
* [docs/bbs.md](docs/bbs.md) — 📟 BBS directory, browser telnet terminal (PETSCII/ANSI), relay security, sources and attribution
* [docs/milestones.md](docs/milestones.md) — what was built per milestone, and what is not verified yet
* [docs/c64-program.md](docs/c64-program.md) — your game list as a program on the C64 itself
* [docs/shared-results.md](docs/shared-results.md) — sharing "worked / did not work" results as a file
* [docs/unified-platform/](docs/unified-platform/PROGRESS.md) — files, devices, blank disks, Byte School: state, API coverage, hardware test sheet, going back
* [docs/retropilot/](docs/retropilot/PROGRESS.md) — Game Studio: how it is built, what was checked, and the plan
* [docs/roadmap.md](docs/roadmap.md) — product direction, TeensyROM / multi-device plans

## License

MIT — see [LICENSE](LICENSE). Third-party components and their licenses: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
