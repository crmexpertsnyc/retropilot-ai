"""The release package, and the quality gates in front of it. Nothing here publishes anything: it makes files, and says
what a person still has to do."""

from __future__ import annotations

import io
import json
import random
import zipfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from app.ultimate.streams import PALETTE

from . import assets
from .build import file_name, sha256
from .engines import choose
from .engines.space_shooter import HERE as ART
from .engines.space_shooter import PALETTES, levels
from .spec import GameSpec

STAMP = (2020, 1, 1, 0, 0, 0)  # one fixed time in the ZIP: the same content gives the same file


def gates(spec: GameSpec, build: dict[str, Any], project: dict[str, Any]) -> list[dict[str, Any]]:
    """What has to be true before a game may be called ready, and what shows it. ``by`` tells who can make it true."""
    tests = build.get("tests", {})
    logic, pal, ntsc = tests.get("logic") or {}, tests.get("emulator-pal") or {}, tests.get("emulator-ntsc") or {}
    plays = build.get("playtests", [])
    good = [p for p in plays if p["verdict"] == "good"]
    sure = {c["id"]: c["ok"] for t in (pal, ntsc) for c in t.get("checks", [])}

    def g(ident: str, label: str, ok: bool, by: str, seen: str = "") -> dict[str, Any]:
        return {"id": ident, "label": label, "ok": bool(ok), "by": by, "seen": seen}

    return [
        g("build", "Built twice with the same bytes", bool(build.get("ok")), "machine", build.get("sha256", "")[:16]),
        g("logic", "The rules work and every level is finite", logic.get("ok"), "machine"),
        g("emulator", "Starts in VICE on PAL and NTSC", pal.get("ok") and ntsc.get("ok"), "machine"),
        g(
            "controls",
            "Joystick, fire and pause work in VICE",
            all(sure.get(k) for k in ("fire", "left", "right", "pause")),
            "machine",
        ),
        g(
            "defects",
            "No serious defect is open",
            not any(p["serious"] for p in plays) and bool(plays),
            "person",
            f"{sum(p['serious'] for p in plays)} open",
        ),
        g(
            "assets",
            "All art and music has a known origin and license",
            bool(build.get("provenance", {}).get("assets")),
            "machine",
        ),
        g("playtest", "A person played it and found it good", bool(good), "person", f"{len(good)} of {len(plays)}"),
        g("name", "The title was checked for trademarks", project.get("nameChecked") == spec.title, "person", spec.title),
        g("approval", "A person approved this release", build.get("approved") is not None, "person"),
    ]


def compatibility(build: dict[str, Any], targets: list[dict[str, str]]) -> list[dict[str, str]]:
    """One line for each target. Built is not tested, started is not played."""
    tests = build.get("tests", {})
    out = []
    for t in targets:
        state, seen = "not tested", ""
        if t["id"].startswith("vice-"):
            r = tests.get("emulator-" + t["id"][5:])
            if r:
                state, seen = ("emulator validated", r.get("at", "")) if r["ok"] else ("failed", r.get("at", ""))
        else:
            runs = [h for h in build.get("hardware", []) if not h["simulated"]]
            if runs:  # the last start counts, good or bad
                state, seen = "hardware validated" if runs[-1]["verified"] else "failed", runs[-1]["at"]
        plays = [p for p in build.get("playtests", []) if p["target"] == t["id"] and p["verdict"] == "good"]
        if plays and state != "failed":
            state, seen = "human playtested", plays[-1]["at"]
        out.append({**t, "state": state, "at": seen})
    return out


