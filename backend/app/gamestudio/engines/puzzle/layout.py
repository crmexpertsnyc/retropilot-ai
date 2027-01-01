"""Boards by lot. Each is solved with ``model.py`` before it is taken, and the one that fits its place in the game best wins."""

from __future__ import annotations

import random
from functools import lru_cache

from .model import COLS, PAD, ROWS, STEP, Found, cells_of, solve, turn

PIECES = ("ice", "crates", "cracks", "gates", "arrows", "pads", "enemies")
TRIES, LOOK = 70, 5000


def _draw(r: random.Random, wide: int, high: int, hard: float, use: tuple[str, ...]) -> list[str] | None:
    grid = {(x, y): "." for x in range(wide) for y in range(high)}

    def free(edge: bool = True) -> tuple[int, int] | None:
        spots = [p for p, c in grid.items() if c == "." and (edge or 0 < p[0] < wide - 1 and 0 < p[1] < high - 1)]
        return r.choice(spots) if spots else None

    if "ice" in use:
        for _ in range(r.randint(1, 2)):
            w, h = r.randint(3, max(3, wide - 1)), r.randint(2, max(2, high - 1))
            left, top = r.randint(0, wide - w), r.randint(0, high - h)
            grid |= {(x, y): "i" for x in range(left, left + w) for y in range(top, top + h)}
    for p in list(grid):
        if r.random() < (0.17 if "ice" in use else 0.22):
            grid[p] = "#"
    if "gates" in use:  # a wall from side to side, with a gate in it
        x = r.randint(wide // 2, wide - 2)
        grid |= {(x, y): "#" for y in range(high)}
        grid[x, r.randrange(high)] = "G"
    if "pads" in use:  # a wall without an opening, and a teleporter on each side
        x = r.randint(1, wide // 2 - 1) if "gates" in use else r.randint(2, wide - 3)
        grid |= {(x, y): "#" for y in range(high)}
        for side in (range(x), range(x + 1, wide)):
            spots = [p for p, c in grid.items() if p[0] in side and c in ".i"]
            if not spots:
                return None
            grid[r.choice(spots)] = "@"
    things = ["P", "E"]
    crates = 0
    if "crates" in use or "gates" in use:
        crates = 1 + (hard > 0.45) + (hard > 0.85 and r.random() < 0.5)
        things += ["B", "T"] * crates
        if r.random() < 0.4:
            things += ["B", "O"]
    if "cracks" in use:
        things += ["x"] * r.randint(3, 6 + round(4 * hard))
    if "arrows" in use:
        things += r.choices("^v<>", k=r.randint(2, 4 + round(3 * hard)))
    things += ["o"] * (r.randint(1, 2) if crates > 1 else r.randint(1, 2 + round(2 * hard)))
    for t in things:
        spot = free(edge=t != "B")
        if spot is None:
            return None
        grid[spot] = t
    if "enemies" in use:  # each where it has room to go to and fro
        for _ in range(1 + (hard > 0.5)):
            lanes = [
                (p, t)
                for p, c in grid.items()
                if c == "."
                for dx, dy, t in ((1, 0, "m"), (0, 1, "w"))
                if sum(grid.get((p[0] + n * dx, p[1] + n * dy)) == "." for n in (-2, -1, 1, 2)) > 1
            ]
            if not lanes:
                return None
            p, t = r.choice(lanes)
            grid[p] = t
    if "ice" in use:  # some gems lie on the ice
        for p, c in list(grid.items()):
            if c == "o" and r.random() < 0.8:
                near = [q for q in ((p[0] + 1, p[1]), (p[0] - 1, p[1]), (p[0], p[1] + 1), (p[0], p[1] - 1)) if grid.get(q) == "i"]
                if near:
                    grid[p], grid[r.choice(near)] = ".", "*"
    left, top = (COLS - wide) // 2, (ROWS - high) // 2
    rows = [[" "] * COLS for _ in range(ROWS)]
    for y in range(-1, high + 1):
        for x in range(-1, wide + 1):
            rows[top + y][left + x] = grid.get((x, y), "#")
    return trimmed(["".join(x) for x in rows])


def trimmed(rows: list[str]) -> list[str]:
    """Walls that touch nothing but walls are taken away, and floor that nobody can reach becomes wall."""
    flat = "".join(rows)
    seen, todo = {flat.index("P")}, [flat.index("P")]
    while todo:
        at = todo.pop()
        near = [at + d for d in STEP]
        if flat[at] == "@":
            near += [i for i, c in enumerate(flat) if c == "@"]
        for to in near:
            if to not in seen and flat[to] not in "# ":
                seen.add(to)
                todo.append(to)
    out = []
    for i, c in enumerate(flat):
        x, y = i % COLS, i // COLS
        near = any(
            0 <= x + a < COLS and 0 <= y + b < ROWS and (y + b) * COLS + x + a in seen for a in (-1, 0, 1) for b in (-1, 0, 1)
        )
        out.append(c if i in seen else "#" if near else " ")
    return ["".join(out[n : n + COLS]) for n in range(0, COLS * ROWS, COLS)]


def _uses(rows: list[str], found: Found) -> bool:
    """Something in the board has to matter: a way that never turns or that needs no thought is not a puzzle."""
    moves = found.moves or ()
    flat = "".join(rows)
    if "@" in flat:  # the way out needs the teleporters
        cells, at = cells_of(rows)
        through = False
        for way in moves:
            cells, at = turn(cells, at, way) or (cells, at)
            through |= cells[at] == PAD
        if not through:
            return False
    if "m" in flat or "w" in flat:  # without them another way would be the shortest
        free = [x.translate(str.maketrans("mw", "..")) for x in rows]
        short = solve(*cells_of(free), LOOK).moves
        if short is None or len(short) == len(moves):
            return False
    return len(set(moves)) > 2 and sum(a != b for a, b in zip(moves, moves[1:], strict=False)) >= len(moves) // 4


@lru_cache(maxsize=128)
def make(seed: int, number: int, hard: float, use: tuple[str, ...]) -> tuple[str, ...]:
    """A board that can be finished. ``hard`` from 0 to 1 is how many moves it should need."""
    r = random.Random(f"board:{seed}:{number}:{hard}:{','.join(use)}")
    want = 9 + 26 * hard
    best: tuple[float, list[str]] | None = None
    for n in range(TRIES * 6):
        if n >= TRIES and best:
            break
        wide, high = r.randint(6, 8 + round(5 * hard)), r.randint(4, 5 + round(3 * hard))
        rows = _draw(r, wide, high, hard, use)
        flat = "".join(rows or ())
        if "E" not in flat or "enemies" in use and not set("mw") & set(flat) or any(c not in flat for c in _needs(use)):
            continue
        found = solve(*cells_of(rows), LOOK)
        if found.moves is None or not _uses(rows, found):
            continue
        off = abs(len(found.moves) - want) / want
        if best is None or off < best[0]:
            best = (off, rows)
            if off < 0.06:
                break
    return tuple(best[1]) if best else PLAIN


def _needs(use: tuple[str, ...]) -> str:
    letters = {"ice": "i", "crates": "BT", "cracks": "x", "gates": "G", "arrows": "", "pads": "@", "enemies": ""}
    return "".join(letters[p] for p in use)


# in the very unlikely case that the lot finds nothing
PLAIN = (
    " " * 20,
    " " * 20,
    "     ##########     ",
    "     #P.....o.#     ",
    "     #.####.#.#     ",
    "     #.#o.....#     ",
    "     #...#.##.#     ",
    "     #.#....#E#     ",
    "     ##########     ",
    " " * 20,
    " " * 20,
)
