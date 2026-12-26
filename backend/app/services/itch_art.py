"""Cover pictures from itch.io, for games whose page there is known.

Known pages: the one a download came from, and the games in What's new, the Game Store and the Amiga list. itch.io's own
search is closed to programs, so a title that is in none of these can't be looked up. One picture is read, once, and kept
in DATA_DIR/art. itch.io's robots.txt allows game pages and feeds.
"""

from __future__ import annotations

import asyncio
import hashlib
import html
import io
import logging
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from sqlalchemy import or_, select

from app.library.titles import loose_key
from app.models.db import NewsItem

log = logging.getLogger("c64.itch-art")
MAX_BYTES, MAX_PIXELS, SIZE = 8 * 1024 * 1024, 40_000_000, (900, 900)
PAGE = re.compile(r"^https://[a-z0-9-]+\.itch\.io/[a-z0-9_-]+/?$", re.I)
UA = {"User-Agent": "C64UltimateAIConsole/1.0 (+cover art)"}


def _page(url: str | None) -> str | None:
    url = (url or "").split("?")[0].split("#")[0].rstrip("/")
    return url.lower() if PAGE.match(url) else None


def _is_picture(url: str | None) -> bool:
    u = urlparse(url or "")
    return u.scheme == "https" and (u.hostname or "").endswith((".itch.zone", ".itch.io"))


def page_picture(page: str) -> str | None:
    """The cover a game page names for itself (og:image)."""
    for tag in re.findall(r"<meta\b[^>]*>", page):
        if re.search(r'property="og:image"', tag) and (m := re.search(r'content="([^"]+)"', tag)):
            url = html.unescape(m[1])
            return url if _is_picture(url) else None
    return None


def to_png(data: bytes) -> bytes:
    from PIL import Image
    with Image.open(io.BytesIO(data)) as im:
        if im.width * im.height > MAX_PIXELS or im.width < 32 or im.height < 32:
            raise ValueError("not a usable picture")
        im.seek(0)
        out = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
        out.thumbnail(SIZE)
        buf = io.BytesIO()
        out.save(buf, "PNG", optimize=True)
        return buf.getvalue()


class ItchArt:
    transport: httpx.AsyncBaseTransport | None = None

    def __init__(self, container):  # noqa: ANN001
        self.c = container

    def _known(self) -> list[dict[str, Any]]:
        """Every itch.io game the app has heard of: {page, title, image, platform, gameId}."""
        with self.c.sf() as s:
            out = [{"page": _page(n.url), "title": n.title, "image": n.image, "gameId": n.game_id,
                    "platform": "amiga" if n.category == "amiga" else "c64"}
                   for n in s.scalars(select(NewsItem).where(or_(NewsItem.url.like("https://%.itch.io/%"))))]
        for svc, items in ((getattr(self.c, "game_store", None), lambda x: x.data["items"]),
                           (getattr(self.c, "amiga_games", None), lambda x: x.data["items"])):
            for i in items(svc) if svc else ():
                out.append({"page": _page(i["url"]), "title": i["title"], "image": i.get("image"), "gameId": None,
                            "platform": i.get("platform") or "c64"})
        return [k for k in out if k["page"]]

    async def linked(self, game_id: int, extra: dict[str, Any]) -> Path | None:
        """The cover of the very page this game came from."""
        known = await asyncio.to_thread(self._known)
        got = extra.get("import") or {}
        page = _page(got.get("url")) or next((k["page"] for k in known if k["gameId"] == game_id), None)
        if not page:
            return None
        image = next((k["image"] for k in known if k["page"] == page and _is_picture(k["image"])), None)
        return await self._fetch(image or await self._from_page(page))

    async def by_title(self, names: list[str], platform: str) -> Path | None:
        """The cover of a game with exactly this title and for this computer. Two different games: neither."""
        keys = {k for n in names if len(k := loose_key(n)) > 2}
        found = {k["page"]: k["image"] for k in await asyncio.to_thread(self._known)
                 if k["platform"] in (platform, "both") and _is_picture(k["image"]) and loose_key(k["title"]) in keys}
        return await self._fetch(next(iter(found.values()))) if len(found) == 1 else None

    async def _get(self, url: str) -> bytes | None:
        if self.c.rest.resting("itch"):
            return None
        try:
            async with httpx.AsyncClient(timeout=25, headers=UA, transport=self.transport) as client, \
                    client.stream("GET", url) as r:
                if self.c.rest.refused("itch", r) or r.status_code != 200:
                    return None
                data = bytearray()
                async for part in r.aiter_bytes():
                    data += part
                    if len(data) > MAX_BYTES:
                        return None
                return bytes(data)
        except httpx.HTTPError as exc:
            log.info("itch.io could not be read: %s", type(exc).__name__)
            return None

    async def _from_page(self, page: str) -> str | None:
        data = await self._get(page)
        return page_picture(data.decode("utf-8", "replace")) if data else None

    async def _fetch(self, url: str | None) -> Path | None:
        if not _is_picture(url):
            return None
        target = self.c.boxart.folder / f"itch-{hashlib.sha256(url.encode()).hexdigest()[:20]}.png"
        if target.exists():
            return target
        data = await self._get(url)
        if not data:
            return None
        try:
            target.write_bytes(await asyncio.to_thread(to_png, data))
        except Exception as exc:  # noqa: BLE001 - damaged pictures fail in many ways
            log.info("a picture from itch.io can't be used: %s", exc)
            target.unlink(missing_ok=True)
            return None
        return target
