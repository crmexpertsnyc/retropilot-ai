# Service lanes engine for the C64

Version 1.2.0, MIT license, original code and art. (The names and the logo in `example.json` are trademarks of CRM Experts Online and not under this license.) One player behind up to four counters. Guests come closer from the right; the player
sends something down a lane, and whoever was served sends something back that has to be caught. What the people, things, counters,
levels and ranks are called comes from the design, so the same engine makes an office, a diner or a shop.

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. `; include name` takes a part from `../common/`, which the space shooter uses too |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `design.py` | The design (`LaneSpec`), the levels made from its numbers, and the words the studio understands |
| `studio.py` | What the studio needs: test player, steps for VICE, cover, manual, store text |
| `pilot.py` | The test player. `emulator_run.mjs` holds the same rules for VICE |
| `art.txt` | People from two parts, 15 rows and 6 rows of legs, looking left; and the things. `.` empty, `1` shared dark, `2` own color, `3` skin |
| `bonus.asm`, `scenes.txt` | The bonus rounds; the backdrops |
| `engine.json`, `example.json` | Facts for the Engine Registry; the example game "CRM: THE GAME", eight levels |

## Rules

- Up and down change the lane, at once and then every 9 pictures; it goes round from the last to the first. Right walks along the counter.
- One press of fire sends one thing. At most three things and four people are in a lane.
- A life is lost when a guest reaches the end, when a thing leaves by the door unwanted, and when something comes back to a lane the
  player is not in. The game says which it was. The people who were not served yet come again.
- Points: 100, 300, 1,000 and 2,500 for the four kinds, 500 for a catch, times two after 5 successes in a row, then 10, 20, 30 for up
  to five. A level without a mistake: 5,000. Each 10 % of satisfaction at the end of a level: 100. An extra life every 100,000 points.
- The third kind wants two things. After the first it steps back.
- Satisfaction begins at 80 %, plus 3 for each guest served, minus 15 for a mistake. Cash is only shown in the report.

## Power-ups

With `boosts` one comes down a random open lane after about 7 seconds, then about every 10, not for the last two guests of a level. It uses a free place of a
thing (`ist` = 3) and is caught like an answer. The five come one after the other. `boon` is the one that works, `boleft` how long still.

| `boon` | Effect | Time |
|---|---|---|
| 1 | Points count twice, on top of the combo | 10 s |
| 2 | Guests who come walk at half speed | 10 s |
| 3 | Satisfaction 100, all who come step back | at once |
| 4 | Answers in other lanes are caught | 12 s |
| 5 | The next mistake costs nothing, all step back | up to 20 s |

Names are `boost_names`, up to 18 letters. A mistake or the end of a level ends what works.

## Hazards

`plan[].hazards` says which can happen in a level; one of up to four is drawn by lot. Only one is there at a time, never together with a power-up, and not
for the last two guests. `hz` is the hazard, `hzw` counts while it is announced (3.6 seconds, a sound and a text), `hzleft` while it lasts.

| `hz` | In a design | Effect | Time |
|---|---|---|---|
| 1 | `stop` | One lane stands still: guests, things and throwing. It is dark; the others go on | 6 s |
| 2 | `slow` | What the player sends flies at half speed | 8 s |
| 3 | `hurry` | Guests walk 1.5 times as fast | 6 s |
| 4 | `crowd` | Two more guests come | at once |

A mistake ends the hazard. Names are `hazard_names`, up to 20 letters.

## The boss

A level with `boss` has a machine instead of an end of guests: `customers` is how many hits it takes. It uses the last of the four places for people in
every lane (`cst` = 5 where it is, 4 where it is not), so sprite 7, twice as wide. It changes the lane after about 4 seconds, sooner after a hit, never
while something flies to it. The power-up for a fresh start hits it too. When it is beaten all go home and it gives 10,000 points on top.

## Bonus rounds

`plan[].bonus` puts one after a level (not after the last): `catch` sends 20 things down the lanes, `hit` shows 20 targets for three seconds each. 500 points
for each, so at most 10,000; combos do not count and nothing can be lost. The code is in `bonus.asm` and stands behind the pictures, since the room
below `$2000` is almost used up. States 7 (round) and 8 (its result).

## Backdrops

`scenes.txt` has nine, each two pictures of 32 x 16 dots. The room always shows the characters 109 to 124; at the start of a level the dots of its
backdrop are copied there. `plan[].scene` names one; `auto` takes one that fits the name of the level, else the next one.

## Pages before a game

Logo (6 seconds, if there is one), title (12), power-ups (12), and again. Fire starts a game from any of them. `logo` is a text made by `../../picture.py`:
up to 38 x 18 characters on black or white, with a character set of its own whose first 64 are letters. The page is stored as pairs of a number and a byte.

## Levels

`plan` is a list of levels: a name, 2 to 4 open counters, speed in percent, how many people, the time between two in pictures (1/50
second of a normal game), and who comes: up to eight entries, drawn by lot. People of one level may come for at most 3 minutes. An empty `plan` means:
levels from the numbers. `generate(spec, first=n)` makes a copy whose games begin at level n + 1.

## Picture

No interrupts. The eight sprites are used again in every lane: the registers are written at the lines 59, 99, 139 and 179 (`bandat`),
in the gap above each lane, and all other work begins below the last one. In a lane sprite 0 is the player, 1 to 3 are things, 4 to 7 are people.
That work has to end before line 59 of the next picture, which is tighter on NTSC; `checks.py` and byte 19 of the report watch it.

## Memory

| Address | Use |
|---|---|
| `$0002-$00FF` | Variables |
| `$0340-$0357` | The game's report, see below |
| `$0400-$07FF` | Screen and sprite pointers |
| `$0801-$1FFF` | BASIC line `SYS 2061`, engine, tables |
| `$2000-$27FF` | Characters: font, power-ups for their page (64 to 94), room (96 to 108), backdrop (109 to 124), title picture (128 to 255) |
| `$2800-$2E7F` | Sprites |
| `$3000-$37FF` | Characters of the logo, if there is one |
| behind them | Logo page, room, tunes, texts |
| `$C000-$C1FF` | People, things, sprite lists |
| `$CD00-$CFFF` | High score file and the two copies of the zero page |

## The game's report (telemetry)

24 bytes at `$0340`, laid out as in the [space shooter](../space_shooter/README.md). Different meanings: 17 people served, 18 things
caught, 19 raster lines after line 59 divided by 2, 21 lane (0 to 3), 22 satisfaction, 23 mistakes.

The high score on disk works as in the space shooter.
