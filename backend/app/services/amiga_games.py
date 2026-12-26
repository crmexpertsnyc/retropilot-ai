"""Amiga games to add to the library: Games Coffer, itch.io's Amiga feeds and the shops of the Game Store.

* Games Coffer (gamescoffer.co.uk) publishes the letters in which rights holders allow their games there. The list in
  ``app/data/games_coffer.json`` was read by a person's request, not crawled. Only a title that such a letter covers can be
  added with one click. Before each download the letter is read again; without it nothing is downloaded. Its text is kept in
  ``DATA_DIR/rights`` as the proof.
* itch.io: its feeds (allowed by its robots.txt). Its download addresses are closed to programs, so a person clicks there
  and ``pickup`` adds the file. A price of zero says nothing about rights: those are "Link only".
* Shops: what the Game Store found for the Amiga, to buy.

No AI or agent can start a download here.
"""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import logging
import re
import zipfile
from datetime import UTC, datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
from sqlalchemy import select

from app.library.rights import LABELS, tagged
from app.library.titles import loose_key
from app.models.db import Game

from .catalog import MAX_TOTAL_BYTES
from .game_store import _iso, _number, _plain
from .news import AMIGA_WORDS, _parse

log = logging.getLogger("c64.amiga-games")
LIST = Path(__file__).resolve().parent.parent / "data" / "games_coffer.json"
HOSTS = ("gamescoffer.co.uk", "www.gamescoffer.co.uk")
UA = {"User-Agent": "C64UltimateAIConsole/1.0 (+amiga games)"}
FEEDS = tuple(f"https://itch.io/games/{p}" for p in (
    "newest/tag-amiga.xml", "newest/tag-amiga.xml?page=2", "new-and-popular/tag-amiga.xml", "top-rated/tag-amiga.xml",
    "free/tag-amiga.xml", "store/tag-amiga.xml"))
GAP, FRESH, KEEP = 2.0, timedelta(hours=20), 600
SOURCES = {"coffer": "Games Coffer", "itch": "itch.io", "shops": "Shops"}


class AmigaGamesError(Exception):
    """Something a person can read."""


def _id(url: str) -> str:
    return hashlib.sha1(url.encode()).hexdigest()[:12]


def _flat(text: str) -> str:
    """A letter without line breaks and quote marks of e-mail programs, to find a sentence in it."""
    return re.sub(r"\s+", " ", re.sub(r"(?m)^[>\s]+", " ", text)).strip().lower()


def parse_feed(xml: str) -> list[dict[str, Any]]:
    """Games that their maker tagged Amiga. One made for other computers only, with no word of an Amiga, is left out."""
    out = []
    for it in _parse(xml).iter("item"):
        def tag(name: str, it=it) -> str:  # noqa: ANN001
            return (it.findtext(name) or "").strip()
        url, title = tag("link"), _plain(tag("plainTitle") or tag("title"), 200)
        text, others = _plain(tag("description")), it.find("platforms")
        if not re.match(r"https://[a-z0-9-]+\.itch\.io/", url) or not title:
            continue
        if others is not None and len(others) and not AMIGA_WORDS.search(f"{title} {text}"):
            continue
        price, image = _number(tag("price")) or None, tag("imageurl")
        out.append({"id": _id(url), "source": "itch", "title": title, "url": url, "platform": "amiga",
                    "image": image if image.startswith("https://") else None, "price": price,
                    "currency": tag("currency") or "USD" if price else None, "text": text, "year": None,
                    "maker": (urlparse(url).hostname or "").split(".")[0].replace("-", " ").title(),
                    "published": _iso(tag("pubDate"))})
    return out


@lru_cache(maxsize=1)
def coffer() -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """(the letters, the games) of the list that comes with the app."""
    d, games = json.loads(LIST.read_text(encoding="utf-8")), {}
    for g in d["games"]:
        url = f"{d['site']}/configtest.php?gd={g['id']}"
        games[_id(url)] = {"id": _id(url), "slug": g["id"], "source": "coffer", "title": g["title"], "url": url,
                           "image": f"{d['site']}/{g['image']}", "platform": "amiga", "price": None, "currency": None,
                           "text": "", "year": g["year"], "maker": g["holder"], "published": None, "letter": g.get("letter")}
    return {k: {**v, "url": f"{d['site']}/permissions/{k}.txt"} for k, v in d["letters"].items()}, games


