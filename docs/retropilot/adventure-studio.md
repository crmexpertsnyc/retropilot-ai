# Adventure Studio: audit, plan and progress

Read this after [PROGRESS.md](PROGRESS.md) when you go on with the point-and-click adventures. It says what was there before, what was
decided, what is proven and what comes next.

**Rules of the owner for this work:** work locally; no push, tag, release, deploy or upload; no money, no real disk, no real C64. The setting
`GAME_STUDIO_ENABLED` stays off by default. Existing games, addresses, saved designs and builds keep working. Never say that something was
tested when it was not. No name, art, text, script or data of another adventure game or engine.

## Phase 0: audit

Checkout: branch `claude/happy-einstein-iklug0` at `45bab5b` (version 0.14.0, the same as `main`). The other branches (`feat/auto-copy-public`,
`feat/combine-unified`, `feat/complete-workflows-public`, `feat/games-on-pc-public`) have no commit that is not in `main`, and no game studio.
No stash. There is no `AGENTS.md` or `CLAUDE.md`. Uncommitted at that time: the unfinished boss of the platform engine.

### How a game goes through the studio

| Step | Where |
|---|---|
| Page and address | `frontend/src/pages/GameStudioPage.tsx`, `/game-studio?game=<id>` |
| API | `backend/app/api/gamestudio_api.py`, `/api/gamestudio/...` |
| Projects, versions, builds, evidence | `backend/app/services/gamestudio.py`, one folder for each in `DATA_DIR/gamestudio` |
| Engines | `engines/__init__.py`: `_load` reads each `engine.json`; `choose(platform, genre)`, `load(design)`, `from_text(text)` |
| What an engine gives | `generate(spec)`, `disk_files(spec)`, and `studio.py`: `Spec`, `Level`, `matches`, `from_text`, `change`, `levels`, `auto_plan`, `drawings`, `problems`, `pilot`, `emulator_steps`, `cover`, `manual`, `listing` |
| Build | `build.py`: assembled twice, compared, D64, record of origin |
| Rules test | `checks.py` with the 6510 of `logic.py`; report of the game at `$0340-$0357` |
| VICE | `emulator.py`, `emulator_run.mjs`; a test player in Python may plan (`"pilot": "plan"`) |
| Browser Play | library, `/emulate/<id>`, `public/emulator/play.html`; games of the studio are `joystickOnly` |
| Preview without saving | `POST games/<id>/try`, `try.prg`, not a build |
| Release | `release.py`: nine gates, ZIP, checksums, manual, store draft |
| AI | `_ask_ai`: only fields of the design, checked by the engine; cost limit, stop switch, a record of each run |

### What was asked for, and what is there

| Capability | Existing owner | Gap | Decision | Test |
|---|---|---|---|---|
| Projects, versions, copy, going back | `services/gamestudio.py` | none | reuse | existing |
| Finding engines | `engines/__init__.py` | two engines with the same id or genre: the last or first wins silently | extend: refuse | contract test |
| Grouping engines into studios | none; the page names engines by hand in `gameKinds.ts` | all of it | extend `engine.json` with `studio`, `editor`, `actions` | catalog test |
| Choosing a studio before the text | none, words decide | an explicit choice must win | extend `create` | routing test |
| Checked design | `studio.Spec` of each engine | made of levels and lives | adapt: an own `Spec`, only shared fields the same | old designs, hashes |
| Rules, conditions, dialogue, inventory, save codes | nowhere (searched code, tests, docs and all branches) | all | create | new |
| Source, assembler, D64 | `build.py`, `asm6502.py` | none | reuse | same bytes twice |
| Music, effects, font, input, text | `engines/common`, `music.py`, `assets.py` | none | reuse | existing |
| Rules test | `checks.logic_test` | asks for lives, levels and enemies | extend: an engine may bring its own checks | both kinds |
| VICE test | `emulator.py` | pass marks for shooting and lives | extend the same way | both kinds |
| Unsaved preview | `try_level` | only levels | extend: a world and a state to begin with | API test |
| Picture editor, colors, tune picker | `SpriteEditor`, `TunePicker` | none | reuse | browser |
| Undo in an editor | `LevelEditor`, one step list each | no redo | create for the world editor, with redo | unit test |
| Pointer in Browser Play | `play.html` passes joystick and keys only | no pointer | extend: a small mailbox in the C64's memory | browser |
| AI | `_ask_ai` | whole-number fields and levels only | extend: proposals for a world, shown before they are used | stand-in model |
| Gates, manual, cover, store draft | `release.py` | "every level is finite", "controls" | adapt the words, keep every gate | package test |
| High score on disk | `common/disk.asm` | an adventure has no score | not used; a code to go on instead | code test |

