"""A finished build in other kinds of files: larger disks, tape and cartridge. They are made from the program that was tested,
when somebody asks, so every build has them, and the same build always gives the same bytes. No ROM is in any of them."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from app.library import asm6502

Files = list[tuple[str, bytes]] | tuple
PAL_HZ = 985_248


def disk_name(title: str) -> str:
    return re.sub(r"[^A-Z0-9 .-]", "", title.upper()).strip()[:16] or "GAME"


# ------------------------------------------------------------------ disks
def _zone(track: int) -> int:
    return 21 if track <= 17 else 19 if track <= 24 else 18 if track <= 30 else 17


@dataclass(frozen=True)
class Shape:
    """How a disk is divided. ``order``: which tracks are filled first; that of the directory is not in it."""

    tracks: tuple[int, ...]  # sectors of each
    order: tuple[int, ...]
    directory: tuple[int, int]
    system: tuple[tuple[int, int], ...]  # sectors that hold no files
    step: int


SIDE = tuple(_zone(t) for t in range(1, 36))
NEAR = tuple(t for d in range(1, 18) for t in (18 - d, 18 + d) if 1 <= t <= 35)
SHAPES = {
    "d64": Shape(SIDE, NEAR, (18, 1), ((18, 0),), 10),
    # the first side is filled first, so a 1541 can read a small game too; track 53 belongs to the system
    "d71": Shape(SIDE * 2, NEAR + tuple(35 + t for t in NEAR), (18, 1), ((18, 0), *((53, s) for s in range(19))), 6),
    "d81": Shape(
        (40,) * 80,
        tuple(t for d in range(1, 41) for t in (40 - d, 40 + d) if 1 <= t <= 80),
        (40, 3),
        ((40, 0), (40, 1), (40, 2)),
        1,
    ),
}


def disk(kind: str, title: str, prg: bytes, files: Files = ()) -> bytes:
    """A disk image with one program and up to 7 small data files (SEQ), laid out as the drive does it."""
    shape = SHAPES[kind]
    start = [0]
    for n in shape.tracks:
        start.append(start[-1] + n)
    image = bytearray(start[-1] * 256)
    free = {t: set(range(n)) for t, n in enumerate(shape.tracks, 1)}

    def put(t: int, s: int, data: bytes) -> None:
        at = (start[t - 1] + s) * 256
        image[at : at + len(data)] = data
        free[t].discard(s)

    def store(sort: int, name: bytes, data: bytes) -> bytes:
        """Writes one file and gives its line of the directory."""
        parts = [data[i : i + 254] for i in range(0, len(data), 254)]
        chain: list[tuple[int, int]] = []
        for t in shape.order:
            s = 0
            while free[t] and len(chain) < len(parts):
                while s not in free[t]:
                    s = (s + 1) % shape.tracks[t - 1]
                chain.append((t, s))
                free[t].discard(s)
                s = (s + shape.step) % shape.tracks[t - 1]
            if len(chain) == len(parts):
                break
        if len(chain) < len(parts):
            raise ValueError("The program does not fit on a disk.")
        for i, (t, s) in enumerate(chain):
            nxt = bytes(chain[i + 1]) if i + 1 < len(chain) else bytes((0, len(parts[i]) + 1))
            put(t, s, nxt + parts[i])
        return bytes((sort, *chain[0])) + name.ljust(16, b"\xa0") + bytes(9) + len(chain).to_bytes(2, "little")

    for t, s in shape.system:
        free[t].discard(s)
    name = disk_name(title).encode("ascii")
    lines = [store(0x82, name, prg)] + [store(0x81, n.encode("ascii"), data) for n, data in files]
    put(*shape.directory, b"\x00\xff" + b"\x00\x00".join(lines))

    def bits(t: int) -> int:
        return sum(1 << s for s in free[t])

    label = name.ljust(16, b"\xa0") + b"\xa0\xa0RP\xa0"
    if kind == "d81":
        put(40, 0, b"\x28\x03\x44\x00" + label + b"3D\xa0\xa0")
        for s, nxt in ((1, b"\x28\x02"), (2, b"\x00\xff")):
            of = range(40 * s - 39, 40 * s + 1)
            part = b"".join(bytes((len(free[t]),)) + bits(t).to_bytes(5, "little") for t in of)
            put(40, s, nxt + b"\x44\xbbRP\xc0\x00" + bytes(8) + part)
        return bytes(image)
    bam = bytearray(b"\x12\x01\x41" + (b"\x80" if kind == "d71" else b"\x00"))
    for t in range(1, 36):
        bam += bytes((len(free[t]),)) + bits(t).to_bytes(3, "little")
    bam += label + b"2A" + b"\xa0" * 4
    if kind == "d71":
        bam = bam.ljust(0xDD, b"\0") + bytes(len(free[t]) for t in range(36, 71))
        put(53, 0, b"".join(bits(t).to_bytes(3, "little") for t in range(36, 71)))
    put(18, 0, bytes(bam))
    return bytes(image)


# ------------------------------------------------------------------ tape
def t64(title: str, prg: bytes, files: Files = ()) -> bytes:
    """The container that emulators and the Ultimate read. It is no recording."""
    name, begin = disk_name(title).encode("ascii"), prg[0] | prg[1] << 8
    end = begin + len(prg) - 2
    head = b"C64S tape image file".ljust(32, b"\0") + bytes((0, 1, 1, 0, 1, 0, 0, 0)) + name.ljust(24)
    line = bytes((1, 0x82)) + begin.to_bytes(2, "little") + end.to_bytes(2, "little") + bytes(2)
    return head + line + (96).to_bytes(4, "little") + bytes(4) + name.ljust(16) + prg[2:]


SHORT, MIDDLE, LONG = 0x30, 0x42, 0x56  # length of a pulse in 8 cycles
_ZERO, _ONE = bytes((SHORT, MIDDLE)), bytes((MIDDLE, SHORT))
_BYTES = [
    bytes((LONG, MIDDLE)) + b"".join(_ONE if v >> k & 1 else _ZERO for k in range(8)) + (_ZERO if v.bit_count() & 1 else _ONE)
    for v in range(256)
]


def _pulses(title: str, prg: bytes) -> bytes:
    """What the C64's own SAVE puts on a tape: a header and the program, each of them twice."""

    def block(data: bytes, leader: int) -> bytes:
        check = 0
        for b in data:
            check ^= b
        body = b"".join(_BYTES[b] for b in (*data, check)) + bytes((LONG, SHORT))
        first, second = (b"".join(_BYTES[n | high] for n in range(9, 0, -1)) for high in (0x80, 0))
        lead = bytes((SHORT,))
        return lead * leader + first + body + lead * 0x4F + second + body + lead * 0x4E

    begin = prg[0] | prg[1] << 8
    end = begin + len(prg) - 2
    head = bytes((1,)) + begin.to_bytes(2, "little") + end.to_bytes(2, "little") + disk_name(title).encode("ascii").ljust(187)
    pause = b"\0" + (400_000).to_bytes(3, "little")
    return block(head, 0x6A00) + pause + block(prg[2:], 0x1A00) + pause