def rights_for(item: dict[str, Any], letters: dict[str, Any]) -> dict[str, Any]:
    if item["source"] == "coffer" and (letter := letters.get(item.get("letter") or "")):
        return {"tag": "freeware", "why": f"{letter['holder']} allowed it to be offered for free at Games Coffer.",
                "proof": {"url": letter["url"], "quote": letter["quote"], "holder": letter["holder"]}}
    if item["source"] == "coffer":
        return {"tag": "link", "why": "No letter that clearly covers this title was found, or another publisher is involved."}
    if item.get("price"):
        return {"tag": "buy", "why": "The maker or publisher sells it."}
    return {"tag": "link", "why": "Free at the maker's page, which is the place to get it. No licence was checked."}


class AmigaGames:
    transport: httpx.AsyncBaseTransport | None = None

    def __init__(self, container):  # noqa: ANN001
        self.c = container
        self.gap = GAP
        self._data: dict[str, Any] | None = None
        self._lock = asyncio.Lock()
        self._adding = asyncio.Lock()
        self._task: asyncio.Task | None = None

    # ------------------------------------------------------------ what itch.io's feeds said, kept over a restart
    @property
    def _file(self) -> Path:
        return self.c.config.settings.data_path / "amiga_games.json"

    @property
    def data(self) -> dict[str, Any]:
        if self._data is None:
            try:
                d = json.loads(self._file.read_text(encoding="utf-8"))
                self._data = {"items": list(d["items"]), "checkedAt": d.get("checkedAt"), "error": d.get("error")}
            except (OSError, ValueError, KeyError, TypeError):
                self._data = {"items": [], "checkedAt": None, "error": None}
        return self._data

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(timeout=30, headers=UA, transport=self.transport)

    async def refresh(self) -> dict[str, Any]:
        """Read itch.io's Amiga feeds, one after the other. What was known stays known."""
        async with self._lock:
            if self.c.rest.resting("itch"):
                self.data["error"] = "itch.io asked for a pause. The list is read again later."
                return self.data
            fresh: dict[str, dict[str, Any]] = {}
            error = None
            async with self._client() as client:
                for n, url in enumerate(FEEDS):
                    if n:
                        await asyncio.sleep(self.gap)
                    try:
                        r = await client.get(url)
                        if self.c.rest.refused("itch", r):
                            error = "itch.io asked for a pause. The list is read again later."
                            break
                        r.raise_for_status()
                        for i in parse_feed(r.text):
                            fresh.setdefault(i["id"], i)
                    except Exception as exc:  # noqa: BLE001 - one feed that fails must not end the rest
                        log.info("%s failed: %s", url, exc)
                        error = "itch.io could not be read completely this time."
            merged = {**{i["id"]: i for i in self.data["items"]}, **fresh}
            items = sorted(merged.values(), key=lambda i: i.get("published") or "", reverse=True)[:KEEP]
            self._data = {"items": items, "error": error,
                          "checkedAt": datetime.now(UTC).isoformat() if fresh else self.data["checkedAt"]}
            tmp = self._file.with_suffix(".tmp")
            tmp.parent.mkdir(parents=True, exist_ok=True)
            tmp.write_text(json.dumps(self._data, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self._file)
            return self._data

    def read_if_old(self) -> None:
        """Opening the page reads the feeds, at most once a day."""
        at = self.data["checkedAt"]
        busy = self._task is not None and not self._task.done()
        old = not at or datetime.now(UTC) - datetime.fromisoformat(at) > FRESH
        if old and not busy and not self.c.rest.resting("itch") and self.c.config.settings.NEWS_MONITOR:
            self._task = asyncio.create_task(self.refresh(), name="amiga-games")

    async def stop(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)

    # ------------------------------------------------------------ the list
    def _all(self) -> dict[str, dict[str, Any]]:
        out = dict(coffer()[1])
        for i in self.data["items"]:
            out[i["id"]] = i
        have = {i["url"].rstrip("/").lower() for i in out.values()}
        for i in self.c.game_store.data["items"] if getattr(self.c, "game_store", None) else ():
            if i.get("platform") in ("amiga", "both") and i["url"].rstrip("/").lower() not in have:
                out[i["id"]] = {**{k: i.get(k) for k in ("id", "title", "url", "image", "price", "currency", "maker", "text")},
                                "source": "itch" if i["shop"] == "itch" else "shops", "platform": i["platform"], "year": None,
                                "published": i.get("released") or i.get("seen"), "shop": True}
        return out

    def catalog(self) -> dict[str, Any]:
        letters, _ = coffer()
        with self.c.sf() as s:
            pages = {}
            for gid, extra in s.execute(select(Game.id, Game.extra)):
                url = ((extra or {}).get("import") or {}).get("url")
                if url:
                    pages[url.split("?")[0].rstrip("/").lower() if ".itch.io/" in url else url] = gid
        items = []
        for i in self._all().values():
            rights = {"tag": "buy", "why": "The maker or publisher sells it."} if i.get("shop") else rights_for(i, letters)
            url = i["url"]
            items.append({k: v for k, v in i.items() if k not in ("slug", "letter", "shop")} | {
                "rights": {**rights, "label": LABELS[rights["tag"]], "proof": rights.get("proof"), "auto": True},
                "gameId": pages.get(url.split("?")[0].rstrip("/").lower() if ".itch.io/" in url else url)})
        items.sort(key=lambda i: (i["rights"]["tag"] != "freeware", loose_key(i["title"])))
        return {"items": items, "sources": SOURCES, "checkedAt": self.data["checkedAt"], "error": self.data["error"],
                "loading": self._lock.locked() or bool(self._task and not self._task.done())}

    # ------------------------------------------------------------ one click, only with proof
    async def _get(self, client: httpx.AsyncClient, url: str, limit: int) -> bytes:
        """A file of Games Coffer. Never follows it to another site."""
        for _ in range(4):
            u = urlparse(url)
            if u.scheme != "https" or (u.hostname or "").lower() not in HOSTS:
                raise AmigaGamesError("The download went to another site, so it was stopped.")
            async with client.stream("GET", url) as r:
                if r.is_redirect:
                    url = str(r.url.join(r.headers["location"]))
                    if url.startswith("http://"):
                        url = "https://" + url[7:]
                    continue
                if r.status_code != 200:
                    raise AmigaGamesError(f"Games Coffer answered with an error (HTTP {r.status_code}).")
                data = bytearray()
                async for part in r.aiter_bytes():
                    data += part
                    if len(data) > limit:
                        raise AmigaGamesError("The file is too large.")
                return bytes(data)
        raise AmigaGamesError("Games Coffer kept sending the app on, so it stopped.")

    async def add(self, item_id: str) -> int:
        """Read the letter again, keep it, download the game and put it in the library with its proof."""
        letters, games = coffer()
        item = games.get(item_id)
        letter = letters.get((item or {}).get("letter") or "")
        if not item or not letter:
            raise PermissionError("This title can't be downloaded with one click: its rights are not proven. Open its page.")
        async with self._adding:
            try:
                async with self._client() as client:
                    raw = await self._get(client, letter["url"], 200_000)
                    try:
                        text = raw.decode("utf-8")
                    except UnicodeDecodeError:
                        text = raw.decode("cp1252", "replace")
                    if _flat(letter["quote"]) not in _flat(text):
                        raise PermissionError("The rights holder's permission is not on Games Coffer any more, "
                                              "so nothing was downloaded.")
                    await asyncio.sleep(min(self.gap, 1))
                    data = await self._get(client, f"https://{HOSTS[0]}/download2.php?ID=1&DL={item['slug']}", MAX_TOTAL_BYTES)
            except httpx.HTTPError as exc:
                raise AmigaGamesError("Games Coffer could not be reached. Try again later.") from exc
            try:
                with zipfile.ZipFile(io.BytesIO(data)) as z:
                    if not any(n.lower().endswith(".adf") for n in z.namelist()):
                        raise AmigaGamesError("There is no Amiga disk (.adf) in the download, so it was not added.")
            except zipfile.BadZipFile as exc:
                raise AmigaGamesError("The download is not a ZIP file, so it was not added.") from exc
            folder = self.c.config.settings.data_path / "rights"
            folder.mkdir(parents=True, exist_ok=True)
            words = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", "(e-mail address)", text)
            (folder / f"gamescoffer-{item['letter']}.txt").write_text(
                f"{letter['url']}\nread {datetime.now(UTC).isoformat()}\n\n{words}", encoding="utf-8")
            game_id = await self.c.imports.import_bytes(f"{item['slug']}.zip", data, title=item["title"], source="gamescoffer",
                                                        url=item["url"])
            r = rights_for(item, letters)
            proof = {**r["proof"], "file": f"rights/gamescoffer-{item['letter']}.txt", "page": item["url"]}
            with self.c.sf() as s:
                g = s.get(Game, game_id)
                if not (g.extra or {}).get("rights"):
                    g.extra = {**(g.extra or {}), "rights": tagged("freeware", proof, r["why"])}
                g.year, g.publisher = g.year or item["year"], g.publisher or item["maker"]
                s.commit()
            return game_id


def attach(container) -> AmigaGames:  # noqa: ANN001
    return AmigaGames(container)