Assumptions found that an adventure breaks: `spec.lives` and `spec.levels` in `checks.py`; `MOVES` in `release.gates`; kills and points in
`emulator.judge`; `gameKind()` falls back to the shooter; `from_text` falls back to the shooter to say no; "adventure" is an unsupported word.

### Baseline (clean copy of `45bab5b`, Python 3.13, Node 22)

- `ruff check app tests`: clean. `pytest -n 4`: 1197 passed, 4 skipped, 1 failed: `test_auth::test_password_protects_api_and_websockets`.
  It passes when run alone (8 of 8), so it is a matter of running in parallel and was there before.
- `tsc -b`, `eslint`, `npm test`, `vite build`: clean.
- First 16 digits of the PRG checksums: Star Patrol `bb46e236ae3415b9`, CRM: THE GAME `78dae5065685c2e3`, CAVERN KEYS `d088520fd796eed5`.
- Tools here: 64tass, acme, VICE only as the browser core. No real C64, no Windows.

### Smallest change

One new engine folder (`engines/adventure`), one new editor in the page, one mailbox in `play.html`, and small optional hooks in the shared
parts. No new app, database, build service or AI gateway. No change of saved designs: platform and genre still name the engine.

## Phase 1: one Game Studio with several workspaces (done, 2026-12-28)

- `engine.json` names `studio`, `editor`, `input`, `actions` and `ask`. `engines.register` refuses two engines with the same id or the same
  genre on the same platform, and names that do not exist. `engines.catalog()` lists only studios that have an engine.
- `POST /games` takes `studio`, `engine` and `sure`; `POST /match` says what a text sounds like. A choice wins; when the text is about something
  else, the answer says so (`Conflict`) and nothing is made. Opening or changing a saved game never looks at words.
- The page: a row of studios (`?studio=arcade` is an address), games and examples of the chosen studio, and a question when words and choice
  disagree. What a game gets on the page follows from its engine (`editor`, `actions`).
- Checked: `test_gamestudio.py` (56 pass, with an engine that exists only in the test), `gameKinds.test.ts`, and Chromium at 1200 and 390 px: all
  three examples open with their own parts, copy, deep link, the question. Star Patrol and CRM: THE GAME are the same bytes as before. The
  platform games differ from the baseline by the boss (engine 1.2.0), which was committed before this phase; their levels are the same.

## Phase 2: two rooms on a C64 (done, 2026-12-29)

Engine `c64-adventure` (then 0.1.0) with the example "NIGHT AT THE ARCHIVE". What it can do, its memory map and its limits: `engines/adventure/README.md`.

- **Standalone:** the PRG holds everything. It needs no network, no AI and no second file. The D64 holds the same PRG.
- **Size:** 21,493 bytes, `$0801` to `$5BF5`. Free: about 1 KB of program space below `$2000`, about 11 KB for tables up to `$8800`.
  The rooms use 30 and 21 of 40 blocks, and 17 variables. The source has 3,858 rows; the assembler now takes 12,000 instead of 5,000.
- **Time (99 % of pictures):** 11,708 of 17,056 cycles on PAL, 10,257 of 14,495 on NTSC.
- **VICE core, PAL and NTSC:** every check passes, 50 to 52 and 60 pictures a second, worst line counts 146 and 152. The test player used only a
  joystick. Pictures of title, menu, play and ending were looked at; the studio keeps them with each build.
- **Trace from VICE, the same on PAL and NTSC.** The state after each move, compared with the rules in Python. One more move, the last answer,
  leads to the ending:

| | Last move | Room | Variables | Against the rules |
|---|---|---|---|---|
| 0 | The beginning | hall | 2 0 1 1 1 1 1 1 1 1 1 1 0 0 1 0 0 | same |
| 1 | Walk to Archive door | hall | 2 0 1 1 1 1 1 1 1 1 1 1 0 0 1 0 0 | same |
| 2 | Pull Pass | hall | 2 0 1 1 1 1 1 1 1 1 1 1 0 0 1 0 0 | same |
| 3 | Pick up Pass | hall | 1 0 1 1 1 1 1 1 1 1 1 1 0 0 1 0 0 | same |
| 4 | Use Pass with Archive door | hall | 0 0 1 2 1 1 1 1 1 1 1 1 0 0 1 0 0 | same |
| 5 | Walk to Archive door | archive | 0 0 1 2 1 1 1 1 1 1 1 1 0 1 1 1 0 | same |
| 6 | Open Cabinet | archive | 0 1 1 2 1 1 1 1 2 1 1 1 0 1 1 1 0 | same |
| 7 | Walk to Way out | hall | 0 1 1 2 1 1 1 1 2 1 1 1 0 1 1 1 1 | same |
| 8 | Talk to Guard | hall | 0 1 1 2 1 1 1 1 2 1 1 1 0 1 1 1 1 | same |
| 9 | Answer 3 | hall | 0 1 1 2 1 1 1 1 2 1 1 1 0 1 1 1 1 | same |

