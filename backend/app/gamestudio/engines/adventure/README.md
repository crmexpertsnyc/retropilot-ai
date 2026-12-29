# Point-and-click adventure engine for the C64

Version 0.2.0, MIT license, original code, art and example story. Rooms with things and people, ten verbs, an inventory, conversations
with answers, rules, hints and several endings. Everything is one program in memory: nothing is loaded while playing.

## Files

| File | What it is |
|---|---|
| `engine.asm` | The fixed engine. `; include name` takes a part from `../common/` |
| `world.py` | The world as data: rooms, things, people, conversations, rules, endings. `faults` finds what does not fit together |
| `model.py` | The same rules in Python, and `explore`, which looks at every state a player can bring about |
| `review.py` | Faults, sizes and whether the story works, without building it |
| `design.py` | The design (`AdventureSpec`) and the words the studio understands |
| `__init__.py` | Turns a design into constants, tables, texts, pictures and tunes, and puts them behind the engine |
| `codes.py` | Codes to go on with a game; `makecode` and `readcode` in `engine.asm` do the same |
| `pilot.py` | The test player: it points and clicks through a list of moves and compares the C64 with `model.py` after each |
| `art.py`, `tiles.txt` | Blocks of 16 x 16 dots, pictures made of them, and people put together from a head and legs |
| `studio.py` | What the studio needs: checks, steps for VICE, cover, manual, store text |
| `engine.json`, `example.json` | Facts for the Engine Registry; the example "NIGHT AT THE ARCHIVE", two rooms |

**A rule means the same in `engine.asm` and in `model.py`.** Both read the same chains. The tests compare every variable after each move.

## The world

- A room is 20 x 8 blocks, and a floor of 20 x 12 steps: `.` blocked, `#` floor, `+` floor behind the scenery. All blocks of a room share
  black, skin and two colors of the room. At most 40 different blocks in a room and 255 in a game. At most 2 people in a room.
- A thing has an `id`, a `name`, a `look` text and `replies` for single verbs. An `Item` can be carried. An `Object` stays in its room and
  has `states`, each with a picture; `gone` hides it. With `to` it is a way to another room, with `when` and `blocked` for a closed one.
- A rule has a verb, a thing, perhaps a second thing (`other`, only for `use` and `give`), up to 6 tests and up to 12 deeds. The first
  rule that fits is used, all its deeds happen in order. Without a rule: `replies`, then what is usual, then `lines`.
- Tests and deeds are words from a fixed list in `world.py`. A world holds no code, no addresses and no file names.

## Memory

| Where | What |
|---|---|
| `$0340` | The report for tests, as in the other engines (below) |
| `$0360` | The mailbox for a mouse or a finger in the browser: number, x, y, clicks, and "P" |
| `$0801-$1FFF` | The program |
| `$2000`, `$2800`, `$3800` | Characters of the title, sprites, characters of the game; from `$3B00` the blocks of the room |
| `$4000-$87FF` | Tables, texts, blocks and tunes of this game |
| `$C000-$CFFF` | What changes: variables (`$C100`), the way search, codes (`$C700`), the room as it is shown |

## Report

`$0340` as in the other engines. Here `level` is the room, `lives` what the game waits for (0 a command, 1 walking, 2 a text, 3 an answer,
4 a pause in a script), `kills` how many things were done, `bosses` the ending, and `x`, `boss_hp` and `weapon` are the pointer, the player
and their step on the floor.

## Codes to go on

- A code holds the room and each variable that rules both change and ask for, in as few bits as it needs, 5 bits to a sign. The signs are A-Z and
  2-9 without I and O. Three more signs are a check (15 bits) that begins with a number made of the title and of what is remembered.
- So one wrong sign, two neighbors that changed places, a code of another game and one of a story with other things to remember are refused.
  New words in a story leave old codes good. A guess fits by chance about once in 32,768 times.
- `readcode` works beside the game that runs. Only a code that fits replaces it. The rules for coming into the room are not run again.

## Known limits

- A code (MENU, SHOW A CODE FOR LATER) brings back what was done and carried, not the place in the room. Nothing is written to a disk.
  A story with too much to remember (over 60 signs) has no codes.
- People stand still and are not animated while they talk. The player has two steps of walking.
- A block has 4 colors, 3 of them shared by the whole game or room.
- Never tried on a real C64.
