"""An engine that is only in the tests: a design becomes source. The folder looks as one in ``app/gamestudio/engines``."""

from __future__ import annotations

from pathlib import Path

from app.gamestudio import assets
from app.gamestudio.engines.common import rows, source, split

from .studio import LampSpec

HERE = Path(__file__).resolve().parent


def generate(spec: LampSpec, first: int = 0) -> str:
    boards = spec.plan[first:]
    texts = [
        (6, 1, spec.title),
        (9, 12, spec.tagline),
        (16, 7, f"PRESS FIRE IN PORT {spec.joystick_port}"),
        (22, 11, spec.author),
        (10, 7, "ALL LAMPS ARE OUT"),
        *((2, 1, b.name) for b in boards),
    ]

    def pointers(name: str, to: str, many: int) -> str:
        return "".join(
            f"{name}{half}:\n" + "".join(f"        .byte {sign}{to}{i}\n" for i in range(many))
            for half, sign in (("lo", "<"), ("hi", ">"))
        )

    port = "$DC00" if spec.joystick_port == 2 else "$DC01"
    return "".join(
        [
            f"FRAMELINE = 251\nJOYPORT = {port}\nNBOARDS = {len(boards)}\n",
            source(HERE / "engine.asm"),
            split("scrlo", "scrhi", [0x400 + 40 * r for r in range(25)]),
            rows("txrow", [t[0] for t in texts]),
            rows("txcol", [t[1] for t in texts]),
            rows("txat", [(40 - len(t[2])) // 2 for t in texts]),
            pointers("tx", "t", len(texts)),
            *(rows(f"t{i}", [*assets.codes(t[2]), 0]) for i, t in enumerate(texts)),
            pointers("bd", "b", len(boards)),
            *(rows(f"b{i}", [*b.presses, 255]) for i, b in enumerate(boards)),
        ]
    )
