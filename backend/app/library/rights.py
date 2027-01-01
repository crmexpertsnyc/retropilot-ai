"""What a person may do with a title: Owned by me, Freeware/licensed, Buy, or Link only.

A title without its own tag gets one from where its file came from. Files a person added are theirs; a file from an online
archive has unknown rights, and unknown means "Link only". "Freeware/licensed" always needs proof: never by default.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from urllib.parse import urlparse

from sqlalchemy import case, func

from app.models.db import Game

Rights = Literal["owned", "freeware", "buy", "link"]
Platform = Literal["c64", "amiga"]
LABELS = {"owned": "Owned by me", "freeware": "Freeware/licensed", "buy": "Buy", "link": "Link only"}
# Files a person put here: dropped in, from their folders or stick, made in the Studio, or downloaded by hand at itch.io.
OWN = ("upload", "folder", "storage", "studio", "itch")


def rights_of(extra: dict[str, Any] | None) -> dict[str, Any]:
    extra = extra or {}
    mine = extra.get("rights") or {}
    if mine.get("tag") in LABELS:
        return {"tag": mine["tag"], "label": LABELS[mine["tag"]], "why": mine.get("why"), "proof": mine.get("proof"),
                "auto": not mine.get("mine")}
    source = (extra.get("import") or {}).get("source")
    if extra.get("assembly64") or (source and source not in OWN):
        tag, why = "link", "It came from an online archive. Who may share it is not known."
    elif source == "itch":
        tag, why = "owned", "You downloaded it yourself from its page on itch.io."
    else:
        tag, why = "owned", "You added this file yourself."
    return {"tag": tag, "label": LABELS[tag], "why": why, "proof": None, "auto": True}


def condition(tag: Rights):  # noqa: ANN201
    """The same rule as ``rights_of``, for the library search."""
    def at(path: str):  # noqa: ANN202
        return func.json_extract(Game.extra, path)
    source = at("$.import.source")
    default = case((at("$.assembly64").is_not(None), "link"), (source.is_(None) | source.in_(OWN), "owned"), else_="link")
    mine = at("$.rights.tag")
    return case((mine.in_(tuple(LABELS)), mine), else_=default) == tag


def tagged(tag: Rights, proof: dict[str, Any] | None = None, why: str | None = None) -> dict[str, Any]:
    """A tag to keep with a title. Freeware without proof is refused."""
    if tag not in LABELS:
        raise ValueError("Unknown rights tag.")
    url, words = (proof or {}).get("url"), str((proof or {}).get("quote") or "").strip()
    if url and (urlparse(str(url)).scheme not in ("http", "https") or not urlparse(str(url)).hostname):
        raise ValueError("The proof needs a web address that starts with https://")
    if tag == "freeware" and not (url and words):
        raise ValueError("Freeware/licensed needs proof: the page with the permission or licence, and what it says.")
    out: dict[str, Any] = {"tag": tag, "why": why}
    if url or words:
        out["proof"] = {**(proof or {}), "url": url, "quote": words[:500], "checked": datetime.now(UTC).date().isoformat()}
    return out
