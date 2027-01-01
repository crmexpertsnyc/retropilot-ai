"""Tracks by lot: a road that winds and comes back to where it began, with things on it and beside it."""

from __future__ import annotations

import random
from functools import lru_cache

from .model import COLS, line_of

PIECES = ("oil", "boosts", "ice", "water", "islands")
START = 14  # straight rows for the grid
FEWEST_TANK, MOST_TANK = 20, 240
APART = 45  # rows between two places with fuel, about


def _middle(r: random.Random, n: int, hard: float, half: float) -> list[float]:
    """The middle of the road for each row. It begins and ends at the same place."""
    low, high = half + 1.5, COLS - half - 1.5
    home = r.uniform(low + 1, high - 1)
    out = [home] * START
    now = home
    while len(out) < n - 30:
        if r.random() < 0.55 - 0.3 * hard:
            out += [now] * r.randint(3, 8)
        to = r.uniform(low, high)
        if abs(to - now) < 2.5:
            to = high if now < (low + high) / 2 else low
        slope = r.uniform(0.25, 0.4 + 0.5 * hard)
        for _ in range(max(1, round(abs(to - now) / slope))):
            now += slope if to > now else -slope
            out.append(min(high, max(low, now)))
    out = out[: n - 30]
    rest = n - len(out)
    now, bend = out[-1], rest - 4
    for i in range(bend):  # home again in a soft curve
        t = (i + 1) / bend
        out.append(now + (home - now) * t * t * (3 - 2 * t))
    return out + [home] * (n - len(out))


@lru_cache(maxsize=128)
def make(seed: int, number: int, hard: float, rows: int, pieces: tuple[str, ...]) -> tuple[str, ...]:
    """``hard`` from 0 to 1: narrower, more bends, more on the road."""
    r = random.Random(f"track:{seed}:{number}:{hard}:{rows}:{'-'.join(pieces)}")
    half = 4.2 - 1.6 * hard
    wide = round(2 * half)
    middle = _middle(r, rows, hard, half)
    grid = [["."] * COLS for _ in range(rows)]
    edges = []
    for i, m in enumerate(middle):
        a = max(1, min(COLS - 1 - wide, round(m - half)))
        b = a + wide - 1
        edges.append((a, b))
        grid[i][a : b + 1] = ["-"] * (b - a + 1)

    def stretch(size: int, gap: int = 6) -> int | None:
        for _ in range(30):
            at = r.randrange(START + 2, rows - size - 6)
            if all(not taken[k] for k in range(max(0, at - gap), min(rows, at + size + gap))):
                for k in range(at, at + size):
                    taken[k] = True
                return at
        return None

    taken = [False] * rows
    many = rows / 100
    if "islands" in pieces:
        for _ in range(round((1 + 1.5 * hard) * many)):
            size = r.randint(6, 12)
            if (at := stretch(size, 8)) is None:
                continue
            for i in range(at - 3, at + size + 3):  # the road grows wider around it
                a, b = edges[i]
                c = min(COLS - 6, max(5, (a + b + 1) // 2))
                a, b = max(1, min(a, c - 4)), min(COLS - 2, max(b, c + 4))
                edges[i] = (a, b)
                grid[i][a : b + 1] = ["-"] * (b - a + 1)
                if at <= i < at + size:
                    grid[i][c] = "T" if at + 1 < i < at + size - 2 and i % 3 == 0 else "."
    if "ice" in pieces:
        for _ in range(round((1 + 2 * hard) * many)):
            size = r.randint(6, 12)
            if (at := stretch(size)) is not None:
                for i in range(at, at + size):
                    grid[i] = ["i" if x == "-" else x for x in grid[i]]
    if "oil" in pieces:
        for _ in range(round((2 + 4 * hard) * many)):
            if (at := stretch(1, 4)) is not None:
                a, b = edges[at]
                c = r.choice((r.randint(a, a + 1), r.randint(b - 1, b)))
                grid[at][c] = "o"
    if "boosts" in pieces:
        for _ in range(round((3 - hard) * many)):
            if (at := stretch(2, 4)) is not None:
                a, b = edges[at]
                c = r.randint(a + 1, b - 1)
                if grid[at][c] == grid[at + 1][c] == "-":
                    grid[at][c] = "+"
    if "water" in pieces:
        for _ in range(round(2 * many)):
            size, left = r.randint(5, 11), r.random() < 0.5
            at = r.randrange(START, rows - size)
            for i in range(at, at + size):
                inset = 2 if i in (at, at + size - 1) else 1
                a, b = min(e[0] for e in edges[max(0, i - 1) : i + 2]), max(e[1] for e in edges[max(0, i - 1) : i + 2])
                for c in range(inset - 1, a - 1) if left else range(b + 2, COLS + 1 - inset):
                    if grid[i][c] == ".":
                        grid[i][c] = "w"
    for i in range(rows):  # trees and houses, never right beside the road
        for c in range(COLS):
            near = [grid[(i + d) % rows][k] for d in (-1, 0, 1) for k in range(max(0, c - 1), min(COLS, c + 2))]
            if grid[i][c] == "." and set(near) <= set(".T") and r.random() < 0.16:
                grid[i][c] = "H" if r.random() < 0.25 else "T"
    return tuple("".join(x) for x in grid)


def with_fuel(rows: list[str] | tuple[str, ...]) -> tuple[list[str], int]:
    """The track with fuel at both sides of the road in turn, and how many rows a tank has to last: one place can't be missed.
    Fuel that is there already stays."""
    out, n = list(rows), len(rows)
    if not any("f" in r for r in out):
        line, many = line_of(tuple(out)).at, max(1, round(n / APART))
        for k in range(many):
            want = round((k + 0.6) * n / many)
            for d in sorted(range(-15, 16), key=abs):
                at = want + d
                if not START <= at < n - 2:
                    continue
                c = line[at] >> 3
                near = range(max(1, c - 4), min(COLS - 3, c + 3))
                free = [s for s in near if all(out[at + i][s : s + 3] == "---" for i in (0, 1))]
                if free:
                    s = free[0] if k % 2 else free[-1]
                    for i in (0, 1):
                        out[at + i] = out[at + i][:s] + "fff" + out[at + i][s + 3 :]
                    break
    at = [i for i, r in enumerate(out) if "f" in r]
    gaps = [(b - a) % n or n for a, b in zip(at, [*at[1:], *at[:1]], strict=True)] or [n]
    return out, min(MOST_TANK, max(FEWEST_TANK, 5 * round(max(gaps) * 0.3)))
