# Platformer engine for the C64

Version 1.9.0, MIT license, original code and art. One player runs and jumps through levels of up to five screens, finds the keys and
reaches the door. The screens change at the side, or the picture follows the player (`scroll`).

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. `; include name` takes a part from `../common/` |
| `scroll.asm`, `scroll.py` | What only a game that scrolls gets: the camera, two pictures, the copying loops |
| `turns.asm` | Two players who take turns; only in games that want it |
| `throw.asm` | Something to throw; only in games that want it |
| `moves.asm` | The special moves of the heroes; only in games that have some |
| `page.asm`, `pack.py` | A picture after a level, and how it is packed; only in games that have some |
| `secret.asm` | Hidden doors and the rooms behind them; only in games that have some |
| `quiz.asm` | A question after a level; only in games that ask |
| `heroes.asm`, `skylines.txt` | Choosing who plays, and what stands far behind a level |
| `example-super-crm-brothers.json` | A second finished game, CRM Quest: Pipeline Run. Until 0.33.0 it was called Super CRM Brothers; its id stays |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `design.py` | The design (`PlatformSpec`, `PlatformLevel`) and the words the studio understands |
| `model.py` | The same movement in Python, and a search for a way through a screen |
| `layout.py` | Makes levels by lot. Each screen is searched with `model.py`, without and with its enemies, before it is taken |
| `pilot.py` | The test player: it plans with `model.py` from what it reads in the memory of the C64 |
| `studio.py` | What the studio needs: steps for VICE, cover, manual, store text |
| `art.txt`, `tiles.txt` | 20 sprites of 12 x 21 dots; 29 tiles of 8 x 16 dots |
| `engine.json`, `example.json` | Facts for the Engine Registry; the example game "CAVERN KEYS", seven levels |

**A change to how things move in `engine.asm` has to be made in `model.py` too.** The tests compare them step by step.

## Levels

`plan` is a list of levels: `name`, `theme` (`auto`, `woods`, `cave`, `castle`, `snow`, `works`), `time` in seconds, `speed` of the
enemies in percent, and `rooms`: 1 to 5 screens of 11 rows with 20 letters. A block is 16 x 16 dots of the screen.

| Letter | Block | Letter | Block |
|---|---|---|---|
| `.` | nothing | `P` | the start, once, in the first screen |
| `#` | ground | `E` | the door, once, in the last screen |
| `=` | platform, can be jumped through from below | `w` | walker |
| `^` | spikes | `j` | jumper |
| `o` | coin | `f` | flyer |
| `K` | key | `s` | spiky, can't be beaten |
| `S` | spring | `L` | extra life |
| `H` | ladder | `m` | platform that moves sideways |
| `D` | hidden door to a secret room, when it scrolls | `u` | lift: a platform that moves up and down |

At most 6 enemies and moving platforms together in a screen, 9 keys and 99 coins in a level. An empty `plan` means: levels from the numbers and `layout_seed`.
`problems(spec)` in `__init__.py` tells which door, key or side can't be reached; the studio does not build such a game. It leaves
enemies out, so a level that passes can still be unfair.

`ladders` and `moving_platforms` only matter for levels made by lot. They are off in a design that does not name them, so a design from
before version 1.1.0 keeps its levels (a test holds their checksum). A game made from a sentence has both, unless the sentence says no.

## Scrolling

`"scroll": true` in a design joins the screens of a level, up to 8 of them. Lines between `; if scroll`, `; else` and `; endif` in the
source are for one of the two kinds; a game without scrolling is the same, byte for byte, as with version 1.2.0.

Behind a level that scrolls, the looks `city` and `harbor` have a skyline (`skylines.txt`, 32 blocks that repeat), and each level can
have `signs`: one or two lines of letters, two letters to a block. Both are only pictures; nothing bumps into them. There are 256
characters, so a game with a skyline has at most 4 looks.

## Heroes

`heroes` holds up to twelve names. With two or more the player chooses on the title with left and right (`heroes.asm`). They differ in name,
pictures (`hero0_2` is `hero0` of the second one) and color (`player_2`), not in what they can do.
Only the pictures to the right are in the program; those to the left are made from them, one picture after the choice (`heroleft`).

## Two players

With `two_players` up and down on the title page choose one or two; with several heroes both choose one. They take turns after a lost life and
after each level (`turns.asm`). `turnat` lists the figures of a player; `keep` puts them and the level (`$C200` to `$CAFF`) below the KERNAL, player 1
at `$E000`, player 2 at `$EA00`. A game without it is the same, byte for byte, as with version 1.5.0.

## Throwing

