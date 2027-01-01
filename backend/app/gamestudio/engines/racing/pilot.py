"""A test player for races: it reads the C64's memory, drives as ``model.drive`` does, and compares every step with the rules.

The same player works on the quick check inside the app and on the emulator."""

from __future__ import annotations

from typing import Any

from ...logic import FIRE, Machine
from .model import Race, Rival, drive, rival_speeds

AHEAD = 24  # steps planned at once on the emulator


def _signed(lo: int, hi: int) -> int:
    v = hi << 8 | lo
    return v - 65536 if v & 0x8000 else v


def _lane(v: int) -> int:
    return v - 256 if v > 127 else v


def state_of(r: Race) -> tuple[Any, ...]:
    """What has to be the same in the C64 and in the rules."""
    cars = tuple((c.x & 255, c.row, c.sub, c.frac, c.dist, c.lane, c.lap, c.wait) for c in r.cars)
    return (r.x, r.vx, r.speed, r.frac, r.dist, r.row, r.sub, r.lap, r.boost, r.spin, r.crash, r.safe, r.tank, *cars)


class Player:
    def __init__(self, spec: Any, symbols: dict[str, int]):
        from .design import auto_plan

        self.y = symbols
        self.tracks = spec.plan or auto_plan(spec)
        self.trace: list[dict[str, Any]] = []
        self.wrong: list[str] = []
        self.used: list[int] = []  # cycles of each picture of a race, on the quick check
        self.before: tuple[int, Race] | None = None  # where the last plan began, on the emulator
        self.halves = 0

    least = 1

    @property
    def more(self) -> int:
        """Seconds the test on the emulator needs beside the usual ones: it finishes the first track."""
        from .model import race

        x = self.tracks[0]
        return race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank).steps // 40

    def read(self, m: bytes | bytearray) -> Race:
        """The race as it is in the memory of the C64."""
        y, x = self.y, self.tracks[m[self.y["level"]]]

        def at(name: str, i: int = 0) -> int:
            return m[y[name] + i]

        r = Race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank)
        r.x, r.vx = at("px") << 8 | at("pxf"), _signed(at("vxl"), at("vxh"))
        r.speed, r.frac, r.dist = at("spl") | at("sph") << 8, at("frac"), at("distl") | at("disth") << 8
        for name in ("row", "sub", "lap", "boost", "spin", "crash", "safe"):
            setattr(r, name, at(name))
        if "tank" in y:  # only a game with fuel has it
            r.tank = at("tank")
        r.cars = [
            Rival(
                at("rx", i),
                at("rrow", i),
                at("rsub", i),
                at("rfrac", i),
                at("rdl", i) | at("rdh", i) << 8,
                _lane(at("rlane", i)),
                at("rspl", i) | at("rsph", i) << 8,
                at("rlap", i),
                at("rwait", i),
            )
            for i in range(x.rivals)
        ]
        return r

    def note(self, ok: bool, what: str) -> None:
        self.trace.append({"what": what, "ok": ok})

    def plan(self, m: bytes | bytearray, symbols: dict[str, int] | None = None) -> list[int]:
        """The joystick for the next steps, on the emulator."""
        if m[self.y["state"]] != 2:
            return [0]
        if m[self.y["rtime"]] != m[self.y["rdone"]]:  # the emulator stopped in the middle of a step: one more
            self.halves += 1
            if self.halves > 100:  # too long ago to compare: its counter has only eight bits
                self.before = None
            return [m[self.y["joy"]]]
        self.halves = 0
        now = self.read(m)
        if self.before:
            count, r = self.before
            steps = m[self.y["rtime"]] - count & 255
            for k in range(1, steps + 1):  # with the joystick as the game saw it
                r.step(m[self.y["joylog"] + (count + k & 63)])
            if steps < 64:
                self.note(state_of(r) == state_of(now), f"row {now.row + 1}, lap {now.lap + 1}")
        self.before = (m[self.y["rtime"]], self.read(m))
        sticks = []
        for _ in range(AHEAD):
            sticks.append(drive(now))
            now.step(sticks[-1])
        return sticks

    def checks(self) -> list[dict[str, Any]]:
        good = sum(t["ok"] for t in self.trace)
        return [
            {
                "id": "state",
                "label": "Cars in the C64 drive as the rules say",
                "ok": len(self.trace) > 5 and good == len(self.trace),
                "seen": f"{good} of {len(self.trace)} stretches were the same in every number",
            },
        ]


def run(machine: Machine, player: Player, tracks: int, most: int = 60_000) -> int:
    """Races on the quick check until so many tracks are finished, comparing each step. Gives how many pictures it took."""
    y, mem, n = machine.symbols, machine.memory, 0
    want = min(len(player.tracks), mem[y["done"]] + tracks)
    r: Race | None = None
    while n < most and mem[y["done"]] < want and not player.wrong:
        state = mem[y["state"]]
        if state != 2:
            r = None
            if state in (4, 5):
                break
            machine.frame(FIRE if n % 8 < 2 and state == 3 else 0)
            n += 1
            continue
        if r is None:
            r, x = player.read(mem), player.tracks[mem[y["level"]]]
            if [c.speed for c in r.cars] != rival_speeds(x.pace, x.rivals):
                player.wrong.append(f"track {mem[y['level']] + 1}: other rivals than the rules")
                break
        stick, was = drive(r), mem[y["rtime"]]
        while mem[y["rtime"]] == was and mem[y["state"]] == 2:  # NTSC leaves out every sixth step
            machine.frame(stick)
            n += 1
            player.used.append(machine.used[-1])
        r.step(stick)
        if mem[y["state"]] == 2:
            if r.finished or state_of(r) != state_of(player.read(mem)):
                player.wrong.append(f"track {mem[y['level']] + 1}, row {r.row + 1}, lap {r.lap + 1}: not as the rules say")
        elif not r.finished or r.place != mem[y["place"]]:
            player.wrong.append(f"track {mem[y['level']] + 1}: place {mem[y['place']]}, not {r.place}")
        else:
            player.note(True, f"track {mem[y['level']] + 1}: place {r.place}")
    return n
