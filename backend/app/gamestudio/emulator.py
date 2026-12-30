"""Runs a build in a real emulator core (VICE x64sc) and keeps the evidence: pictures, what the game reported from the
C64's memory, and what was measured. It needs Node.js, Playwright and Chromium, so it is for the studio's own computer;
everybody else plays the build in Browser Play, which uses the same core."""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Any

from .build import Build
from .checks import check
from .engines import ENGINES
from .spec import GameSpec

HERE = Path(__file__).resolve().parent
PLAYER = HERE.parents[2] / "frontend" / "public" / "emulator" / "data"
SECONDS = 75


def available(player: Path = PLAYER) -> dict[str, Any]:
    """{ok, why}. Only looks; whether Playwright is there shows when it is used."""
    if not shutil.which("node"):
        return {"ok": False, "why": "Node.js is not installed on the computer RetroPilot runs on."}
    if not (player / "cores" / "vice_x64sc-wasm.data").is_file():
        return {"ok": False, "why": "The emulator core is not here. Build the web pages once (npm run build)."}
    return {"ok": True, "why": None}


def _steps(kind: ModuleType) -> list[dict[str, Any]]:
    return [
        {"do": "find", "ms": 25000},
        {"do": "hold", "keys": [], "ms": 500},
        {"do": "shot", "name": "title"},
        {"do": "hold", "keys": ["fire"], "ms": 140},
        {"do": "hold", "keys": [], "ms": 200, "id": "begun"},
        {"do": "until", "is": {"state": 2}, "ms": 6000, "id": "ready"},
        *kind.emulator_steps(),
    ]


