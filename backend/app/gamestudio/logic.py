"""A quick check of a game's rules without an emulator: a 6510 with counted cycles, and just enough of the machine around
it (raster line, joystick, one key, a drive with small files) for a program that uses no interrupts.

This is NOT an emulator and proves nothing about picture, sound or a real C64. It finds crashes, wrong rules and frames
that take too long, in seconds and everywhere, also where no browser is. Evidence from it is marked "logic".
"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.library.asm6502 import BY_CODE, SIZE

UP, DOWN, LEFT, RIGHT, FIRE = 1, 2, 4, 8, 16
STATES = ("title", "ready", "play", "clear", "over", "win", "pause", "bonus", "bonus end")
TELEMETRY = 0x0340
_READ = {"im": 2, "zp": 3, "zx": 4, "zy": 4, "ab": 4, "ax": 4, "ay": 4, "ix": 6, "iy": 5}
_WRITE = {**_READ, "ax": 5, "ay": 5, "iy": 6}
_CHANGE = {"ac": 2, "zp": 5, "zx": 6, "ab": 6, "ax": 7}
_REST = {"JSR": 6, "RTS": 6, "RTI": 6, "BRK": 7, "PHA": 3, "PHP": 3, "PLA": 4, "PLP": 4}
_LOADS = {"LDA", "LDX", "LDY", "ADC", "SBC", "AND", "ORA", "EOR", "CMP", "CPX", "CPY", "BIT"}


def _cycles(name: str, mode: str) -> int:
    if name in _LOADS:
        return _READ[mode]
    if name in ("STA", "STX", "STY"):
        return _WRITE[mode]
    if name in ("ASL", "LSR", "ROL", "ROR", "INC", "DEC"):
        return _CHANGE[mode]
    if name == "JMP":
        return 5 if mode == "in" else 3
    return _REST.get(name, 2)


_CODES = {code: (name, mode, SIZE[mode], _cycles(name, mode)) for code, (name, mode) in BY_CODE.items()}


class Crash(RuntimeError):
    pass


@dataclass
class Telemetry:
    state: str
    level: int
    lives: int
    score: int
    pal: bool
    kills: int
    bosses: int
    worst_lines: int
    x: int
    boss_hp: int
    weapon: int


def telemetry(block: bytes | bytearray) -> Telemetry | None:
    """The game's own report, from 24 bytes at $0340. The same bytes can be read from an emulator or a real C64."""
    if len(block) < 24 or bytes(block[:5]) != b"RPGS\x01" or block[5] >= len(STATES) or any(d > 9 for d in block[10:16]):
        return None
    return Telemetry(
        STATES[block[5]],
        block[8],
        block[9],
        int("".join(map(str, block[10:16]))),
        bool(block[16]),
        block[17],
        block[18],
        block[19] * 2,
        block[21],
        block[22],
        block[23],
    )