# ------------------------------------------------------------------ pictures
def cover(spec: GameSpec, width: int = 630, height: int = 500) -> bytes:
    """Cover art from the game's own sprites and title. 630 x 500 is the size itch.io asks for."""
    _, dark, light, ship, kinds, bosses, logo = PALETTES[spec.palette]
    img = Image.new("RGB", (width, height), (4, 4, 12))
    d = ImageDraw.Draw(img)
    rng = random.Random(spec.title)
    for _ in range(150):
        x, y, s = rng.randrange(width), rng.randrange(height), rng.choice((1, 1, 2, 3))
        d.rectangle((x, y, x + s, y + s), fill=PALETTE[rng.choice((11, 12, 15, 1))])
    art = assets.read_art(ART / "art.txt")

    def sprite(name: str, x: int, y: int, scale: int, color: int) -> None:
        for r, half in enumerate(art[name]):
            for c, dot in enumerate(half + half[::-1]):
                if dot != ".":
                    at = (x + c * 2 * scale, y + r * scale)
                    d.rectangle(
                        (*at, at[0] + 2 * scale - 1, at[1] + scale - 1), fill=PALETTE[{"1": dark, "2": color, "3": light}[dot]]
                    )

    sprite("bossA", 195, 150, 5, bosses[0])
    for x, y, name, color in ((60, 190, "drifter0", kinds[0]), (490, 170, "weaver0", kinds[1]), (90, 330, "hunter0", kinds[2])):
        sprite(name, x, y, 4, color)
    sprite("ship0", 278, 395, 4, ship)
    bits, left, top = assets.logo(spec.title), (width - 512) // 2, 26
    for cy in range(4):
        for cx in range(32):
            for r in range(8):
                b = bits[(cy * 32 + cx) * 8 + r]
                for n in range(8):
                    if b >> (7 - n) & 1:
                        x, y = left + (cx * 8 + n) * 2, top + (cy * 8 + r) * 3
                        d.rectangle((x + 3, y + 3, x + 4, y + 5), fill=PALETTE[0])
                        d.rectangle((x, y, x + 1, y + 2), fill=PALETTE[logo[cy]])
    out = io.BytesIO()
    img.save(out, "PNG", optimize=True)
    return out.getvalue()


# ------------------------------------------------------------------ texts
def manual(spec: GameSpec) -> str:
    extra = " Every 10,000 points give you one more." if spec.extra_life else ""
    lv = levels(spec)
    boss = [i + 1 for i, x in enumerate(lv) if x["boss"]]
    power = {
        "weapon": "**W** makes your weapon stronger: one, two, then three shots.",
        "shield": "**S** is a shield. It takes one hit.",
        "ship": "**L** is an extra ship.",
        "bomb": "**B** destroys everything on the screen except a boss.",
    }
    end = f"A boss waits at the end of level {', '.join(map(str, boss))}." if boss else "There is no boss."
    score = "The high score is kept until you switch the computer off."
    if "d64" in spec.formats:
        score = (
            "Started from its disk, the game saves a new high score there: leave the disk in the drive and do not switch off "
            "while SAVING is on the screen. A write-protected disk stays as it is. Started as a program file, the high score "
            "is kept until you switch the computer off."
        )
    return f"""# {spec.title}

{spec.tagline.capitalize()}.

## Start

You need a Commodore 64 (PAL or NTSC), a compatible computer or an emulator, and a joystick in port {spec.joystick_port}.

- Disk: `LOAD"*",8,1`, then `RUN`.
- Program file: load it, then `RUN`. On an Ultimate choose "Run".

## Play

- Move with the joystick and hold fire to shoot.
- RUN/STOP stops the game. Fire or RUN/STOP goes on.
- You have {spec.lives} {"ship" if spec.lives == 1 else "ships"}.{extra}
- There are {spec.levels} levels. {end}

| Enemy | Points | What it does |
|---|---|---|
| Drifter | 50 | Comes down slowly |
| Weaver | 100 | Swings far to both sides |
| Hunter | 200 | Fast, and comes for you |
| Bruiser | 300 | Takes several hits |
| Boss | 5,000 | Has a bar that shows its strength |

{"## Things to catch" if spec.power_ups else ""}

{chr(10).join("- " + power[p] for p in spec.power_ups)}

{score}
"""


