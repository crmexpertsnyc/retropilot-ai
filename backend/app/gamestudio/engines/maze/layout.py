"""Mazes by lot: a hall is divided again and again, walls get doors, and the key of a locked door lies before it."""

from __future__ import annotations

import random
from functools import lru_cache

from .model import BLASTER, BOSS, ENEMIES, MOST_THINGS, SIZE, THINGS, WAYS, look, reached, way

LAST = SIZE - 1


def _divide(
    r: random.Random, g: list[list[str]], box: tuple[int, int, int, int], least: int, doors: list[tuple[int, int]]
) -> None:
    """A wall with a door through the free cells from (x, y) to (x2, y2), and the same again on both sides."""
    x, y, x2, y2 = box
    wide, tall = x2 - x + 1, y2 - y + 1
    ways = [d for d, size in (("x", wide), ("y", tall)) if size >= 2 * least + 1]
    if not ways or min(wide, tall) <= 4 and max(wide, tall) <= 7 and r.random() < 0.4:
        return
    d = "x" if len(ways) == 2 and wide > tall or ways == ["x"] else "y" if ways == ["y"] or tall > wide else r.choice(ways)
    low, high = (x + least, x2 - least) if d == "x" else (y + least, y2 - least)
    places = list(range(low, high + 1))
    r.shuffle(places)
    for at in places:
        ends = ((at, y - 1), (at, y2 + 1)) if d == "x" else ((x - 1, at), (x2 + 1, at))
        if any(g[b][a] == "+" for a, b in ends):  # it would stand in front of a door
            continue
        kind = r.choice("##234")
        line = [(at, k) for k in range(y, y2 + 1)] if d == "x" else [(k, at) for k in range(x, x2 + 1)]
        for a, b in line:
            g[b][a] = kind
        a, b = r.choice(line)
        g[b][a] = "+"
        doors.append((a, b))
        halves = ((x, y, at - 1, y2), (at + 1, y, x2, y2)) if d == "x" else ((x, y, x2, at - 1), (x, at + 1, x2, y2))
        for half in halves:
            _divide(r, g, half, least, doors)
        return


