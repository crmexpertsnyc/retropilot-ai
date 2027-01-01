"""The rules of a board, the same as in ``engine.asm``: whoever changes one changes the other too, and
``frontend/src/services/puzzlePlan.ts``. Tests compare all three.

A board is 20 by 11 cells in one row of bytes. A cell is what lies on the ground; 128 is added when a crate stands on it.
"""

from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

COLS, ROWS = 20, 11
FLOOR, WALL, ICE, PLATE, HOLE, CRACK, GATE, EXIT = range(8)
ARROWS = 8  # to 11: up, down, left, right
GEM, ICEGEM, VOID, PAD = 12, 13, 14, 15
ENEMY = 16  # to 19: one that goes up, down, left, right next
MOST_ENEMIES = 6
CRATE = 128
KINDS = {
    ".": FLOOR, "#": WALL, "i": ICE, "T": PLATE, "O": HOLE, "x": CRACK, "G": GATE, "E": EXIT, "^": 8, "v": 9, "<": 10, ">": 11,
    "o": GEM, "*": ICEGEM, " ": VOID, "P": FLOOR, "B": FLOOR | CRATE, "b": ICE | CRATE, "X": PLATE | CRATE, "@": PAD,
    "W": 16, "w": 17, "M": 18, "m": 19,
}  # fmt: skip
TILES = "".join(KINDS)
UP, DOWN, LEFT, RIGHT = range(4)
STEP = (-COLS, COLS, -1, 1)
MOST_STATES, MOST_MOVES = 200_000, 250
SHUT = frozenset({WALL, VOID, HOLE, *range(ENEMY, ENEMY + 4)})
_ENEMIES = re.compile(b"[\x10-\x13]")
_CARRIES = frozenset({FLOOR, ICE, PLATE, HOLE})  # where a crate can go


def cells_of(rows: list[str]) -> tuple[bytes, int]:
    """The cells, and where the player begins."""
    line = "".join(rows)
    return bytes(KINDS[c] for c in line), line.index("P")


def walks(cells: bytes | bytearray, to: int, way: int) -> bool:
    """The player can step on this cell, coming this way. A crate is not pushed here."""
    k = cells[to]
    if k in (FLOOR, ICE):
        return True
    if k >= CRATE or k in SHUT:
        return False
    if k == GATE:
        return PLATE not in cells
    return not ARROWS <= k < GEM or k - ARROWS == way


def other(cells: bytes | bytearray, at: int) -> int:
    """Where a teleporter leads to. A board has none or two."""
    first = cells.index(PAD)
    return first if first != at else max(cells.find(PAD, at + 1), at)


def turn(cells: bytes, at: int, way: int) -> tuple[bytes, int] | None:
    """One push of the joystick: the board and the place after everything has come to rest. None: nothing moved, or an enemy
    got the player, and the game took the move back."""
    new = _go(cells, at, way)
    if new is None or not _ENEMIES.search(new[0]) or new[0][new[1]] == EXIT and ready(new[0]):
        return new
    now = patrol(new[0], new[1])
    return now and (now, new[1])


def patrol(cells: bytes, at: int) -> bytes | None:
    """Every enemy goes one cell on, over floor only. Where it can't, it turns round and goes the other way, if it can. None: one
    of them got the player."""
    now = bytearray(cells)
    for m in _ENEMIES.finditer(cells):
        for way in (cells[m.start()] - ENEMY, cells[m.start()] - ENEMY ^ 1):
            to = m.start() + STEP[way]
            if now[to] == FLOOR:
                now[m.start()], now[to] = FLOOR, ENEMY + way
                if to == at:
                    return None
                break
    return bytes(now)