With `throwing` the joystick pulled down throws something straight ahead (`throw.asm`), away from ladders, where down climbs. Fire and up
jump as before, so `model.py` and the check that a level can be finished stay as they are: no level needs a throw. One at a time, 24 steps
of 6 dots; it ends at ground, at the side of the picture and when it hits. It beats every enemy, also a spiky, for 100 points (a jump gives
200), and is a hit for the boss. It uses a sprite nobody needs; when there is none, it and the boss are shown in turn. A game without it is the
same, byte for byte, as with version 1.6.0.

## Special moves

`moves` gives each hero one, in the order of `heroes`, and only when the game scrolls: `slow` (enemies and moving platforms at half speed),
`reveal` (an arrow beside the name of the level points to the nearest coin, key, heart or hidden door; hidden doors blink) or `agents`
(helpers bring coins, keys and hearts that are up to six blocks away, in steps of one thing). Down and fire together begin it, when the star
is shown. It lasts 250 steps and is ready again after 752 (`moves.asm`). Not in a secret room.

## Pictures after a level

`picture` of a level is an image as characters (see `../../picture.py`, the same as the logo of a lane game): at most 38 by 18 cells, one
color in each, on black. It is shown after the result of the level and before its question, for about ten seconds or until the button. Its
shapes take the place of the tiles at $3800, which wait below the KERNAL at $F400 meanwhile. Packed by repeats within the last 255 bytes
(`pack.py`), a drawing needs 500 to 1,200 bytes and the most detailed photo about 3,000; all levels share the memory below $C000. Those of CRM Quest:
Pipeline Run come from `scripts/make_postcards.py`. Pictures never go to a model, and a template loses them.

## Secret rooms

`D` in a level that scrolls is a hidden door, at most two in a level. Pulling the joystick down there leads to a secret room (`secret.asm`,
`SECRET_ROOMS` in `__init__.py`): one screen with coins, 1,000 points and the card from `secrets` (four lines of 36 letters, the first card for the
door furthest to the left). The time stands still there and nothing can hurt. Down at the door inside leads back; each door opens once. The level waits
from `$F400` on, below the KERNAL. `problems` also tries whether each door can be reached; a level never needs one. A game that does not scroll
ignores them, and a game without them is the same, byte for byte, as without this part.

## Lessons

`lesson` of a level holds up to four lines of 38 letters: a heading and what the player learns. They stand below the result when the level is
done, and that screen then stays twice as long. A game without lessons is the same, byte for byte, as with version 1.4.0.

`quiz` of a level asks a question after it (`quiz.asm`): `ask` holds one or two lines, `answers` two or three, `right` the number of the right one from 0.
Up and down choose, fire answers. Right at the first try gives 1,000 points; a wrong answer can be tried again. Without an answer the game goes on
after about 20 seconds. A game without questions is the same, byte for byte, as with version 1.7.0.

- The picture moves in steps of 2 dots. The next one is made ahead in a second place ($3400), the colors move ahead of the beam, and an
  interrupt at line 66 keeps the numbers at the top still.
- All enemies of a level always move, and none leaves its screen of 20 blocks. Two neighboring screens have at most 6 together.
- After losing a life the player goes on where they first stood in the screen they had reached.
- `explore_wide` in `model.py` looks for a way through the whole level.

## Rules

- A jump is up to 2 blocks high and 3 wide, lower when the button is let go early. A spring throws the player about 5 blocks up.
- Ladders: up and down climb, one line in a step; the player is drawn to the middle. Up is no jump at a ladder; the button jumps off it.
  To the side the player lets go. The upper end can be stood on. Going up in a jump the player does not catch a ladder, falling with up
  held they do.
- Moving platforms are 3 blocks wide (one sprite of double width), drawn from their middle, and need a free block at both sides. They can
  be jumped through from below and take the player along. One that moves sideways turns at ground, platforms, ladders and the edge of the
  screen. A lift turns above ground, and early enough at the top to leave room for the player. They begin at their place, to the right or
  up, each time the screen is entered.
- Points: coin 100, key 500, enemy jumped on 200, each second left 10, all coins of a level 5,000. An extra life every 10,000 points.
- After losing a life the player goes on where they came into the screen, for a moment without danger. What was found stays found. When the time is over
  the level begins again.
- Enemies turn at walls and edges and never leave their screen.

- The boss (`B`, once, in the last screen) is in `boss.asm`, which only games with a boss get. It walks for 112 steps, blinks for 32, leaps
  for 48, and turns at walls and edges. A hit from above counts when the feet are 16 to 29 lines above its own; then it rests for 50 steps
  and gets faster. The door needs all keys and a beaten boss. It keeps its hits when the player loses a life.
- `boss` in a design puts one at the end of the last level made by lot; "add a boss" works for one level too.

## Report

`$0340` as in the other engines. Here `kills` counts coins and keys, `bosses` beaten enemies, `x` and `boss_hp` are where the player is,
and `weapon` is the screen.

## Known limits

One thing at a time to throw, no other weapons. Never tried on a real C64.
