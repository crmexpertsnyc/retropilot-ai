"""The player for the tests: plans its way with ``model.way`` and follows it, step by step. ``Way.missed`` counts the steps in
which the program did something else than the model said, so a test can compare the two."""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from ...logic import DOWN, FIRE, UP, Machine
from .model import BOSS, COIN, COLS, DOOR, KEY, LIFT_X, LIFTS, ROWS, WIDTH, Body, Boss, Foe, Scene, Wide, meets_boss, way, width


@dataclass
class Way:
    todo: list[int] = field(default_factory=list)
    expect: Body | None = None
    last: tuple[int, int, int] = (-1, -1, -1)  # level, screen, step
    joy: int = 0
    steps: int = 0
    missed: int = 0


def _signed(hi: int, lo: int) -> int:
    v = hi << 8 | lo
    return v - 65536 if v & 0x8000 else v


def body(y: dict[str, int], mem: bytes | bytearray) -> Body:
    cam = mem[y["cam"]] * 2048 if "cam" in y else 0  # when the level scrolls, x is counted from a column
    return Body(
        cam + (mem[y["px"]] << 8 | mem[y["pxf"]]),
        mem[y["py"]] << 8 | mem[y["pyf"]],
        _signed(mem[y["vy"]], mem[y["vyf"]]),
        bool(mem[y["ground"]]),
        bool(mem[y["jumping"]]),
        mem[y["joy"]],
        bool(mem[y["climb"]]),
        mem[y["ride"]],
    )


def cells_now(y: dict[str, int], mem: bytes | bytearray) -> bytes:
    if "cam" not in y:
        at = mem[y["mptr"]] | mem[y["mptr"] + 1] << 8
        return bytes(mem[at : at + 256])
    first, cols = y["rooms"], COLS * (mem[y["lastrm"]] + 1)  # they lie column by column
    out = Wide(b"".join(bytes(mem[first + r : first + ROWS * cols : ROWS]) for r in range(ROWS)))
    out.cols = cols
    return out


def scene(y: dict[str, int], mem: bytes | bytearray) -> Scene:
    wide = "cam" in y
    speeds = [mem[y["lvspeed"] + 4 * mem[y["level"]] + k] for k in range(4)]

    def one(name: str, i: int) -> int:
        return mem[y[name] + i]

    def foe(i: int) -> Foe:
        kind, off = one("ek", i), one("erm", i) * WIDTH << 8 if wide else 0
        if kind >= LIFTS:
            top, part = one("ey", i), one("exf", i)
            side = kind == LIFTS
            x = one("ex", i) << 8 | (part if side else 0)
            return Foe(kind, off + x, top, top if side else top << 8 | part, one("edir", i) == 1, LIFT_X, i)
        x = off + (one("ex", i) << 8 | one("exf", i))
        return Foe(kind, x, one("ey", i), one("eyb", i), one("edir", i) == 1, speeds[kind], i)

    foes = [foe(i) for i in range(y.get("nfoe", 6)) if one("est", i) == 1]
    rooms = (not wide and mem[y["rm"]] > 0, not wide and mem[y["rm"]] < mem[y["lastrm"]])
    boss = None
    if mem[y["bon"]] and mem[y["bhp"]]:
        x = (mem[y["lastrm"]] * WIDTH << 8 if wide else 0) + (mem[y["bx"]] << 8 | mem[y["bxf"]])
        boss = Boss(x, mem[y["by"]], mem[y["byb"]], mem[y["bdir"]] == 1, mem[y["bspeed"]], mem[y["bt"]], mem[y["bstun"]])
    return Scene(cells_now(y, mem), foes, mem[y["rtime"]], mem[y["safe"]], rooms, boss)


