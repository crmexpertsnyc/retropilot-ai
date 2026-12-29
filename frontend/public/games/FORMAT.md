# How a browser game is built

A game is one HTML file with three parts. Nothing is loaded from elsewhere.

| Part | What it is |
|---|---|
| `<script id="game">` | The data of the game as JSON: title, texts, heroes, enemies, levels, music. Everything that makes it *this* game. |
| `<script id="rules">` | The rules: movement, enemies, boss. No picture, no sound, no browser functions. One call of `step(buttons)` is 1/60 second, and the whole state is in one plain object. |
| `<script id="show">` | Pictures, sound, menus, keys, touch and gamepad. |

To move a game to another machine, keep the data, translate the rules, and write the third part anew. The rules stay within what a C64 can
do: at most 8 moving things at a time, 16 colors, blocks of 16 by 16 dots, a view of 20 by 11 blocks. A finished C64 version does not exist.

## Levels

`parts` is a list of screens from left to right, `rooms` are extra rooms behind doors. Each is 11 rows of 20 letters.

`.` nothing, `#` ground, `B` block, `=` platform, `C` cabinet that breaks, `D` cell that falls, `>` `<` belts, `^` spikes, `e` error message
that comes and goes, `R` turning platform, `O` two circling platforms.

`o` card, `q` lead, `h` hidden lead, `s` opportunity, `$` deal, `f` speed, `x` shield, `r` helper, `c` extra life.

`m` slime, `t` twins, `p` flyer, `g` thrower, `z` copier, `Z` grower.

`P` start and `E` exit, once each. `K` checkpoint, `W` billboard (texts in `signs`, `|` begins the second line), `1` and `2` a pair of doors,
`3` a secret door and `4` the way back. A shot at `T` opens all `X`. A room with `A` and three `Y` is the place of the boss.

A gap to jump is at most 4 blocks wide, a climb at most 3 high. Game Studio checks this, and that nobody can get stuck.

## Heroes and background

One to three heroes: `sprite` is `jp`, `michal` or `daria` and only tells them apart, `weapon` is `blaster`, `boomerang` or `plane`, `special` is `slow`, `reveal`
or `agents`. `banners` are up to 20 texts of 24 letters for the signs on the houses. The `theme` of a level picks its view of the city:
`fields` park, `dungeon` subway, `dusk` harbor, `fortress` night.

`look` is the picture of a hero: `head` (10 rows) and `body` (6 rows) of 16 letters, `0` to `f` for the colors of the C64, `g` for a light
skin, `.` for see-through. `build` is `broad` or `slim`, `tall` 0 to 4, and `sleeve`, `hand` and `trousers` are one color each. Legs and
movements follow by themselves.

`harbor` may be left out: `sign` is the name on the ferry and its hall, `lines` (up to 4 of 40 letters) are told on the trip at the start.

## Music

`lead` is a line of notes, `C#5:3` for a note of three sixteenths and `.:2` for a rest. `chords` has one chord for each bar of 16.
`bass` and `drums` are bars of 16 signs (`x`; `k` kick, `s` snare, `h` hat).

## License

MIT, see the notice at the top of the file. Names and brands in a game belong to their owners and are not covered by it.
