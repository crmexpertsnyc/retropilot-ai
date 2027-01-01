"""The maze as the engine sees it: letters, what can be reached with which key, and the shortest way."""

from __future__ import annotations

from collections import deque
from functools import lru_cache
from typing import NamedTuple

SIZE, MOST_THINGS = 16, 24
CELLS = {"#": 1, "2": 2, "3": 3, "4": 4, "+": 5, "R": 6, "B": 7, "E": 8, "S": 9}  # what stands in a cell; anything else is free
THINGS = {"g": 1, "c": 2, "w": 3, "o": 4, "h": 5, "a": 6, "r": 7, "b": 8, "K": 9, "H": 10}  # enemies first
ENEMIES = "gcw"
BOSS = "K"
BLASTER = "H"
TILES = {
    ".": "nothing",
    "#": "wall",
    "2": "second wall",
    "3": "third wall",
    "4": "fourth wall",
    "+": "door",
    "R": "red door",
    "B": "blue door",
    "E": "the way out",
    "S": "hidden door",
    "P": "the start",
    "g": "sentry",
    "c": "crawler",
    "w": "warden",
    "K": "boss",
    "o": "crystal",
    "h": "health",
    "a": "charge",
    "H": "heavy blaster",
    "r": "red key",
    "b": "blue key",
}
WAYS = (1, -1, SIZE, -SIZE)
Rows = tuple[str, ...]


class Look(NamedTuple):
    """What is wrong with a maze, in words; empty: it can be finished and everything in it can be had."""

    wrong: tuple[str, ...]
    steps: int  # cells of the shortest way out, with the keys it needs


def cell_of(rows: Rows, letter: str) -> int:
    return "".join(rows).find(letter)


def disguised(cells: str) -> str:
    """Hidden doors as what they look like: the wall beside them."""
    out = list(cells)
    for i, x in enumerate(cells):
        if x == "S":
            out[i] = next((cells[i + d] for d in WAYS if 0 <= i + d < SIZE * SIZE and cells[i + d] in "#234"), "#")
    return "".join(out)


def _open(x: str, keys: int, hidden: bool = False) -> bool:
    return x not in "#234E" and (x != "S" or hidden) and (x != "R" or bool(keys & 1)) and (x != "B" or bool(keys & 2))


def way(cells: str, start: int, goal: str | set[int], keys: int = 0) -> list[int] | None:
    """The shortest way from ``start`` to the next cell with a letter of ``goal`` (or one of these cells), keys picked up
    on the way. Hidden doors are walls here. The cells after the start, the goal last."""
    first = (start, keys)
    before: dict[tuple[int, int], tuple[int, int] | None] = {first: None}
    todo = deque([first])
    while todo:
        at, have = now = todo.popleft()
        for d in WAYS:
            to = at + d
            if not 0 <= to < SIZE * SIZE:
                continue
            x = cells[to]
            hit = x in goal if isinstance(goal, str) else to in goal
            if not hit and not _open(x, have):
                continue
            new = (to, have | (1 if x == "r" else 2 if x == "b" else 0))
            if new in before:
                continue
            before[new] = now
            if hit:
                path, back = [to], now
                while back != first:
                    path.append(back[0])
                    back = before[back]  # type: ignore[assignment]
                return path[::-1]
            todo.append(new)
    return None


def reached(cells: str, start: int, hidden: bool = False) -> set[int]:
    """Every free cell somebody can get to, with the keys that can be had."""
    keys = 0
    while True:
        seen, todo, more = {start}, [start], keys
        while todo:
            at = todo.pop()
            for d in WAYS:
                to = at + d
                if 0 <= to < SIZE * SIZE and to not in seen and _open(cells[to], keys, hidden):
                    seen.add(to)
                    todo.append(to)
                    more |= 1 if cells[to] == "r" else 2 if cells[to] == "b" else 0
        if more == keys:
            return seen
        keys = more


@lru_cache(maxsize=512)
def look(rows: Rows) -> Look:
    cells = "".join(rows)
    edge = [*range(SIZE), *range(SIZE * (SIZE - 1), SIZE * SIZE), *(r * SIZE + c for r in range(SIZE) for c in (0, SIZE - 1))]
    wrong = []
    if any(cells[i] not in "#234E" for i in edge):
        wrong.append("the outside has to be closed: walls, or the way out")
    if cells.count("P") != 1:
        wrong.append("it needs one start")
    if "E" not in cells:
        wrong.append("it needs a way out")
    if wrong:
        return Look(tuple(wrong), 0)
    start = cells.index("P")
    out = way(cells, start, "E")
    seen = reached(cells, start, hidden=True)
    if out is None:
        only = any(cells[i + d] == "E" for i in seen for d in WAYS if 0 <= i + d < SIZE * SIZE)
        wrong.append("nobody may need a hidden door to get out" if only else "the way out can't be reached")
    if cells.count(BOSS) > 1:
        wrong.append("it has room for one boss")
    elif BOSS in cells and cells.index(BOSS) in seen - reached(cells, start):
        wrong.append("nobody may need a hidden door to get to the boss")
    for i, x in enumerate(cells):
        if x in THINGS and i not in seen:
            wrong.append(f"row {i // SIZE + 1}, column {i % SIZE + 1}: nobody can get to the {TILES[x]}")
    return Look(tuple(wrong), len(out or ()))


def heading(rows: Rows) -> int:
    """Where the player looks at first, in 256 steps: along the longest free way."""
    cells, start = "".join(rows), cell_of(rows, "P")

    def free(d: int) -> int:
        n, at = 0, start + d
        while cells[at] not in CELLS:
            n, at = n + 1, at + d
        return n

    return max(((1, 0), (SIZE, 64), (-1, 128), (-SIZE, 192)), key=lambda x: free(x[0]))[1]
