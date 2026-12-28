"""Reading a wish in words: what every kind of game has in common."""

from __future__ import annotations

import re

from ... import assets


def fits(text: str, size: int) -> str:
    text = " ".join(assets.clean(text.replace("—", " ").replace("–", " ")).split()).strip(" -:.,")
    return text if len(text) <= size else ""


def plain(text: str) -> str:
    return re.sub(r"[*_`]+", "", text)


def sections_of(text: str) -> list[tuple[int, str, str]]:
    """Headings of a long text (depth, heading, what stands below it)."""
    parts = re.split(r"(?m)^(#{1,6})[ \t]+(.+)$", text)
    return [(len(parts[i]), parts[i + 1].strip(), parts[i + 2]) for i in range(1, len(parts), 3)]


def title_of(text: str) -> tuple[str, str]:
    """(title, the same without a limit)."""
    found = (
        re.search(r"(?mi)^#*\s*(?:project|title|game|name of the game)\s*:\s*(.+)$", text)
        or re.search(r"(?:called|named|titled|title is)\s+[\"“”'‘]([^\"“”\n]+?)[\"“”'’](?=[\s,.;!?]|$)", text, re.I)
        or re.search(r"(?:called|named|titled|title is)\s+((?:[A-Z0-9][\w'-]*[ ]?){1,4})", text)
        or re.search(r"[\"“]([^\"“”\n]{2,40})[\"”]", text)
    )
    if not found:
        return "", ""
    full = " ".join(assets.clean(found[1]).split()).strip(" -:.,")
    if len(full) <= 21:
        return full, full
    short = "".join(w[0] for w in full.split() if w[0].isalnum())
    return (f"{short}: THE GAME" if 2 <= len(short) <= 11 else full[:21].rsplit(" ", 1)[0]), full


def level_names(text: str, most: int) -> dict[int, str]:
    found = re.findall(r"(?mi)^#*\s*(?:level|stage|day|quarter|world)\s+(\d{1,2})\s*[:.–—-]\s*(.+)$", text)
    return {int(n): fits(name, 24) or fits(name, 60)[:24].rsplit(" ", 1)[0] for n, name in found if 1 <= int(n) <= most}
