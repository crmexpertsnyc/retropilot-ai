# Space shooter engine for the C64

Version 1.3.0, MIT license, original code. One player, stars that scroll down, waves of four kinds of enemies, bosses, things to
catch, SID music and effects. `generate(spec)` gives one 6502 source text for `app/library/asm6502.py`.

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. It never changes for a game. |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `art.txt` | Asset template: the left half of each sprite, 12 x 21 dots; the right half is its mirror. `.` empty, `1` shared dark, `2` own color, `3` shared light |
| `engine.json` | Facts for the Engine Registry |
| `example.json` | The design of the example game: 10 levels, 3 bosses |

To change a picture, edit `art.txt` and keep its size. `auto_plan()` in `spec.py` makes the levels of a design
without `plan`; `levels()` turns either kind into numbers for the engine.

## Parameters

The fields of `GameSpec` in `app/gamestudio/spec.py`, with their limits. Speeds, fire and strength are percentages of the normal game.
A boss comes at most once in a level.

## Levels and waves

`plan` is a list of levels made by hand: speed and fire in percent, a boss or not, and 1 to 12 waves. A wave has its enemies (one to
four kinds, drawn by lot), how many, a formation, the time between two enemies, the time before the first, and whether it waits until
the screen is empty. Times are in pictures (1/50 second) of a normal game; a hard game is faster. An empty `plan` means: levels from
the numbers, one long scattered wave each.

| Formation | Start | Step |
|---|---|---|
| `scattered` | by lot | |
| `left`, `middle`, `right` | that place | 0 |
| `stairs-right`, `stairs-left` | one rim | a fifth of the width; turns round at the rim |
| `sides` | left rim | the whole width, so left and right take turns |
| `row` | centered, at most 6 | all in one picture, after the screen is empty |

Weavers swing far, so waves with them use the middle half of the screen. New enemies of one level may come for at most 3 minutes.
`generate(spec, first=n)` makes a copy whose games begin at level n + 1, to try a level. Builds always begin at the first.
The tables `lvfirst` and `wv...` stand at the end of the program: 8 bytes for each wave.

## Two players

With `two_players` left and right on the title page choose one or two; `turns.asm` is only in games that want it. They take turns with one
joystick: after a lost ship and after each level. `turnat` lists what belongs to a player; `swap` exchanges it with `other`. A level goes on with the
wave where it stopped: those who were on the screen come again (`rcount`), and a boss keeps the hits he took (`rboss`). `waiting` is not 0
while the other one still has ships. A trial of one level has one player.

## Memory

| Address | Use |
|---|---|
| `$0002-$00FF` | Variables (the KERNAL gets its own copy back while it saves) |
| `$0340-$0357` | The game's report, see below |
| `$0370-$039F` | Stars |
| `$03A0-$03B0` | What belongs to the player who waits; only with two players |
| `$0400-$07FF` | Screen and sprite pointers |
| `$0801-$1FFF` | BASIC line `SYS 2061`, engine, tables, texts |
| `$2000-$27FF` | Characters, with the title picture |
| `$2800-` | Sprites, then tunes and note tables (a usual game ends near `$3300`) |

## The game's report (telemetry)

24 bytes at `$0340`, written once for each picture. The rules test, VICE and a real C64 are all read the same way.

| Byte | Meaning |
|---|---|
| 0-4 | `RPGS` and the version of this layout, 1 |
| 5 | State: 0 title, 1 ready, 2 play, 3 clear, 4 over, 5 win, 6 pause |
| 6-7 | Counter of pictures, low byte first |
| 8, 9 | Level, lives |
| 10-15 | Score, one digit in each byte |
| 16 | 1 on PAL, 0 on NTSC |
| 17, 18 | Enemies hit, bosses beaten |
| 19 | Most raster lines used for one picture, divided by 2 |
| 20, 21 | Joystick, x of the ship |
| 22, 23 | Strength of the boss, weapon |

## The high score on disk

The disk image holds the file `HISCORE` (SEQ, 13 bytes): `RPHS`, two bytes made from the title, six digits, a check byte. The game
reads it at the start from the drive in `$BA`. After a new record it deletes the file and writes it again. **It writes only if it
found its own file at the start**, so a disk of something else is never changed. Without a drive, with a write-protected disk, with the free
Open ROMs KERNAL (its file writing hangs with a 1541, seen in VICE; the game knows it by `OR` at `$E4B9` and only reads), or
started as a PRG, the score lasts until the C64 is switched off. If the power goes away between deleting and writing, the file is
gone and later scores are not saved; a fresh copy of the disk image puts that right.

While it saves (a second or more on a 1541) the picture stands still with the word SAVING and there is no sound.

| Address | Use |
|---|---|
| `$CD00-$CD22` | The file, and whether it may be written |
| `$CE00`, `$CF00` | Zero page of the game and of the KERNAL, whichever is not in use |

## Measured

Default speeds, 10 levels, 3 bosses. Rules test: 99% of the pictures need at most 6,800 of 19,656 cycles on PAL and 5,800 of 17,095
on NTSC, before the time the VIC takes. The most seen in VICE was 88 of 312 lines (PAL) and 92 of 263 (NTSC), at 50 and 60 pictures a
second. With every speed at 250% and 20 levels the most was 132 lines.

## Hardware

Uses only documented 6502 instructions, VIC-II, SID and CIA 1, and finds out PAL or NTSC by itself. Tried in VICE x64sc on both.
**Not tried on a real C64 yet**, and nobody has judged the sound by ear.

## Known limits

- The high score is saved only when the game was started from its own disk; see below.
- At most 6 enemies, 8 shots of the player and 6 enemy shots at once: there is no sprite multiplexer.
- Stars instead of a landscape. Two players take turns. One SID.
- RESTORE is ignored while the game runs. To leave, reset the C64.
