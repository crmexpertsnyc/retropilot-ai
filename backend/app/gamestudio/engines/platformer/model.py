"""The rules of movement of ``engine.asm`` once more, step by step the same, and a search for a way through a screen.

With it the studio knows before a build that a level can be finished, and the test player finds its way. A test compares every
step with the real program: whoever changes the engine's movement changes it here too.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field, replace
from math import pi, sin
from typing import Any

from ...logic import DOWN, FIRE, LEFT, RIGHT, UP

COLS, ROWS = 20, 11
LETTERS = ".#=^oKESLH"  # what stands for 0 to 9 in the engine's cells
WALL, THIN, SPIKES, COIN, KEY, DOOR, SPRING, HEART, LADDER, FOES = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
FOE_LETTERS = "wjfsmu"  # the last two are platforms that move: to the sides, and up and down
LIFTS = 4  # kinds of enemies from here on are moving platforms
LIFT_X, LIFT_Y = 96, 128  # their steps, in 1/256 of 2 dots and of a line
WALK = 192  # a step to the side, in 1/256 of 2 dots
GRAVITY = 56  # in 1/256 of a line
JUMP, SPRING_UP = -0x466, -0x633
BOB = [round(6 * sin(i * pi / 32)) for i in range(64)]
HOP = [max(0, round(44 - 44 * ((i - 24) / 24) ** 2)) if i <= 48 else 0 for i in range(128)]
WIDTH, HEIGHT = COLS * 8, ROWS * 16
BOSS = 2  # as a goal for ``way``: jump on it
WARN, LEAPS, AGAIN = 112, 144, 192  # it walks, stands and warns, and leaps
LEAP = [max(0, round(44 - 44 * ((i - 24) / 24) ** 2)) for i in range(48)]
STUNNED = 50


def numbers(room: list[str]) -> bytes:
    """The cells as the engine has them, on a page of 256 bytes."""
    out = bytearray(256)
    for r, line in enumerate(room):
        for c, x in enumerate(line):
            out[r * COLS + c] = LETTERS.index(x) if x in LETTERS else FOES + FOE_LETTERS.index(x) if x in FOE_LETTERS else 0
    return bytes(out)


class Wide(bytes):
    """The cells of a level that scrolls: all its screens side by side, row after row."""

    cols = COLS


def wide(rooms: list[list[str]]) -> Wide:
    parts = [numbers(x) for x in rooms]
    out = Wide(b"".join(p[r * COLS : r * COLS + COLS] for r in range(ROWS) for p in parts))
    out.cols = COLS * len(rooms)
    return out


def without(cells: bytes, cell: int) -> bytes:
    out = type(cells)(cells[:cell] + b"\0" + cells[cell + 1 :])
    if isinstance(out, Wide):
        out.cols = cells.cols  # type: ignore[attr-defined]
    return out


def width(cells: bytes) -> int:
    return cells.cols if type(cells) is Wide else COLS


def at(cells: bytes, x: int, y: int) -> int:
    row = (y & 255) >> 4
    if type(cells) is Wide:
        return cells[row * cells.cols + (x >> 3)] if row < ROWS else 0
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
    climb: bool = False
    ride: int = 0  # the place of the moving platform below the feet, from 1


@dataclass
class Foe:
    """An enemy, or a moving platform: then ``y`` is its upper edge, and ``base`` of a lift is that in 1/256."""

    kind: int
    x: int
    y: int
    base: int
    left: bool
    speed: int = 0
    place: int = 0  # which one of the six in the engine


@dataclass(frozen=True)
class Lift:
    """A moving platform before a step, and its upper edge after it."""

    place: int
    kind: int
    x: int
    y: int
    left: bool
    after: int

    def under(self, x: int) -> bool:
        return abs(x - self.x) < 15


@dataclass
class Step:
    body: Body
    dead: bool = False
    out: int = 0  # 1: to the right, -1: to the left
    touched: tuple[int, ...] = ()


def beside(cells: bytes, x: int, y: int) -> bool:
    return any(at(cells, x, y - d) == WALL for d in (1, 9, 17))


def below(cells: bytes, x: int, y: int) -> bool:
    """Is there ground, a platform or the upper end of a ladder at this line?"""

    def floor(x: int) -> bool:
        what = at(cells, x, y)
        return what in (WALL, THIN) or what == LADDER and (y < 16 or at(cells, x, y - 16) != LADDER)

    return floor(x - 3) or floor(x + 2)


def head(cells: bytes, x: int, line: int) -> bool:
    return at(cells, x - 3, line) == WALL or at(cells, x + 2, line) == WALL


def solid(cells: bytes, x: int, y: int) -> bool:
    return at(cells, x, y) in (WALL, THIN, LADDER)


def at_ladder(cells: bytes, b: Body) -> bool:
    return at(cells, b.x >> 8, (b.y >> 8) - 1) == LADDER


def over_ladder(cells: bytes, b: Body) -> bool:
    return at(cells, b.x >> 8, b.y >> 8) == LADDER


def _climb(cells: bytes, b: Body, joy: int, here: bool) -> Body | None:
    """A step up or down a ladder. None: the player does not climb."""
    x, y = b.x >> 8, b.y >> 8
    middle = x & ~7 | 4
    near = x + (middle > x) - (middle < x)
    if joy & UP and here:
        if not head(cells, near, y - 19):
            y -= 1
        top = at(cells, near, y - 1) != LADDER
        return Body(near << 8, y << 8, 0, top, False, joy, not top)
    if joy & DOWN and (b.ground or b.climb) and at(cells, x, y) == LADDER:
        return Body(near << 8, y + 1 << 8, 0, False, False, joy, True)
    return None


def step(  # noqa: C901 - as the engine does it
    cells: bytes, b: Body, joy: int, rooms: tuple[bool, bool] = (True, True), lifts: tuple[Lift, ...] = ()
) -> Step:
    """One step. ``rooms``: is there a screen to the left, and to the right? ``lifts``: the moving platforms at this moment."""
    x, y, v, ground, jumping, climb, ride = b.x, b.y, b.v, b.ground, b.jumping, b.climb, b.ride
    here, new = at_ladder(cells, b), joy & ~b.joy
    if (new & FIRE or new & UP and not here) and (ground or climb):
        v, ground, jumping, climb, ride = JUMP, False, True, False, 0
    climbed = _climb(cells, Body(x, y, v, ground, jumping, joy, climb, ride), joy, here) if v >= 0 else None
    if climbed:
        return _touch(cells, climbed, False)
    if climb and joy & DOWN and not joy & UP and v >= 0:  # the lower end
        climb, ground = False, True
    if joy & RIGHT:
        n = x + WALK
        if n >> 8 >= width(cells) * 8 - 2:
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
    if climb and at(cells, px, (y >> 8) - 1) == LADDER:
        return _touch(cells, Body(x, y, v, False, jumping, joy, True), False)
    climb = False
    if ground:
        if not (ride and y >> 8 & 15) and below(cells, px, y >> 8):
            ride = 0
        elif not any(i.place + 1 == ride and i.under(px) for i in lifts):
            ground, v, ride = False, 0, 0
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
            elif head(cells, px, (y >> 8) - 18):
                y, v, jumping = (((y >> 8) - 18 & 0xF0) + 34) << 8, 0, False
        elif y >> 8 >= 190:
            dead = True
        elif (y >> 8 & 0xF0) >= old and below(cells, px, y >> 8):
            y, v, ground, jumping = (y >> 8 & 0xF0) << 8, 0, True, False
        else:
            for i in sorted(lifts, key=lambda i: -i.place):
                if old <= i.y <= y >> 8 and i.under(px):
                    y, v, ground, jumping, ride = i.y << 8, 0, True, False, i.place + 1
                    break
    if on := next((i for i in lifts if ride and i.place + 1 == ride), None):
        if on.kind == LIFTS:
            n = x + (-LIFT_X if on.left else LIFT_X)
            if 3 <= n >> 8 < width(cells) * 8 - 2 and not beside(cells, (n >> 8) + (-3 if on.left else 2), y >> 8):
                x = n
        elif on.after != on.y:
            if head(cells, px, on.after - 18):
                ride, ground = 0, False
            else:
                y = on.after << 8
    return _touch(cells, Body(x, y, v, ground, jumping, joy, False, ride), dead)


def _touch(cells: bytes, b: Body, dead: bool) -> Step:
    """What the player touches at the end of a step."""
    px, y = b.x >> 8, b.y
    touched = []
    for n, (dx, dy) in enumerate(((-2, 2), (1, 2), (-2, 14), (1, 14))):
        line = (y >> 8) - dy
        if not 0 <= line < HEIGHT:
            continue
        cell = (line >> 4) * width(cells) + (px + dx >> 3)
        what = cells[cell]
        if what in (COIN, KEY, HEART) or what == DOOR and b.ground:
            touched.append(cell)
        elif n < 2 and what == SPIKES and line & 15 >= 4:
            dead = True
        elif n < 2 and what == SPRING and b.v >= 0 and line & 15 >= 8:
            b = Body(b.x, y, SPRING_UP, False, False, b.joy)
    return Step(b, dead, 0, tuple(touched))


def move_foe(cells: bytes, f: Foe, rtime: int) -> None:
    if f.kind == 1:
        f.y = f.base - HOP[rtime & 127]
        return
    if f.kind == LIFTS + 1:
        before = f.y
        f.base += LIFT_Y if f.left else -LIFT_Y
        f.y = f.base >> 8
        x, line = f.x >> 8, f.y + 8 if f.left else f.y - 19
        if f.y != before and ((f.y >= 160 if f.left else f.y < 33) or any(solid(cells, i, line) for i in (x - 12, x, x + 11))):
            f.left = not f.left
        return
    before = f.x >> 8
    edge = before - before % WIDTH  # nobody leaves their screen, also when the level scrolls
    f.x += -f.speed if f.left else f.speed
    now = f.x >> 8
    if f.kind == LIFTS:
        ahead = now - 13 if f.left else now + 12
        if now != before and (not 0 <= ahead - edge < WIDTH or solid(cells, ahead, f.y)):
            f.left = not f.left
        return
    if now != before:
        ahead = now - 5 if f.left else now + 4
        if (
            not 0 <= ahead - edge < WIDTH
            or at(cells, ahead, f.base - 1) == WALL
            or f.kind != 2
            and at(cells, ahead, f.base) not in (WALL, THIN, LADDER)
        ):
            f.left = not f.left
    if f.kind == 2:
        f.y = f.base - BOB[rtime & 63]


@dataclass
class Boss:
    x: int
    y: int
    base: int
    left: bool = True
    speed: int = 96
    t: int = 0
    stun: int = 0

    def walk(self, cells: bytes) -> None:
        before = self.x >> 8
        edge = before - before % WIDTH
        self.x += -self.speed if self.left else self.speed
        now = self.x >> 8
        ahead = now - 13 if self.left else now + 12
        if now != before and (
            not 0 <= ahead - edge < WIDTH
            or WALL in (at(cells, ahead, self.base - 1), at(cells, ahead, self.base - 17))
            or not solid(cells, ahead, self.base)
        ):
            self.left = not self.left

    def move(self, cells: bytes) -> None:
        if self.stun:
            self.stun -= 1
            return
        self.t += 1
        if self.t < WARN:
            self.walk(cells)
        elif self.t == AGAIN:
            self.t, self.y = 0, self.base
        elif self.t >= LEAPS:
            self.y = self.base - LEAP[self.t - LEAPS]
            self.walk(cells)
            self.walk(cells)


def boss_of(room: list[str], speed: int = 96) -> Boss | None:
    """The boss of a drawn screen when the player comes in."""
    for r, line in enumerate(room):
        if "B" in line:
            y = r * 16 + 16
            return Boss((line.index("B") * 8 + 4) << 8, y, y, speed=speed)
    return None


def meets_boss(b: Body, boss: tuple[int, int, bool] | None) -> str:
    """ "" for no, "hurt", or "hit" when the player jumps on it."""
    if not boss or not boss[2] or abs((b.x >> 8) - boss[0]) >= 12 or not -16 <= boss[1] - (b.y >> 8) < 30:
        return ""
    return "hit" if boss[1] - (b.y >> 8) >= 16 and not b.ground and not b.climb and b.v >= 0 else "hurt"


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
    boss: Boss | None = None

    def __post_init__(self) -> None:
        self._boss = replace(self.boss) if self.boss else None
        self._bosses = [self._boss_now()]
        self._now = [Foe(**vars(f)) for f in self.foes]
        self.timed = bool(self.foes or self.boss)
        self._there: list[list[tuple[int, int]]] = [self._foes()]
        self._lifts: list[tuple[Lift, ...]] = []

    def _boss_now(self) -> tuple[int, int, bool] | None:
        return (self._boss.x >> 8, self._boss.y, not self._boss.stun) if self._boss else None

    def boss_at(self, t: int) -> tuple[int, int, bool] | None:
        while len(self._bosses) <= t and self._boss:
            self._boss.move(self.cells)
            self._bosses.append(self._boss_now())
        return self._bosses[t] if self._boss else None

    def hurts(self, b: Body, t: int) -> bool:
        return meets(b, self.foes_at(t)) or self.boss is not None and bool(meets_boss(b, self.boss_at(t)))

    def _foes(self) -> list[tuple[int, int]]:
        return [(f.x >> 8, f.y) for f in self._now if f.kind < LIFTS]

    def foes_at(self, t: int) -> list[tuple[int, int]]:
        """Where the enemies are after ``t`` more steps."""
        while len(self._there) <= t:
            before = [(f, f.x >> 8, f.y, f.left) for f in self._now if f.kind >= LIFTS]
            for f in self._now:
                move_foe(self.cells, f, self.rtime + len(self._there))
            self._there.append(self._foes())
            self._lifts.append(tuple(Lift(f.place, f.kind, x, y, left, f.y) for f, x, y, left in before))
        return self._there[t]

    def lifts_at(self, t: int) -> tuple[Lift, ...]:
        """The moving platforms as the step after ``t`` steps finds them."""
        self.foes_at(t + 1)
        return self._lifts[t]

    def step(self, b: Body, joy: int, t: int = 0) -> Step:
        return step(self.cells, b, joy, self.rooms, self.lifts_at(t) if self.timed else ())


# what a player can do on the ground: joystick, steps with the button, steps to the side; 0: until the ground is reached
_JUMPS = [(d, high, side) for d in (RIGHT, LEFT) for high, side in ((0, 0), (0, 22), (0, 12), (4, 0))] + [(0, 0, 0)]


def way(  # noqa: C901
    scene: Scene, body: Body, goal: set[int] | int, most: int = 6000, late: int = 1500, land: bool = False, rough: int = 3
) -> list[int] | None:
    """The joystick for each step up to ``goal``: one of these cells, 1 and -1 for out at the right and the left,
    ``BOSS``, or a larger number: to stand that far to the right, in a level that scrolls.
    ``land``: what is reached in the air only counts if there is a way down from there.
    ``rough``: how alike two places of a moving platform are, for screens without enemies."""
    timed, enemies = scene.timed, any(f.kind < LIFTS for f in scene.foes) or scene.boss is not None
    cols = width(scene.cells)
    xs = [(c % cols) * 8 + 4 for c in goal] if isinstance(goal, set) else [goal if goal > BOSS else WIDTH if goal > 0 else 0]
    if goal == BOSS and scene.boss:
        xs = [scene.boss.x >> 8]
    # ladders and lifts can mean a long way up. Without them the search stays as it was, and so do the levels made with it
    tall = isinstance(goal, set) and (LADDER in scene.cells or any(f.kind >= LIFTS for f in scene.foes))
    spots = [((c % cols) * 8 + 4, c // cols * 16 + 16) for c in goal] if tall else []

    def far(b: Body) -> float:
        if tall:
            return min(abs(x - (b.x >> 8)) / 0.75 + abs(y - (b.y >> 8)) for x, y in spots)
        return min(abs(x - (b.x >> 8)) for x in xs) / 0.75

    def done(s: Step, t: int) -> bool:
        if goal == BOSS:
            return not s.dead and meets_boss(s.body, scene.boss_at(t)) == "hit"
        if isinstance(goal, int) and goal > BOSS:
            return s.body.ground and not s.dead and s.body.x >> 8 >= goal
        return bool(goal.intersection(s.touched)) if isinstance(goal, set) else s.out == goal

    def safe(b: Body, t: int) -> bool:
        def down(b: Body, inputs: list[int]) -> bool:
            for n in range(400):
                if b.ground:
                    return True
                s = scene.step(b, inputs[min(n, len(inputs) - 1)], t + n)
                if s.dead or s.out:
                    return False
                b = s.body
            return False

        return not land or isinstance(goal, int) or b.climb or any(down(b, x) for x in _falls(b))

    def run(b: Body, t: int, inputs: list[int]) -> tuple[Body, int, list[int], bool] | None:
        """Does this, and goes on with the last one until there is ground or a ladder again."""
        used = []
        n = 0
        while n < len(inputs) or not (b.ground or b.climb) and n < 400:
            j = inputs[min(n, len(inputs) - 1)]
            s = scene.step(b, j, t)
            t, n = t + 1, n + 1
            used.append(j)
            if done(s, t):
                return (s.body, t, used, True) if safe(s.body, t) else None
            if s.dead or s.out or t > scene.safe and timed and scene.hurts(s.body, t):
                return None
            b = s.body
        return (b, t, used, False) if b.ground or b.climb else None

    if body.ground or body.climb:
        starts = [(body, 0, [], False)]
    else:  # in the air: down first
        starts = [x for inputs in _falls(body) if (x := run(body, 0, inputs))]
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
        # without enemies only the moving platforms make one moment different from another, and they come back
        lifts_only = timed and not enemies
        when = tuple((i.x >> rough, i.y >> rough, i.left) for i in scene.lifts_at(t)) if lifts_only else t >> 3 if timed else 0
        key = (b.x >> (10 if lifts_only else 9), b.y >> 12, when, b.climb, b.ride)
        if key in seen or t > late:
            continue
        seen.add(key)
        acts = [([RIGHT] * 6, False), ([LEFT] * 6, False)]
        if timed:
            acts.append(([0] * 8, False))
        if at_ladder(scene.cells, b):
            acts.append(([UP] * 16, False))
        if (b.ground or b.climb) and over_ladder(scene.cells, b):
            acts.append(([DOWN] * 16, False))
        for d, high, side in _JUMPS:
            up = [d] + [d | FIRE] * (high or 90)
            if high:
                up += [d]
            if side:
                up = [j if i < side else j & ~d for i, j in enumerate(up)]
            acts.append((up, True))
        for inputs, jump in acts:
            # after a jump the button is let go when the ground is reached
            got = _jump(scene, b, t, inputs, done, safe, timed) if jump else run(b, t, inputs)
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


def _falls(b: Body) -> list[list[int]]:
    """Ways down: straight or to a side, perhaps only for a moment, with the button still held or not."""
    held = b.joy & (FIRE | UP)
    return [[d | x] * n + [x] for x in ({0, held}) for d in (0, RIGHT, LEFT) for n in ((90, 8, 18) if d else (1,))]


def _jump(scene: Scene, b: Body, t: int, inputs: list[int], done, safe, timed: bool):  # noqa: ANN001, ANN202
    used = []
    for n in range(400):
        j = inputs[min(n, len(inputs) - 1)]
        s = scene.step(b, j, t)
        t += 1
        used.append(j)
        if done(s, t):
            return (s.body, t, used, True) if safe(s.body, t) else None
        if s.dead or s.out or t > scene.safe and timed and scene.hurts(s.body, t):
            return None
        b = s.body
        if n > 1 and b.ground:
            return b, t, used, False
    return None


def foes_of(cells: bytes, speeds: tuple[int, ...] = (0, 0, 0, 0)) -> list[Foe]:
    """The enemies of a screen at the moment when the player comes in."""
    if type(cells) is Wide:
        out = []
        for n in range(cells.cols // COLS):
            room = b"".join(cells[r * cells.cols + n * COLS :][:COLS] for r in range(ROWS))
            for f in foes_of(room, speeds):
                f.place, f.x = len(out), f.x + (n * WIDTH << 8)
                f.left = f.kind < LIFTS and f.place % 2 == 1
                out.append(f)
        return out
    out: list[Foe] = []
    for i, what in enumerate(cells[:220]):
        if what >= FOES and len(out) < 6:
            x, y, kind, n = (i % COLS * 8 + 4) << 8, i // COLS * 16 + 16, what - FOES, len(out)
            if kind >= LIFTS:
                y -= 16
                out.append(Foe(kind, x, y, y if kind == LIFTS else y << 8, False, LIFT_X, n))
            else:
                out.append(Foe(kind, x, y, y, n % 2 == 1, speeds[kind], n))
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
        now = [0, [f for f in foes_of(cells, speeds or (0, 0, 0, 0)) if speeds or f.kind >= LIFTS]]

        def go(  # noqa: PLR0913
            goal: set[int] | int, cells: bytes, body: Body, last: bool = last, now: list[Any] = now, boss: Boss | None = None
        ) -> Body | None:
            scene = Scene(cells, now[1], now[0], rooms=(False, not last), boss=boss)
            only_lifts = bool(now[1]) and all(f.kind >= LIFTS for f in now[1])
            if only_lifts and not boss:
                found = way(scene, body, goal, 16000, 4000, rough=4) or way(scene, body, goal, 16000, 4000)
            else:
                found = way(scene, body, goal, 5000 if now[1] else 6000)
            for t, j in enumerate(found or []):
                body = scene.step(body, j, t).body
            for _ in found or []:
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
            # nobody has to beat it here: that it can be hit once is enough
            if (boss := boss_of(room)) and go(BOSS, bytes(cells), body, boss=boss) is None:
                out.append(f"screen {n + 1}: nobody can jump on the boss")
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


def explore_wide(rooms: list[list[str]], speeds: tuple[int, ...] | None = None) -> list[str]:
    """As ``explore``, for a level that scrolls: screen by screen, but a key may also need a way through the next one."""
    cells: bytes = wide(rooms)
    cols, last = width(cells), len(rooms) - 1
    start = cells_of(rooms, "P")
    body = Body((start % cols * 8 + 4) << 8, (start // cols * 16 + 16) << 8)
    foes = [f for f in foes_of(cells, speeds or (0, 0, 0, 0)) if speeds or f.kind >= LIFTS]
    now = 0

    def near(x: int) -> list[Foe]:
        """Only those that can matter on the way: the search has to tell their places apart."""
        return [f for f in foes if abs((f.x >> 8) - x) < 2 * WIDTH]

    def go(goal: set[int] | int, boss: Boss | None = None) -> bool:
        nonlocal body, now
        scene = Scene(cells, near(body.x >> 8), now, rooms=(False, False), boss=boss)
        found = None
        if scene.foes and all(f.kind >= LIFTS for f in scene.foes) and not boss:
            found = way(scene, body, goal, 16000, 4000, rough=4) or way(scene, body, goal, 16000, 4000)
        else:
            found = way(scene, body, goal, 9000)
        if found is None or boss:
            return found is not None
        for t, j in enumerate(found):
            body = scene.step(body, j, t).body
        for _ in found:
            now += 1
            for f in foes:
                move_foe(cells, f, now)
        return True

    left = [i for i in range(cols * ROWS) if cells[i] == KEY]
    for n in range(last + 1):
        here = [i for i in left if i % cols // COLS <= n]
        while here:
            x = body.x >> 8
            got = next((i for i in sorted(here, key=lambda i: abs(i % cols * 8 + 4 - x)) if go({i})), None)
            if got is None:
                break
            cells = without(cells, got)
            here.remove(got)
            left.remove(got)
        if n < last and not go((n + 1) * WIDTH + 12):
            return [f"screen {n + 1}: there is no way on to the right"]
    if left:
        return [f"screen {left[0] % cols // COLS + 1}: a key can't be reached"]
    out = []
    if boss := boss_of(rooms[-1]):
        boss.x += last * WIDTH << 8
        if not go(BOSS, boss):
            out.append(f"screen {last + 1}: nobody can jump on the boss")
    if not go({i for i in range(cols * ROWS) if cells[i] == DOOR}):
        out.append(f"screen {last + 1}: the door can't be reached")
    return out


def cells_of(rooms: list[list[str]], letter: str) -> int:
    """Where the first of these letters is, counted as in ``wide``."""
    cols = COLS * len(rooms)
    return next(r * cols + n * COLS + q[r].index(letter) for r in range(ROWS) for n, q in enumerate(rooms) if letter in q[r])


def arrive(cells: bytes, b: Body) -> Body:
    """The player in a new screen: never inside the ground."""
    y = b.y
    while beside(cells, b.x >> 8, y >> 8):
        y = ((y >> 8 & 0xF0) - 16 << 8) | y & 255
        if y >> 8 < 17:
            break
    return Body(b.x, y, b.v, b.ground, b.jumping, b.joy)
