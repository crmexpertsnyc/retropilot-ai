"""What the C64 engines share: parts of the source, and data written as rows for the assembler."""

from __future__ import annotations

import re
from collections.abc import Iterable
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIRST_SCORE = (0, 0, 5, 0, 0, 0)


def source(path: Path, kind: str = "") -> str:
    """An engine's source with ``; include <name>`` replaced by the shared part of that name. An engine of more than one kind
    has parts between ``; if <kind>``, perhaps ``; else``, and ``; endif``; they do not stand in each other."""
    text = path.read_text(encoding="utf-8")
    if kind:
        parts = r"^; if (\w+)\n(.*?)(?:^; else\n(.*?))?^; endif\n"
        text = re.sub(parts, lambda m: m[2] if m[1] == kind else m[3] or "", text, flags=re.M | re.S)
    return re.sub(r"^; include (\w+)$", lambda m: (HERE / f"{m[1]}.asm").read_text(encoding="utf-8"), text, flags=re.M)


def rows(label: str, data: Iterable[float]) -> str:
    data = [int(b) & 0xFF for b in data]
    lines = [",".join(f"${b:02X}" for b in data[i : i + 16]) for i in range(0, len(data), 16)]
    return f"{label}:\n" + "".join(f"        .byte {r}\n" for r in lines)


def split(lo: str, hi: str, words: list[int]) -> str:
    return rows(lo, [w & 255 for w in words]) + rows(hi, [w >> 8 for w in words])


def within(v: float, low: int, high: int) -> int:
    return max(low, min(high, round(v)))


def score_id(title: str) -> bytes:
    """The mark in the file with the high score. The number keeps two games from taking each other's file."""
    return b"RPHS" + sha256(title.encode()).digest()[:2]


def score_file(title: str) -> list[tuple[str, bytes]]:
    """The file next to the program on the disk. A game writes its high score only where it finds this one."""
    data = score_id(title) + bytes(FIRST_SCORE)
    total = 0x5A
    for b in reversed(data):  # as hssum in disk.asm adds, with the carry
        total = (total & 255) + b + (total >> 8)
    return [("HISCORE", data + bytes((total & 255,)))]