- **Browser Play, a build from the library:** mouse at 1200 x 900 and 1900 x 700, bars at the sides or above; touch on an emulated phone, upright
  and sideways; verbs by key, Space and arrow keys. Closed door, pass, open door, second room, cabinet: read from the C64's memory.
- **Unsaved preview, tested apart from that:** `POST /try` with a changed world and room 2 begins in room 2; the saved design stays as it was.
- **D64:** boots in Browser Play and plays. That needs the owner's own `dos1541.bin`; without it the page says so, as for every disk.
- **Clicks at bad moments** (`test_gamestudio_adventure.py`): a new choice while walking, double clicks, clicks while the room changes, USE taken
  back, a thing out of reach, more things than the list shows.
- **Other engines:** their programs are the same bytes as in 0.15.0. Shooter (PAL), lanes (NTSC) and platformer (PAL) pass in VICE.
- **Suites:** backend in four parts, 1,241 passed and 3 failed; the 3 (a missing README, a stand-in without the new argument, no picture editor for
  adventures) were repaired and those files run again: all pass. Frontend 73 of 73; ruff, eslint, `tsc` clean.

Found and fixed on the way: a game that this version can't read hid the whole list of games; it is now left out and named in the answer
(`unreadable`). The on-screen joystick covered the room on phones; adventures hide it, because a tap does everything.

Open: no real C64 and no person has played it. The remarks of a new adventure already speak of the editor (phase 4) and of AI (phase 5), and
"Use as template" keeps the texts of the story until phase 4. So this is not ready for a release yet.

**Next:** phase 3, limits with counts before assembly, and fixtures for stories that can't be finished.

## Phase 3: rules, limits and whether a story works (done, 2026-12-29)

- **One model:** `world.py` is what an editor, a person, a proposal of an AI and the C64 program share. `review.py` looks it over without building:
  faults (place, message, repair), sizes, and the story. `POST /games/{id}/review` does it for unsaved rooms too and changes nothing.
- **Order of rules:** the first rule that fits, from top to bottom; its deeds in order, all of them. Written rules come before what follows from the
  things themselves. Chains can't run forever: coming in can't send on, and a conversation can't start another one.
- **Limits, counted before assembly:** 40 blocks in a room, 255 in a game, 250 variables, 18,432 bytes of data with the largest part named, 254
  bytes for a rule. The counted bytes are exactly those of the assembled program (a test compares them for two games).
- **The story:** every state a player can bring about, wrong choices too, up to 40,000. Flags that no rule asks for make no new state. The verdict is
  `solvable`, `broken` or `inconclusive`; one good way is never taken as proof. It keeps the shortest way to each ending in words, the way
  to the nearest dead end, rules that never happen and rooms nobody can enter. A bad ending that is meant is no dead end.
- **Broken fixtures** (`test_gamestudio_adventure_rules.py`): a key behind its own lock, a needed thing given away, a conversation without a way out, a
  floor cut in two, a name that does not exist, two things with one name, a start inside a wall, a covered thing, too many blocks, too much text.
- **Against the C64:** a second story with every kind of test and deed, two people and two endings. Four random games of up to 60 moves on the
  quick check, and one of 22 moves to the ending in the VICE core on PAL and NTSC: every state the same, both traces identical.
- The VICE test now gets more time for a longer story (4 seconds a move, at most 3 minutes more). Other games keep their time.
- **Tests:** all Game Studio files pass, in parts; ruff clean.

| Limit | C64 | Used by the example |
|---|---|---|
| Data | 18,432 bytes | 7,158 |
| Blocks in a room | 40 | 30 and 21 |
| Variables | 250 | 17 |
| Rooms, things to carry, people | 12, 24, 8 | 2, 2, 1 |

Open: a person covering a thing on the floor is not reported. A big story may be inconclusive; then it says so.

