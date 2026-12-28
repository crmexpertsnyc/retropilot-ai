"""Runs a build in a real emulator core (VICE x64sc) and keeps the evidence: pictures, what the game reported from the
C64's memory, and what was measured. It needs Node.js, Playwright and Chromium, so it is for the studio's own computer;
everybody else plays the build in Browser Play, which uses the same core."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any

from .build import Build
from .checks import check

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


def _steps() -> list[dict[str, Any]]:
    return [
        {"do": "find", "ms": 25000},
        {"do": "hold", "keys": [], "ms": 500},
        {"do": "shot", "name": "title"},
        {"do": "hold", "keys": ["fire"], "ms": 140},
        {"do": "hold", "keys": [], "ms": 200, "id": "begun"},
        {"do": "until", "is": {"state": 2}, "ms": 6000, "id": "ready"},
        {"do": "hold", "keys": ["left"], "ms": 500, "id": "left"},
        {"do": "hold", "keys": ["right"], "ms": 500, "id": "right"},
        {"do": "hold", "keys": [], "ms": 80},
        {"do": "stopkey", "id": "pause"},
        {"do": "stopkey", "id": "resume"},
        {"do": "play", "ms": 9000, "least": {"kills": 2}},
        {"do": "shot", "name": "play-1"},
        {"do": "play", "ms": 6000, "least": {"kills": 7}, "id": "played"},
        {"do": "shot", "name": "play-2"},
    ]


async def run(build: Build, out: Path, *, pal: bool = True, port: int = 2, player: Path = PLAYER) -> dict[str, Any]:
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        prg = Path(tmp) / "game.prg"
        prg.write_bytes(build.prg)
        job = {
            "prg": str(prg),
            "player": str(player),
            "out": str(out),
            "pal": pal,
            "port": port,
            "steps": _steps(),
            "seconds": SECONDS - 15,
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
            stdout=asyncio.subprocess.DEVNULL,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            _, err = await asyncio.wait_for(proc.communicate(), SECONDS + 15)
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
    return judge(report, pal)


def _failed(why: str) -> dict[str, Any]:
    return {
        "kind": "emulator",
        "ok": False,
        "checks": [check("run", "The emulator ran", False, why)],
        "screenshots": [],
        "facts": {},
    }


def judge(report: dict[str, Any], pal: bool) -> dict[str, Any]:
    """The pass marks, apart from the run, so they can be tested without a browser."""
    steps = report.get("steps", [])
    by_id = {s.get("id") or s["do"]: s for s in steps}

    def seen(name: str) -> dict[str, Any]:
        return by_id.get(name, {}).get("telemetry") or {}

    find, begun, left, right, played = by_id.get("find", {}), seen("begun"), seen("left"), seen("right"), seen("played")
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
        check(
            "left",
            "The joystick moves the ship left",
            left.get("x", 999) < seen("ready").get("x", 0),
            f"{seen('ready').get('x')} to {left.get('x')}",
        ),
        check(
            "right",
            "The joystick moves the ship right",
            right.get("x", 0) > left.get("x", 999),
            f"{left.get('x')} to {right.get('x')}",
        ),
        check(
            "pause",
            "RUN/STOP stops the game and lets it go on",
            seen("pause").get("state") == 6 and seen("resume").get("state") == 2,
            f"{seen('pause').get('state')}, {seen('resume').get('state')}",
        ),
        check(
            "score",
            "Shots hit enemies and give points",
            played.get("kills", 0) >= 1 and played.get("score", 0) > 0,
            f"{played.get('kills')} hits, {played.get('score')} points",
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
        },
    }
