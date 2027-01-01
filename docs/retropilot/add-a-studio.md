# Adding a studio or an engine

A **studio** is where a person makes a kind of game. An **engine** runs one set of rules on one machine. Projects, versions, spending limits,
AI checks, builds, tests, gates, playtests, packages, the library and copying are shared: a new engine writes none of them.

The working example is `backend/tests/lamp_puzzle`, a small puzzle that is registered only in `test_gamestudio_new_studio.py`. That test goes from
a sentence over changes, a wrong and a right answer of a stand-in for a model, build, tests and gates to the package. The app does not offer it.

A real one is the Puzzle Studio (`engines/puzzle`, `PuzzleEditor.tsx`), added in 0.28.0 with just the places in this table. The Racing Studio (`engines/racing`,
`TrackEditor.tsx`, 0.29.0) and the 3D Studio (`engines/maze`, `MazeEditor.tsx`, 0.39.0) followed the same list.

## The smallest change for a new studio

| Where | What | Lines in the example |
|---|---|---|
| `engines/<name>/engine.json` | Facts: id, genre, studio, editor, input, actions, limits | 18 |
| `engines/<name>/studio.py` | The design, its words, a player for the tests, cover, manual, store text | about 140 |
| `engines/<name>/__init__.py` | `generate(spec)`: the design as source | about 45 |
| `engines/<name>/engine.asm` | The fixed rules; `; include input` and others from `engines/common` | about 300 |
| `engines/<name>/example.json`, `README.md` | A finished game; what the engine can do, its memory, its report at `$0340` | |
| `engines/__init__.py` | One line in `STUDIOS`, one name in `EDITORS` | 2 |
| `frontend/src/services/gameKinds.ts` | Fields and example sentence | about 10 |
| `frontend/src/pages/GameStudioPage.tsx` | One case that opens the new editor component. Without it the page shows the editor for waves, which does not fit | 1 and the component |

No change in the service, the API, the database, the AI connection, the package or the emulator.

## What an engine has to offer

- **The design** (`Spec`) is a pydantic model that refuses unknown fields. Shared code reads `title`, `tagline`, `author`, `platform`, `genre`,
  `formats`, `joystick_port`, `music`, `mood`, `music_seed`, and calls `changed(fields)`. `Level` describes one level for a model.
  A design cleans its own texts to the letters of the C64 (`assets.clean`).
- **Functions of `studio.py`:** `matches`, `from_text`, `change`, `short`, `auto_plan`, `levels`, `level_changes`, `drawings`, `cover`, `manual`,
  `listing`. Constants: `MOVES`, `AI`, `AI_LEVELS`. Look at the example for the smallest form of each.
- **Tests of a build:** `logic_checks(build, spec)`, or the usual fields for games with lives and levels. For VICE also `emulator_steps`.
- **Only when needed:** `problems` (stops a build, with a repair), `review` and `step`, `blank`, `unnamed` (for copies without the maker's texts),
  `writer` (stories in steps), `WORKS`, `disk_files`.
- **The program** has the labels `start`, `wf1`, `waitframe` and `sfxsave`, waits for the picture as the other engines do, and keeps the
  report of `$0340`: its mark, the state, the picture counter, PAL or NTSC. The gates depend on it.
- `register` refuses an id or a genre that exists already, and unknown studios, editors and actions. A project or a model can never name a module.

## A role-playing game later (a plan, not built)

`adventure/world.py` and `adventure/model.py` hold conversations, conditions, deeds, flags, counters and the search for dead ends. They import
nothing but pydantic: no pictures, no C64 source, no editor. A test loads them alone and talks to both people of the ferry story.

An RPG would keep `Test`, `Deed`, `Talk`, `Rulebook` and `Game`, and bring its own map, fights and numbers. When it exists, these two files move to
`engines/common`. Not before: with one user nobody knows which parts are really common. The C64 part (`script`, `holds`, `answers` in `engine.asm`)
would need its own copy or an include then.

## Targets

| Target | State | What shows it |
|---|---|---|
| C64 PRG | **Verified in VICE**, PAL and NTSC; not on a real C64 | Both endings of two stories, every variable after each move; codes |
| C64 D64 | **Partial:** started cold in the VICE core and a code entered (PAL); needs the ROM of a 1541, which is not free | Browser Play with the owner's ROM; the build test reads the disk back |
| Browser emulation | **Verified** in Chromium with mouse and keyboard; this is VICE in a page, not a browser game | Browser Play of the PRG |
| Standalone HTML5 | **Unsupported** for adventures. Super CRM Brothers is a browser game of its own, not an export of this engine | |
| Amiga | **Planned**, nothing built | |
| Desktop | **Planned**, nothing built | |

A new target gets an entry in `platforms.py` and an engine that reads the same `World`:

- **Data:** `World` holds no addresses and no C64 bytes. `Rulebook` gives the chains; only the tables in `__init__.py` are for the C64.
- **Text:** `text_bytes` breaks lines at 38 letters and 6 rows. Another screen needs its own limits, and `review` has to count with them.
- **Input:** the player gives a verb and one or two things. Mouse, finger or pad only have to say which.
- **Pictures:** rooms are 20 x 8 blocks of 16 x 16 dots with four colors. They can be shown larger; new art would need its own set.
- **Memory:** `limits` and `sizes` count for the C64. Another machine brings its own numbers and names what is too big in the same way.
- **The same rules:** `explore` gives the shortest way to each ending, and the test player keeps every variable after each move. A new target is
  right when it gives the same list. Codes to go on (`codes.py`) can be made and read there too.