def tap(title: str, prg: bytes, files: Files = ()) -> bytes:
    data = _pulses(title, prg)
    return b"C64-TAPE-RAW" + bytes((1, 0, 0, 0)) + len(data).to_bytes(4, "little") + data


def tape_minutes(prg: bytes) -> int:
    per = sum(_BYTES[0x55]) * 8 * 2  # every byte takes about as long, and is there twice
    return max(1, round(((len(prg) - 2) * per + 0x8400 * SHORT * 8) / PAL_HZ / 60))


# ------------------------------------------------------------------ cartridge
BANK = 0x2000
START = """
        * = $8000
        .byte <cold,>cold,<none,>none,$C3,$C2,$CD,$38,$30
cold:   SEI
        CLD
        LDX #$FF
        TXS
        JSR $FF84               ; the KERNAL makes the machine ready, as after switching on
        JSR $FF87
        JSR $FF8A
        JSR $FF81
        SEI
        LDX #0
cd1:    LDA mover,X             ; the rest runs in RAM: the cartridge is switched off at the end
        STA $0200,X
        INX
        CPX #moverend-mover
        BNE cd1
        JMP $0200
none:   RTI
mover:
bank = $02
from = $FB
to = $FD
        LDA #1
        STA bank
        STA $DE00
        LDA #0
        STA from
        LDA #$80
        STA from+1
        LDA #<BEGIN
        STA to
        LDA #>BEGIN
        STA to+1
        LDX #PAGES
        LDY #0
mv1:    LDA (from),Y            ; writing goes to the RAM, also below the cartridge
        STA (to),Y
        INY
        BNE mv1
        INC to+1
        INC from+1
        LDA from+1
        CMP #$A0
        BNE mv2
        LDA #$80
        STA from+1
        INC bank
        LDA bank
        STA $DE00
mv2:    DEX
        BNE mv1
        LDA #$80
        STA $DE00
        STX bank
        STX from
        STX from+1
        STX to
        STX to+1
        JMP GO
moverend:
"""


