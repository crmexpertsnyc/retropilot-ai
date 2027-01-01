#!/usr/bin/env python3
"""Makes the previews of the Game Studio's kinds of games, in ``frontend/public/previews``.

    PYTHONPATH=backend python scripts/make_previews.py [engine ...] [--sheet FOLDER]

Every demo is a finished example of that engine, played by the studio's own test player in the studio's own C64 for web pages.
Kept is the state of that machine at one moment and the joystick from there on: the page plays it again, no video is needed.
Run it again when an engine, an example or ``webplayer.html`` changes. Needs Node.js and Pillow."""

from __future__ import annotations

import argparse
import json
import re
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from app.gamestudio import web
from app.gamestudio.build import build
from app.gamestudio.engines import ENGINES, load
from app.gamestudio.engines.adventure import pilot as adventure
from app.gamestudio.logic import FIRE, telemetry

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend" / "public" / "previews"
WIDE, HIGH = 352, 216
# engine: (example, pictures to play, first picture of the demo, how many, card, screenshot)
SCENES: dict[str, tuple[str, int, int, int, int, int]] = {
    "c64-space-shooter": ("c64-space-shooter", 8480, 7980, 480, 8400, 7860),
    "c64-adventure": ("c64-adventure", 1260, 155, 500, 345, 1200),
    "c64-platformer": ("c64-platformer", 2400, 400, 440, 480, 2340),
    "c64-puzzle": ("c64-puzzle", 1600, 620, 450, 660, 1560),
    "c64-maze-shooter": ("c64-maze-shooter", 1500, 330, 450, 480, 1380),
    "c64-racing": ("c64-racing", 2100, 270, 450, 540, 2040),
    "c64-service-lanes": ("c64-service-lanes", 2200, 600, 450, 660, 2160),
}
# what the adventure shows: talk to somebody, ask, take what they speak of, and go on with it
STORY = [
    ("talk", "guard", ""),
    ("say", 0, ""),
    ("take", "pass", ""),
    ("use", "pass", "door"),
    ("walk", "door", ""),
    ("open", "cabinet", ""),
]
READ = 45  # steps a text stays, so that one can read it


def player_js() -> str:
    """The machine of ``webplayer.html`` as a module, so that both are always the same."""
    core = re.search(r'<script id="core">\n(.*?)</script>', web.PAGE.read_text(encoding="utf-8"), re.S)
    assert core
    body = core[1].replace("@OPS@", web._codes()).replace("function C64(", "export function C64(", 1)
    note = "// Made by scripts/make_previews.py from backend/app/gamestudio/webplayer.html: change it there."
    return f"{note}\n/* eslint-disable */\n{body}"


class Enough(Exception):
    pass


class Recorder:
    """Looks like ``logic.Machine`` to the test players, and is the machine for web pages."""

    def __init__(self, player: Path, prg: bytes, symbols: dict[str, int], port: int, most: int, at: set[int]):
        self.symbols, self.memory, self.used, self.pal = symbols, bytearray(65536), [0], True
        self.joystick, self.sticks, self.most, self.at = 0, [], most, at
        self.states: dict[int, bytes] = {}
        self.pictures: dict[int, bytes] = {}
        self.line = symbols.get("frameline", 251)
        with tempfile.NamedTemporaryFile(suffix=".prg", delete=False) as f:
            f.write(prg)
        self.file = Path(f.name)
        args = ["node", str(ROOT / "scripts/preview-machine.mjs"), str(player), f.name, str(port), str(self.line)]
        self.node = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def _ask(self, what: str, size: int) -> bytes:
        assert self.node.stdin and self.node.stdout
        self.node.stdin.write(what.encode() + b"\n")
        self.node.stdin.flush()
        got = self.node.stdout.read(size)
        if len(got) != size:
            raise RuntimeError("The machine stopped.")
        return got

    def frame(self, joystick: int = 0) -> Any:
        n = len(self.sticks)
        if n >= self.most:
            raise Enough
        if n in self.at:
            assert self.node.stdout
            head = self._ask("s", 4)
            info = self.node.stdout.read(struct.unpack("<I", head)[0])
            self.states[n] = info + b"\n" + self.node.stdout.read(65536 + 4096)
        self.joystick = joystick
        self.memory[:] = self._ask(f"f{joystick}", 65536)
        self.sticks.append(joystick)
        self.used.append(0)
        if n in self.at or n % 30 == 0:
            self.pictures[n] = self._ask("p", WIDE * HIGH * 4)
        return telemetry(self.memory[0x340:0x358])

    def close(self) -> None:
        assert self.node.stdin and self.node.stdout
        self.node.stdin.close()
        self.node.wait()
        self.node.stdout.close()
        self.file.unlink()


