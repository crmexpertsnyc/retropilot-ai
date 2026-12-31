"""A finished build as one web page: the program and a small player of our own that runs it.

The player holds no ROM and no code of an emulator, so the page may be put on any website. It knows what the engines of the
Game Studio use of a C64 and nothing more: other programs do not run in it."""

from __future__ import annotations

import base64
import json
import re
from html import escape
from pathlib import Path

from .formats import Files
from .logic import _CODES

PAGE = Path(__file__).with_name("webplayer.html")


def _codes() -> str:
    """The instructions of the processor for the page: number, way to find the value, and cycles of each."""
    by: dict[str, list[str]] = {}
    for code, (name, mode, _, cost) in sorted(_CODES.items()):
        by.setdefault(name, []).append(f"{code:02X}{mode}{cost}")
    return " ".join(f"{name}:{','.join(v)}" for name, v in by.items())


def page(title: str, author: str, prg: bytes, files: Files, port: int) -> str:
    save = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "game"
    credit = f"{author.title()} · Made with RetroPilot" if author else "Made with RetroPilot"
    game = {
        "title": title,
        "credit": credit,
        "save": save,
        "port": port,
        "prg": base64.b64encode(prg).decode(),
        "files": {name: base64.b64encode(data).decode() for name, data in files},
    }
    put = {
        "TITLE": escape(title),
        "CREDIT": escape(credit),
        "OPS": _codes(),
        "GAME": json.dumps(game).replace("<", "\\u003c"),
    }
    return re.sub(r"@([A-Z]+)@", lambda m: put[m[1]], PAGE.read_text(encoding="utf-8"))