@dataclass
class Machine:
    prg: bytes
    symbols: dict[str, int]
    pal: bool = True
    memory: bytearray = field(default_factory=lambda: bytearray(65536))
    joystick: int = 0
    stop_key: bool = False
    cycles: int = 0
    frames: int = 0
    disk: dict[str, bytes] | None = None  # files in drive 8; None: no drive
    used: list[int] = field(default_factory=list)  # cycles of work for each picture
    turbo: int = 0  # a processor that can be so many times faster, chosen in $D031 as on a C64 Ultimate

    def __post_init__(self) -> None:
        at = self.prg[0] | self.prg[1] << 8
        self.memory[at : at + len(self.prg) - 2] = self.prg[2:]
        self.code_end = self.symbols.get("chars", at + len(self.prg) - 2)
        self.memory[1] = 0x37
        self.memory[0xBA] = 0 if self.disk is None else 8
        self._name, self._open, self._status, self._file = "", {}, 0, (0, 0, 0)
        self.line_cycles, self.lines = (63, 312) if self.pal else (65, 263)
        self._usual = self.line_cycles
        self.memory[0xD031] = 0x70
        self.pc, self.a, self.x, self.y, self.sp = 2061, 0, 0, 0, 0xFF
        self.c = self.z = self.n = self.v = 0
        self.wait = self.symbols["wf1"]
        self.port = 0xDC00 if self.symbols.get("joyport", 0xDC00) == 0xDC00 else 0xDC01
        self.wild: list[str] = []
        self._run(3_000_000)  # up to the first wait for the picture

    @property
    def budget(self) -> int:
        return self.line_cycles * self.lines

    def report(self) -> Telemetry:
        t = telemetry(self.memory[TELEMETRY : TELEMETRY + 24])
        if t is None:
            raise Crash("The game's own report is damaged.")
        return t

    def frame(self, joystick: int = 0) -> Telemetry:
        """One picture: the work after the raster line the engine waits for, up to the next wait."""
        self.joystick = joystick
        self._speed()
        line = self.symbols.get("frameline", 251) * self.line_cycles
        self.cycles += (line - self.cycles) % self.budget
        before = self.cycles
        self.pc = self.symbols["waitframe"] + 7  # behind the loop: the RTS
        self._run(400_000)
        self.used.append(self.cycles - before)
        self.frames += 1
        return self.report()

    def _speed(self) -> None:
        """As many cycles fit into a line as the speed register says. The place on the television stays."""
        now = self._usual * (self.turbo if self.turbo and self.memory[0xD031] & 15 == 15 else 1)
        if now != self.line_cycles:
            self.cycles = self.cycles * now // self.line_cycles
            self.line_cycles = now

    def _input(self, addr: int) -> int:
        if addr == 0xD031:
            return self.memory[addr] if self.turbo else 0xFF
        line = self.cycles // self.line_cycles % self.lines
        if addr == 0xD012:
            return line & 255
        if addr == 0xD011:
            return self.memory[addr] & 0x7F | (line >> 8) << 7
        if addr in (0xDC00, 0xDC01):
            v = 0xFF ^ (self.joystick if addr == self.port else 0)
            return v & 0x7F if addr == 0xDC01 and self.stop_key and self.memory[0xDC00] == 0x7F else v
        return self.memory[addr]

    def _kernal(self, pc: int, a: int, x: int, y: int) -> tuple[int, int] | None:
        """The few KERNAL routines for files, for a drive that does what it should. Gives A and carry."""
        if not self.memory[1] & 2:
            return None
        if self.turbo and self.memory[0xD031] & 15:
            raise Crash("The game uses the drive while the processor runs fast.")
        if pc == 0xFFBA:
            self._file = (a, x, y)
        elif pc == 0xFFBD:
            self._name = bytes(self.memory[x + 256 * y : x + 256 * y + a]).decode("latin1")
        elif pc == 0xFFC0:
            if self.disk is None:
                return 5, 1
            name, message = self._name, b"00, OK,00,00\r"
            if name.startswith("S:"):
                self.disk.pop(name[2:], None)
            elif name.endswith(",S,W"):
                message = bytearray()
                if name[:-4] in self.disk:
                    raise Crash("The game writes a file that is still on the disk.")
                self.disk[name[:-4]] = b""
            elif name.endswith(",S,R"):
                message = self.disk.get(name[:-4], b"")
            self._open[self._file[0]] = [name, message, 0]
        elif pc in (0xFFC6, 0xFFC9):
            self._now, self._status = self._open[x], 0
        elif pc == 0xFFCF:
            name, data, at = self._now
            self._now[2] += 1
            self._status = 0 if at + 1 < len(data) else 0x40 if data else 0x42
            return (data[at] if at < len(data) else 13), 0
        elif pc == 0xFFD2:
            self._now[1].append(a)
        elif pc == 0xFFC3:
            name, data, _ = self._open.pop(a, ("", b"", 0))
            if name.endswith(",S,W"):
                self.disk[name[:-4]] = bytes(data)
        elif pc == 0xFFB7:
            return self._status, 0
        elif pc != 0xFFCC:
            return None
        return a, 0

    def _run(self, limit: int) -> None:  # noqa: C901 - one processor, one function: calls would make it many times slower
        mem, codes, wait = self.memory, _CODES, self.wait
        a, x, y, sp, c, z, n, v, pc, cyc = self.a, self.x, self.y, self.sp, self.c, self.z, self.n, self.v, self.pc, self.cycles
        end = cyc + limit
        first = True
        while True:
            if pc == wait and (not first):
                break
            first = False
            if cyc > end:
                raise Crash(f"The program did not come back to the picture loop (at ${pc:04X}).")
            op = codes.get(mem[pc])
            if (op is None or op[0] == "BRK") and (did := self._kernal(pc, a, x, y)):
                (a, c), z, n = did, int(did[0] == 0), did[0] >> 7
                pc = (mem[0x100 + (sp + 1 & 255)] | mem[0x100 + (sp + 2 & 255)] << 8) + 1
                sp = sp + 2 & 255
                continue
            if op is None or op[0] == "BRK":
                raise Crash(f"No instruction at ${pc:04X}: the program ran into data.")
            name, mode, size, cost = op
            cyc += cost
            nxt = pc + size
            if size == 2:
                arg = mem[pc + 1]
            elif size == 3:
                arg = mem[pc + 1] | mem[pc + 2] << 8
            else:
                arg = 0
            if mode == "zp" or mode == "ab":
                addr = arg
            elif mode == "zx":
                addr = arg + x & 255
            elif mode == "ax":
                addr = arg + x & 0xFFFF
            elif mode == "ay":
                addr = arg + y & 0xFFFF
            elif mode == "iy":
                addr = (mem[arg] | mem[arg + 1 & 255] << 8) + y & 0xFFFF
            elif mode == "zy":
                addr = arg + y & 255
            elif mode == "in":
                addr = mem[arg] | mem[arg & 0xFF00 | arg + 1 & 255] << 8
            elif mode == "ix":
                p = arg + x & 255
                addr = mem[p] | mem[p + 1 & 255] << 8
            else:
                addr = 0
            r = -1
            if name in ("STA", "STX", "STY"):
                mem[addr] = a if name == "STA" else x if name == "STX" else y
                own = self.symbols  # a game may draw some of its characters itself
                if (
                    0x080D <= addr < self.code_end
                    or 0x2000 <= addr < 0x4000
                    and not ("heroshow" in own and own["pics"] <= addr < own["pics"] + 0xC00)
                    and not 0 <= addr - own.get("backdrop", 0) < own.get("backdropsize", 128)
                ) and addr != own["sfxsave"]:  # the sounds' own byte among the code; in a large game it is above $2000
                    raise Crash(f"${pc:04X} wrote into the program itself, at ${addr:04X}.")
            elif mode == "re":
                if {"BNE": not z, "BEQ": z, "BCC": not c, "BCS": c, "BPL": not n, "BMI": n, "BVC": not v, "BVS": v}[name]:
                    to = nxt + (arg - 256 if arg > 127 else arg)
                    cyc += 1 if to >> 8 == nxt >> 8 else 2
                    nxt = to
            elif name in _LOADS:
                if mode == "im":
                    val = arg
                elif 0xD000 <= addr < 0xE000:
                    self.cycles = cyc
                    val = self._input(addr)
                else:
                    val = mem[addr]
                    if mode in ("ax", "ay", "iy") and (addr & 255) < (x if mode == "ax" else y):
                        cyc += 1  # over a page
                if name == "LDA":
                    r = a = val
                elif name == "LDX":
                    r = x = val
                elif name == "LDY":
                    r = y = val
                elif name in ("ADC", "SBC"):
                    w = val if name == "ADC" else val ^ 255
                    t = a + w + c
                    v = 1 if ~(a ^ w) & (a ^ t) & 128 else 0
                    c = 1 if t > 255 else 0
                    r = a = t & 255
                elif name in ("CMP", "CPX", "CPY"):
                    q = a if name == "CMP" else x if name == "CPX" else y
                    c = 1 if q >= val else 0
                    r = q - val & 255
                elif name == "AND":
                    r = a = a & val
                elif name == "ORA":
                    r = a = a | val
                elif name == "EOR":
                    r = a = a ^ val
                else:
                    z, n, v = int(not a & val), val >> 7, val >> 6 & 1
            elif name in ("INC", "DEC"):
                r = mem[addr] = mem[addr] + (1 if name == "INC" else -1) & 255
            elif name in ("ASL", "LSR", "ROL", "ROR"):
                val, old = a if mode == "ac" else mem[addr], c
                if name in ("ASL", "ROL"):
                    c, r = val >> 7, (val << 1 | (old if name == "ROL" else 0)) & 255
                else:
                    c, r = val & 1, val >> 1 | (old << 7 if name == "ROR" else 0)
                if mode == "ac":
                    a = r
                else:
                    mem[addr] = r
            elif name == "JSR":
                back = pc + 2
                mem[0x100 + sp] = back >> 8
                mem[0x100 + (sp - 1 & 255)] = back & 255
                sp, nxt = sp - 2 & 255, addr
            elif name == "RTS":
                nxt = (mem[0x100 + (sp + 1 & 255)] | mem[0x100 + (sp + 2 & 255)] << 8) + 1
                sp = sp + 2 & 255
            elif name == "JMP":
                nxt = addr
            elif name == "INX":
                r = x = x + 1 & 255
            elif name == "DEX":
                r = x = x - 1 & 255
            elif name == "INY":
                r = y = y + 1 & 255
            elif name == "DEY":
                r = y = y - 1 & 255
            elif name == "TAX":
                r = x = a
            elif name == "TAY":
                r = y = a
            elif name == "TXA":
                r = a = x
            elif name == "TYA":
                r = a = y
            elif name == "CLC":
                c = 0
            elif name == "SEC":
                c = 1
            elif name == "PHA":
                mem[0x100 + sp] = a
                sp = sp - 1 & 255
            elif name == "PLA":
                sp = sp + 1 & 255
                r = a = mem[0x100 + sp]
            elif name == "PHP":
                mem[0x100 + sp] = n << 7 | v << 6 | 0x30 | z << 1 | c
                sp = sp - 1 & 255
            elif name == "PLP":
                sp = sp + 1 & 255
                p = mem[0x100 + sp]
                n, v, z, c = p >> 7, p >> 6 & 1, p >> 1 & 1, p & 1
            elif name == "TXS":
                sp = x
            elif name not in ("SEI", "CLI", "CLD", "NOP"):
                raise Crash(f"{name} at ${pc:04X} is not known to this check.")
            if r >= 0:
                z, n = int(r == 0), r >> 7
            pc = nxt & 0xFFFF
        self.a, self.x, self.y, self.sp, self.c, self.z, self.n, self.v, self.pc, self.cycles = a, x, y, sp, c, z, n, v, pc, cyc


