"""Tests with pass marks that can be measured. ``logic_test`` needs nothing; ``emulator.py`` needs a browser core."""

from __future__ import annotations

import time
from typing import Any

from . import logic
from .build import Build
from .engines import studio
from .spec import GameSpec


def check(ident: str, label: str, ok: bool, seen: str) -> dict[str, Any]:
    return {"id": ident, "label": label, "ok": bool(ok), "seen": seen}


def logic_test(build: Build, spec: GameSpec) -> dict[str, Any]:
    """The game's rules on both television standards: starts, controls, a full level by a simple pilot, the end of a game."""
    out, facts, kind = [], {}, studio(spec)
    if own := getattr(kind, "logic_checks", None):  # a kind of game without levels, lives and points
        began = time.perf_counter()
        out, facts = own(build, spec)
        return _report(out, facts, began)
    longest = [min(30000, max(4000, x["longest"] * 5 // 4 + 500)) for x in kind.levels(spec)]
    began = time.perf_counter()
    for pal in (True, False):
        tv = "PAL" if pal else "NTSC"
        try:
            m = logic.Machine(build.prg, build.symbols, pal=pal)
            for _ in range(20):
                t = m.frame()
            out.append(check(f"start-{tv}", f"Starts and shows the title ({tv})", t.state == "title" and t.pal == pal, t.state))
            m.frame(logic.FIRE)
            t = m.frame()
            out.append(
                check(
                    f"fire-{tv}",
                    f"Fire starts a game ({tv})",
                    t.state == "ready" and t.lives == spec.lives,
                    f"{t.state}, {t.lives} lives",
                )
            )
            for _ in range(10):  # before the first enemy comes
                t = m.frame()
            seen, right = [t.x], []
            for _, _, stick, pictures, grows in kind.MOVES:
                for _ in range(pictures):
                    t = m.frame(stick)
                right.append(t.x > seen[-1] if grows else t.x < seen[-1])
                seen.append(t.x)
                m.frame()
            out.append(check(f"move-{tv}", f"{kind.FOLLOWS} ({tv})", all(right), ", ".join(map(str, seen))))
            since = len(m.used)
            ends = set()
            for _ in range(longest[0]):
                m.memory[build.symbols["lives"]] = max(m.memory[build.symbols["lives"]], 2)
                t = m.frame(kind.pilot(m))
                ends.add(t.state)
                if t.level > 1 or t.state == "win":
                    break
            out.append(
                check(
                    f"level-{tv}",
                    f"The first level can be finished ({tv})",
                    "clear" in ends or t.level > 1 or t.state == "win",
                    f"{t.kills} {kind.WINS[1]}, {t.score} points",
                )
            )
            if pal and spec.levels > 1:  # the hardest level, to measure the time for one picture
                m.memory[build.symbols["level"]] = spec.levels - 2
                m.memory[build.symbols["state"]], m.memory[build.symbols["timer"]] = 3, 1
                for _ in range(longest[-1]):
                    m.memory[build.symbols["lives"]] = max(m.memory[build.symbols["lives"]], 2)
                    t = m.frame(kind.pilot(m))
                    if t.state == "win":
                        break
                out.append(
                    check(
                        "last-level", "The last level can be finished", t.state == "win", f"{t.state}, {t.bosses} {kind.WINS[2]}"
                    )
                )
            play = sorted(m.used[since:])
            usual = play[int(len(play) * 0.99)]
            facts[tv] = {"cycles_99_percent": usual, "cycles_available": m.budget, "worst_raster_lines": t.worst_lines}
            # the VIC takes about 2,600 cycles for text rows and eight sprites
            out.append(
                check(
                    f"time-{tv}",
                    f"The work fits into one picture ({tv})",
                    usual + 2600 < m.budget,
                    f"{usual:,} of {m.budget - 2600:,} cycles",
                )
            )
            m.memory[build.symbols["lives"]], m.memory[build.symbols["state"]] = 0, 2
            m.memory[build.symbols["pdead"]] = 1
            t = m.frame()
            t = m.frame() if t.state == "play" else t  # NTSC leaves out every sixth picture
            out.append(check(f"over-{tv}", f"A game without lives is over ({tv})", t.state == "over", t.state))
        except logic.Crash as exc:
            out.append(check(f"crash-{tv}", f"Runs without a crash ({tv})", False, str(exc)))
    return _report(out, facts, began)


def _report(out: list[dict[str, Any]], facts: dict[str, Any], began: float) -> dict[str, Any]:
    return {
        "kind": "logic",
        "ok": all(c["ok"] for c in out),
        "checks": out,
        "facts": facts,
        "seconds": round(time.perf_counter() - began, 1),
        "note": "A check of the rules inside the app. Not an emulator and not a real C64.",
    }
