"""Two connected copies of RetroPilot show the same C64 at the same time.

The Ultimate sends its picture to one address, its sound to one, and cannot say which. So one copy receives them and passes
them on to the other over the connection that a person made for the library sync: the copy that connected keeps one WebSocket
open to the other, and both use it in both directions. (The Windows app listens on its own computer only, so the other copy
could not call it.) Every few seconds each side says which C64 it uses and what it receives; that also shows when the other
side is gone.

Only copies that use the same C64 share. The picture goes as the C64 drew it (colour numbers, packed), the sound as it came.
"""

from __future__ import annotations

import asyncio
import contextlib
import hashlib
import json
import logging
import struct
import zlib
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy import select
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus, WebSocketException

from app.models.library_sync import SyncPeer
from app.ultimate.client import UltimateError
from app.ultimate.streams import PAL_HEIGHT, WIDTH

from .library_sync import SyncError

log = logging.getLogger("c64.share")

KINDS = ("video", "audio")
FRAME = struct.Struct("<cHH")                       # b"V", height, frame number; then the packed picture
LARGEST = 1_000_000


class Closed(Exception):
    pass


class _Connect(connect):
    def process_redirect(self, exc: Exception) -> Exception | str:
        return exc                                  # the key goes to the paired address and nowhere else


class Link:
    """One open connection to another copy, whoever opened it."""

    def __init__(self, peer_id: int, name: str, send: Callable[[str | bytes], Awaitable[None]],
                 receive: Callable[[], Awaitable[str | bytes]]):
        self.peer_id, self.name, self.send, self.receive = peer_id, name, send, receive
        self.me = ""
        self.same = False                           # the other copy uses the same C64
        self.have: set[str] = set()                 # what it receives from the C64 itself
        self.held: dict[str, str] = {}
        self.serving: dict[str, asyncio.Task] = {}  # what it gets from us
        self.wake = asyncio.Event()