# ------------------------------------------------------------------ playing
def pilot(m: Machine) -> int:
    """What a simple player would do now: stay under the lowest enemy, step aside for what comes close, keep firing."""
    y = m.symbols
    mem, px = m.memory, m.memory[y["px"]]
    danger = [
        mem[y["esc"] + i] * 4 + 8 for i in range(6) if 26 <= mem[y["esh"] + i] < 46 and abs(mem[y["esc"] + i] * 4 + 8 - px) < 11
    ]
    danger += [
        mem[y["sx"] + i]
        for i in range(1, 7)
        if mem[y["est"] + i] == 1 and 165 < mem[y["sy"] + i] < 235 and abs(mem[y["sx"] + i] - px) < 15
    ]
    if danger:
        near = min(danger, key=lambda d: abs(d - px))
        left = near >= px and px > 24 or px > 148
        return FIRE | (LEFT if left else RIGHT)
    if mem[y["bossst"]]:
        goal = mem[y["bx"]] + 6
    elif mem[y["pust"]] and mem[y["puy"]] > 90:
        goal = mem[y["pux"]]
    else:
        there = [(mem[y["sy"] + i], mem[y["sx"] + i]) for i in range(1, 7) if mem[y["est"] + i] == 1 and mem[y["sy"] + i] < 175]
        goal = max(there)[1] if there else 86
    return FIRE | (0 if abs(goal - px) < 3 else RIGHT if goal > px else LEFT)
