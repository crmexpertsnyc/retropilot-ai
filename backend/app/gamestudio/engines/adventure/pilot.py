"""A test player for adventures: it reads the C64's memory, knows the rules from ``model.py``, and steers only with the joystick.

After each action it compares what the C64 remembers with what the rules say. The same player works on the quick check inside the
app and on the emulator."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ...logic import DOWN, FIRE, LEFT, RIGHT, UP, Machine
from . import codes
from .design import AdventureSpec
from .model import Game, Rulebook, explore, sentence
from .world import VERBS

MCMD, MTEXT, MCHOICE = 0, 2, 3
CLICK = [0, FIRE, FIRE, FIRE, 0, 0, 0]
VROW = (24, 18, 18, 18, 20, 20, 20, 22, 22, 22)
VCOL = (1, 1, 10, 19, 1, 10, 19, 1, 10, 19)
Move = tuple[Any, ...]


def route(spec: AdventureSpec, ending: str = "") -> list[Move]:
    """Every closed way of the first room, one useless thing to do, and then the shortest way to an ending."""
    book = Rulebook(spec.world)
    found = explore(book)["endings"]
    if not found:
        return []
    return [*mistakes(book), *(found.get(ending) or next(iter(found.values())))]


def mistakes(book: Rulebook) -> list[Move]:
    """Things that change nothing: a closed way, and a verb nobody wrote a rule for."""
    g, out = Game(book), []
    g.said = []
    if g.node or g.ended:
        return out
    for t, o in book.objects.items():
        if o.to and g.visible(t):
            n = g.copy()
            n.act("walk", t)
            if n.key == g.key and n.said:
                out.append(("walk", t, ""))
                break
    for t in book.things:
        n = g.copy()
        if g.visible(t) and g.reachable(t) and not n.act("pull", t):
            out.append(("pull", t, ""))
            break
    return out


class Player:
    """Plays a list of moves. ``plan`` gets the memory of the C64 and gives the joystick for the next steps."""

    def __init__(self, spec: AdventureSpec, symbols: dict[str, int], moves: list[Move]):
        self.spec, self.y, self.moves, self.at = spec, symbols, moves, 0
        self.book = Rulebook(spec.world)
        self.game = Game(self.book)
        self.parts: list[Any] = []  # places and things still to be clicked for this move
        self.begun = False
        self.trace: list[dict[str, Any]] = []
        self.wrong: list[str] = []

    @property
    def more(self) -> int:
        """Seconds the test on the emulator needs beside the usual ones."""
        return max(0, len(self.moves) - 10) * 4

    @property
    def done(self) -> bool:
        return self.at >= len(self.moves)

    def checks(self) -> list[dict[str, Any]]:
        """What the run showed, move by move."""
        good, kinds = sum(t["ok"] for t in self.trace), {m[0] for m in self.moves}
        seen = f"{good} of {len(self.trace)} states compared"
        out = [
            {"id": "state", "label": "After each move the C64 remembers what the rules say", "seen": seen, "ok": not self.wrong},
            {"id": "end", "label": "The story can be played to an ending", "ok": self.done and not self.wrong, "seen": ""},
        ]
        out[0]["seen"] = "; ".join(self.wrong)[:200] or seen
        out[1]["seen"] = f"{self.at} of {len(self.moves)} moves" + (", with people" if "talk" in kinds else "")
        return out

    # -------------------------------------------------------------- what the C64 remembers
    def compare(self, m: bytes | bytearray) -> None:
        """The state on the C64 against the rules, after a move."""
        n, at = len(self.book.names), self.y["vars"]
        got = list(m[at : at + n])
        diff = [f"{self.book.names[i]} is {got[i]}, not {v}" for i, v in enumerate(self.game.vars) if got[i] != v]
        room = self.book.rooms[m[self.y["rm"]]] if m[self.y["rm"]] < len(self.book.rooms) else "?"
        if room != self.game.room:
            diff.append(f"the room is {room}, not {self.game.room}")
        move = sentence(self.book, self.moves[self.at - 1]) if self.at else "The beginning"
        self.trace.append({"move": move, "room": room, "vars": got, "ok": not diff})
        if diff:
            self.wrong.append(f"{move}: {', '.join(diff[:3])}")

    def _things(self, m: bytes | bytearray) -> Callable[[int, int], int]:
        """The number of the thing below a place, as the engine finds it."""
        y = self.y
        people = [(m[y["ax"] + i], m[y["ay"] + i], m[y["athing"] + i]) for i in (2, 1) if m[y["aon"] + i]]
        rm = m[y["rm"]]
        at, boxes = m[y["rmhitlo"] + rm] | m[y["rmhithi"] + rm] << 8, []
        while m[at]:
            t = m[at]
            v = m[y["vars"] + m[y["thvar"] + t]]
            if v == 2 if m[y["thtype"] + t] == 1 else v:
                boxes.append(tuple(m[at : at + 5]))
            at += 5

        def under(px: int, py: int) -> int:
            for ax, ay, t in people:
                if 0 <= px - ax + 6 < 13 and 0 <= ay - py < 42:
                    return t
            return next((b[0] for b in boxes if b[1] <= px // 4 < b[3] and b[2] <= py // 8 < b[4]), 0)

        return under

    def place(self, m: bytes | bytearray, thing: str) -> tuple[int, int] | None:
        """Where to click for a thing: in the list of what is carried, or in the room, near the middle of what can be seen."""
        number, y = self.book.things.index(thing) + 1, self.y
        carried = list(m[y["invlist"] : y["invlist"] + m[y["invn"]]])
        if number in carried:
            n = carried.index(number) - m[y["invtop"]]
            return (120, 24 * 8 + 4) if not 0 <= n < 6 else (120, (18 + n) * 8 + 4)
        under = self._things(m)
        spots = [(px, py) for py in range(1, 128, 3) for px in range(1, 158, 2) if under(px, py) == number]
        if not spots:
            return None
        mx, my = sum(p[0] for p in spots) / len(spots), sum(p[1] for p in spots) / len(spots)
        return min(spots, key=lambda p: (p[0] - mx) ** 2 + (p[1] - my) ** 2)

    # -------------------------------------------------------------- the joystick
    def aim(self, m: bytes | bytearray, to: tuple[int, int]) -> list[int]:
        """The steps that bring the pointer there."""
        x, y = m[self.y["cx"]], m[self.y["cy"]]
        out, held = [0], 0
        while (abs(x - to[0]) > 1 or abs(y - to[1]) > 2) and len(out) < 250:
            fast = held >= 8
            dx, dy = to[0] - x, to[1] - y
            step = 2 if fast else 1
            stick = (RIGHT if dx > 1 else LEFT if dx < -1 else 0) | (DOWN if dy > 2 else UP if dy < -2 else 0)
            x = max(0, min(158, x + (step if stick & RIGHT else -step if stick & LEFT else 0)))
            y = max(0, min(198, y + 2 * (step if stick & DOWN else -step if stick & UP else 0)))
            held = min(held + 1, 8)
            out.append(stick)
        return [*out, 0, 0]

    def plan(self, m: bytes | bytearray, symbols: dict[str, int] | None = None) -> list[int]:
        """What to do now."""
        mode = m[self.y["mode"]]
        if m[self.y["state"]] != 2:
            return [0, 0]
        if mode == MTEXT:
            return CLICK
        if mode not in (MCMD, MCHOICE):
            return [0] * 4
        if not self.parts:
            if not self.begun:
                self.begun = True
                self.compare(m)
            elif self.at and len(self.trace) <= self.at:
                self.compare(m)
            if self.done or self.wrong:
                return [0] * 10
            move = self.moves[self.at]
            if move[0] == "say":
                shown = list(m[self.y["chlist"] : self.y["chlist"] + m[self.y["nchoice"]]])
                if move[1] not in shown or mode != MCHOICE:
                    self.wrong.append(f"{sentence(self.book, move)} is not offered")
                    return [0]
                self.parts = [(40, (18 + shown.index(move[1]) * (1 + m[self.y["gap"]])) * 8 + 4)]
            else:
                v = VERBS.index(move[0])
                self.parts = [
                    (VCOL[v] * 4 + 8, VROW[v] * 8 + 4),
                    *([move[1]] if move[1] else []),
                    *([move[2]] if move[2] else []),
                ]
        part = self.parts[0]
        where = self.place(m, part) if isinstance(part, str) else part
        if where is None:
            self.wrong.append(f"{part} can't be seen")
            return [0]
        if abs(m[self.y["cx"]] - where[0]) > 1 or abs(m[self.y["cy"]] - where[1]) > 2:
            return self.aim(m, where)  # and look again: an emulator may miss a step
        if not (isinstance(part, str) and where[1] >= 192):  # that is MORE, and the thing comes after it
            self.parts.pop(0)
        if not self.parts:
            self.game.play(self.moves[self.at])
            self.at += 1
        return CLICK


def run(machine: Machine, player: Player, most: int = 40_000) -> int:
    """On the quick check. Gives how many pictures it took."""
    count, n = machine.symbols["rtime"], 0
    while n < most and not player.wrong:
        if machine.memory[machine.symbols["state"]] != 2:
            break
        for stick in player.plan(machine.memory):
            was = machine.memory[count]
            while machine.memory[count] == was:  # NTSC leaves out every sixth step
                machine.frame(stick)
                n += 1
        if player.done and len(player.trace) > player.at:
            break
    return n


class Desk:
    """A C64 with a pointer and keys, in the first command of a new game."""

    PLAY, PAUSE, CODE, ENTER = 2, 6, 7, 8

    def __init__(self, spec: Any, prg: bytes, symbols: dict[str, int], pal: bool = True):
        self.y, self.book = symbols, Rulebook(spec.world)
        self.spec, self.m = spec, Machine(prg, symbols, pal=pal)
        for stick in (*[0] * 20, FIRE, FIRE, 0):
            self.m.frame(stick)
        for n in range(1500):
            if self["state"] == self.PLAY and self["mode"] == 0:
                break
            if self["mode"] == MCHOICE:  # a story can begin with a question
                self.click(5, 18)
            self.m.frame(FIRE if n % 8 < 3 else 0)

    def __getitem__(self, name: str) -> int:
        return self.m.memory[self.y[name]]

    def click(self, col: int, row: int) -> None:
        mem = self.m.memory
        mem[0x361], mem[0x362] = col * 4 + 2, row * 8 + 4
        mem[0x360], mem[0x363] = mem[0x360] + 1 & 255, mem[0x363] + 1 & 255
        for _ in range(3):
            self.m.frame(0)

    def menu(self, n: int) -> None:
        self.click(20, 24)
        self.click(5, 18 + n)

    def line(self, row: int) -> str:
        got = self.m.memory[0x400 + row * 40 : 0x428 + row * 40]
        return "".join(chr(c + 64) if 1 <= c <= 26 else chr(c) if 32 <= c < 64 else "?" for c in got).rstrip()

    def shown(self) -> str:
        self.menu(3)
        return (self.line(17) + self.line(18)).replace(" ", "")

    def enter(self, code: str) -> None:
        self.menu(4)
        self.type(code)

    def type(self, code: str) -> None:
        for c in code:
            n = codes.ALPHABET.index(c)
            self.click(4 + n % 16 * 2, 20 + n // 16 * 2)

    def set(self, g: Game) -> None:
        """This state, as if somebody had played to it."""
        self.m.memory[self.y["rm"]] = self.book.rooms.index(g.room)
        for n, v in enumerate(g.vars):
            self.m.memory[self.y["vars"] + n] = v

    def game(self) -> Game:
        at = self.y["vars"]
        return Game(self.book, list(self.m.memory[at : at + len(self.book.names)]), self.book.rooms[self["rm"]])
