"""Pictures of an adventure: the blocks of the rooms from tiles.txt, and people put together from a head and legs.

A person is two sprites, one above the other, each with a color of its own. Heads differ in hair, bodies in clothes, so eight
people need few pictures. All of it was drawn for RetroPilot (MIT)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from ... import assets
from .world import BLOCK_ROWS, BLOCKS, World

HERE = Path(__file__).resolve().parent
HAIR = ("short", "long", "cap", "hat", "bald")
CLEAR = ("thing", "hanging")  # what is behind these shows where they have no dot
BODY = ("trousers", "coat")


@lru_cache(maxsize=1)
def starter() -> tuple[dict[str, tuple[int, tuple[str, ...]]], dict[str, dict[str, Any]]]:
    """(blocks by letter: color and 16 rows of 8 dots, stamps by name: kind, size, rows of letters)"""
    empty = (0, ("." * 8,) * 16)
    blocks: dict[str, tuple[int, tuple[str, ...]]] = {" ": empty, ".": empty}
    stamps: dict[str, dict[str, Any]] = {}
    lines = (HERE / "tiles.txt").read_text(encoding="utf-8").split("\n")
    n = 2
    while n < len(lines):
        line = lines[n]
        if line.startswith("= "):
            blocks[line[2]] = (int(line[4:]), tuple(lines[n + 1 : n + 17]))
            n += 17
            continue
        if line.startswith("@ "):
            name, kind, rows = (x.strip() for x in line[2:].split("|", 2))
            grid = rows.split()
            stamps[name] = {"kind": kind, "size": (max(map(len, grid)), len(grid)), "rows": grid}
        n += 1
    return blocks, stamps


Kit = tuple[dict[str, Any], dict[str, dict[str, Any]]]


def kit(w: World) -> Kit:
    """The starter pictures and those a person drew for this game."""
    blocks, stamps = starter()
    if not w.own:
        return blocks, stamps
    blocks, stamps = dict(blocks), dict(stamps)
    for d in w.own:
        (wide, high), rows, grid = d.size, d.dots.split("/"), []
        for y in range(high):
            grid.append("")
            for x in range(wide):
                letter = chr(ord(d.letter) + y * wide + x)
                own = tuple(int(d.colors[(y * 2 + b) * wide * 2 + x * 2 + a]) for b in (0, 1) for a in (0, 1))
                blocks[letter] = own, tuple(r[x * 8 : x * 8 + 8] for r in rows[y * 16 : y * 16 + 16])
                grid[y] += letter
        stamps[d.id] = {"kind": "thing" if d.clear else "own", "size": (wide, high), "rows": grid}
    return blocks, stamps


def _four(color: int | tuple[int, ...]) -> tuple[int, ...]:
    return color if isinstance(color, tuple) else (color,) * 4


def over(top: str, below: str, blocks: dict[str, Any]) -> tuple[tuple[int, int, int, int], tuple[str, ...]]:
    """A small thing on the block it lies on: where the thing has no dot, the block shows."""
    (above, a), (under, b) = blocks[top], blocks[below]
    colors, out = [], [list(r) for r in a]
    for q, (color, other) in enumerate(zip(_four(above), _four(under), strict=True)):
        rows, cols = range(q // 2 * 8, q // 2 * 8 + 8), range(q % 2 * 4, q % 2 * 4 + 4)
        used = any(a[y][x] == "3" for y in rows for x in cols)
        colors.append(color if used else other)
        for y in rows:
            for x in cols:
                if a[y][x] == ".":
                    d = b[y][x]
                    out[y][x] = "2" if d == "3" and used and color != other else d
    return tuple(colors), tuple("".join(r) for r in out)


def picture_of(letter: str, blocks: dict[str, Any]) -> tuple[tuple[int, int, int, int], tuple[str, ...]]:
    color, rows = blocks[letter]
    return _four(color), rows


def packed(pic: tuple[tuple[int, int, int, int], tuple[str, ...]]) -> bytes:
    """Four characters and their colors."""
    colors, dots = pic
    out = bytes(
        sum(int(d.replace(".", "0")) << (6 - 2 * n) for n, d in enumerate(dots[r + y][c : c + 4]))
        for r in (0, 8)
        for c in (0, 4)
        for y in range(8)
    )
    return out + bytes(8 + c for c in colors)


def stamp_at(room: Any, name: str, at: tuple[int, int], pics: Kit) -> list[tuple[int, Any]]:
    """The blocks of a picture in a room: (place, picture)."""
    blocks, s = pics[0], pics[1][name]
    out = []
    for y, line in enumerate(s["rows"]):
        for x, letter in enumerate(line):
            bx, by = at[0] + x, at[1] + y
            if bx < BLOCKS and by < BLOCK_ROWS:
                pic = over(letter, room.blocks[by][bx], blocks) if s["kind"] in CLEAR else picture_of(letter, blocks)
                out.append((by * BLOCKS + bx, pic))
    return out


def plain(room: Any, pics: Kit) -> list[Any]:
    """The pictures of a room without its things: 160 blocks."""
    out = [picture_of(b, pics[0]) for line in room.blocks for b in line]
    for d in room.decor:
        for at, pic in stamp_at(room, d.art, d.at, pics):
            out[at] = pic
    return out


# ------------------------------------------------------------------ people: 1 dark, 2 own color, 3 skin
def _canvas() -> list[list[str]]:
    return [["."] * 12 for _ in range(21)]


def _fill(g: list[list[str]], x: int, y: int, w: int, h: int, c: str) -> None:
    for j in range(y, y + h):
        for i in range(x, x + w):
            if 0 <= i < 12 and 0 <= j < 21:
                g[j][i] = c


def head(hair: str, front: bool) -> list[str]:
    """Head and chest, looking to the right or at us."""
    g = _canvas()
    _fill(g, 4, 3, 5, 7, "3")
    if front:
        _fill(g, 3, 4, 6, 5, "3")
        g[6][4] = g[6][7] = "1"
        _fill(g, 5, 8, 2, 1, "1")
    else:
        g[6][8] = "3"
        g[7][9] = "3"
        g[5][7] = "1"
        g[6][7] = "1"
    if hair != "bald":
        _fill(g, 3, 1, 6, 2, "1")
        _fill(g, 3, 3, 1 if front else 2, 3, "1")
        if front:
            _fill(g, 8, 3, 1, 3, "1")
    if hair == "long":
        _fill(g, 3 if front else 2, 3, 1 if front else 3, 9, "1")
        if front:
            _fill(g, 9, 3, 1, 9, "1")
            _fill(g, 2, 3, 1, 9, "1")
    if hair in ("cap", "hat"):
        _fill(g, 3, 0, 6, 3, "2")
        _fill(g, *((1, 3, 10, 1) if hair == "hat" else (2 if front else 5, 3, 7, 1)), "1")
    _fill(g, 5, 9, 2, 2, "3")
    wide = (1, 10) if front else (3, 6)
    _fill(g, wide[0] + 1, 11, wide[1] - 2, 1, "2")
    _fill(g, wide[0], 12, wide[1], 9, "2")
    if front:
        _fill(g, 5, 11, 2, 2, "3")
        for x in (2, 9):
            _fill(g, x, 14, 1, 7, "1")
    else:
        _fill(g, 5, 13, 1, 8, "1")
        _fill(g, 7, 13, 1, 8, "1")
    if hair == "long" and not front:
        _fill(g, 2, 9, 2, 5, "1")
    return ["".join(r) for r in g]


def legs(body: str, step: int, front: bool) -> list[str]:
    g = _canvas()
    long = body == "coat"
    if front:
        _fill(g, 2, 0, 8, 4, "2")
        g[1][1] = g[2][1] = g[1][10] = g[2][10] = "3"
        _fill(g, 2, 4, 8, 7, "2") if long else None
        for x in (2, 7):
            _fill(g, x, 11 if long else 4, 3, 8 if long else 15, "1" if long else "2")
            _fill(g, x, 18, 3, 3, "1")
        return ["".join(r) for r in g]
    _fill(g, 3, 0, 6, 4, "2")
    _fill(g, 6, 0, 2, 2, "3")
    if long:
        _fill(g, 3, 4, 6, 7, "2")
    cloth, top = ("1", 11) if long else ("2", 4)
    a, b = ((4, 5), (2, 7), (3, 6))[step]
    for x in (a, b):
        for y in range(top, 18):  # the legs spread downwards
            part = (y - top) / (18 - top)
            _fill(g, round(4.5 + (x - 4.5) * part), y, 3, 1, cloth)
        lift = 2 if step == 2 and x == a else 0
        _fill(g, x, 18 - lift, 4 if x == b else 3, 3, "1")
        if lift:
            _fill(g, x, 19, 4, 2, ".")
    return ["".join(r) for r in g]


ART = tuple(f"head {h} {v}" for h in HAIR for v in ("side", "front")) + tuple(
    f"legs {b} {v}" for b in BODY for v in ("stand", "step 1", "step 2", "front")
)


def drawn(own: dict[str, str]) -> dict[str, list[str]]:
    """Every picture of people by name, with those a person drew again."""
    out = {f"head {h} {v}": head(h, v == "front") for h in HAIR for v in ("side", "front")}
    for b in BODY:
        out |= {f"legs {b} {v}": legs(b, n % 3, v == "front") for n, v in enumerate(("stand", "step 1", "step 2", "front"))}
    return out | {k: v.split("/") for k, v in own.items()}


def drawings(own: dict[str, str], w: World, dark: int, skin: int) -> dict[str, Any]:
    """What a person can draw again: the people of this game, as rows of dots, and the colors."""
    people = [w.hero, *w.actors]
    first, now = drawn({}), drawn(own)
    used = [f"head {h} " for h in dict.fromkeys(p.hair for p in people)] + [
        f"legs {b} " for b in dict.fromkeys(p.body for p in people)
    ]

    def picture(name: str) -> dict[str, Any]:
        part, kind, view = name.split(" ", 2)
        words = f"{'Head and chest' if part == 'head' else 'Legs'}, {kind}"
        return {
            "id": name,
            "label": f"{words}, {view}",
            "mirror": False,
            "color": "top" if part == "head" else "bottom",
            "below": f"legs {w.hero.body} {'front' if view == 'front' else 'stand'}" if part == "head" else None,
            "rows": now[name],
            "original": first[name],
        }

    return {
        "colors": [
            {"id": "dark", "label": "Shared dark", "color": dark},
            {"id": "skin", "label": "Shared skin", "color": skin},
            {"id": "top", "label": "You, above", "color": w.hero.top},
            {"id": "bottom", "label": "You, below", "color": w.hero.bottom},
        ],
        "shared": ["dark", "skin"],
        "pictures": [picture(n) for u in used for n in ART if n.startswith(u)],
        "kit": {  # what the room editor draws with; pictures of this game's own are in its world
            "blocks": {k: {"color": c, "rows": rows} for k, (c, rows) in starter()[0].items()},
            "stamps": [{"id": k, **s} for k, s in starter()[1].items()],
            "people": now,
        },
    }


def _pointer() -> bytes:
    """One color, finer dots: an arrow whose tip is the place that counts."""
    rows = ["1", "11", "101", "1001", "10001", "100001", "1000001", "10000001", "100000001", "10001111", "1011001", "11.1001"]
    rows += ["1..1001", "....11"]
    bits = [int(r.replace(".", "0").ljust(24, "0"), 2) for r in rows] + [0] * (21 - len(rows))
    return b"".join(b.to_bytes(3, "big") for b in bits) + b"\0"


def sprites(w: World, own: dict[str, str]) -> tuple[bytes, dict[str, int], dict[str, int]]:
    """(all pictures, where the heads begin by hair, where the legs begin by clothes): only those this game needs."""
    people = [w.hero, *w.actors]
    hair, body = [h for h in HAIR if any(p.hair == h for p in people)], [b for b in BODY if any(p.body == b for p in people)]
    art, out, tops, bottoms = drawn(own), [_pointer()], {}, {}

    def both(rows: list[str]) -> tuple[bytes, bytes]:
        return assets.sprite(rows), assets.sprite([r[::-1] for r in rows])

    for h in hair:
        tops[h] = len(out)
        out += [*both(art[f"head {h} side"]), assets.sprite(art[f"head {h} front"])]
    for b in body:
        bottoms[b] = len(out)
        pairs = [both(art[f"legs {b} {v}"]) for v in ("stand", "step 1", "step 2")]
        out += [p[0] for p in pairs] + [p[1] for p in pairs] + [assets.sprite(art[f"legs {b} front"])]
    return b"".join(out), tops, bottoms