def listing(spec: GameSpec, good: list[dict[str, str]]) -> str:
    tested = [f"- {t['name']}: {t['state']}" for t in good]
    formats = " and ".join(f.upper() for f in spec.formats)
    kinds = f"{spec.levels} levels, {spec.bosses} {'boss' if spec.bosses == 1 else 'bosses'}"
    more = (", things to catch" if spec.power_ups else "") + (" and SID music" if spec.music else "")
    return f"""# Page for itch.io: {spec.title}

A draft to copy by hand. Nothing was uploaded.

- **Title:** {spec.title.title()}
- **Short text:** {spec.tagline.capitalize()}. A new space shooter for the Commodore 64.
- **Kind:** Game, downloadable. **Platforms:** none of the listed ones; it is a C64 program ({formats}).
- **Tags:** commodore-64, shoot-em-up, retro, 8-bit, space, arcade, homebrew
- **Price:** decide before you publish.
- **Cover:** `cover.png` (630 x 500). **Pictures:** the files in `screenshots`.
- **Use of generative AI:** answer the question on the page truthfully. The design, art, music and code come from RetroPilot's
  engine and rules, which were written with the help of an AI.

## Text

{spec.title.title()} is a new game for a classic computer: {kinds}{more}. It runs on PAL and NTSC machines.

You need a Commodore 64 or an emulator, and a joystick in port {spec.joystick_port}. No emulator and no system ROM is included.

Tested so far:

{chr(10).join(tested) or "- nothing yet"}

## Upload, when you decide to

1. Make the page on itch.io and leave it as a draft.
2. Upload the ZIP there, or use itch.io's own tool butler:
   `butler push <this folder> <your name>/{file_name(spec.title)}:c64 --userversion <version>`
3. Look at the page yourself before you make it public.
"""


def package(
    spec: GameSpec,
    files: dict[str, bytes],
    build: dict[str, Any],
    project: dict[str, Any],
    targets: list[dict[str, str]],
    version: str,
    draft: bool,
    with_source: bool = True,
) -> tuple[str, bytes, dict[str, str]]:
    """(file name, ZIP, checksums). ``files``: game.prg, game.d64, source.asm and screenshots/*.png of this build."""
    name, table, checks = file_name(spec.title), compatibility(build, targets), gates(spec, build, project)
    engine = choose(spec.platform, spec.genre)
    lines = "\n".join(f"| {t['name']} | {t['state']} | {t['at'][:10]} |" for t in table)
    todo = [f"- {g['label']}" for g in checks if not g["ok"]]
    content: dict[str, bytes] = {f"{name}.prg": files["game.prg"]}
    if "game.d64" in files:
        content[f"{name}.d64"] = files["game.d64"]
    if with_source:
        content["source/game.asm"] = files["source.asm"]
        content["source/design.json"] = json.dumps(spec.model_dump(), indent=1).encode()
    for k, v in files.items():
        if k.startswith("screenshots/"):
            content[k] = v
    content["cover.png"] = cover(spec)
    draft_note = " (draft, not for release)" if draft else ""
    texts = {
        "README.md": f"# {spec.title}\n\nVersion {version}{draft_note}. By {spec.author.title()}.\n\n"
        f"Read MANUAL.md to play and COMPATIBILITY.md for what was tested.\n",
        "MANUAL.md": manual(spec),
        "RELEASE-NOTES.md": f"# {spec.title} {version}\n\nDesign version {build['version']}, build {build['id']}.\n",
        "COMPATIBILITY.md": "# What was tested\n\nBuilt is not tested, and started is not played. Each line says how far "
        f"this exact file came.\n\n| Target | State | When |\n|---|---|---|\n{lines}\n"
        + (f"\nStill open before a release:\n\n{chr(10).join(todo)}\n" if todo else ""),
        "LICENSES.md": f"# Licenses\n\nThe engine ({engine.info['name']} {engine.version}) is MIT licensed; its notice is below. "
        "The design and the title belong to the maker of this game.\n\n"
        + "\n".join(f"- {a['what']}: {a['origin']} ({a['license']})" for a in build["provenance"]["assets"])
        + "\n\nNo ROM, no emulator and no part of another game is included.\n\n"
        + (Path(__file__).with_name("ENGINE-LICENSE.txt").read_text(encoding="utf-8")),
        "store/LISTING.md": listing(spec, table),
        "PROVENANCE.json": json.dumps(build["provenance"], indent=1, sort_keys=True),
    }
    content |= {k: v.encode() for k, v in texts.items()}
    sums = {k: sha256(v) for k, v in sorted(content.items())}
    content["SHA256SUMS"] = "".join(f"{h}  {k}\n" for k, h in sums.items()).encode()
    out = io.BytesIO()
    folder = f"{name}-{version}{'-draft' if draft else ''}"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for k in sorted(content):
            info = zipfile.ZipInfo(f"{folder}/{k}", STAMP)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, content[k])
    return f"{folder}.zip", out.getvalue(), sums