**Next:** phase 4, the editor.

## Phase 4: the visual editor (done, 2026-12-29)

A person makes a small adventure without code. The editor is in "Rooms and story" of an adventure and works on the same data as everything else.

- **Start:** two empty rooms, the example, a copy or a template of any game (a template now loses its story texts too), or a text.
- **Map:** rooms and ways between them; new, copy with ids of its own, connect both ways or one way, start, one-way and broken ways, delete.
- **Rooms:** paint walls and ground, floor in front of and behind scenery, decoration, things, things to carry, people; areas, places to stand,
  states with their pictures, a walking preview, and the count of blocks out of 40.
- **Own pictures:** drawn dot by dot, begun from a picture of the studio, or read from a file in the browser. Up to 40, kept in the design.
- **What happens:** rules as plain sentences, conditions, effects in order, the line for everything else, things that happen on coming in.
- **Conversations:** parts and answers, a plain list, and a test from there. **Story:** beginning, endings with why nobody reaches them, what depends
  on what, hints, events, counters, usual lines.
- **Test:** faults that lead to their place, the verdict, solutions only when asked for, the story step by step with why something did not happen,
  one room on the C64 with other values, and the whole game from the beginning. Changed values are marked, and only in the test program.
- **Protection:** undo and redo, also after saving; unsaved work is kept in the browser; saving over a newer version is refused, and the own work
  stays one click away; deleting says what needs the part and offers another one in its place.

Files: `frontend/src/services/adventure.ts` and `roomPicture.ts` (no page in them, 11 tests), `pages/Adventure*.tsx`, `pages/RoomCanvas.tsx`;
server: own pictures, `blank`, `given`, `step`, `PUT /design?base=N`.

**Evidence, in Chromium against a test server:**

- **Pointer:** new game, third room added and linked, a person with a conversation that gives a key, the key opens a gate and ends the game; 23 steps
  undone and done again to the same data; reloaded unsaved, saved, reloaded, solvable. The ten other projects are the same bytes as before.
- **Keyboard only:** the same kind of game with Tab, arrows, letters, Space and Enter (637 Tab presses), then its story played to the end.
- **That game in the VICE core:** played to its ending on PAL and NTSC, all states as the rules say. Whole game, one room, and one room with changed
  values also begin in the page's emulator, and the project stays the same.
- **Picture:** the archive looks the same in the editor and in the emulator (compared by eye).
- **Layouts:** 1280 and 390 dots wide, nothing sticks out sideways.
- **A change from elsewhere:** a changed title keeps the unsaved work; a changed story shows the newer one and offers the own work back.

Found and fixed on the way: "Night sky" and "Gate open" used a block that did not exist, so a game with them could not be built (since phase 1; every
picture is now tested). Undo took the focus away, and with it the keys for undo and save.

- **Suites:** the whole backend in six parts, 1,278 passed and 4 skipped; frontend 84 of 84; ruff, eslint, `tsc` clean. The programs of the older
  engines are still the same bytes as in 0.15.0.

Open: no person has used the editor yet. It is long on a phone. Several tabs that try the same game at once can show each other's test program.

**Next:** phase 5, making and changing adventures with AI, with a stand-in for the provider in all tests.

## Phase 5: writing with AI (done with a stand-in, 2026-12-29)

**No real model was asked.** Every result below comes from a stand-in with fixed answers. How well a real model writes is not known.

- **Order of work:** a text becomes an outline that a person can change; the outline becomes a story, in batches. Or both in one go. The model
  never places a block: rooms, floors, ways and rules are built by the studio from the outline, and checked before anyone sees them.
- **Changes** are named operations (set, add, remove at a path). They are shown one by one with old and new, what they need, and what they do to
  the endings, the story check and the memory. Any of them can be left out. Accepting adds one version.
- **Questions** are answered without any change, even when the answer brings changes along. A wish that can mean two things comes back as a question.
- **Protection:** at most two repairs of an unusable answer, none after a timeout; the spending limit is checked before each question and the
  money is counted also when a job ends badly; one job at a time for a game; a stop button; a proposal for an older version is refused and can be
  fitted to the newer one, where work done by hand wins. Author, publisher and own pictures are never sent. Text in a game is marked as data.
- **Without a model** the starter comes as before, and now says what was understood from the text and what was not.

Files: `engines/adventure/outline.py`, `arrange.py`, `changes.py`, `writer.py`; `services/gamestudio_ai.py` (jobs, `ai/<id>.json` beside the
project); `/games/{id}/ai` in the API; `frontend/src/pages/AdventureAi.tsx`.

