# Racing engine for the C64

Version 1.3.0, MIT license, original code and art. A race seen from above: laps on a winding road against up to six rivals. The road scrolls
dot by dot over the whole picture while the cars drive up.

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. `; include name` takes a part from `../common/` |
| `turns.asm` | Two players who take turns; only in games that want it |
| `roll.py` | Writes the long copying loops that move the road |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `design.py` | The design (`RacingSpec`, `Track`) and the words the studio understands |
| `model.py` | The rules in whole numbers, the line around a track, and a driver |
| `layout.py` | Makes tracks by lot |
| `ground.py` | The road as characters, with kerbs and cut corners |
| `pilot.py` | The test player: it drives like `model.drive` and compares the memory of the C64 with `model.py` |
| `studio.py` | What the studio needs: checks, steps for VICE, cover, manual, store text |
| `art.txt`, `tiles.txt` | 10 sprites of 12 x 21 dots; pictures of the ground, 8 x 16 dots, in five looks |
| `engine.json`, `example.json` | Facts for the Engine Registry; the example game "FIVE ROADS HOME", five tracks |

**The rules exist three times: `engine.asm`, `model.py` and `frontend/src/services/trackPlan.ts`.** Whoever changes one changes all. The
tests compare them: the program with the model step by step, the model and the page through `frontend/tests/racing-rules.json`.
`python -m tests.racing_rules` in `backend/` writes that file anew.

## Tracks

`plan` is a list of tracks: `name`, `look` (`auto`, `country`, `desert`, `snow`, `city`, `coast`), `laps` (1 to 5), `rivals` (1 to 6), `pace` (1 to 9), `goal`
(the last place that goes on), `tank` (rows that a full tank lasts, 20 to 240; 0: no fuel is needed) and `rows`: 60 to 160 rows of 20 letters, 1,200 rows for all tracks together. The first row is the starting
line, and after the last row comes the first again. A cell is 16 x 16 dots of the screen.

| Letter | Cell | Letter | Cell |
|---|---|---|---|
| `-` | road | `+` | boost |
| `.` | ground, slow | `T` | tree, stops the car |
| `i` | slippery road | `H` | house, stops the car |
| `o` | oil, the car spins | `w` | water, stops the car |
| `f` | fuel, fills the tank | | |

An empty `plan` means: tracks by lot, from `levels`, `laps`, `rivals`, `difficulty`, `pieces` and `layout_seed`. `problems(spec)` names every track
without a road of three cells all the way around, and every track on which the studio's own driver misses the place that is needed. The
studio does not build such a game.

## Rules

- 50 steps a second, on NTSC too: there every sixth picture is left out.
- Up or fire speeds up, down brakes. Beside the road a car is slow. Bends at full speed need room, more so on a slippery road.
- On oil the car spins and can't be steered for a moment. A boost makes it faster than the rivals for a moment.
- A tree, a house or water costs a second. The car goes on from the middle of the road, and for a moment nothing can hit it.
- With a tank each row costs one. `f` fills it. When it is empty the car is as slow as beside the road, except on a boost, so it can always get to
  the next pump. Rivals need no fuel. The line leads over every pump, and the driver of the studio with it.
- Rivals keep to the line that `line_of` finds, each a little beside it. Who drives into one from behind is slowed and pushed aside.
- The place at the finish decides: good enough goes on, too late costs a try. Points: 3,000, 2,000, 1,000, then 500.

## Shots

With `shots` (1 to 9 for each race) the button fires instead of being gas. One shot flies at a time, straight up the screen and 5 dots a step
faster than the car. It goes over trees and houses. A rival that is hit stands for 80 steps (`rwait`, the same counter as after a bump) and is
shown spinning. Rivals don't shoot. These rules stand only in `engine.asm`: the driver of the studio never shoots, so a track it finishes well enough
can be finished without a shot, and the comparison with `model.py` holds.

## Two players

With `two_players` up and down on the title page choose one or two. They take turns with one joystick, one race each, and have a track, tries,
points and a color of their own. `turnat` lists what belongs to a player; `swap` exchanges it with `other` at `$03A0`. `waiting` is not 0
while the other one still has tries. A trial of one track has one player.

## Memory

| Where | What |
|---|---|
| `$0400`, `$3400` | Two screens that take turns, one is shown while the other is built |
| `$0801` | Engine and tables, below `$2000` |
| `$2000`, `$3800` | Letters; characters of the road and of the panel |
| `$2800` | Sprites |
| `$3000` | The panel at the bottom |
| `$4000` | Copying loops, tiles, tunes, tracks, texts. The largest game ends at about `$B600`, behind the BASIC ROM, which is off |
| `$CC00` | Rivals, and the joystick of the last 64 steps for a tester |
| `$CD00` | The file with the high score |

## Report

`$0340` as in the other engines. Here `kills` counts finished tracks, `bosses` crashes, `x` is where the car is, `lives` are the tries left;
22 is the place and 23 the lap.

## Known limits

Seen from above only. The road goes only up the screen, so a track can't turn back on itself. Rivals never brake and never leave their line
except to pass around a car they touched. Never tried on a real C64.