def crt(title: str, prg: bytes, files: Files = ()) -> bytes:
    """A cartridge of the kind "Magic Desk": 8 KB at a time. It copies the program to where it belongs and starts it."""
    begin, data = prg[0] | prg[1] << 8, prg[2:]
    if begin != 0x0801 or not (sys := re.match(rb"\d+", data[5:10])) or data[4] != 0x9E:
        raise ValueError("Only a program that begins with SYS can be a cartridge.")
    if begin + len(data) > 0xD000:
        raise ValueError("The game is too large for a cartridge.")
    pages = (len(data) + 255) // 256
    got = asm6502.assemble(f"BEGIN = {begin}\nPAGES = {pages}\nGO = {int(sys[0])}\n{START}")
    if got["prg"] is None:
        raise RuntimeError(f"The start of the cartridge has a fault: {got['problems']}")
    rom = got["prg"][2:].ljust(BANK, b"\xff") + data
    banks = next(n for n in (4, 8, 16) if n * BANK >= len(rom))
    rom = rom.ljust(banks * BANK, b"\xff")
    head = b"C64 CARTRIDGE   " + (0x40).to_bytes(4) + b"\x01\x00" + (19).to_bytes(2) + bytes((0, 1)) + bytes(6)
    chips = [
        b"CHIP" + (BANK + 16).to_bytes(4) + bytes(2) + n.to_bytes(2) + (0x8000).to_bytes(2) + BANK.to_bytes(2)
        + rom[n * BANK : (n + 1) * BANK]
        for n in range(banks)
    ]  # fmt: skip
    return head + disk_name(title).encode("ascii").ljust(32, b"\0") + b"".join(chips)


# ------------------------------------------------------------------ the list
@dataclass(frozen=True)
class Format:
    name: str
    what: str
    make: Callable[[str, bytes, Files], bytes]
    disk: bool = False


FORMATS = {
    "d71": Format("D71", "disk for a 1571", lambda t, p, f: disk("d71", t, p, f), True),
    "d81": Format("D81", "disk for a 1581", lambda t, p, f: disk("d81", t, p, f), True),
    "crt": Format("CRT", "cartridge", crt),
    "t64": Format("T64", "tape file for emulators and the Ultimate", t64),
    "tap": Format("TAP", "tape recording", tap),
}


def about(title: str, prg: bytes, files: Files) -> list[dict[str, str | bool | None]]:
    """Every other format with what a person should know before choosing it, and ``why`` this game can't use it.
    ``files``: what the game keeps on its disk; ``saves``: this file can keep it."""
    out, saves = [], bool(files)
    for i, f in FORMATS.items():
        why = None
        try:
            f.make(title, prg, files)
        except ValueError as exc:
            why = str(exc)
        note = "" if f.disk or not saves else "High scores are not kept when the C64 is switched off."
        if i == "tap":
            note = f"Loads in about {tape_minutes(prg)} minutes, as a tape did. {note}".strip()
        out.append({"id": i, "name": f.name, "what": f.what, "note": note, "why": why, "saves": saves and f.disk})
    return out