class ScreenShare:
    BEAT, DEAD = 3.0, 10.0                          # seconds between two signs of life; without one the other is gone
    AGAIN, OLD_VERSION = 10.0, 300.0                # seconds until the next try to connect
    GRACE = 3.0                                     # a connection that dropped may be back before the C64 is asked

    def __init__(self, container):  # noqa: ANN001
        self.c, self.device = container, container.device
        self.links: list[Link] = []
        self.borrowing: dict[str, Link] = {}
        self._dialing: dict[tuple[int, str], asyncio.Task] = {}
        self._tasks: set[asyncio.Task] = set()
        self._main: asyncio.Task | None = None
        self._stopping = False
        self.device.share = self

    # ------------------------------------------------------------------ running
    def start(self) -> None:
        if self._main is None:
            self._main = asyncio.create_task(self._keep_connected(), name="screen-share")

    async def stop(self) -> None:
        self._stopping = True
        tasks = [t for t in (self._main, *self._dialing.values(), *self._tasks) if t]
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def _spawn(self, what: Awaitable[Any]) -> asyncio.Task:
        async def run() -> None:
            try:
                await what
            except Exception:  # noqa: BLE001 - in the background: there is nobody to tell
                log.exception("sharing the C64's screen")
        t = asyncio.create_task(run())
        self._tasks.add(t)
        t.add_done_callback(self._tasks.discard)
        return t

    def _peers(self) -> dict[int, tuple[str | None, str | None, str]]:
        with self.c.sf() as s:
            return {p.id: (p.url, p.token, p.name) for p in s.scalars(select(SyncPeer))}

    async def _keep_connected(self) -> None:
        while True:
            try:
                usable = self._device_key() is not None
                for i, (url, token, name) in self._peers().items():
                    if usable and url and token and (i, token) not in self._dialing:
                        t = self._dialing[i, token] = asyncio.create_task(self._dial(i, url, token, name))
                        t.add_done_callback(lambda _, key=(i, token): self._dialing.pop(key, None))
            except Exception:  # noqa: BLE001
                log.exception("looking for connected copies")
            await asyncio.sleep(min(2.0, self.AGAIN))

    async def _dial(self, peer_id: int, url: str, token: str, name: str) -> None:
        wait = self.AGAIN
        try:
            async with _Connect(url.replace("http", "ws", 1) + "/api/sync/v1/screen", proxy=None, max_size=LARGEST,
                                additional_headers={"Authorization": f"Bearer {token}"}, compression=None,
                                open_timeout=5, close_timeout=1) as ws:
                await self.run(Link(peer_id, name, ws.send, ws.recv))
        except InvalidStatus as exc:                # too old for this, or it no longer knows this copy
            log.info("%s does not share its C64 screen: %s", name, exc)
            wait = self.OLD_VERSION
        except (OSError, TimeoutError, WebSocketException) as exc:
            log.debug("%s: %s", name, exc)
        await asyncio.sleep(wait)

    # ------------------------------------------------------------------ one connection
    async def run(self, link: Link) -> None:
        """Until either side leaves. ``receive`` raises when the connection is closed."""
        self.links.append(link)
        beat = asyncio.create_task(self._beat(link))
        try:
            while not beat.done():
                self._received(link, await asyncio.wait_for(link.receive(), self.DEAD))
        except (Closed, TimeoutError, OSError, WebSocketException):
            pass
        except (ValueError, KeyError, TypeError, AttributeError, struct.error, zlib.error) as exc:
            log.warning("%s sent something this copy does not understand: %s", link.name, exc)
        finally:
            self.links.remove(link)
            for t in (beat, *link.serving.values()):
                t.cancel()
            for kind in [k for k, other in self.borrowing.items() if other is link]:
                del self.borrowing[kind]
                if not self._stopping:
                    self._spawn(self._replace(kind))

    async def _beat(self, link: Link) -> None:
        with contextlib.suppress(Closed, OSError, WebSocketException, RuntimeError):
            while link.peer_id in self._peers():    # disconnected by a person: no picture either
                link.wake.clear()
                await link.send(json.dumps(self._state(link)))
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(link.wake.wait(), self.BEAT)

    def _state(self, link: Link) -> dict[str, Any]:
        dev = self.device
        return {"me": self.c.library_sync.me, "device": self._device_key(),
                "have": [k for k in KINDS if self._have(k)],
                "held": {k: dev.held(k) for k in KINDS if dev.held(k) in ("taken", "silent")},
                "want": [k for k, other in self.borrowing.items() if other is link]}

    def _device_key(self) -> list[str] | None:
        """Tells the other copy whether it is the same C64, without saying which."""
        dev = self.device
        if dev.simulator is not None or not dev.settings.device_configured:
            return None
        own = dev.info.unique_id if dev.info else ""
        return [hashlib.sha256(str(x).strip().lower().encode()).hexdigest()[:16] if x else ""
                for x in (own, dev.settings.C64_ULTIMATE_HOST)]

    def _same(self, theirs: Any) -> bool:
        mine = self._device_key()
        if not mine or not isinstance(theirs, list) or len(theirs) != 2:
            return False
        if mine[0] and theirs[0]:
            return mine[0] == theirs[0]
        return bool(mine[1]) and mine[1] == theirs[1]

    def _have(self, kind: str) -> bool:
        return self.device.owns(kind) and self.device.held(kind) is None

    def _received(self, link: Link, data: str | bytes) -> None:
        if isinstance(data, bytes):
            kind = "video" if data[:1] == b"V" else "audio"
            if self.borrowing.get(kind) is not link:
                return
            if kind == "audio":
                self.device.streams.audio.feed(b"\0\0" + data[1:])
                return
            _, height, number = FRAME.unpack_from(data)
            frame = zlib.decompressobj().decompress(data[FRAME.size:], WIDTH * PAL_HEIGHT + 1)
            self.device.streams.video.accept(frame, height, number)
            return
        d = json.loads(data)
        link.me, link.same = str(d["me"]), self._same(d["device"])
        link.have = {k for k in KINDS if k in d["have"]} if link.same else set()
        link.held = {k: str(d["held"][k]) for k in KINDS if k in d["held"]} if link.same else {}
        want = {k for k in KINDS if k in d["want"]} if link.same else set()
        for kind, task in list(link.serving.items()):
            if kind not in want or task.done():
                task.cancel()
                del link.serving[kind]
        for kind in want - link.serving.keys():
            if self._have(kind):
                link.serving[kind] = self._spawn(self._serve(link, kind))
        self._settle(link, ask_again=True)

    # ------------------------------------------------------------------ who asks the C64
    def _settle(self, link: Link, ask_again: bool = False) -> None:
        dev = self.device
        for kind in KINDS:
            if self.borrowing.get(kind) is link:
                if kind not in link.have:
                    del self.borrowing[kind]
                    if link.held.get(kind) == "taken":
                        dev.give_way(kind)          # somebody else has it: do not start over from here
                    else:
                        self._spawn(dev.share_ended(kind))
            elif kind in link.have:
                if dev.held(kind) or (dev.owns(kind) and link.me < self.c.library_sync.me):
                    if dev.held(kind) != "left":
                        self.borrowing[kind] = link
                        dev.borrowed(kind)
                elif dev.owns(kind) and ask_again:  # both asked at the same moment and this one keeps it
                    self._spawn(self._ask_again(kind))

    async def _ask_again(self, kind: str) -> None:
        with contextlib.suppress(UltimateError):
            if self.device.owns(kind):
                await self.device.start_stream(kind)

    async def _replace(self, kind: str) -> None:
        await asyncio.sleep(self.GRACE)
        if kind not in self.borrowing:
            await self.device.share_ended(kind)

    def changed(self) -> None:
        """Something started or stopped here: tell the others now, not at the next sign of life."""
        for link in self.links:
            link.wake.set()
            self._settle(link)

    def borrow(self, kind: str) -> bool:
        """Take the stream from a connected copy that has it, instead of from the C64."""
        if self.device.owns(kind):
            return False
        link = next((x for x in self.links if kind in x.have), None)
        if link is None:
            return False
        self.borrowing[kind] = link
        return True

    def give_back(self, kind: str) -> None:
        self.borrowing.pop(kind, None)

    # ------------------------------------------------------------------ passing it on
    async def _serve(self, link: Link, kind: str) -> None:
        dev = self.device
        try:
            await dev.join_stream(kind)             # the other copy counts as a viewer: the stream stays on for it
        except (UltimateError, ValueError):
            return
        try:
            with contextlib.suppress(Closed, OSError, WebSocketException, RuntimeError):
                await (self._send_video(link) if kind == "video" else self._send_audio(link))
        finally:
            await dev.leave_stream(kind)

    async def _send_video(self, link: Link) -> None:
        video, last = self.device.streams.video, -1
        while self.device.owns("video"):
            if video.frames == last or video.frame is None:
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(video.new_frame.wait(), 1.0)
                continue
            last, head = video.frames, FRAME.pack(b"V", video.height, video.frame_number & 0xFFFF)
            await link.send(head + await asyncio.to_thread(zlib.compress, video.frame, 1))

    async def _send_audio(self, link: Link) -> None:
        audio = self.device.streams.audio
        q = audio.subscribe()
        try:
            while self.device.owns("audio"):
                with contextlib.suppress(TimeoutError):
                    await link.send(b"A" + await asyncio.wait_for(q.get(), 1.0))
        finally:
            audio.unsubscribe(q)

    # ------------------------------------------------------------------ what the page says
    def via(self, kind: str) -> str | None:
        link = self.borrowing.get(kind)
        return link.name if link else None

    def reason(self, kind: str) -> str | None:
        """Why there is no picture or sound: ``taken``, ``silent``, ``port``."""
        link = self.borrowing.get(kind)
        why = link.held.get(kind) if link else self.device.held(kind)
        if why in ("taken", "silent"):
            return why
        return "port" if kind in self.device.streams.port_taken and kind not in self.device.streams.active else None

    async def notice(self, kind: str) -> dict[str, Any] | None:
        why = self.reason(kind)
        if why is None:
            return None
        what = "picture" if kind == "video" else "sound"
        text = {
            "taken": f"Another copy of RetroPilot, or another program, is using the {what}. "
                     "The C64 sends it to one place at a time.",
            "port": f"Another program on this computer, probably a second RetroPilot, is receiving the {what} already.",
            "silent": f"The C64 was asked for the {what}, but nothing arrives. It sends only through its network cable, "
                      "and a firewall on this computer can block it.",
        }[why]
        return {"reason": why, "text": text, "canTake": why != "port",
                "others": [] if why == "silent" else await self._others()}

    async def _others(self) -> list[dict[str, Any]]:
        """Where the other copy may be open: connected ones with an address, and those on this same computer."""
        out = {url: {"name": name, "url": url} for url, _, name in self._peers().values() if url}
        try:
            for x in await self.c.library_sync.nearby():
                out.setdefault(x["url"], {"name": x["name"], "url": x["url"]})
        except SyncError:
            pass
        return list(out.values())


def attach(container) -> ScreenShare:  # noqa: ANN001
    return ScreenShare(container)
