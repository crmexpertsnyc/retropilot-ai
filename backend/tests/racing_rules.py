"""Tracks and races on them with what the rules make of each: the page's tests read the same file, so both stay the same.

``python -m tests.racing_rules`` writes it anew after the rules were changed on purpose."""

import json
import random
from pathlib import Path

from app.gamestudio.engines.racing.layout import PIECES, make
from app.gamestudio.engines.racing.model import COLS, Race, line_of, race
from app.gamestudio.engines.racing.pilot import state_of

FILE = Path(__file__).resolve().parents[2] / "frontend" / "tests" / "racing-rules.json"


def tracks(many: int = 12) -> list[list[str]]:
    """Some by lot, some where everything is next to everything."""
    out = [list(make(n, n, n / 10, 60 + 8 * n, PIECES)) for n in range(many // 2)]
    for n in range(many - len(out)):
        r = random.Random(n)
        out.append(["".join(r.choice("------iio+f.THw") for _ in range(COLS)) for _ in range(60)])
    return out


def sticks(seed: int, many: int = 400) -> list[int]:
    """Somebody who does not know the way: each stick is held for five steps."""
    r = random.Random(seed)
    held = [r.choice((1, 1, 1, 5, 9, 17, 2, 0, 6)) for _ in range(many // 5)]
    return [j for j in held for _ in range(5)]


def tank(seed: int) -> int:
    return (0, 20, 45)[seed % 3]


def drive(rows: list[str], seed: int) -> dict[str, object]:
    t = tuple(rows)
    laps, rivals, pace = 1 + seed % 3, 1 + seed % 6, 1 + seed % 9
    r = Race(t, laps, rivals, pace, tank(seed))
    for joy in sticks(seed):
        r.step(joy)
    end, line = race(t, laps, rivals, pace, tank(seed)), line_of(t)
    return {
        "rows": rows,
        "laps": laps,
        "rivals": rivals,
        "pace": pace,
        "tank": tank(seed),
        "line": list(line.at),
        "bad": list(line.bad),
        "sticks": "".join(f"{j:02}" for j in sticks(seed)[::5]),
        "state": state_of(r),
        "crashes": r.crashes,
        "race": [end.place, end.steps, end.crashes, end.dry],
    }


def rules() -> list[dict[str, object]]:
    return [drive(rows, n) for n, rows in enumerate(tracks())]


if __name__ == "__main__":
    FILE.write_text("[\n" + ",\n".join(json.dumps(x) for x in rules()) + "\n]\n", encoding="utf-8")
