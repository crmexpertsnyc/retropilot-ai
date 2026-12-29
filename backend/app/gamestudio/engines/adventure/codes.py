"""Codes to go on with a game later. The C64 can't write to a disk that is mounted read-only, so the player writes some letters
down.

A code holds the room and everything that rules can change and ask for. It does not hold where the player stands: a game goes on
at the entrance of its room. Three letters at the end check the rest. They also depend on the story: a code of another game, or
of a version in which other things are remembered, does not fit. The C64 makes and reads the same codes (``makecode`` in
engine.asm)."""

from __future__ import annotations

import json
from hashlib import sha256
from typing import Any

from .model import Game, Rulebook
from .world import Place, World

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no I, O, 0 and 1
FORMAT = 1
MOST = 60  # letters: two rows of the screen
CHECK, POLY = 15, 0x4599


def fields(book: Rulebook) -> list[tuple[int, int]]:
    """(variable, highest value) of everything that has to be remembered."""
    chains = (*book.chains.values(), *book.enter.values(), *book.answers.values())
    changed = {d[1] for c in chains for e in c for d in e.then if d[0] in ("set", "add")}
    changed |= {book.var(r) for r in book.rooms}
    out = []
    for n in sorted(changed & set(book.matters)):
        name = book.names[n]
        states = len(book.objects[name].states) if name in book.objects else 1
        out.append((n, 2 if name in book.items else 99 if name in book.world.counters else states))
    return out


def letters(book: Rulebook) -> int:
    """How long a code is. 0: the game has too much to remember, so it has none."""
    bits = (len(book.rooms) - 1).bit_length() + sum(most.bit_length() for _, most in fields(book))
    n = (bits + 4) // 5 + CHECK // 5
    return n if n <= MOST else 0


def seed(book: Rulebook, title: str) -> int:
    """What the check begins with: another title, or other things to remember, and old codes don't fit any more."""
    what = [FORMAT, title, book.rooms, [(book.names[n], most) for n, most in fields(book)]]
    what.append([list(book.objects[book.names[n]].states) for n, _ in fields(book) if book.names[n] in book.objects])
    return int.from_bytes(sha256(json.dumps(what).encode()).digest()[:2], "big") & 0x7FFF


def _crc(bits: list[int], start: int) -> int:
    for b in bits:
        start = (start << 1 & 0x7FFF) ^ (POLY if (start >> 14 ^ b) & 1 else 0)
    return start


def _pack(values: list[int], sizes: list[int], start: int) -> str:
    bits = [v >> k & 1 for v, size in zip(values, sizes, strict=True) for k in range(size)]
    bits += [0] * (-len(bits) % 5)
    crc = _crc(bits, start)
    bits += [crc >> k & 1 for k in reversed(range(CHECK))]
    return "".join(ALPHABET[int("".join(map(str, bits[i : i + 5])), 2)] for i in range(0, len(bits), 5))


def make(g: Game, title: str) -> str:
    """The code of a game in which the player can choose what to do."""
    kept = fields(g.book)
    if not letters(g.book) or g.node or g.ended:
        return ""
    sizes = [(len(g.book.rooms) - 1).bit_length(), *(most.bit_length() for _, most in kept)]
    return _pack([g.book.rooms.index(g.room), *(g.vars[n] for n, _ in kept)], sizes, seed(g.book, title))


def read(book: Rulebook, title: str, code: str) -> Game | None:
    """The game a code stands for, or None when it does not fit."""
    code = "".join(code.upper().split())
    if not code or len(code) != letters(book) or set(code) - set(ALPHABET):
        return None
    kept = fields(book)
    most = [len(book.rooms) - 1, *(m for _, m in kept)]
    bits, at, values = [ALPHABET.index(c) >> k & 1 for c in code for k in (4, 3, 2, 1, 0)], 0, []
    for m in most:
        values.append(sum(b << k for k, b in enumerate(bits[at : at + m.bit_length()])))
        at += m.bit_length()
    if any(v > m for v, m in zip(values, most, strict=True)):
        return None
    if _pack(values, [m.bit_length() for m in most], seed(book, title)) != code:
        return None
    g = Game(book, list(book.start), book.rooms[values[0]])
    g.vars[book.var(g.room)] = 1
    for (n, _), v in zip(kept, values[1:], strict=True):
        g.vars[n] = v
    return g


def entrance(w: World, room: Any) -> Place:
    """Where somebody stands who goes on in this room, or tries it: where one usually comes in."""
    ways = [o.arrive for r in w.rooms for o in r.objects if o.to == room.id and o.arrive]
    if ways:
        return ways[0]
    if room.id == w.room:
        return w.place
    return Place(at=next((x, y) for y, line in enumerate(room.floor) for x, c in enumerate(line) if c != "."))


__all__ = ["ALPHABET", "MOST", "entrance", "fields", "letters", "make", "read", "seed"]
