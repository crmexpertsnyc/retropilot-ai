"""The rules of the racing game, number for number as in ``engine.asm``: whoever changes one changes the other too.

A track is a ring of rows, 20 cells each; row 0 is the starting line and the first row a car drives over. Across, places
are counted in pairs of dots (0 to 159), along the track in dots. A step is a fiftieth of a second.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import lru_cache

COLS, CELL = 20, 16
UP, DOWN, LEFT, RIGHT, FIRE = 1, 2, 4, 8, 16
# the letters of a track, and their numbers in the C64
TILES = {".": 0, "-": 1, "i": 2, "o": 3, "+": 4, "f": 5, "T": 6, "H": 7, "w": 8}
GROUND, ROAD, ICE, OIL, PAD, FUEL, TREE, HOUSE, WATER = range(9)
TOP, FAST, SLOW = 0x0400, 0x0560, 0x0180  # speeds in 256ths of a dot: on the road, on a boost, off the road
ACC, PUSH, LESS, BRAKE, DRAG = 0x0A, 0x30, 0x28, 0x20, 0x06
SIDE = (0x20, 0x70, 0xA8, 0xC8, 0xE0, 0xF8, 0x110, 0x128, 0x140, 0x140, 0x140)  # how fast it steers, for each half dot of speed
GRIP, SLIP = 0x30, 0x06
CRASH, SAFE, SPIN, BOOST, WAIT = 50, 60, 36, 45, 12
LOW, HIGH = 4, 155  # the edges of the picture
KNOCK = 0x0180
MOST_RIVALS = 6
LANES = (-8, 8, 0, 8, -8, 0)
GRID = 30  # dots between the cars at the start
REST = 16  # rows behind the finish where rivals stop


def rival_speeds(pace: int, rivals: int) -> list[int]:
    """The one right in front of the player is the slowest."""
    return [0x0240 + pace * 0x22 + i * 0x0C for i in range(rivals)]


def cells_of(rows: tuple[str, ...] | list[str]) -> bytes:
    return bytes(TILES[c] for r in rows for c in r)


@dataclass(frozen=True)
class Line:
    """The way the rivals take: one place for each row. ``bad``: rows where the road is missing or too narrow."""

    at: tuple[int, ...]
    bad: tuple[int, ...]


@lru_cache(maxsize=64)
def line_of(rows: tuple[str, ...]) -> Line:
    """The cheapest way around: three cells of road wide, few turns, no oil, a boost where it lies near, fuel always."""
    n = len(rows)
    price = []
    for r in rows:
        row = []
        for c in range(1, COLS - 1):
            near = r[c - 1 : c + 2]
            cost = 0.0
            for k, x in enumerate(near):
                mid = k == 1
                cost += 4000 if x in "THw" else 400 if x == "." else (12 if mid else 5) if x == "o" else 1.0 if x == "i" else 0
            wide = r[max(0, c - 2)] in ".THw" or r[min(COLS - 1, c + 2)] in ".THw"
            row.append(cost + (0.7 if wide else 0) - {"+": 2.5, "f": 20.0}.get(near[1], 0))
        price.append(row)
    wide = COLS - 2
    best, back = list(price[0]), []
    for i in range(1, 3 * n):
        new, frm = [], []
        for c in range(wide):
            cost, at = best[c], c
            if c and best[c - 1] + 1.6 < cost:
                cost, at = best[c - 1] + 1.6, c - 1
            if c < wide - 1 and best[c + 1] + 1.6 < cost:
                cost, at = best[c + 1] + 1.6, c + 1
            new.append(cost + price[i % n][c])
            frm.append(at)
        best = new
        back.append(frm)
    c = min(range(wide), key=best.__getitem__)
    way = [c]
    for frm in reversed(back):
        c = frm[c]
        way.append(c)
    way = [c + 1 for c in reversed(way)][n : 2 * n]
    bad = tuple(i for i, c in enumerate(way) if set(rows[i][c - 1 : c + 2]) & set(".THw"))
    at = []
    for i, c in enumerate(way):
        near = [way[(i + d) % n] * 8 + 4 for d in range(-2, 3)]
        at.append(max(c * 8, min(c * 8 + 7, sum(near) // 5)))
    return Line(tuple(at), bad)


@dataclass
class Rival:
    x: int
    row: int
    sub: int
    frac: int
    dist: int
    lane: int
    speed: int
    lap: int = 0
    wait: int = 0


@dataclass
class Race:
    """Everything that moves in one race."""

    rows: tuple[str, ...]
    laps: int
    rivals: int
    pace: int
    full: int = 0  # rows that a full tank lasts; 0: no fuel is needed
    x: int = 0  # 8.8
    vx: int = 0
    speed: int = 0
    frac: int = 0
    dist: int = 0
    row: int = 0
    sub: int = 0
    lap: int = 0
    boost: int = 0
    spin: int = 0
    crash: int = 0
    safe: int = 0
    crashes: int = 0
    tank: int = 0
    dry: int = 0  # the row where it was empty for the first time, counted from 1
    steps: int = 0
    finished: bool = False
    cars: list[Rival] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.cells, self.line, self.n = cells_of(self.rows), line_of(self.rows).at, len(self.rows)
        self.x, self.tank = self.line[0] << 8, self.full
        for i, v in enumerate(rival_speeds(self.pace, self.rivals)):
            d = GRID * (i + 1)
            row = d // CELL
            self.cars.append(Rival((self.line[row] + LANES[i]) & 255, row, d % CELL, 0, d, LANES[i], v))

    @property
    def place(self) -> int:
        return 1 + sum(c.dist > self.dist for c in self.cars)

    def cell(self, row: int, x: int) -> int:
        return self.cells[row * COLS + (x >> 3)]

    def step(self, joy: int) -> None:
        if self.finished:
            return
        self.steps += 1
        if self.crash:
            self.crash -= 1
            if not self.crash:
                self.x, self.vx, self.speed, self.safe = self.line[self.row] << 8, 0, 0, SAFE
        elif not self._hits():
            self._drive(joy)
            if self.finished:
                return
        for c in self.cars:
            self._rival(c)

    def _hits(self) -> bool:
        if self.safe:
            self.safe -= 1
            return False
        row = self.row
        if self.sub >= 8:
            row = 0 if row + 1 == self.n else row + 1
        px = self.x >> 8
        if self.cell(row, px - 3) < TREE and self.cell(row, px + 3) < TREE:
            return False
        self.crash, self.boost, self.spin, self.speed = CRASH, 0, 0, 0
        self.crashes += 1
        return True

    def _drive(self, joy: int) -> None:
        on = self.cell(self.row, self.x >> 8)
        if on == OIL and not self.spin and not self.safe:
            self.spin = SPIN
        if on == PAD:
            self.boost = BOOST
        if on == FUEL:
            self.tank = self.full
        if self.boost:
            self.boost -= 1
        empty = self.full and not self.tank and not self.boost
        top = SLOW if on == GROUND or on >= TREE or empty else FAST if self.boost else TOP
        if self.spin:
            self.spin -= 1
            if self.speed >= 0x0100:
                self.speed -= DRAG
        elif self.speed > top:
            self.speed = max(top, self.speed - LESS)
        elif joy & DOWN:
            self.speed = max(0, self.speed - BRAKE)
        elif joy & (UP | FIRE) or self.boost:
            self.speed = min(top, self.speed + (PUSH if self.boost else ACC))
        else:
            self.speed = max(0, self.speed - DRAG)
        if not self.spin:
            most = SIDE[self.speed >> 7]
            want = -most if joy & LEFT else most if joy & RIGHT else 0
            grip = SLIP if on == ICE else GRIP
            if self.vx < want:
                self.vx = min(want, self.vx + grip)
            else:
                self.vx = max(want, self.vx - grip)
        self.x += self.vx
        if self.x >> 8 < LOW:
            self.x, self.vx = LOW << 8, 0
        elif self.x >> 8 >= HIGH:
            self.x, self.vx = HIGH << 8, 0
        self.frac += self.speed
        d, self.frac = self.frac >> 8, self.frac & 255
        self.dist += d
        self.sub += d
        if self.sub >= CELL:
            self.sub -= CELL
            self.row += 1
            if self.row == self.n:
                self.row = 0
                self.lap += 1
                self.finished = self.lap == self.laps
            if self.tank:
                self.tank -= 1
                if not self.tank and not self.dry:
                    self.dry = self.row + 1

    def _rival(self, c: Rival) -> None:
        if c.lap == self.laps and c.row >= REST:
            return
        if c.wait:
            c.wait -= 1
        else:
            c.frac += c.speed
            d, c.frac = c.frac >> 8, c.frac & 255
            c.dist += d
            c.sub += d
            if c.sub >= CELL:
                c.sub -= CELL
                c.row += 1
                if c.row == self.n:
                    c.row = 0
                    c.lap += 1
        away = self.line[c.row] + c.lane - c.x
        if away:
            by = 1 if abs(away) < 5 else 2
            c.x += by if away > 0 else -by
        rel = c.dist - self.dist
        if self.crash or self.safe or not -20 < rel < 20:
            return
        side = (self.x >> 8) - c.x
        if not -8 < side < 8:
            return
        if rel >= 0:
            self.speed = min(self.speed, c.speed - 0x0100)
            self.vx = KNOCK if side >= 0 else -KNOCK
        else:
            c.wait = WAIT
            c.lane = -8 if side >= 0 else 8


# ------------------------------------------------------------------ a driver
def drive(r: Race) -> int:
    """What a careful driver does now: follows the line, brakes for bends it can't take, and goes around cars and oil. With the
    tank less than three quarters full it heads for the next pump."""
    if r.crash:
        return 0
    px, line, n = r.x >> 8, r.line, r.n
    v = max(r.speed, 0x80) / 256
    goal = line[(r.row + 1 + int(v / 2)) % n]
    ahead = [c for c in r.cars if -12 < c.dist - r.dist < 110 and (c.speed < r.speed or c.dist - r.dist < 26)]
    for c in sorted(ahead, key=lambda c: c.dist):
        if abs(c.x - goal) < 11:
            row = c.row % n
            sides = [s for s in (c.x - 12, c.x + 12) if all(8 <= s + k < 152 and 1 <= r.cell(row, s + k) < TREE for k in (-4, 4))]
            others = [o for o in ahead if o is not c and abs(o.dist - c.dist) <= 30]
            sides = [s for s in sides if all(abs(o.x - s) >= 9 for o in others)] or sides
            if sides:
                goal = min(sides, key=lambda s: abs(s - px))
            break
    if r.tank * 4 < r.full * 3:
        for j in range(8):
            row = (r.row + j) % n
            if pumps := [c * 8 + 4 for c in range(COLS) if r.cells[row * COLS + c] == FUEL]:
                free = [p for p in pumps if all(abs(o.x - p) >= 9 for o in ahead)]
                goal = min(free or pumps, key=lambda p: abs(p - px))
                break
    joy = UP
    for j in range(2, 9):
        steps = (j * CELL - r.sub) / v
        if (abs(line[(r.row + j) % n] - px) - 7) / steps > SIDE[r.speed >> 7] / 256 and r.speed > 0x0160:
            joy = DOWN
            break
    off = goal - px - (r.vx * 3 >> 8)
    return joy | (RIGHT if off > 1 else LEFT if off < -1 else 0)


@dataclass(frozen=True)
class Result:
    place: int
    steps: int
    crashes: int
    dry: int = 0


@lru_cache(maxsize=256)
def race(rows: tuple[str, ...], laps: int, rivals: int, pace: int, tank: int = 0) -> Result:
    """The race as the driver above runs it. More than ten minutes: it does not get around."""
    r = Race(rows, laps, rivals, pace, tank)
    while not r.finished and r.steps < 30_000:
        r.step(drive(r))
        if r.crashes > 40:
            break
    return Result(r.place if r.finished else rivals + 1, r.steps, r.crashes, r.dry)