**Evidence:**

- `tests/test_gamestudio_adventure_ai.py`, 53 tests: good answers, no JSON, cut JSON, unknown operations, invented names, too long texts, conflicting
  edits, a timeout, the spending limit in the middle of a story, stopping, orders hidden in a game's text.
- **Gate, in Chromium** with a local server that speaks the protocol of a real provider: brief, outline changed by hand, story, played as a preview,
  accepted (version 2), a question, one change accepted (version 3) and taken back to the same data, a stopped job and a rejected change with
  the saved game unchanged each time. 390 dots wide, nothing sticks out.
- **Suites:** the whole backend in four parts, 1,331 passed and 4 skipped; ruff, eslint and `tsc` clean.

**Next:** phase 6, the sample game.

## Phase 6: the sample game (done, 2026-12-29)

**LAST FERRY AT MIDNIGHT** (working title) is a finished example in Game Studio, normal content in `engines/adventure/example-last-ferry.json`:
four rooms, two people, three puzzles that build on each other, two good endings, hints in up to three steps. All of it is original.
"NIGHT AT THE ARCHIVE" stays as the small starter.

- **Counted before assembly:** 14,952 of 18,432 bytes, 33 variables, 36, 20, 31 and 29 of 40 blocks. Nothing had to be left out.
- **The story:** 231 states, no dead end. A test goes through all of them: both endings stay reachable from every state until the last step.
- **Not special:** a test looks for words of the story in the engine. A second story, "SNAIL MAIL" (`tests/data/adventure-snail-mail.json`), has other
  rooms, a picture of its own, a counter, PULL and CLOSE, and a bad ending. It passes the same checks.
- **C64:** all endings of both stories with the joystick on PAL and NTSC in the quick check. In the VICE core the ferry story ended with the manifest
  on PAL and with the signed log on NTSC, every state as the rules say; the same for both endings of the snail. Pictures were looked at.
- **As every other game:** a copy makes the same program, byte for byte; the package speaks of an adventure and gives no solution away.

**Two walkthroughs** (spoilers; they are not in the manual of the game):

1. Booth: ask the clerk for the punch, HL-7. Hall: use the punch with the blank slip, the pass with the workshop door. Workshop: show the pass to the
   mechanic, use the fuse with the terminal. Pier: give the manifest to the Harbor Light. (14 moves, the shortest known)
2. The same up to the open workshop. Pier: look at the backup switch. Workshop: pick up the log book, give it to the mechanic. Pier: use the
   signed log with the switch. (17 moves, the shortest known)

The code can be guessed; the board in the hall tells it. That is meant: a wrong code costs nothing.

Found and fixed on the way:

- A rule for giving something to a thing (not a person) worked on the C64, but the rules in Python did not know it. So the check and the test desk
  said nothing about it. Both agree now.
- After a pause in a rule, the player stood on the text of the ending. Hats touched the line under the title.
- A title of an adventure may have 22 letters.

Open: no person has played it; nobody has listened to it; no real C64.

**Next:** phase 7, going on with a game (codes), packaging and the checks for a release.

## Phase 7: going on, packaging, and the hard cases (done, 2026-12-29)

