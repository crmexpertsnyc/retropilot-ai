# Feature inventory

States: **Implemented**, **Partial**, **Needs work** (exists, not enough for this use), **New** (not built), **Blocked** (needs
something from outside). The state is the one after this phase.

## RetroPilot (hardware)

| Feature | State | Where or why |
|---|---|---|
| Find, connect and control a C64 Ultimate | Implemented | `app/ultimate` |
| Files, disks, sync, transfers | Implemented | `docs/unified-platform` |
| TeensyROM | Partial | Never tried on a real cartridge |
| Library, browser emulator, saves | Implemented | |
| BASIC and 6502 projects | Implemented | Byte School, `/studio` |
| Local AI models, cost records | Implemented | `app/ai` |
| One switch that stops all internet use | Implemented | `app/net.py`, Settings, Internet. The home network goes on; links a person clicks still open |

## AI Game Studio

| Feature | State | Where or why |
|---|---|---|
| Sentence to design, wishes, versions, going back | Implemented | `gamestudio/spec.py`, `services/gamestudio.py` |
| Engine Registry, space shooter engine, lane game engine, platformer engine, puzzle engine, racing engine, maze engine (first person) | Implemented | `gamestudio/engines` |
| Finished example games with one click | Implemented | `POST /api/gamestudio/examples/{engine}` |
| Bonus rounds and backdrops in lane games | Implemented | engine `service-lanes` 1.2.0 |
| Two players who take turns | Built | engines `service-lanes` 1.3.0, `platformer` 1.6.0, `space-shooter` 1.4.0, `racing` 1.1.0 and `c64-maze-shooter` 1.5.0; not yet played by people |
| Something to throw in platform games | Built | engine `platformer` 1.7.0, `throw.asm`; not yet played by people |
| Hazards and a boss in lane games | Implemented | engine `service-lanes` 1.2.0 |
| Five more kinds of people, endless play and a demonstration in lane games | Implemented | engine `service-lanes` 1.3.0 |
| Own logo and named power-ups in lane games | Implemented | `gamestudio/picture.py`, engine 1.1.0 |
| Design from a long description with headings | Implemented | Lane games: title, counters, people, level names. Platform games: title and level names; the rest is listed as left out |
| Levels of a platform game drawn block by block, and checked that they can be finished | Implemented | `PlatformEditor.tsx`, `engines/platformer/model.py` |
| Boards of a puzzle game drawn cell by cell, solved while they are drawn | Built | `PuzzleEditor.tsx`, `engines/puzzle/model.py`; never tried on a real C64 |
| Tracks of a racing game drawn cell by cell, raced while they are drawn, with a race to watch | Built | `TrackEditor.tsx`, `engines/racing/model.py`; never tried on a real C64 |
| Ladders and moving platforms in platform games | Built | Since engine 1.1.0; never tried on a real C64 |
| Bosses in platform games | Built | Engine 1.2.0; never tried on a real C64 |
| Browser games: Super CRM Brothers | Built | `frontend/public/games/super-crm-brothers/index.html`, one file; a script finished an earlier version with three heroes, and the new level 1-4 with four of the eleven; a person liked an earlier version |
| Own version of a finished game | Built | Browser game: `/game-studio/web/<id>`, download as one HTML file. C64 games: “Use as template” |
| Point-and-click adventures: a two-room prototype with verbs, inventory, conversations, rules, hints | Built | `engines/adventure` 0.2.0; codes to go on another day; never tried on a real C64 |
| Finished adventure: LAST FERRY AT MIDNIGHT | Built | `engines/adventure/example-last-ferry.json`; both endings played in VICE; not yet by a person |
| Visual editor for adventures: map, rooms, own pictures, rules, conversations, story, tests | Built | `pages/AdventureEditor.tsx`; tried in a browser with pointer and keys only, not yet by a person |
| Mouse and touch in Browser Play for adventures | Built | `public/emulator/pointer.js`; other games are never touched |
| Drawing the heroes of a browser game | Built | Head and body by hand, build, height and colors; the movements follow |
| Browser game as a package for a website | Built | Zip, embed code, steps for WordPress, itch.io and others; nothing is uploaded. Not tried on a real website |
| Previews of each kind of game | Built | `frontend/public/previews`, made by `scripts/make_previews.py`; not tried on a real phone |
| C64 game as a web page for phones and websites | Built | `gamestudio/web.py`, `webplayer.html`: own player, touch, score picture, no ROM. Installable from the zip on a site with https. Not tried on a real phone |
| Publish a browser game on Vercel or itch.io | Built, **no real upload yet** | After a key and a confirmed click by the owner; tested with stand-ins |
| CRM Quest: Pipeline Run for the C64 (called Super CRM Brothers until 0.33.0) | Built | Platform engine 1.3.0 and later; never tried on a real C64 |
| Writing adventures with AI | Built, **no real model tried** | 53 tests and a browser run with a stand-in |
| Scrolling in platform games | Built | Platform engine 1.3.0; never tried on a real C64 |
| Puzzle, adventure, racing engines | Built | Never tried on a real C64 |
| First-person mazes: engine, editor, a walk through the maze on the page | Built (0.39.0) | `engines/maze`, `MazeEditor.tsx`; never tried on a real C64, not yet played by people |
| Build: PRG, D64 | Implemented | Own assembler, compared with 64tass |
| CRT, TAP, T64, D71, D81 | Built | Made from a finished build; started in VICE. Not on real drives, a tape or a real cartridge |
| Copy a build to the C64 Ultimate with one button | Built, **no real C64 yet** | Chooses format, storage and folder; compares the copy; never replaces a file. Tried on the simulator |
| Cover suggestions from the description and the game | Implemented | `gamestudio/covers.py`, up to eight, no AI |
| Test in VICE, pictures | Implemented | Needs Node.js and Playwright on the server |
| Test on a C64 | Partial | Built, not proven on real hardware |
| Picture, level and SID editors | Partial | Byte School draws sprites and characters; the engine takes text files; the Game Studio has a level editor for each kind of game, a picture editor and a tune picker |
| Draw a game's pictures again and choose its colors | Implemented | `sprites` and `colors` in a design, `SpriteEditor.tsx` |
| Listen to tunes and pick one | Implemented | `GET /api/gamestudio/tunes`; the browser plays the notes, it does not imitate the SID chip |
| Copy a game to start a new one | Implemented | `POST /api/gamestudio/games/{id}/copy` |
| Agents: design, code, build, tests, package | Implemented | `gamestudio/agents.py` |
| Agents: market, revenue, improvement | Blocked | No sales or usage data exist |
| Team roles, projects of several customers | New | Needs accounts first |

## RetroPilot Studios

| Feature | State | Where or why |
|---|---|---|
| Pipeline from design to release, real numbers | Implemented | `/game-studio` |
| Monitoring after release | Blocked | Nothing is published |
| First game (free demo) | Partial | Playable; needs a human playtest and a checked name |
| Second and third game | New | |
| itch.io page text, cover, package | Implemented | Draft only |
| Publish on itch.io with butler | Built, **no real upload yet** | Browser games only; needs a key of the owner |

## Marketplace, collectors, business

| Feature | State | Where or why |
|---|---|---|
| Hardware and game shop pages | Implemented | They link to other shops; nothing is sold here |
| Selling, licenses, payouts, reviews | Blocked | Needs a hosted service, a payment provider and legal advice |
| Collector editions | Blocked | Needs producers and quotes |
| Plans, credits, billing | Blocked | Needs accounts and a payment provider |
| Pages /studios, /games, /marketplace, /developers, /collectors, /pricing | Blocked | They belong to the public website, which is not here |
| Command Center link | Blocked | Its API is unknown; [the contract](command-center.md) is ready |
