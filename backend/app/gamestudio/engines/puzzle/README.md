# Board puzzle engine for the C64

Version 1.3.0, MIT license, original code and art. One player moves over boards of one screen, slides on ice, pushes crates onto plates,
finds every gem and reaches the way out. There are no lives, a time limit only if the design wants one, and each move can be taken back.

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. `; include name` takes a part from `../common/` |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `design.py` | The design (`PuzzleSpec`, `Board`) and the words the studio understands |
| `model.py` | The rules in Python, and a search for the shortest way out |
| `layout.py` | Makes boards by lot. Each is solved with `model.py` before it is taken |
| `pilot.py` | The test player: it plays the shortest ways and compares the memory of the C64 with `model.py` after each move |
| `studio.py` | What the studio needs: checks, steps for VICE, cover, manual, store text |
| `art.txt`, `tiles.txt` | 7 sprites of 12 x 21 dots; tiles of 8 x 16 dots in five looks |
| `engine.json`, `example.json` | Facts for the Engine Registry; the example game "THE QUIET DEPOT", fourteen boards |

**The rules exist three times: `engine.asm`, `model.py` and `frontend/src/services/puzzlePlan.ts`.** Whoever changes one changes all. The
tests compare them: the program with the model on random walks, the model and the page through `frontend/tests/puzzle-rules.json`.
`python -m tests.puzzle_rules` in `backend/` writes that file anew.

## Boards

`plan` is a list of boards: `name`, `look` (`auto`, `store`, `frost`, `garden`, `ruins`, `station`), `hint` (a line below the board) and
`rows`: 11 rows of 20 letters. A cell is 16 x 16 dots of the screen. The outermost cells are walls or nothing.

| Letter | Cell | Letter | Cell |
|---|---|---|---|
| `.` | floor | `T` | plate |
| `#` | wall | `B` | crate |
| space | nothing, the same as a wall | `b` | crate on ice |
| `P` | the start, once | `X` | crate on a plate |
| `E` | the way out, once | `O` | hole |
| `o` | gem | `x` | cracked floor |
| `i` | ice | `G` | gate |
| `*` | gem on ice | `^` `v` `<` `>` | arrow: can only be entered that way |
| `@` | teleporter, none or two | `W` `w` `M` `m` | enemy that goes up, down, left, right first; at most 6 |

An empty `plan` means: boards by lot, from `levels`, `difficulty`, `pieces` and `layout_seed`. `problems(spec)` names every drawn board
that can't be finished; the studio does not build such a game.

## Rules

- One push of the joystick is one move. On ice the player goes on until something stops them, and takes gems on the way.
- A crate is pushed one cell; on ice it slides on, off the ice by one cell, or into a hole. A crate in a hole makes floor. Crates go only
  onto floor, ice, plates and into holes. Two at once can't be pushed, and nothing can be pulled.
- The player who pushes a crate on ice slides after it, one cell behind until it stops.
- Cracked floor becomes a hole when the player leaves it.
- Gates are open while a crate stands on every plate. The way out is open when that is so and every gem is found.
- Who steps or slides onto a teleporter stands on the other one and stops there. Crates can't go onto them. To go back, step off and on again.
- When a move is over and everything rests, each enemy goes one cell on, the one nearest to the top left first. It only goes over floor: not over
  ice, plates, arrows, cracks or gems. Where it can't go on it turns round and goes the other way in the same step, if it can.
- An enemy stands in the way like a wall, for the player and for crates. When one goes to the cell of the player, the game says so for about a
  second and takes the move back. On the open way out the board is solved before they go.
- The board is solved when the player comes to rest on the open way out. Three stars for the goal, the fewest moves, two up to a quarter more plus
  two, one for the rest. A star is 1,000 points.
- `seconds` above 0 switches a clock on: that many seconds for each move of the goal and ten more, in steps of five, at most 9:55. It counts
  while the board is played, not in a pause. Taking moves back gives no time back. At 0:00 the board begins again, nothing else is lost.
  A design without `seconds` has no clock.
- Fire takes back a move, held it goes on. The program notes each changed cell (1,024 notes, the oldest are forgotten all at once when
  fewer than about 100 are free).

## Report

`$0340` as in the other engines. Here `kills` counts finished boards, `bosses` moves taken back, `x` is where the player looks (0 left,
1 up or down, 2 right), `boss_hp` the cell they stand on, and `weapon` the moves on this board. `lives` is always 1.

## Known limits

The search for the shortest way looks at 200,000 positions. When that is not enough (a wide room with many gems), a second search takes the
next gem or plate that is easy to get; its way becomes the goal, so a good player can beat it. When that finds nothing either (many crates
in much room), the studio says so and does not build the game. Never tried on a real C64.