class Reader(adventure.Player):
    """The test player of the adventures, but it leaves the texts there for a while."""

    def plan(self, m: bytes | bytearray, symbols: dict[str, int] | None = None) -> list[int]:
        sticks = super().plan(m, symbols)
        return [0] * READ + sticks if m[self.y["state"]] == 2 and m[self.y["mode"]] == adventure.MTEXT else sticks


def play(m: Recorder, kind: Any, spec: Any) -> None:
    """From the title into the game, and on until there is enough."""
    for stick in (*[0] * 60, *[FIRE] * 4, *[0] * 6):
        m.frame(stick)
    if hasattr(kind, "pilot"):
        while True:
            t = telemetry(m.memory[0x340:0x358])
            m.frame(kind.pilot(m) if t and t.state in ("play", "bonus") else 0)
    who = kind.player(spec, m.symbols, True) if spec.genre != "point-and-click-adventure" else Reader(spec, m.symbols, STORY)
    if spec.genre in ("racing", "puzzle", "first-person-shooter"):
        kind.run(m, who, 99)
    else:
        kind.run(m, who)
        if who.wrong:
            raise RuntimeError("; ".join(who.wrong))
    while True:
        m.frame(0)


def picture(data: bytes) -> Any:
    from PIL import Image

    return Image.frombytes("RGBA", (WIDE, HIGH), data).convert("RGB")


def make(ident: str, player: Path, sheet: Path | None) -> None:
    example, most, start, long, card, shot = SCENES[ident]
    engine = ENGINES[ident]
    spec = load(engine.examples[example])
    built = build(spec)
    m = Recorder(player, built.prg, built.symbols, getattr(spec, "joystick_port", 2), most, {start, card, shot})
    try:
        play(m, engine.studio, spec)
    except Enough:
        pass
    finally:
        m.close()
    info = json.loads(m.states[start].split(b"\n", 1)[0])
    rest = m.states[start].split(b"\n", 1)[1]
    info |= {"title": spec.title, "engine": engine.version, "port": getattr(spec, "joystick_port", 2)}
    info |= {"end": m.line, "pictures": long}
    head = json.dumps(info, separators=(",", ":")).encode()
    (OUT / f"{ident}.bin").write_bytes(head + b"\n" + rest + bytes(m.sticks[start : start + long]))
    from PIL import Image

    for name, n in (("", card), ("-2", shot)):
        picture(m.pictures[n]).quantize(16, dither=Image.Dither.NONE).save(OUT / f"{ident}{name}.png", optimize=True)
    if sheet:
        many = sorted(n for n in m.pictures if n % 30 == 0)
        wide = 10
        out = Image.new("RGB", (wide * 176, (len(many) + wide - 1) // wide * 108))
        for i, n in enumerate(many):
            out.paste(picture(m.pictures[n]).resize((176, 108)), (i % wide * 176, i // wide * 108))
        out.save(sheet / f"{ident}.png")


def main() -> None:
    ask = argparse.ArgumentParser()
    ask.add_argument("engines", nargs="*", default=list(ENGINES))
    ask.add_argument("--sheet", type=Path, help="a folder for a picture of each second, to choose the scenes")
    got = ask.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    player = OUT / "player.js"
    player.write_text(player_js(), encoding="utf-8")
    module = Path(tempfile.mkdtemp()) / "player.mjs"
    module.write_text(player_js(), encoding="utf-8")
    for ident in got.engines or ENGINES:
        make(ident, module, got.sheet)
        print(ident)


if __name__ == "__main__":
    main()
