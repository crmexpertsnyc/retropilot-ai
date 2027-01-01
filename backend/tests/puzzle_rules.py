"""Boards and walks over them with what the rules make of each: the page's tests read the same file, so both stay the same.

``python -m tests.puzzle_rules`` writes it anew after the rules were changed on purpose."""

import json
import random
from pathlib import Path

from app.gamestudio.engines.puzzle.model import COLS, KINDS, ROWS, cells_of, find, solve, turn

FILE = Path(__file__).resolve().parents[2] / "frontend" / "tests" / "puzzle-rules.json"
LETTER = {k: c for c, k in KINDS.items() if c != "P"}


def boards(many: int = 40) -> list[list[str]]:
    """Not good boards, but everything next to everything."""
    out = []
    for n in range(many):
        r = random.Random(n)
        line = [["#"] * COLS for _ in range(ROWS)]
        for y in range(1, 7):
            for x in range(1, 9):
                line[y][x] = r.choice("......iiiiiiiiBBbbXTOxG^v<>o* #")
        line[r.randrange(1, 4)][r.randrange(1, 9)] = "P"
        line[r.randrange(4, 7)][r.randrange(1, 9)] = "E"
        if n % 2:
            spots = [(y, x) for y in range(1, 7) for x in range(1, 9) if line[y][x] not in "PE"]
            for y, x in r.sample(spots, 2):
                line[y][x] = "@"
        if n % 4 > 1:
            spots = [(y, x) for y in range(1, 7) for x in range(1, 9) if line[y][x] not in "PE@"]
            for y, x in r.sample(spots, 3):
                line[y][x] = r.choice("WwMm")
        out.append(["".join(x) for x in line])
    return out


def walk(rows: list[str], seed: int) -> dict[str, object]:
    r = random.Random(seed)
    cells, at = cells_of(rows)
    ways = []
    for _ in range(60):
        way = r.randrange(4)
        ways.append(way)
        cells, at = turn(cells, at, way) or (cells, at)
    line = "".join(LETTER[k] for k in cells)
    found = solve(*cells_of(rows), most=3000)
    return {
        "rows": rows,
        "ways": "".join(map(str, ways)),
        "end": [line[i : i + COLS] for i in range(0, len(line), COLS)],
        "at": at,
        "fewest": len(found.moves) if found.moves else None,
        "sure": found.sure,
        "some": len(some.moves) if (some := find(*cells_of(rows), most=3000)).moves else None,
    }


def rules() -> list[dict[str, object]]:
    return [walk(rows, n) for n, rows in enumerate(boards())]


if __name__ == "__main__":
    FILE.write_text("[\n" + ",\n".join(json.dumps(x) for x in rules()) + "\n]\n", encoding="utf-8")