def _try(r: random.Random, hard: float, enemies: str, locks: bool) -> tuple[str, ...] | None:
    g = [["#"] * SIZE for _ in range(SIZE)]
    for row in g[1:LAST]:
        row[1:LAST] = ["."] * (SIZE - 2)
    doors: list[tuple[int, int]] = []
    _divide(r, g, (1, 1, LAST - 1, LAST - 1), 3, doors)
    for _ in range(r.randint(1, 4)):  # pillars, only where there is room around them
        a, b = r.randrange(2, LAST - 1), r.randrange(2, LAST - 1)
        if all(g[b + j][a + i] == "." for i in (-1, 0, 1) for j in (-1, 0, 1)):
            g[b][a] = r.choice("234")
    for a, b in doors:  # some doors stand open
        if r.random() < 0.3:
            g[b][a] = "."
    shut = [d for d in doors if g[d[1]][d[0]] == "+"]

    def text() -> str:
        return "".join("".join(x) for x in g)

    free = [i for i, x in enumerate(text()) if x == "."]
    start = r.choice([i for i in free if not any(text()[i + d] == "+" for d in WAYS)])
    g[start // SIZE][start % SIZE] = "P"
    # the way out: in an outer wall, as far away as possible
    sides = [(k, 0) for k in range(1, LAST)] + [(k, LAST) for k in range(1, LAST)]
    sides += [(0, k) for k in range(1, LAST)] + [(LAST, k) for k in range(1, LAST)]
    flat, far = text(), []
    for a, b in sides:
        inner = min(max(b, 1), LAST - 1) * SIZE + min(max(a, 1), LAST - 1)
        if flat[inner] == "." and (p := way(flat, start, {inner})):
            far.append((len(p), a, b))
    _, a, b = max(far)
    g[b][a] = "E"
    path = way(text(), start, "E") or []
    on_way = [(i % SIZE, i // SIZE) for i in path if (i % SIZE, i // SIZE) in shut]
    for lock, key in (("B", "b"), ("R", "r")) if hard > 0.35 else (("R", "r"),):
        if not locks or not on_way:
            break
        a, b = on_way.pop(r.randrange(max(1, len(on_way))))
        g[b][a] = lock
        flat = text()
        before = [i for i in reached(flat, start) if flat[i] == "." and len(way(flat, start, {i}) or ()) > 3]
        if not before:
            return None
        before.sort(key=lambda i: -len(way(flat, start, {i}) or ()))
        at = r.choice(before[: max(3, len(before) // 3)])
        g[at // SIZE][at % SIZE] = key
    flat = text()
    places = [i for i, x in enumerate(flat) if x == "." and not any(flat[i + d] in "+RB" for d in WAYS)]
    r.shuffle(places)
    distance = {i: len(way(flat, start, {i}) or ()) for i in places}
    many = round(4 + 7 * hard)
    kinds = [e for e in ENEMIES if e in enemies] or ["g"]
    chosen = [r.choice(kinds if hard > 0.3 or len(kinds) == 1 else kinds[:2]) for _ in range(many)]
    if hard > 0.45 and "w" in kinds:
        chosen[0] = "w"
    for x in chosen:
        spot = next((i for i in places if distance[i] > 5), None)
        if spot is None:
            break
        places.remove(spot)
        g[spot // SIZE][spot % SIZE] = x
    for x in "o" * 5 + "h" * 2 + "a" * 3:
        if places and sum(c in "gcwohrab" for c in text()) < MOST_THINGS:
            spot = places.pop()
            g[spot // SIZE][spot % SIZE] = x
    return tuple("".join(x) for x in g)


def hide(rows: tuple[str, ...]) -> tuple[str, ...]:
    """The same maze with the smallest room nobody has to go through behind a hidden door, and crystals in it.
    As it was, if it has a hidden door or no such room."""
    flat = "".join(rows)
    if "S" in flat:
        return rows
    start, best = flat.index("P"), (99, "", frozenset[int]())
    for i, x in enumerate(flat):
        if x not in ".+" or not any(flat[i - d] in "#234" and flat[i + d] in "#234" for d in (1, SIZE)):
            continue
        new = flat[:i] + "S" + flat[i + 1 :]
        if look(_rows(new)).wrong:
            continue
        room = frozenset(reached(new, start, hidden=True) - reached(new, start) - {i})
        if 2 <= len(room) < best[0]:
            best = (len(room), new, room)
    size, flat, room = best
    if size > 40:
        return rows
    free = [i for i in sorted(room) if flat[i] == "." and not any(flat[i + d] in "S+RB" for d in WAYS)]
    lot = random.Random(flat)
    lot.shuffle(free)
    for x in "ooha":
        if free and sum(c in THINGS for c in flat) < MOST_THINGS:
            at = free.pop()
            flat = flat[:at] + x + flat[at + 1 :]
    return _rows(flat)


def guard(rows: tuple[str, ...]) -> tuple[str, ...]:
    """The same maze with a boss on the way out, as near to it as there is room."""
    flat = "".join(rows)
    if BOSS in flat:
        return rows
    start = flat.index("P")
    path = way(flat, start, "E") or []
    rest = [i for i in sorted(reached(flat, start)) if i not in path]
    free = [i for i in [*path[-3::-1], *rest] if flat[i] in ".ogcw" and not any(flat[i + d] in "S+RBP" for d in WAYS)]
    if not free:
        return rows
    flat = flat[: free[0]] + BOSS + flat[free[0] + 1 :]
    if sum(c in THINGS for c in flat) > MOST_THINGS:
        at = next(i for i, c in enumerate(flat) if c in ENEMIES + "oha")
        flat = flat[:at] + "." + flat[at + 1 :]
    return _rows(flat)


def arm(rows: tuple[str, ...]) -> tuple[str, ...]:
    """The same maze with a heavy blaster where nobody needs a hidden door: in place of a charge, else beside the way out."""
    flat = "".join(rows)
    if BLASTER in flat:
        return rows
    start = flat.index("P")
    there, path = sorted(reached(flat, start)), way(flat, start, "E") or []
    full = sum(c in THINGS for c in flat) >= MOST_THINGS
    places = [i for i in there if flat[i] == "a"]
    places = places or [i for i in there if flat[i] == ("o" if full else ".") and i not in path and i != start]
    if not places:
        return rows
    at = random.Random(flat).choice(places)
    return _rows(flat[:at] + BLASTER + flat[at + 1 :])


def _rows(flat: str) -> tuple[str, ...]:
    return tuple(flat[i : i + SIZE] for i in range(0, SIZE * SIZE, SIZE))


@lru_cache(maxsize=256)
def make(seed: int, number: int, hard: float, enemies: str, locks: bool, hidden: bool = False) -> tuple[str, ...]:
    """``hard`` from 0 to 1: more enemies, a longer way, more locked doors.
    ``hidden``: a room behind a door that looks like a wall, where there is one that suits."""
    r = random.Random(f"maze:{seed}:{number}:{hard}:{enemies}:{locks}")
    best: tuple[int, tuple[str, ...]] | None = None
    for _ in range(60):
        rows = _try(r, hard, enemies, locks)
        if rows is None or (seen := look(rows)).wrong:
            continue
        if best is None or seen.steps > best[0]:
            best = (seen.steps, rows)
        if seen.steps >= 16 + 16 * hard:
            break
    assert best
    return hide(best[1]) if hidden else best[1]