def _go(cells: bytes, at: int, way: int) -> tuple[bytes, int] | None:
    d = STEP[way]
    to = at + d
    if cells[to] >= CRATE:
        c = to + d
        if cells[c] not in _CARRIES:
            return None
        now = bytearray(cells)
        now[to] -= CRATE
        while True:
            if now[c] == HOLE:
                now[c] = FLOOR  # it fills the hole
                break
            if now[c] == ICE and now[c + d] in _CARRIES:
                c += d
                continue
            now[c] += CRATE
            break
    elif walks(cells, to, way):
        now = bytearray(cells)
    else:
        return None
    if now[at] == CRACK:
        now[at] = HOLE
    while True:
        at += d
        if now[at] == GEM:
            now[at] = FLOOR
        elif now[at] == ICEGEM:
            now[at] = ICE
        elif now[at] == PAD:
            return bytes(now), other(now, at)
        if now[at] != ICE or not walks(now, at + d, way):
            return bytes(now), at


def ready(cells: bytes | bytearray) -> bool:
    """The way out is open: every gem is found and a crate stands on every plate."""
    return PLATE not in cells and GEM not in cells and ICEGEM not in cells


@dataclass(frozen=True)
class Found:
    moves: tuple[int, ...] | None  # None: there is no way, or it was not found
    states: int
    sure: bool  # it is the shortest way, or there is none


def _back(came: dict[Any, Any], here: Any) -> tuple[int, ...]:
    moves = []
    while (back := came[here]) is not None:
        here, way = back
        moves.append(way)
    return tuple(reversed(moves))


def solve(cells: bytes, at: int, most: int = MOST_STATES) -> Found:
    """The shortest way out, by looking at every position that can be reached."""
    first = (cells, at)
    came: dict[tuple[bytes, int], tuple[tuple[bytes, int], int] | None] = {first: None}
    todo = deque([first])
    while todo:
        here = todo.popleft()
        for way in range(4):
            new = turn(*here, way)
            if new is None or new in came:
                continue
            came[new] = (here, way)
            if new[0][new[1]] == EXIT and ready(new[0]):
                return Found(_back(came, new), len(came), True)
            if len(came) >= most:
                return Found(None, len(came), False)
            todo.append(new)
    return Found(None, len(came), True)


def left(cells: bytes) -> int:
    """How many gems and plates are still to do."""
    return cells.count(PLATE) + cells.count(GEM) + cells.count(ICEGEM)


def find(cells: bytes, at: int, most: int = MOST_STATES) -> Found:
    """Some way out, mostly not the shortest: it always goes on where the least is left to do, first come first served. For
    open rooms full of gems, where there are too many orders to look at all of them."""
    first = (cells, at)
    came: dict[tuple[bytes, int], tuple[tuple[bytes, int], int] | None] = {first: None}
    todo: dict[int, deque[tuple[bytes, int]]] = {left(cells): deque([first])}
    while todo:
        least = min(todo)
        here = todo[least].popleft()
        if not todo[least]:
            del todo[least]
        for way in range(4):
            new = turn(*here, way)
            if new is None or new in came:
                continue
            came[new] = (here, way)
            if new[0][new[1]] == EXIT and ready(new[0]):
                return Found(_back(came, new), len(came), False)
            if len(came) >= most:
                return Found(None, len(came), False)
            todo.setdefault(left(new[0]), deque()).append(new)
    return Found(None, len(came), True)


@lru_cache(maxsize=256)
def solved(rows: tuple[str, ...]) -> Found:
    """The shortest way out, or some way when there is too much to look at."""
    start = cells_of(list(rows))
    found = solve(*start)
    return found if found.sure else find(*start)


def problem(rows: list[str]) -> str:
    """Why a board can't be in a game. Empty: it can be finished."""
    found = solved(tuple(rows))
    if found.moves is None:
        if found.sure:
            return "can't be finished: from the start there is no way to all gems, a crate on every plate and the way out"
        return f"is too big to check: after {MOST_STATES:,} positions there was still no way out. Use fewer crates or less room"
    if len(found.moves) > MOST_MOVES:
        return f"needs {len(found.moves)} moves. {MOST_MOVES} are the most"
    return ""
