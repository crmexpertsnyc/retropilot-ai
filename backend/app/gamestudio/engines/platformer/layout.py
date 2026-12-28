"""Levels made from a number: ground, holes, platforms, keys and enemies by lot, and each one tried by ``model.explore``
before it is taken. The same number gives the same levels everywhere."""

from __future__ import annotations

from functools import lru_cache
from random import Random

from .model import COLS, ROWS, explore

FLOOR = 9  # the row where the ground begins at both sides of every screen
PACE = (110, 0, 150, 90)  # how fast the enemies are for a test
PLAIN = ("." * COLS,) * FLOOR + ("#" * COLS,) * (ROWS - FLOOR)


def _room(r: Random, first: bool, last: bool, hard: float, foes: int, key: bool) -> list[str]:
    grid = [["."] * COLS for _ in range(ROWS)]
    tops: list[int | None] = [FLOOR] * COLS  # row of the ground in each column; None: a hole
    c = 4 if first else 2 + r.randrange(2)
    edge = COLS - (4 if last else 2)
    while c < edge:
        what, room = r.random(), edge - c
        if what < 0.22 + 0.25 * hard and room > 4:  # a hole
            wide = 2 + (r.random() < hard) + (r.random() < hard - 0.4)
            for x in range(c, c + wide):
                tops[x] = None
            c += wide + 2 + r.randrange(2)
        elif what < 0.62 and room > 4:  # a hill
            wide, up = 3 + r.randrange(3), 1 + (r.random() < 0.5)
            for x in range(c, min(edge - 1, c + wide)):
                tops[x] = FLOOR - up
            c += wide + 1 + r.randrange(3)
        else:
            c += 2 + r.randrange(3)
    for x, top in enumerate(tops):
        for y in range(top if top is not None else ROWS, ROWS):
            grid[y][x] = "#"

    def ground(x: int) -> int:
        return tops[x] if tops[x] is not None else ROWS

    high: list[tuple[int, int, int]] = []  # platforms: row, first and last column
    at = 3 + r.randrange(3)
    while at < COLS - 4:
        wide = 3 + r.randrange(3)
        end = min(COLS - 3, at + wide - 1)
        low = min([ground(x) for x in range(max(0, at - 2), min(COLS, end + 3)) if tops[x] is not None] or [FLOOR])
        row = low - 3 + r.randrange(2)
        if row >= 3 and all(grid[row][x] == "." and grid[row - 1][x] == "." for x in range(at, end + 1)):
            for x in range(at, end + 1):
                grid[row][x] = "="
            high.append((row, at, end))
            if row >= 5 and r.random() < 0.5 and end + 2 < COLS - 2:  # one more, higher up
                a, b, up = end + 1, min(COLS - 3, end + 3), row - 2
                if b > a and all(grid[up][x] == "." for x in range(a, b + 1)):
                    for x in range(a, b + 1):
                        grid[up][x] = "="
                    high.append((up, a, b))
        at = end + 3 + r.randrange(3)
    # what lies on them
    spots = [(row - 1, x) for row, a, b in high for x in range(a, b + 1) if grid[row - 1][x] == "."]
    if key:
        top = sorted(high)[:2]
        row, a, b = r.choice(top) if top else (FLOOR, 8, 10)
        grid[row - 1][(a + b) // 2] = "K"
    for y, x in spots:
        if grid[y][x] == "." and r.random() < 0.55:
            grid[y][x] = "o"
    flat = [x for x in range(4, COLS - 4) if tops[x] is not None and tops[x - 1] == tops[x] == tops[x + 1]]
    for x in flat:
        if grid[ground(x) - 1][x] == "." and r.random() < 0.3:
            grid[ground(x) - 1][x] = "o"
    if hard > 0.2:
        for x in r.sample(flat, min(len(flat), 1 + (r.random() < hard))):
            if grid[ground(x) - 1][x] in ".o" and r.random() < 0.7:
                grid[ground(x) - 1][x] = "^"
    if r.random() < 0.18 and flat:
        x = r.choice(flat)
        if grid[ground(x) - 1][x] in ".o" and all(grid[y][x] in ".=" for y in range(2, ground(x) - 1)):
            grid[ground(x) - 1][x] = "S"
    if r.random() < 0.08 and high:
        row, _, b = min(high)
        if grid[row - 1][b] in ".o":
            grid[row - 1][b] = "L"
    # enemies: never close to where the player comes in
    kinds = "ww" + ("j" if hard > 0.15 else "") + ("f" if hard > 0.3 else "") + ("s" if hard > 0.45 else "")
    taken: list[int] = [x for x in range(COLS) for y in range(ROWS) if grid[y][x] in "^S"]
    for _ in range(foes):
        kind = r.choice(kinds)
        if kind == "f":
            row, x = 4 + r.randrange(3), 7 + r.randrange(9)
            if all(grid[row][i] == "." for i in (x - 1, x, x + 1)) and "f" not in "".join(grid[row]):
                grid[row][x] = kind
        else:
            places = [x for x in flat if 6 <= x < COLS - 4 and all(abs(x - i) > 2 for i in taken)]
            if places:
                x = r.choice(places)
                taken.append(x)
                grid[ground(x) - 1][x] = kind
    if first:
        grid[FLOOR - 1][1] = "P"
    if last:
        grid[FLOOR - 1][COLS - 2] = "E"
        for x in (COLS - 3, COLS - 1):
            grid[FLOOR - 1][x] = "."
    return ["".join(x) for x in grid]


@lru_cache(maxsize=256)
def make(seed: int, level: int, screens: int, hard: float, enemies: int) -> tuple[tuple[str, ...], ...]:
    """The screens of a level. ``hard``: 0 to 1, ``enemies``: percent."""
    out: list[list[str]] = []
    for n in range(screens):
        first, last = n == 0, n == screens - 1
        key = last or n % 2 == 1
        for turn in range(40):
            r = Random(f"{seed} {level} {n} {turn}")  # noqa: S311 - a game, not a secret
            foes = min(6, round((1 + 2.2 * hard + (n > 0) * 0.6) * enemies / 100))
            room = _room(r, first, last, hard, foes, key)
            if not explore([room], alone=(first, last)) and (not foes or not explore([room], (first, last), PACE)):
                break
        else:
            room = list(PLAIN)
            mark = list(room[FLOOR - 1])
            for c, x in ((1, "P" if first else "."), (10, "K" if key else "."), (COLS - 2, "E" if last else ".")):
                mark[c] = x
            room[FLOOR - 1] = "".join(mark)
        out.append(room)
    return tuple(tuple(x) for x in out)
