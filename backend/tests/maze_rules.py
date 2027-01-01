"""Mazes and what the studio says about them, for the page to compare with. ``python -m tests.maze_rules`` writes the file."""

from __future__ import annotations

import json
import random
from pathlib import Path

from app.gamestudio.engines.maze.layout import make
from app.gamestudio.engines.maze.model import SIZE, look

FILE = Path(__file__).resolve().parents[2] / "frontend" / "tests" / "maze-rules.json"


def mazes() -> list[list[str]]:
    """Some by lot, and the same with cells changed at random: most of these have something wrong."""
    out = []
    for n in range(10):
        rows = list(make(n, n % 8, n / 10, "gcw", n % 2 == 0, n > 4))
        out.append(rows)
        lot = random.Random(n)
        cells = list("".join(rows))
        for _ in range(3 + n):
            cells[lot.randrange(SIZE * SIZE)] = lot.choice("####..RB+rbogESKH")
        out.append(["".join(cells[i * SIZE : (i + 1) * SIZE]) for i in range(SIZE)])
    return out


def rules() -> list[dict[str, object]]:
    return [{"rows": x, "wrong": list(look(tuple(x)).wrong), "steps": look(tuple(x)).steps} for x in mazes()]


if __name__ == "__main__":
    FILE.write_text("[\n" + ",\n".join(json.dumps(x) for x in rules()) + "\n]\n", encoding="utf-8")