def plan(mem: bytes | bytearray, y: dict[str, int]) -> list[int]:
    """The joystick for the next steps: to a coin if none was found yet, else to the nearest key, else out or to the door."""
    here, there = body(y, mem), scene(y, mem)
    if "cam" in y:
        return _plan_wide(here, there, not mem[y["got"]])
    cells = there.cells[:220]
    goals: list[set[int] | int] = [{i} for i, x in enumerate(cells) if x == KEY]
    goals.sort(key=lambda g: abs(min(g) % COLS * 8 + 4 - (here.x >> 8)))  # type: ignore[type-var]
    if there.rooms[1]:
        goals.append(1)
    elif mem[y["keys"]] and KEY not in cells and there.rooms[0]:
        goals.append(-1)  # a key was left behind
    elif there.boss:
        goals.append(BOSS)
    else:
        goals.append({i for i, x in enumerate(cells) if x == DOOR})
    coins = {i for i, x in enumerate(cells) if x == COIN}
    if not mem[y["got"]] and coins:
        goals.insert(0, coins)
    for goal in goals:
        key = isinstance(goal, set) and cells[min(goal)] == KEY
        if found := way(there, here, goal, most=6000 if key else 2500, late=1500 if key else 900, land=True):
            return found
    return [0] * 10  # nothing safe now: wait a moment


def _plan_wide(here: Body, there: Scene, first: bool) -> list[int]:
    """The same in a level that scrolls: what is near, then a piece further to the right."""
    cells, cols = there.cells, width(there.cells)
    x, door = here.x >> 8, next(i for i, what in enumerate(cells) if what == DOOR)

    def off(i: int) -> int:
        return i % cols * 8 + 4 - x

    there.foes = [f for f in there.foes if abs((f.x >> 8) - x) < WIDTH * 1.5]  # the others are too far away to matter
    there = Scene(cells, there.foes, there.rtime, there.safe, there.rooms, there.boss if off(door) < WIDTH * 1.5 else None)
    keys = sorted((i for i, what in enumerate(cells) if what == KEY), key=lambda i: abs(off(i)))
    goals: list[set[int] | int] = [{i} for i in keys if off(i) < 120]
    if first:
        goals[:0] = [{i for i, what in enumerate(cells) if what == COIN and abs(off(i)) < 120} or {-1}]
    if off(door) > 120:
        goals += [x + 80, x + 40, x + 24]
    elif there.boss:
        goals.append(BOSS)
    elif not keys:
        goals.append({door})
    for goal in goals:
        key = isinstance(goal, set)
        if goal != {-1} and (found := way(there, here, goal, most=6000 if key else 2500, late=1500 if key else 900, land=True)):
            return found
    return [0] * 10


def answer(mem: bytearray, y: dict[str, int]) -> int:
    """The right answer to the question after a level. The joystick rests in between: only a new push counts."""
    if mem[y["joy"]] & 31:
        return 0
    at, right = mem[y["qat"]], mem[y["qzright"] + mem[y["level"]]]
    return DOWN if at < right else UP if at > right else FIRE


def pilot(m: Machine) -> int:
    y, mem = m.symbols, m.memory
    if "way" not in m.__dict__:
        m.__dict__["way"] = Way()
    me: Way = m.__dict__["way"]
    if mem[y["state"]] == 3 and "pgst" in y and mem[y["pgst"]]:
        return 0 if mem[y["joy"]] & 31 else FIRE  # seen enough of the picture
    if mem[y["state"]] == 3 and "qst" in y and mem[y["qst"]] == 1:
        return answer(mem, y)
    if mem[y["state"]] != 2 or mem[y["pdead"]]:
        me.todo, me.expect, me.last = [], None, (-1, -1, -1)
        return 0
    now = (mem[y["level"]], 0 if "cam" in y else mem[y["rm"]], mem[y["rtime"]])
    if now == me.last:
        return me.joy  # NTSC: this picture had no step
    here = body(y, mem)
    if now[:2] != me.last[:2]:
        me.todo = []
    elif me.expect is not None:
        me.steps += 1
        if me.expect != here:
            me.missed += 1
            me.todo = []
    me.todo = me.todo or plan(mem, y)
    me.joy = me.todo.pop(0)
    me.last = now
    there = scene(y, mem)
    me.expect = there.step(here, me.joy).body
    if meets_boss(me.expect, there.boss_at(1)) == "hit":
        me.expect = replace(me.expect, v=-0x400, jumping=True)
    return me.joy
