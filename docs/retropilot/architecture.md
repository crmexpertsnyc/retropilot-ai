# Architecture

```
page /game-studio ─ REST /api/gamestudio ─ services/gamestudio.py ─ DATA_DIR/gamestudio/<game>/
                                                  │                    project.json, builds/<build>/
        ┌──────────┬───────────┬──────────────────┼─────────────┬─────────────┐
      spec.py   engines/     build.py          checks.py     emulator.py   release.py
      design    registry     assembler, D64    rules test    VICE          gates, ZIP
        │                                                        │
   app/ai (only when allowed)                        the C64: app/ultimate (run_prg, readmem)
```

`agents.py` runs every step with a time limit, a number of tries, a cost limit and a record. No step can start another one.

## Rules

1. **A model only fills in fields.** Its answer is checked by `GameSpec`; unknown fields are dropped and values outside the limits
   are refused. It never writes code that is run.
2. **Source can't run anything on the computer.** The assembler turns text into bytes inside the app. The result only runs in the
   rules test, in an emulator or on a C64.
3. **The same design gives the same bytes.** Each build is made twice and compared.
4. **Evidence belongs to one build.** A new build starts with none. Files are compared with their checksum before each use.
5. **Built, seen in an emulator, seen on hardware and played by a person are different states.** The simulated C64 never counts.
6. **A person decides.** Design, each start on a C64, name check and release need a person. MCP agents can only read. A release
   can be approved on the console's own computer or after signing in with the password.
7. **Nothing is published.** The app makes files and says what to do.

## The game's report

Each game writes 24 bytes at `$0340` with its state, score and timing. The rules test, VICE and the C64 are read the same way, so
one definition of "it works" covers all three. The layout is in the engine's README.

On a C64 the app reads this block several times and compares the program in memory with the build. The state "hardware validated"
needs the same program, a counter that moves, and a device that is not the simulator.

## Adding an engine

A folder in `gamestudio/engines` with `engine.json`, `README.md`, `example.json`, `__init__.py` with `generate(spec)`, and `studio.py`:
the class of its design, the words it understands, a test player, the steps for VICE, and cover, manual and store text. It needs
the same report block and the labels that `logic.py` and `checks.py` use. Joystick, texts, sound and the high score on disk are in
`engines/common` and shared by all engines. Each design says its `genre`; `engines.load` finds the class for it. The page's fields for a kind of game are in
`frontend/src/services/gameKinds.ts`.

`engines.from_text` gives an idea to the engine whose words fit best. If none fits, it says so and makes nothing.

## Adding a platform

An entry in `platforms.py`, an engine, and an emulator adapter. Planned only after the C64 has shown that it works and sells.

## Settings

| Setting | Default | Meaning |
|---|---|---|
| `GAME_STUDIO_ENABLED` | off | The whole feature |
| `GAME_STUDIO_CLOUD_AI` | off | May send design texts to an AI on the internet |
| `GAME_STUDIO_USD_LIMIT` | 1.00 | Most AI money for one game. The highest price of a call is compared with it before the call |
| `ITCH_API_KEY`, `VERCEL_TOKEN` | empty | Secrets for publishing browser games. Used only after a confirmed click by the owner |
