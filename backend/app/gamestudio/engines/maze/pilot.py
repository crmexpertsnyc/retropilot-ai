"""A test player for mazes: it reads the C64's memory, walks the shortest way ``model.way`` knows, and shoots what it sees.

The same player works on the quick check inside the app and on the emulator. It steers only with the joystick."""

from __future__ import annotations

from math import atan2, hypot, pi
from typing import Any

from ...logic import DOWN, FIRE, LEFT, RIGHT, UP, Machine
from .model import CELLS, SIZE, THINGS, way

TURN = 512
LETTERS = {v: k for k, v in CELLS.items()} | dict.fromkeys(range(9, 13), "S")
KIND = {v: k for k, v in THINGS.items()}


def angle(dx: float, dy: float) -> int:
    return round(atan2(dy, dx) * TURN / 2 / pi) % TURN


def off(a: int, b: int) -> int:
    """How far to turn from b to a; more than 0 is to the right."""
    return (a - b + TURN // 2) % TURN - TURN // 2


class Player:
    def __init__(self, spec: Any, symbols: dict[str, int]):
        from .design import auto_plan

        self.y = symbols
        self.mazes = spec.plan or auto_plan(spec)
        self.trace: list[dict[str, Any]] = []
        self.wrong: list[str] = []
        self.used: list[int] = []  # cycles of each picture of a maze, on the quick check
        self.last: tuple[float, float, int] = (0, 0, 0)
        self.still = 0
        self.before: tuple[tuple[int, int, int], bytes, int] | None = None

    least = 1

    @property
    def more(self) -> int:
        """Seconds the test on the emulator needs beside the usual ones: it finishes the first maze."""
        from .model import look

        x = look(tuple(self.mazes[0].rows))
        return x.steps * 2

    def cells(self, m: bytes | bytearray) -> str:
        """The maze as it is now: doors that were opened and things that were taken are gone."""
        y = self.y
        out = [LETTERS.get(c, ".") for c in m[y["cmap"] : y["cmap"] + SIZE * SIZE]]
        for i in range(m[y["nobj"]]):
            if m[y["ost"] + i]:
                out[m[y["ocell"] + i]] = KIND[m[y["okind"] + i]]
        return "".join(out)

    def look(self, m: bytes | bytearray) -> None:
        """Compares with the rules: nobody walks through walls, and a locked door only opens for its key."""
        y = self.y
        level, keys = m[y["level"]], m[y["keys"]]
        turn = (level, m[y["lives"]], m[y["who"]] if "who" in y else 0)
        now = bytes(m[y["cmap"] : y["cmap"] + SIZE * SIZE])
        if now[m[y["my"]] * SIZE + m[y["mx"]]]:
            self.wrong.append(f"maze {level + 1}: the player stands in a wall")
        if self.before and self.before[0] == turn:  # who loses a life finds the maze as it was
            for i, (a, b) in enumerate(zip(self.before[1], now, strict=True)):
                if a != b and (b or a not in (5, 6, 7, 9, 10, 11, 12) or a == 6 and not keys & 1 or a == 7 and not keys & 2):
                    self.wrong.append(f"maze {level + 1}, row {i // SIZE + 1}, column {i % SIZE + 1}: changed from {a} to {b}")
        self.before = (turn, now, keys)

    def stick(self, m: bytes | bytearray) -> tuple[int, int]:
        """The joystick now, and for how many pictures of the television."""
        y = self.y
        self.look(m)
        px, py = m[y["mx"]] + m[y["fx"]] / 256, m[y["my"]] + m[y["fy"]] / 256
        head = m[y["hdl"]] | m[y["hdh"]] << 8
        foes = []
        for i in range(m[y["nobj"]]):
            if m[y["okind"] + i] < 4 and 1 <= m[y["ost"] + i] <= 3:
                dx = m[y["oxh"] + i] + m[y["oxl"] + i] / 256 - px
                dy = m[y["oyh"] + i] + m[y["oyl"] + i] / 256 - py
                far = hypot(dx, dy)
                if m[y["oseen"] + i]:
                    foes.append((far, off(angle(dx, dy), head)))
        if m[y["aimed"]] < 128 and m[y["ammo"]]:
            return (0, 2) if m[y["cool"]] else (FIRE, 3)
        if foes and m[y["ammo"]]:
            _, turn = min(foes)
            if abs(turn) > 3:
                return (RIGHT if turn > 0 else LEFT, 1 if abs(turn) < 12 else 3)
        cells, here = self.cells(m), m[y["my"]] * SIZE + m[y["mx"]]
        path = way(cells, here, "h", m[y["keys"]]) if m[y["health"]] < 45 and "h" in cells else None
        boss = m[y["chief"]]  # the way out stays shut until it is beaten
        goal: str | set[int] = "E" if boss > 127 else {m[y["ocell"] + boss]}
        path = path or way(cells, here, goal, m[y["keys"]])
        if not path:
            return 0, 5
        # once in a while it does not get on: an enemy stands in the way
        self.still = self.still + 1 if self.last == (px, py, head) else 0
        self.last = (px, py, head)
        if self.still > 12:
            self.still = 0
            return DOWN, 10
        to = path[0]
        want = angle(to % SIZE + 0.5 - px, to // SIZE + 0.5 - py)
        turn = off(want, head)
        if abs(turn) > 40:
            return (RIGHT if turn > 0 else LEFT), min(12, abs(turn) // 8)
        return UP | (RIGHT if turn > 7 else LEFT if turn < -7 else 0), 3

    def plan(self, m: bytes | bytearray, symbols: dict[str, int] | None = None) -> list[int]:
        """The joystick for the next pictures, on the emulator."""
        if m[self.y["state"]] != 2:
            return [0]
        stick, many = self.stick(m)
        ok = not self.wrong
        self.trace.append({"what": self.wrong[-1] if self.wrong else f"cell {m[self.y['pcell']]}", "ok": ok})
        return [stick] * many

    def checks(self) -> list[dict[str, Any]]:
        good = sum(t["ok"] for t in self.trace)
        return [
            {
                "id": "state",
                "label": "Walls stop the player, and locked doors only open with their key",
                "ok": len(self.trace) > 5 and good == len(self.trace),
                "seen": f"{good} of {len(self.trace)} looks at the memory were as the rules say",
            },
        ]


def run(machine: Machine, player: Player, mazes: int, most: int = 12_000) -> int:
    """Plays on the quick check until so many mazes are finished. Gives how many pictures it took."""
    y, mem, n = machine.symbols, machine.memory, 0
    want = mem[y["done"]] + mazes
    while n < most and mem[y["done"]] < want and not player.wrong:
        state = mem[y["state"]]
        if state in (4, 5):
            break
        if state != 2:
            machine.frame(FIRE if n % 30 < 3 else 0)
        else:
            stick, _ = player.stick(mem)
            machine.frame(stick)
            player.used.append(machine.used[-1])
        n += 1
    return n
