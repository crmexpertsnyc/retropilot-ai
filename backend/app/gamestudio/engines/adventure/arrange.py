"""Rooms and places without a person drawing them: finished scenes made of the starter blocks, and free places for things.

A model says what is in a room, never where a dot goes. So a proposal fits the engine's grid from the beginning, and everything
in it can be moved and painted over in the editor."""

from __future__ import annotations

from typing import Any, Literal

from . import art
from .world import BLOCKS, STEP_ROWS, STEPS

Scene = Literal["room", "office", "hall", "workshop", "cabin", "cellar", "street", "pier", "garden", "beach"]
SKY = ["....5...............", "..............5....."]
CITY = ["9:;<" * 5, "=>?@" * 5]


def _inside(wall: str, ground: str, colors: tuple[int, int]) -> tuple[tuple[int, int], list[str]]:
    return colors, ["(" * 20, *[wall * 20] * 3, ")" * 20, *[ground * 20] * 3]


# colors, and the eight rows of blocks; the floor is always the lower half
SCENES: dict[str, tuple[tuple[int, int], list[str]]] = {
    "room": _inside("&", "/", (9, 8)),
    "office": _inside("$", "-", (11, 12)),
    "hall": _inside("%", "-", (6, 14)),
    "workshop": _inside("+", "1", (11, 12)),
    "cabin": _inside("+", "/", (9, 8)),
    "cellar": _inside("$", ",", (11, 12)),
    "street": ((11, 12), [SKY[0], SKY[1], "." * 20, *CITY, *["4" * 20] * 3]),
    "pier": ((6, 14), [SKY[0], SKY[1], "." * 20, "7" * 20, "8" * 20, *["/" * 20] * 3]),
    "garden": ((5, 13), [SKY[0], SKY[1], "." * 20, "." * 20, "GH" * 10, *["2" * 20] * 3]),
    "beach": ((8, 10), [SKY[0], SKY[1], "." * 20, "7" * 20, "8" * 20, *["3" * 20] * 3]),
}
FLOOR = ["." * STEPS] * 6 + ["#" * STEPS] * (STEP_ROWS - 6)
HIGH = ("sign", "window", "hanging")  # these belong on the wall, above the head of nobody
WAY_COLUMNS = (17, 1, 9, 13, 5)


def scene(name: str, colors: tuple[int, int] | list[int] | None = None) -> dict[str, Any]:
    own, blocks = SCENES[name]
    return {"colors": tuple(colors) if colors else own, "blocks": list(blocks), "floor": list(FLOOR)}


def _cells(at: Any, size: Any) -> set[tuple[int, int]]:
    return {(at[0] + x, at[1] + y) for x in range(size[0]) for y in range(size[1])}


def _taken(world: dict[str, Any], room: dict[str, Any], stamps: dict[str, Any]) -> set[tuple[int, int]]:
    out: set[tuple[int, int]] = set()
    for o in room.get("objects", []):
        if o.get("at") is not None:
            out |= _cells(o["at"], o.get("size", (1, 1)))
    for d in room.get("decor", []):
        out |= _cells(d["at"], stamps[d["art"]]["size"] if d["art"] in stamps else (1, 1))
    for i in world.get("items", []):
        if i.get("room") == room["id"] and i.get("at") is not None:
            out.add(tuple(i["at"]))
    return out


def _free(taken: set[tuple[int, int]], size: tuple[int, int], rows: list[int]) -> tuple[int, int]:
    """The free place farthest from everything else. Rows are tried in order; a full room gets the least bad place."""
    best, at = -1, (0, rows[0])
    for y in rows:
        for x in range(BLOCKS - size[0] + 1):
            if _cells((x, y), size) & taken:
                continue
            middle = x + (size[0] - 1) / 2
            gap = min([*(abs(middle - tx) for tx, _ in taken), 9.0]) * 10 - abs(middle - 9.5) / 10
            if gap > best:
                best, at = gap, (x, y)
        if best >= 0:
            return at
    return at


def near(room: dict[str, Any], x: int, y: int = 6) -> tuple[int, int]:
    """The step on the floor nearest to a place."""
    cells = [(a, b) for b, line in enumerate(room["floor"]) for a, c in enumerate(line) if c != "."]
    return min(cells, key=lambda c: (abs(c[0] - x) + abs(c[1] - y), c)) if cells else (0, 0)


def put_object(world: dict[str, Any], room: dict[str, Any], o: dict[str, Any], way: bool = False) -> None:
    """Gives an object the places it does not have yet."""
    stamps = art.starter()[1] | {d["id"]: {"kind": "own", "size": d["size"]} for d in world.get("own", [])}
    pictures = [stamps[a] for a in (o.get("states") or {}).values() if a in stamps]
    if pictures and "size" not in o:
        o["size"] = tuple(max(p["size"][k] for p in pictures) for k in (0, 1))
    size = tuple(o.setdefault("size", (1, 1)))
    if o.get("at") is None:
        taken = _taken(world, room, stamps)
        if way:
            columns = [x for x in WAY_COLUMNS if not _cells((x, 5 - size[1]), size) & taken]
            o["at"] = (columns[0], 5 - size[1]) if columns else _free(taken, size, [5 - size[1]])
        else:
            high = bool(pictures) and pictures[0]["kind"] in HIGH and o["states"] and "chair" not in o["states"].values()
            o["at"] = _free(taken, size, [1, 2] if high and size[1] < 4 else [5 - size[1], 6 - size[1]])
    if o.get("stand") is None:
        o["stand"] = {"at": near(room, min(o["at"][0] + size[0] // 2, STEPS - 1)), "face": "front"}


def put_item(world: dict[str, Any], room: dict[str, Any], i: dict[str, Any]) -> None:
    if i.get("at") is None:
        i["at"] = _free(_taken(world, room, art.starter()[1]), (1, 1), [4, 5])
    if i.get("stand") is None:
        i["stand"] = {"at": near(room, i["at"][0], 7), "face": "front"}


def put_person(world: dict[str, Any], room: dict[str, Any], a: dict[str, Any]) -> None:
    if a.get("place") is None:
        others = [x["place"]["at"][0] for x in world.get("actors", []) if x.get("room") == room["id"] and x.get("place")]
        x = next((x for x in (12, 6, 9, 15) if all(abs(x - o) >= 4 for o in others)), 9)
        a["place"] = {"at": near(room, x, 8), "face": "front"}


__all__ = ["SCENES", "Scene", "near", "put_item", "put_object", "put_person", "scene"]
