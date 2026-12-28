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
