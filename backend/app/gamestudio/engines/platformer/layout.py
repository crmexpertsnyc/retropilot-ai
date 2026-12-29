"""Levels made from a number: ground, holes, platforms, keys and enemies by lot, and each one tried by ``model.explore``
before it is taken. The same number gives the same levels everywhere."""

from __future__ import annotations

from functools import lru_cache
from random import Random

from .model import COLS, ROWS, explore, explore_wide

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


def _ladder(r: Random, grid: list[list[str]]) -> bool:
    """A ladder from the ground to a place high up, with coins, and with the key if there is one."""
    for x in r.sample(range(3, COLS - 5), COLS - 8):
        row = 3 + r.randrange(2)
        foot = next((y for y in range(row, ROWS) if grid[y][x] == "#"), 0)
        a, b = max(1, x - r.randrange(1, 3)), min(COLS - 3, x + r.randrange(1, 3))
        if foot - row < 4 or any(grid[y][x] not in ".o=" for y in range(row, foot)):
            continue
        if any(grid[y][i] != "." for i in range(a, b + 1) for y in (row - 1, row)):
            continue
        for i in range(a, b + 1):
            grid[row][i] = "="
            if i != x:
                grid[row - 1][i] = "o"
        for y in range(row, foot):
            grid[y][x] = "H"
        keys = [(y, i) for y in range(ROWS) for i in range(COLS) if grid[y][i] == "K"]
        if keys and r.random() < 0.6:
            y, i = keys[0]
            grid[y][i], grid[row - 1][b if b != x else a] = ".", "K"
        return True
    return False


def _moving(r: Random, grid: list[list[str]]) -> bool:
    """A wide hole with a platform that goes to and fro, or a lift to a place high up."""
    if sum(x in "wjfsmu" for line in grid for x in line) >= 6:
        return False
    if r.random() < 0.6:
        wide = 7 + r.randrange(2)
        for c in r.sample(range(3, COLS - 3 - wide), COLS - 6 - wide):
            part = range(c, c + wide)
            if any(grid[y][x] not in ".#" for y in range(FLOOR, ROWS) for x in part) or any(
                grid[y][x] in "#PESHK" for y in range(FLOOR - 3, FLOOR) for x in part
            ):
                continue
            if any(grid[FLOOR][x] != "#" or grid[FLOOR - 1][x] not in ".ow" for x in (c - 1, c + wide)):
                continue
            for x in part:
                for y in range(FLOOR, ROWS):
                    grid[y][x] = "."
                for y in range(FLOOR - 1, FLOOR - 4, -1):  # nothing that stood on the ground, nothing to jump over it with
                    grid[y][x] = "."
            grid[FLOOR][c + wide // 2] = "m"
            grid[FLOOR - 2][c + wide // 2] = "o"
            return True
        return False
    for c in r.sample(range(4, COLS - 7), COLS - 11):
        row = 3
        shaft = [(y, x) for y in range(1, FLOOR) for x in range(c - 2, c + 3)]
        shelf = [(y, x) for y in (row - 1, row) for x in range(c + 3, min(COLS - 1, c + 6))]
        if any(grid[y][x] in "#KPEHSL" for y, x in shaft) or any(grid[y][x] != "." for y, x in shelf):
            continue
        for y, x in shaft:
            grid[y][x] = "."
        for y, x in shelf:
            grid[y][x] = "=" if y == row else "o"
        grid[FLOOR - 2][c] = "u"
        return True
    return False


def _fine(room: list[str], first: bool, last: bool) -> bool:
    foes = any(x in "wjfs" for line in room for x in line)
    return not explore([room], alone=(first, last)) and (not foes or not explore([room], (first, last), PACE))


def adorn(rooms: list[list[str]], seed: int, ladders: bool, moving: bool) -> list[list[str]]:
    """The same screens with ladders and moving platforms where there is room for them, and still a way through each one."""
    out = []
    for n, room in enumerate(rooms):
        now, first, last = room, n == 0, n == len(rooms) - 1
        for what, wanted in ((_ladder, ladders), (_moving, moving)):
            r = Random(f"{seed} {n} {what.__name__}")  # noqa: S311 - a game, not a secret
            if not wanted or len(rooms) > 1 and r.random() < 0.3:
                continue
            for _ in range(4):
                grid = [list(x) for x in now]
                if not what(r, grid):
                    break
                if _fine(new := ["".join(x) for x in grid], first, last):
                    now = new
                    break
        out.append(now)
    return out


def arena(seed: int, first: bool) -> list[str]:
    """The screen of a boss: flat ground, two low platforms and the key above them."""
    r = Random(f"{seed} arena")  # noqa: S311 - a game, not a secret
    grid = [list(x) for x in PLAIN]
    a, b = 3 + r.randrange(2), 13 + r.randrange(2)
    wide = 3 + r.randrange(2)
    for c in (a, b):
        for x in range(c, c + wide):
            grid[7][x] = "="
            grid[6][x] = "o"
    middle = 8 + r.randrange(3)
    for x in range(middle, middle + 3):
        grid[5][x] = "="
    grid[4][middle + 1] = "K"
    grid[8][12], grid[8][COLS - 2] = "B", "E"
    if first:
        grid[8][1] = "P"
    return ["".join(x) for x in grid]


def with_boss(rooms: list[list[str]], seed: int, more: bool) -> list[list[str]] | None:
    """The same level with a boss at its end. ``more``: in a screen of its own behind the others, else instead of the last one."""
    if any("B" in line for line in rooms[-1]):
        return rooms
    if not more:
        return [*rooms[:-1], arena(seed, len(rooms) == 1)]
    before = [line.replace("E", ".") for line in rooms[-1]]
    if len(rooms) >= 5 or explore([before], alone=(len(rooms) == 1, False)):
        return None
    return [*rooms[:-1], before, arena(seed, False)]


@lru_cache(maxsize=256)
def make(
    seed: int, level: int, screens: int, hard: float, enemies: int, ladders: bool = False, moving: bool = False
) -> tuple[tuple[str, ...], ...]:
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
    if ladders or moving:
        out = adorn(out, seed * 31 + level, ladders, moving)
    return tuple(tuple(x) for x in out)


def spread(rooms: list[list[str]]) -> list[list[str]]:
    """The same with at most six enemies and moving platforms in two screens side by side, as a level that scrolls needs it."""
    rooms = [list(x) for x in rooms]
    for a, b in zip(rooms, rooms[1:], strict=False):
        while sum(x in "wjfsmu" for x in "".join(a + b)) > 6:
            letters = "wjfs" if any(x in "wjfs" for x in "".join(a + b)) else "mu"
            room = b if any(x in letters for x in "".join(b)) else a
            r = next(r for r, line in enumerate(room) if any(x in letters for x in line))
            c = next(c for c, x in enumerate(room[r]) if x in letters)
            room[r] = room[r][:c] + "." + room[r][c + 1 :]
    return rooms


@lru_cache(maxsize=256)
def make_wide(  # noqa: PLR0913
    seed: int, level: int, screens: int, hard: float, enemies: int, ladders: bool = False, moving: bool = False
) -> tuple[tuple[str, ...], ...]:
    """The same for a level that scrolls: not too many enemies side by side, and a way through all of it."""
    for turn in range(6):
        rooms = [list(x) for x in make(seed + turn * 7919, level, screens, hard, enemies, ladders, moving)]
        rooms = spread(rooms)
        if not explore_wide(rooms):
            break
    else:
        rooms = [list(x) for x in make(seed, level, screens, 0.0, 0)]
    return tuple(tuple(x) for x in rooms)