**Three things that are kept apart:** versions of a project (in the studio, never lost), the state set for a test in the editor (never saved, and its
codes don't fit the game), and the progress of a player (a code).

- **Codes** (engine 0.2.0): MENU, SHOW A CODE FOR LATER; MENU, GO ON WITH A CODE. Entered by pointing or on the keyboard. The ferry story has 8 signs,
  the archive 6, the snail 7. How they work and what they refuse: `engines/adventure/README.md`.
- **Limit, said in the manual:** the player stands at the entrance of the room, not where they stood. No code during a talk.
- **Nothing is written to a disk.** Saving to a disk was left out: the free ROM can't write files, a disk of the library is not to be written to,
  and a code works everywhere.
- **Gates:** the quick check of a build now also shows a code, refuses a wrong one and goes on with the right one, on PAL and NTSC. The other
  gates stay as they were; a person still has to play, check the name and approve.
- **Manual in the package:** controls, what is needed, codes, what the game does not do. No solutions: a test looks for them.

**Evidence:**

| What | How | Result |
|---|---|---|
| Codes in Python | 900 states of three stories, each sign changed to each other one, neighbors changed | all as expected |
| Codes on the C64 | 36 states shown and 36 entered, PAL and NTSC, 25 random codes refused, both endings after going on | the same as Python |
| Codes in VICE | Browser Play, PAL: shown, typed wrong, deleted, half typed and half pointed | goes on |
| D64 | Cold start in the VICE core with a 1541 ROM; the code of the PRG entered | goes on |
| Ferry in VICE | PAL 16 of 16 states, NTSC 19 of 19, a different ending each | right |
| Largest game | 12 rooms, longest title, texts up to the last 260 bytes | plays to its end |
| Clumsy hands | Pointer at all edges, button held, two clicks, clicks while a room changes, places outside the picture | nothing breaks |
| Names, texts, pictures | Longest names in the command line; pages of 38 x 6; a missing picture is named before a build | fits |

Looked at by eye: the menu, both code screens, title and room after going on. Not done: a person playing, listening, a real C64.

The program of the ferry is 29,566 bytes; about 14,950 of 18,432 bytes for its data are used.

### Limits

| In a game | At most |
|---|---|
| Rooms, people, things to carry, things in rooms | 12, 8, 24, 96 (20 in a room) |
| People in a room beside the player | 2 |
| Rules, conversations, endings, hints | 200, 24, 8, 24 |
| Tests and deeds in a rule | 6 and 12 |
| Different blocks | 40 in a room, 255 in the game |
| Things to remember | 250 |
| Data | 18,432 bytes |
| Name of a thing to carry, of a thing in a room, title | 11, 16 and 22 letters |
| Code to go on | 60 signs, otherwise none |

## Phase 8: can another studio be added? (done, 2026-12-29)

Yes, with a folder, two names and an editor component. `add-a-studio.md` lists every change, what a role-playing game could reuse, and the targets.

- `tests/lamp_puzzle` is a complete small puzzle, registered only in a test. It uses the shared projects, changes, checks of an AI answer (a
  stand-in), build, tests, gates and package. The app does not show it.
- Found on the way: comparing two versions of a design failed for a kind of game without pictures of its own. Fixed in `services/gamestudio.py`.
- The rules and conversations load without the rest of the adventure engine. They stay where they are until a second game uses them.
- Not shown: an editor for the puzzle on the page (each kind of game needs its own), and the puzzle in VICE.

## For the person who makes games

1. **Switch it on:** Game Studio in the menu, "Switch on". It is off by default. Off again: Settings, `GAME_STUDIO_ENABLED`. Games are kept.
2. **Open an example:** Adventure Studio, "LAST FERRY AT MIDNIGHT". It opens as a copy of your own, built and ready.
3. **Play:** "Play in the browser". Arrows and Space, or the mouse.
4. **Change a puzzle:** open "Rooms and story", choose a rule, change it, Save. "Is it right?" says whether the story can still be finished, and
   "Show me the solutions" gives the way to each ending.
5. **A new game:** write a sentence, or begin empty with two rooms.
6. **The files:** approve the design, then build. PRG and D64 are beside the build. The package holds both with manual, cover and checksums.

**From this checkout:** `cd backend`, then `GAME_STUDIO_ENABLED=true SIMULATE_C64=true uvicorn app.main:app --port 8064`. The page has to be built once:
`npm ci && npm run build` in `frontend`. In PowerShell: `$env:GAME_STUDIO_ENABLED="true"` first, on a line of its own.

### When something is wrong

| What you see | What to do |
|---|---|
| "This game can't be built yet" | Each line names the place and a repair |
| "The game needs … bytes" | Take out texts or pictures from the largest part, which is named |
| A dead end | "Is it right?" shows a way into it. Usually a thing can be lost that is needed later |
| "THIS CODE DOES NOT FIT" | Look for a wrong sign. After a change of what the story remembers, old codes are gone |
| The disk does not start in the browser | It needs the ROM of a 1541. Use the PRG |
| The mouse does nothing | Only games of the studio's own library entry read it. Arrows and Space always work |

**Back to an older app:** saved games stay in their folders, and finished builds keep their own program. Version 0.19.0 and older take titles of at most
21 letters: an adventure whose title has 22, as LAST FERRY AT MIDNIGHT, is listed there as unreadable until the newer app is back or the title is shorter.

**All together, 2026-12-29:** 1,410 backend tests passed and 4 were skipped, 91 frontend tests passed; ruff, eslint, `tsc` and the build are clean. The
programs and disks of Cavern Keys, Super CRM Brothers, CRM: THE GAME and Star Patrol are the same bytes as in 0.19.0, and sentences lead to the same
kinds of games.
