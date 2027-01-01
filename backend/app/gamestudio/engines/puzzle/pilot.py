"""A test player for puzzles: it knows the shortest way out of every board from ``model.py`` and steers only with the joystick.

After each move it compares the board in the memory of the C64 with what the rules say, cell by cell. The same player works on
the quick check inside the app and on the emulator."""

from __future__ import annotations

from typing import Any

from ...logic import DOWN, FIRE, LEFT, RIGHT, UP, Machine
from .model import CRATE, EXIT, GEM, ICE, ICEGEM, PAD, PLATE, ROWS, STEP, cells_of, find, other, ready, solve, solved, turn

STICKS = (UP, DOWN, LEFT, RIGHT)
WAYS = ("up", "down", "left", "right")


def steps_of(cells: bytes, at: int, way: int) -> int:
    """How many pictures a move takes: 8 for the first cell, 4 for each one more."""
    new = turn(cells, at, way)
    if new is None:
        return 1
    d = STEP[way]
    to = other(cells, new[1]) if cells[new[1]] == PAD else new[1]  # the steps lead to the first of the two
    far = [abs(to - at) // abs(d)]
    if cells[at + d] >= CRATE:
        c, n = at + 2 * d, 1
        while cells[c] == ICE and (cells[c + d] in (0, ICE, PLATE, 4)):
            c, n = c + d, n + 1
        far.append(n)
    return 8 + 4 * (max(far) - 1)


class Player:
    """Plays all boards from the memory of the C64. ``plan`` gives the joystick for the next steps."""

    def __init__(self, spec: Any, symbols: dict[str, int]):
        from .design import auto_plan

        self.y = symbols
        self.boards = [tuple(x.rows) for x in spec.plan or auto_plan(spec)]
        self.trace: list[dict[str, Any]] = []
        self.wrong: list[str] = []
        self.expect: tuple[int, bytes, int] | None = None
        self.todo: list[int] = []
        self.finished: set[Any] = set()
        self.used: list[int] = []  # cycles of each picture while a board is played, on the quick check

    @property
    def least(self) -> int:
        """How many boards it solves on the emulator."""
        return min(2, len(self.boards))

    @property
    def more(self) -> int:
        """Seconds the test on the emulator needs beside the usual ones: it plays the first two boards."""
        return sum(len(solved(b).moves or ()) for b in self.boards[: self.least]) * 2 // 3

    def board(self, m: bytes | bytearray) -> tuple[bytes, int]:
        at = self.y["cells"]
        return bytes(m[at : at + 20 * ROWS]), m[self.y["place"]]

    def compare(self, m: bytes | bytearray) -> None:
        if self.expect is None:
            return
        n, cells, at = self.expect
        self.expect = None
        if n != m[self.y["level"]]:
            return
        now = self.board(m)
        good = now == (cells, at) and not (cells[at] == EXIT and ready(cells))
        left = (sum(cells.count(x) for x in (GEM, ICEGEM)), cells.count(PLATE)) == (m[self.y["gems"]], m[self.y["plates"]])
        self.trace.append({"board": n + 1, "place": now[1], "ok": good and left})
        if not good or not left:
            self.wrong.append(f"board {n + 1}: the player stands at {now[1]}, not {at}, or cells differ")

    def plan(self, m: bytes | bytearray, symbols: dict[str, int] | None = None) -> list[int]:
        """What to do now."""
        if m[self.y["state"]] != 2 or m[self.y["busy"]]:
            return [0]
        self.compare(m)
        if self.wrong:
            return [0] * 10
        n = m[self.y["level"]]
        cells, at = self.board(m)
        first = cells_of(list(self.boards[n]))
        moved = m[self.y["movesl"]] | m[self.y["movesh"]] << 8
        if self.expect is None and moved and (n, "clean") not in self.finished:
            return [FIRE, 0, 0]  # what the first tests moved is taken back
        if (n, "clean") not in self.finished:
            self.finished.add((n, "clean"))
            if (cells, at) != first:
                self.wrong.append(f"board {n + 1}: after taking back every move it is not as it was")
            self.todo = list(solved(self.boards[n]).moves or ())
        if not self.todo:
            self.todo = list(solve(cells, at).moves or find(cells, at).moves or ())
            if not self.todo:
                self.wrong.append(f"board {n + 1}: no way out from here")
                return [0]
        way = self.todo.pop(0)
        new = turn(cells, at, way)
        if new is None:
            self.wrong.append(f"board {n + 1}: {WAYS[way]} is not possible")
            return [0]
        # compared when the next move is asked for. After the last one nobody asks, unless the program is wrong
        self.expect = (n, *new)
        return [STICKS[way]] * 3 + [0] * (steps_of(cells, at, way) - 1)

    def checks(self) -> list[dict[str, Any]]:
        good = sum(t["ok"] for t in self.trace)
        return [
            {
                "id": "state",
                "label": "After each move the board in the C64 is as the rules say",
                "ok": bool(self.trace) and not self.wrong,
                "seen": "; ".join(self.wrong)[:200] or f"{good} of {len(self.trace)} moves compared",
            },
        ]


def run(machine: Machine, player: Player, boards: int, most: int = 60_000) -> int:
    """Plays this many boards on the quick check. Gives how many pictures it took."""
    y, mem, n = machine.symbols, machine.memory, 0
    want = mem[y["done"]] + boards
    while n < most and mem[y["done"]] < want and not player.wrong:
        if mem[y["state"]] != 2:
            machine.frame(FIRE if n % 8 < 2 and mem[y["state"]] != 0 else 0)
            n += 1
            continue
        for stick in player.plan(mem):
            was = mem[y["rtime"]]
            while mem[y["rtime"]] == was and mem[y["state"]] == 2:  # NTSC leaves out every sixth step
                machine.frame(stick)
                n += 1
                if mem[y["state"]] == 2:
                    player.used.append(machine.used[-1])
    return n
