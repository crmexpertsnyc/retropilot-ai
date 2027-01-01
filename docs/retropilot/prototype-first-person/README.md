# Prototype: a first-person view on the C64

Not part of RetroPilot. The engine that came from it is `backend/app/gamestudio/engines/maze` (0.39.0). It answers one question: how fast can a C64 without extras show a maze from inside?

**25 pictures a second** on a PAL C64 in VICE (41 pictures in 1.6 s while turning, 52 in 2.1 s while walking). NTSC and a real C64 were not tried.
Everything is original: own program, map and patterns; nothing comes from another game.

- 40 columns, each one ray through a map of 16 by 16 cells; heights to one dot. Characters in four colors, two pictures in turn at $0400 and $3400.
- A picture costs 26,000 to 38,500 cycles without enemies. That leaves little: with enemies, about 17 pictures a second are to be expected.
- `make.py` writes the tables and builds `first-person.prg`. Joystick in port 2: left and right turn, up and down walk.

## From here to a kind of game

1. Rules: health, shots, doors that open, keys, an exit, points, several levels, sound, pause, the report for testers.
2. Enemies and things as sprites in a few sizes, hidden behind walls column by column.
3. A test player and a search that proves each level can be finished, as the other engines have.
4. Maps by lot, a map editor, pictures, manual, cover, preview, words the studio understands.

## C64 Ultimate

A game for the Ultimate alone should be a separate choice, "C64 Ultimate", because it would not run on a C64. According to its documentation, read
only through a web search so far, `$D031` sets the speed (bits 0 to 3) and switches bad lines off (bit 7) when "Turbo Control" is set to
"U64 Turbo Registers", and memory expansions of 16 MB are there. Sources name 48 MHz or 64 MHz as the most, by model. Before anything is built:
read the speeds back on the owner's machine, and find out what a game sees when the setting is off.

| More speed and memory would allow | What a plain C64 does |
|---|---|
| This view with finer walls and patterns, more enemies at once | 40 columns, plain patterns, few enemies |
| Larger worlds, many more levels without loading | what fits into 64 KB |
| Long tunes and spoken words | short tunes |
| Large animated pictures between levels | texts |
