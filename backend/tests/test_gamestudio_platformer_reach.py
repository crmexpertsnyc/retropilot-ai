"""CRM Quest: Pipeline Run: everything in its levels can be had. The studio only insists on keys, hidden doors and the exit."""

from __future__ import annotations

import pytest

from app.gamestudio.engines import ENGINES, load
from app.gamestudio.engines.platformer.model import explore_wide

CRM = load(ENGINES["c64-platformer"].examples["super-crm-brothers"])
PLAIN = str.maketrans("KEBDPoLwjfs", "." * 11)


def put(room: list[str], col: int, row: int, letter: str) -> None:
    room[row] = room[row][:col] + letter + room[row][col + 1 :]


def within_reach(rooms: list[list[str]], n: int, col: int, row: int) -> bool:
    """From the ground of the screen before to this place, also by way of the next screen. Without enemies."""
    first = max(0, n - 1)
    near = [[line.translate(PLAIN) for line in room] for room in rooms[first : n + 2]]
    for end in range(n - first + 1, len(near) + 1):
        level = [list(room) for room in near[:end]]
        if end - 1 == n - first:
            put(level[-1], col, row, "E")
        else:
            put(level[n - first], col, row, "K")
            put(level[-1], 19, 8, "E")
        start = next(x for x in range(1, 20) if level[0][9][x] == "#" and level[0][8][x - 1 : x + 1] == "..")
        put(level[0], start, 8, "P")
        if not explore_wide(level):
            return True
    return False


@pytest.mark.parametrize("n", range(len(CRM.plan)))
def test_everything_can_be_had(n):
    rooms = CRM.plan[n].rooms
    things = [(k, c, r) for k, room in enumerate(rooms) for r, line in enumerate(room) for c, x in enumerate(line) if x in "oKLD"]
    assert len(rooms) >= 7 and len(things) > 20
    assert [x for x in things if not within_reach(rooms, *x)] == []


def test_a_coin_too_high_is_noticed():
    high = ["." * 20] * 3 + [".............ooo....", "............=====..."] + ["." * 20] * 2
    room = [*high, "........====........", ".P.................E", "#" * 20, "#" * 20]  # as it was up to 0.38.0
    assert not within_reach([room], 0, 14, 3)
    assert within_reach([room], 0, 9, 6)
