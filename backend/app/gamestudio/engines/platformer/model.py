"""The rules of movement of ``engine.asm`` once more, step by step the same, and a search for a way through a screen.

With it the studio knows before a build that a level can be finished, and the test player finds its way. A test compares every
step with the real program: whoever changes the engine's movement changes it here too.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from math import pi, sin
from typing import Any

from ...logic import FIRE, LEFT, RIGHT, UP

COLS, ROWS = 20, 11
LETTERS = ".#=^oKESL"  # what stands for 0 to 8 in the engine's cells
WALL, THIN, SPIKES, COIN, KEY, DOOR, SPRING, HEART, FOES = 1, 2, 3, 4, 5, 6, 7, 8, 10
FOE_LETTERS = "wjfs"
WALK = 192  # a step to the side, in 1/256 of 2 dots
GRAVITY = 56  # in 1/256 of a line
JUMP, SPRING_UP = -0x466, -0x633
BOB = [round(6 * sin(i * pi / 32)) for i in range(64)]
HOP = [max(0, round(44 - 44 * ((i - 24) / 24) ** 2)) if i <= 48 else 0 for i in range(128)]
WIDTH, HEIGHT = COLS * 8, ROWS * 16


def numbers(room: list[str]) -> bytes:
    """The cells as the engine has them, on a page of 256 bytes."""
    out = bytearray(256)
    for r, line in enumerate(room):
        for c, x in enumerate(line):
            out[r * COLS + c] = LETTERS.index(x) if x in LETTERS else FOES + FOE_LETTERS.index(x) if x in FOE_LETTERS else 0
    return bytes(out)


def at(cells: bytes, x: int, y: int) -> int:
    row = (y & 255) >> 4
    return cells[(row * COLS if row < ROWS else 220) + (x >> 3)]


@dataclass(frozen=True)
class Body:
    """x and y in 1/256; ``v`` with a sign. ``joy``: the joystick of the step before."""

    x: int
    y: int
    v: int = 0
    ground: bool = False
    jumping: bool = False
    joy: int = 0


@dataclass
class Foe:
    kind: int
    x: int
    y: int
    base: int
    left: bool
    speed: int = 0


@dataclass
class Step:
    body: Body
    dead: bool = False
    out: int = 0  # 1: to the right, -1: to the left
    touched: tuple[int, ...] = ()


def beside(cells: bytes, x: int, y: int) -> bool:
    return any(at(cells, x, y - d) == WALL for d in (1, 9, 17))


def below(cells: bytes, x: int, y: int) -> bool:
    return at(cells, x - 3, y) in (WALL, THIN) or at(cells, x + 2, y) in (WALL, THIN)


def step(cells: bytes, b: Body, joy: int, rooms: tuple[bool, bool] = (True, True)) -> Step:  # noqa: C901 - as the engine does it
    """One step. ``rooms``: is there a screen to the left, and to the right?"""
    x, y, v, ground, jumping = b.x, b.y, b.v, b.ground, b.jumping
    if joy & ~b.joy & (FIRE | UP) and ground:
        v, ground, jumping = JUMP, False, True
    if joy & RIGHT:
        n = x + WALK
        if n >> 8 >= 158:
            if rooms[1]:
                return Step(Body(3 << 8, y, v, ground, jumping, joy), out=1)
        elif not beside(cells, (n >> 8) + 2, y >> 8):
            x = n
    elif joy & LEFT:
        n = x - WALK
        if n >> 8 < 3:
            if rooms[0]:
                return Step(Body(157 << 8, y, v, ground, jumping, joy), out=-1)
        elif not beside(cells, (n >> 8) - 3, y >> 8):
            x = n
    px = x >> 8
    dead = False
    if ground and not below(cells, px, y >> 8):
        ground, v = False, 0
    if not ground:
        v += GRAVITY
        if v >= 0:
            v = min(v, 0x400)
        elif jumping and v < -0x200 and not joy & (FIRE | UP):
            v, jumping = -0x200, False
        old = y >> 8
        y += v
        if v < 0:
            if y < 0:
                y = v = 0
                jumping = False
            elif at(cells, px - 3, (y >> 8) - 18) == WALL or at(cells, px + 2, (y >> 8) - 18) == WALL:
                y, v, jumping = (((y >> 8) - 18 & 0xF0) + 34) << 8, 0, False
        elif y >> 8 >= 190:
            dead = True
        elif (y >> 8 & 0xF0) >= old and below(cells, px, y >> 8):
            y, v, ground, jumping = (y >> 8 & 0xF0) << 8, 0, True, False
    touched = []
    for n, (dx, dy) in enumerate(((-2, 2), (1, 2), (-2, 14), (1, 14))):
        line = (y >> 8) - dy
        if not 0 <= line < HEIGHT:
            continue
        cell = (line >> 4) * COLS + (px + dx >> 3)
        what = cells[cell]
        if what in (COIN, KEY, HEART) or what == DOOR and ground:
            touched.append(cell)
        elif n < 2 and what == SPIKES and line & 15 >= 4:
            dead = True
        elif n < 2 and what == SPRING and v >= 0 and line & 15 >= 8:
            v, ground, jumping = SPRING_UP, False, False
    return Step(Body(x, y, v, ground, jumping, joy), dead, 0, tuple(touched))


def move_foe(cells: bytes, f: Foe, rtime: int) -> None:
    if f.kind == 1:
        f.y = f.base - HOP[rtime & 127]
        return
    before = f.x >> 8
    f.x += -f.speed if f.left else f.speed
    now = f.x >> 8
    if now != before:
        ahead = now - 5 if f.left else now + 4
        if (
            not 0 <= ahead < WIDTH
            or at(cells, ahead, f.base - 1) == WALL
            or f.kind != 2
            and at(cells, ahead, f.base) not in (WALL, THIN)
        ):
            f.left = not f.left
    if f.kind == 2:
        f.y = f.base - BOB[rtime & 63]


def meets(b: Body, foes: list[tuple[int, int]]) -> bool:
    x, y = b.x >> 8, b.y >> 8
    return any(abs(x - fx) < 5 and -17 <= fy - y < 14 for fx, fy in foes)


@dataclass
class Scene:
    """A screen at one moment."""

    cells: bytes
    foes: list[Foe] = field(default_factory=list)
    rtime: int = 0
    safe: int = 0
    rooms: tuple[bool, bool] = (True, True)

    def __post_init__(self) -> None:
        self._now = [Foe(**vars(f)) for f in self.foes]
        self._there: list[list[tuple[int, int]]] = [[(f.x >> 8, f.y) for f in self._now]]

    def foes_at(self, t: int) -> list[tuple[int, int]]:
        """Where the enemies are after ``t`` more steps."""
        while len(self._there) <= t:
            for f in self._now:
                move_foe(self.cells, f, self.rtime + len(self._there))
            self._there.append([(f.x >> 8, f.y) for f in self._now])
        return self._there[t]


# what a player can do on the ground: joystick, steps with the button, steps to the side; 0: until the ground is reached
_JUMPS = [(d, high, side) for d in (RIGHT, LEFT) for high, side in ((0, 0), (0, 22), (0, 12), (4, 0))] + [(0, 0, 0)]


def way(  # noqa: C901
    scene: Scene, body: Body, goal: set[int] | int, most: int = 6000, late: int = 1500
) -> list[int] | None:
    """The joystick for each step up to ``goal``: one of these cells, or 1 and -1 for out at the right and the left."""
    timed = bool(scene.foes)
    xs = [(c % COLS) * 8 + 4 for c in goal] if isinstance(goal, set) else [WIDTH if goal > 0 else 0]

    def far(b: Body) -> float:
        return min(abs(x - (b.x >> 8)) for x in xs) / 0.75

    def done(s: Step) -> bool:
        return bool(goal.intersection(s.touched)) if isinstance(goal, set) else s.out == goal

    def run(b: Body, t: int, inputs: list[int], until: bool) -> tuple[Body, int, list[int], bool] | None:
        """Does this. ``until``: goes on with the last one until there is ground again."""
        used = []
        n = 0
        while n < len(inputs) or (until or not b.ground) and not b.ground and n < 400:
            j = inputs[min(n, len(inputs) - 1)]
            s = step(scene.cells, b, j, scene.rooms)
            t, n = t + 1, n + 1
            used.append(j)
            if done(s):
                return s.body, t, used, True
            if s.dead or s.out or t > scene.safe and timed and meets(s.body, scene.foes_at(t)):
                return None
            b = s.body
        return (b, t, used, False) if b.ground else None

    if body.ground:
        starts = [(body, 0, [], False)]
    else:  # in the air: down first, straight or to a side, perhaps only for a moment, with the button still held or not
        held = body.joy & (FIRE | UP)
        falls = [[d | b] * n + [b] for b in ({0, held}) for d in (0, RIGHT, LEFT) for n in ((90, 8, 18) if d else (1,))]
        starts = [x for inputs in falls if (x := run(body, 0, inputs, True))]
        if end := next((x for x in starts if x[3]), None):
            return end[2]
    count = 0
    ways: list[tuple[int, list[int]]] = []  # the one before, and what was done
    todo: list[tuple[float, int, int, Body, int]] = []
    for b, t, used, _ in starts:
        ways.append((-1, used))
        count += 1
        heapq.heappush(todo, (t + far(b), count, t, b, len(ways) - 1))
    seen = set()
    while todo and count < most:
        _, _, t, b, me = heapq.heappop(todo)
        key = (b.x >> 9, b.y >> 12, t >> 3 if timed else 0)
        if key in seen or t > late:
            continue
        seen.add(key)
        acts = [([RIGHT] * 6, False), ([LEFT] * 6, False)]
        if timed:
            acts.append(([0] * 8, False))
        for d, high, side in _JUMPS:
            up = [d] + [d | FIRE] * (high or 90)
            if high:
                up += [d]
            if side:
                up = [j if i < side else j & ~d for i, j in enumerate(up)]
            acts.append((up, True))
        for inputs, jump in acts:
            # after a jump the button is let go when the ground is reached
            got = _jump(scene, b, t, inputs, done, timed) if jump else run(b, t, inputs, False)
            if got is None:
                continue
            nb, nt, used, end = got
            count += 1
            ways.append((me, used))
            if end:
                out, i = [], len(ways) - 1
                while i >= 0:
                    out.append(ways[i][1])
                    i = ways[i][0]
                return [j for part in reversed(out) for j in part]
            heapq.heappush(todo, (nt + far(nb) * 1.5, count, nt, nb, len(ways) - 1))
    return None


def _jump(scene: Scene, b: Body, t: int, inputs: list[int], done, timed: bool):  # noqa: ANN001, ANN202
    used = []
    for n in range(400):
        j = inputs[min(n, len(inputs) - 1)]
        s = step(scene.cells, b, j, scene.rooms)
        t += 1
        used.append(j)
        if done(s):
            return s.body, t, used, True
        if s.dead or s.out or t > scene.safe and timed and meets(s.body, scene.foes_at(t)):
            return None
        b = s.body
        if n > 1 and b.ground:
            return b, t, used, False
    return None


def foes_of(cells: bytes, speeds: tuple[int, ...] = (0, 0, 0, 0)) -> list[Foe]:
    """The enemies of a screen at the moment when the player comes in."""
    out: list[Foe] = []
    for i, what in enumerate(cells[:220]):
        if what >= FOES and len(out) < 6:
            y = i // COLS * 16 + 16
            out.append(Foe(what - FOES, (i % COLS * 8 + 4) << 8, y, y, len(out) % 2 == 1, speeds[what - FOES]))
    return out


def explore(rooms: list[list[str]], alone: tuple[bool, bool] | None = None, speeds: tuple[int, ...] | None = None) -> list[str]:
    """Goes through a level: every key, then the door. What can't be reached, in words; empty: all is well.
    ``alone``: only one screen, and whether it is the first and the last of its level. ``speeds``: with its enemies, as fast as
    this; else without them."""
    out: list[str] = []
    is_first, is_last = alone or (True, True)
    start = next(((r, line.index("P")) for r, line in enumerate(rooms[0]) if "P" in line), (8, 1))
    body = Body((start[1] * 8 + 4) << 8, (start[0] * 16 + 16) << 8)
    if not is_first:
        body = arrive(numbers(rooms[0]), Body(3 << 8, 9 * 16 << 8, ground=True))
    for n, room in enumerate(rooms):
        cells = bytearray(numbers(room))
        last = n == len(rooms) - 1 and is_last
        now = [0, foes_of(cells, speeds) if speeds else []]

        def go(goal: set[int] | int, cells: bytes, body: Body, last: bool = last, now: list[Any] = now) -> Body | None:
            scene = Scene(cells, now[1], now[0], rooms=(False, not last))
            found = way(scene, body, goal, most=5000 if now[1] else 6000)
            for j in found or []:
                body = step(cells, body, j, scene.rooms).body
                now[0] += 1
                for f in now[1]:
                    move_foe(cells, f, now[0])
            return body if found is not None else None

        while KEY in cells[:220]:
            x = body.x >> 8
            keys = sorted((i for i, what in enumerate(cells[:220]) if what == KEY), key=lambda i: abs(i % COLS * 8 + 4 - x))
            for i in keys:
                if there := go({i}, bytes(cells), body):
                    body, cells[i] = there, 0
                    break
            else:
                out.append(f"screen {n + 1}: a key can't be reached")
                break
        if last:
            if go({i for i, what in enumerate(cells[:220]) if what == DOOR}, bytes(cells), body) is None:
                out.append(f"screen {n + 1}: the door can't be reached")
            break
        there = go(1, bytes(cells), body)
        if there is None:
            out.append(f"screen {n + 1}: there is no way out at the right side")
            break
        if n + 1 < len(rooms):
            body = arrive(numbers(rooms[n + 1]), there)
    return out


def arrive(cells: bytes, b: Body) -> Body:
    """The player in a new screen: never inside the ground."""
    y = b.y
    while beside(cells, b.x >> 8, y >> 8):
        y = ((y >> 8 & 0xF0) - 16 << 8) | y & 255
        if y >> 8 < 17:
            break
    return Body(b.x, y, b.v, b.ground, b.jumping, b.joy)
