# Maze engine for the C64: a shooter seen from inside

Version 1.6.0, MIT license, original code and art. The player walks through mazes that are seen through their own eyes, shoots machines, finds
keys and looks for the way out. Nothing in it comes from another game: no map, picture, name, tune or line of code.

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. `; include name` takes a part from `../common/` |
| `turns.asm` | Two players who take turns; only in games that want it |
| `view.py` | Tables and unrolled loops for the picture: squares, rays, columns, wall patterns, sizes |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `design.py` | The design (`MazeSpec`, `Maze`) and the words the studio understands |
| `model.py` | What the letters mean, what can be reached with which key, the shortest way out |
| `layout.py` | Makes mazes by lot |
| `pilot.py` | The test player: it reads the memory of the C64 and steers only with the joystick |
| `studio.py` | What the studio needs: checks, steps for VICE, cover, manual, store text |
| `art.txt` | 18 pictures of 12 x 21 dots |
| `engine.json`, `example.json` | Facts for the Engine Registry; the example game "NIGHT CIRCUIT", five mazes |

## Mazes

`plan` is a list of mazes: `name`, `look` (`auto`, `vault`, `cellar`, `station`, `ruins`, `lab`) and `rows`, 16 rows of 16 letters seen from above.

| Letter | Cell | Letter | Cell |
|---|---|---|---|
| `#` `2` `3` `4` | walls in four colors | `g` | sentry: stops, aims, shoots |
| `.` | nothing | `c` | crawler: fast, hurts when it is beside you |
| `+` | door | `w` | warden: slow, many hits, hard shots |
| `R` `B` | door that needs the red or blue key | `r` `b` | red, blue key |
| `E` | the way out, in place of a wall | `o` | crystal, 250 points |
| `P` | the start | `h` `a` | health, charge with 10 shots |
| `S` | hidden door | `K` | the boss, at most one |
| `H` | heavy blaster | | |

A hidden door looks like the wall beside it, in the maze and on the map; walking against it opens it and gives 500 points. The way out and its keys
may never need one. `hidden` puts a room behind one into mazes made by lot (`layout.hide`), where there is a room nobody has to go through.

At most 24 enemies and things. An empty `plan` means: mazes by lot, from `levels`, `difficulty`, `enemies`, `locks` and `layout_seed`. `problems(spec)`
names every maze that is open at the outside, has no start or no way out, or has something nobody can get to. The studio does not build such a game.

The boss is a warden in another color that takes `boss_hits` shots (4 to 20), and nothing spoils its aim. The way out stays shut until it falls; that
gives 2,000 points. At half of its strength it wakes everybody in the maze. Stars in the last line show what it still takes. `boss` puts it on
the way out of the last maze made by lot (`layout.guard`).

The heavy blaster (`H`) makes every hit count twice, also on the boss, and gives 10 shots. It is kept from maze to maze until a life is lost. `blaster`
puts one into the middle maze made by lot (`layout.arm`), always where nobody needs a hidden door.

## Steps to the side

With `sidestep` down together with left or right moves the player at a right angle to where they look, as fast as walking and with the same test for
walls. Nobody turns meanwhile. Without it down and left walks back in a curve, as games before version 1.6.0 do.

## Two players

With `two_players` up and down on the title page choose one or two. They take turns with one joystick, after each lost life and each maze. `turnat` lists
what belongs to a player; `swap` exchanges it with `other` at `$03A0`. A maze begins anew with every turn, so nothing of it has to be kept. `waiting`
is not 0 while the other one still has lives. A trial of one maze has one player.

## How the picture is made

- 40 rays, one for each column of letters, go from cell to cell until they meet a wall. Products come from tables of squares, not from loops.
- The distance picks a height; an unrolled loop for each kind of column writes the letters. Eight patterns make walls, doors and the way out.
- Two screens take turns, so nobody sees how one is drawn. Machines and things are sprites in seven sizes, made once at build time.
- The nearest three are shown. Each third of a sprite that a wall hides is cut out, column by column, against the distances of the rays.
- About 45,000 cycles a picture, so about 20 a second. The clock of the game counts pictures of the television, so a slow picture never slows
  the game down. NTSC leaves out every sixth step.

- **Full speed:** a C64 Ultimate whose Turbo Control is set to "U64 Turbo Registers" has the speed in `$D031`. Where that reads `$FF`, as on every
  other C64, nothing changes. Otherwise the engine chooses the fastest (`quick`), keeps the upper half of the register, and goes back to the usual speed
  while it writes the high score (`slow`). Then there is one picture for each of the television. The quick check has such a processor
  (`logic.Machine(turbo=6)`); it stops when the drive is used at full speed. Not tried on a real C64 Ultimate.

## Memory

| Where | What |
|---|---|
| `$0801` | The engine |
| `$4000`, `$4400` | Two screens that take turns |
| `$4800`, `$5000` | Letters of the view; letters of the texts |
| `$5800` | Twelve places for sprites with a part cut out |
| `$5B00` | All pictures in all sizes |
| `$8000` | Tables, mazes, texts, tunes; the largest game ends below `$C000`. The BASIC ROM is off |
| `$C000` | The maze in play, machines and things, distances |
| `$CD00` | The file with the high score |

## Report

`$0340` as in the other engines. Here `kills` counts machines, `bosses` finished mazes, `x` is how far the player has turned since the start of the
maze (128: not at all), 22 is health and 23 the shots. `worst` is the longest picture, in pictures of the television.