async def run(
    build: Build, out: Path, *, pal: bool = True, port: int = 2, player: Path = PLAYER, spec: GameSpec | None = None
) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    kind = ENGINES[build.provenance["engine"]["id"]].studio
    # a studio whose test player has to know the design makes one for each run; the others only look at the memory
    mind = kind.player(spec, build.symbols, pal) if spec is not None and hasattr(kind, "player") else None
    more = min(getattr(mind, "more", 0), 180)  # a longer story needs longer than the usual test
    steps = [s | ({"ms": s["ms"] + more * 1000} if s.get("id") == "played" and "ms" in s else {}) for s in _steps(kind)]
    with tempfile.TemporaryDirectory() as tmp:
        prg = Path(tmp) / "game.prg"
        prg.write_bytes(build.prg)
        job = {
            "prg": str(prg),
            "player": str(player),
            "out": str(out),
            "pal": pal,
            "port": port,
            "steps": steps,
            "symbols": build.symbols,
            "seconds": SECONDS - 15 + more,
            "fixed": [build.symbols["start"], build.symbols["sfxsave"]],
            "chrome": os.environ.get("GAME_STUDIO_CHROME", ""),
        }
        (Path(tmp) / "job.json").write_text(json.dumps(job), encoding="utf-8")
        # no secrets for the child: only what Node needs to find its modules and the browser
        env = {
            k: v
            for k, v in os.environ.items()
            if k
            in (
                "PATH",
                "HOME",
                "NODE_PATH",
                "SYSTEMROOT",
                "TEMP",
                "TMP",
                "LOCALAPPDATA",
                "PLAYWRIGHT_BROWSERS_PATH",
                "GAME_STUDIO_PLAYWRIGHT",
            )
        }
        proc = await asyncio.create_subprocess_exec(
            "node",
            str(HERE / "emulator_run.mjs"),
            str(Path(tmp) / "job.json"),
            env=env,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            limit=1 << 20,
        )
        try:
            err = await asyncio.wait_for(_talk(proc, build, mind or kind), SECONDS + 15 + more)
        except (TimeoutError, asyncio.CancelledError) as exc:
            proc.kill()
            await proc.wait()
            if isinstance(exc, asyncio.CancelledError):
                raise
            return _failed("The emulator did not finish in time.")
    try:
        report = json.loads((out / "report.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return _failed(f"The emulator could not be started: {err.decode(errors='replace').strip()[-300:] or 'no message'}")
    return judge(report, pal, kind, mind)


async def _talk(proc: asyncio.subprocess.Process, build: Build, kind: Any) -> bytes:
    """Answers the script's questions until it ends: what a test player would do with this memory of the C64."""
    errors = asyncio.create_task(proc.stderr.read())
    while line := await proc.stdout.readline():
        try:
            asked = json.loads(line)
            memory = base64.b64decode(asked["plan"])
        except (ValueError, KeyError, TypeError):
            continue
        plan = await asyncio.to_thread(kind.plan, memory, build.symbols)
        proc.stdin.write(json.dumps(plan).encode() + b"\n")
        await proc.stdin.drain()
    await proc.wait()
    return await errors


def _failed(why: str) -> dict[str, Any]:
    return {
        "kind": "emulator",
        "ok": False,
        "checks": [check("run", "The emulator ran", False, why)],
        "screenshots": [],
        "facts": {},
    }


def judge(
    report: dict[str, Any], pal: bool, kind: ModuleType = ENGINES["c64-space-shooter"].studio, mind: Any = None
) -> dict[str, Any]:
    """The pass marks, apart from the run, so they can be tested without a browser."""
    steps = report.get("steps", [])
    by_id = {s.get("id") or s["do"]: s for s in steps}

    def seen(name: str) -> dict[str, Any]:
        return by_id.get(name, {}).get("telemetry") or {}

    find, begun, played = by_id.get("find", {}), seen("begun"), seen("played")
    first, then = kind.MOVES

    def moved(move: tuple, before: int | None, after: int | None) -> dict[str, Any]:
        ok = before is not None and after is not None and (after > before if move[4] else after < before)
        return check(move[0], move[1], ok, f"{before} to {after}")

    fps, want = report.get("fps", 0), 50 if pal else 60
    checks = [
        check("run", "The test ran to its end", report.get("ok"), "; ".join(report.get("problems", [])) or "no problems"),
        check("program", "The program in the C64's memory is this build", find.get("sameProgram"), str(find.get("sameProgram"))),
        check("tv", f"The game saw {'PAL' if pal else 'NTSC'}", begun.get("pal") is pal, str(begun.get("pal"))),
        check(
            "fire",
            "Fire starts a game",
            begun.get("state") in (1, 2) and by_id.get("ready", {}).get("met"),
            str(begun.get("state")),
        ),
        moved(first, seen("ready").get("x"), seen(first[0]).get("x")),
        moved(then, seen(first[0]).get("x"), seen(then[0]).get("x")),
        check(
            "pause",
            "RUN/STOP stops the game and lets it go on",
            seen("pause").get("state") == 6 and seen("resume").get("state") == 2,
            f"{seen('pause').get('state')}, {seen('resume').get('state')}",
        ),
        *(mind.checks() if mind else []),
        *(
            [
                check(
                    "score",
                    kind.WINS[0],
                    played.get("kills", 0) >= getattr(mind, "least", 1) and played.get("score", 0) > 0,
                    f"{played.get('kills')} {kind.WINS[1]}, {played.get('score')} points",
                )
            ]
            if hasattr(kind, "WINS")
            else []
        ),
        check("speed", f"About {want} pictures a second", abs(fps - want) <= want * 0.15, f"{fps}"),
    ]
    return {
        "kind": "emulator",
        "ok": all(c["ok"] for c in checks),
        "checks": checks,
        "screenshots": report.get("screenshots", []),
        "facts": {
            "core": report.get("core"),
            "player": report.get("version"),
            "browser": report.get("browser"),
            "pal": pal,
            "worst_raster_lines": played.get("worst"),
            "fps": fps,
            **({"trace": mind.trace} if mind else {}),
        },
    }
