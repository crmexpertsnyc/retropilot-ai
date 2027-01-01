"""Offline mode: one switch (OFFLINE_MODE) that keeps the whole console off the internet.

Everything that leaves this computer passes one of the gates below, and with the switch on a gate lets only the home
network through (this computer, private addresses, Tailscale, and names such as ``nas`` or ``c64.local``):

* web requests: every request of ``httpx``, each step of a redirect included, wherever in the code it is made;
* names: ``socket.getaddrinfo``, so an outside name is refused before it is looked up;
* plain connections: ``open_connection`` here, which the BBS relay and the C64 services use;
* other programs that would go online (git, the updater, butler, ffmpeg going live): ``need_internet`` before they start.

``PLACES`` is the list a person sees in Settings. ``tests/test_offline.py`` reads the source and fails when a file
starts using the network without standing in it, so a new feature can't forget the switch.
"""

from __future__ import annotations

import asyncio
import ipaddress
import socket
import time
from collections.abc import Callable
from typing import Any

import httpx
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import PlainTextResponse

MESSAGE = "Offline mode is on, so RetroPilot stays off the internet. You can switch it off in Settings → Internet."
WAITS = "waits: offline mode is on"
LOCAL_ENDINGS = (".local", ".localhost", ".lan", ".home", ".internal", ".home.arpa", ".fritz.box")
TAILSCALE = ipaddress.ip_network("100.64.0.0/10")


class OfflineModeIsOn(httpx.ConnectError):
    """A web request that offline mode stopped. A ConnectError, so every feature treats it like a missing connection."""

    def __init__(self, message: str = MESSAGE, **kw: Any):
        super().__init__(message, **kw)


class OfflineLookup(OSError):
    """A name or plain connection that offline mode stopped."""


def _off() -> bool:
    return False


_switch: Callable[[], bool] = _off


def follow(switch: Callable[[], bool]) -> None:
    """Where the switch is read from: the settings of the running console."""
    global _switch
    _switch = switch


def offline() -> bool:
    return bool(_switch())


def need_internet() -> None:
    """Before something that only works online. The message is for the person."""
    if offline():
        raise ValueError(MESSAGE)


def why(exc: BaseException) -> str:
    """The reason in a message for the person: the offline message, or the kind of problem as before."""
    return MESSAGE.rstrip(".") if isinstance(exc, OfflineModeIsOn | OfflineLookup) else type(exc).__name__


# ------------------------------------------------------------------ what counts as home
def _ip(host: str) -> ipaddress.IPv4Address | ipaddress.IPv6Address | None:
    try:
        ip = ipaddress.ip_address(host.split("%")[0])
    except ValueError:
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def _home_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (ip.is_loopback or ip.is_private or ip.is_link_local or ip.is_unspecified or ip.is_multicast
            or (ip.version == 4 and ip in TAILSCALE))


def is_home(host: str | bytes | None) -> bool:
    """Is this address or name on this computer or the home network, going by what it looks like?"""
    if isinstance(host, bytes):
        host = host.decode("ascii", "replace")
    host = (host or "").strip().strip("[]").rstrip(".").lower()
    if not host:
        return True                       # "any address of this computer"
    ip = _ip(host)
    if ip is not None:
        return _home_ip(ip)
    return "." not in host or host.endswith(LOCAL_ENDINGS)


def check(host: str | bytes | None) -> None:
    if offline() and not is_home(host):
        raise OfflineLookup(MESSAGE)


# ------------------------------------------------------------------ the gates
_lookup = socket.getaddrinfo


def _getaddrinfo(host, port, *args, **kw):  # noqa: ANN001, ANN002, ANN003, ANN202
    if not offline():
        return _lookup(host, port, *args, **kw)
    check(host)
    found = _lookup(host, port, *args, **kw)
    # a home name that points outside (a router can answer anything) is not home
    if any((ip := _ip(str(f[4][0]))) is not None and not _home_ip(ip) for f in found):
        raise OfflineLookup(MESSAGE)
    return found


_seen: dict[str, float] = {}


def _known(host: str) -> bool:
    """Needs no lookup: an address, this computer, or a name that was looked up a moment ago."""
    return _ip(host) is not None or host == "localhost" or time.monotonic() - _seen.get(host, -1e9) < 60


async def _check_name(host: str) -> None:
    """The same check for event loops that look names up by themselves."""
    check(host)
    if offline() and host and not _known(host):
        try:
            await asyncio.to_thread(_getaddrinfo, host, None)
        except socket.gaierror:
            return                        # no such name: the request itself will say so
        _seen[host] = time.monotonic()


_send = httpx.AsyncHTTPTransport.handle_async_request
_send_sync = httpx.HTTPTransport.handle_request


async def _guarded(self, request: httpx.Request) -> httpx.Response:  # noqa: ANN001
    if offline():
        try:
            await _check_name(request.url.host.strip("[]"))
        except OfflineLookup:
            raise OfflineModeIsOn(request=request) from None
    return await _send(self, request)


def _guarded_sync(self, request: httpx.Request) -> httpx.Response:  # noqa: ANN001
    if offline() and not is_home(request.url.host):
        raise OfflineModeIsOn(request=request)
    return _send_sync(self, request)


async def open_connection(host: str, port: int) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """``asyncio.open_connection``, for the home network only while offline mode is on."""
    if offline():
        await _check_name(host)
    return await asyncio.open_connection(host, port)


socket.getaddrinfo = _getaddrinfo
httpx.AsyncHTTPTransport.handle_async_request = _guarded
httpx.HTTPTransport.handle_request = _guarded_sync


# ------------------------------------------------------------------ the page in the browser
def page_policy(host: str) -> str:
    """What a page of the console may load while offline: only its own files. The browser holds itself to it."""
    here = f" ws://{host} wss://{host}" if host and all(c.isalnum() or c in ".-:[]" for c in host) else ""
    return ("default-src 'self' data: blob: 'unsafe-inline' 'unsafe-eval'; "
            f"connect-src 'self' data: blob:{here}; form-action 'self'; base-uri 'self'; object-src 'none'")


class StayHome:
    """Puts ``page_policy`` on every page while offline: no pictures, videos or scripts from outside."""

    def __init__(self, app: Any):
        self.app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope["type"] != "http" or not offline():
            await self.app(scope, receive, send)
            return
        if scope["path"] in ("/docs", "/redoc"):
            await PlainTextResponse("This page loads its parts from the internet, and offline mode is on. "
                                    "The same description as a file: /openapi.json")(scope, receive, send)
            return
        host = Headers(scope=scope).get("host", "")

        async def held(message: Any) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                if headers.get("content-type", "").startswith("text/html"):
                    headers.setdefault("Content-Security-Policy", page_policy(host))
            await send(message)
        await self.app(scope, receive, held)


# ------------------------------------------------------------------ the list for the person
# where: "internet" stops with the switch · "home" keeps working · "both" depends on the address in Settings
PLACES: list[dict[str, Any]] = [
    {"what": "News, new releases, videos and events", "who": "CSDb, itch.io, C64 news sites, YouTube, demoparty.net",
     "when": "in the background and when you refresh", "where": "internet",
     "files": ["services/news.py", "services/directory.py", "services/retro_events.py", "services/firmware_watch.py",
               "services/sources.py"]},
    {"what": "Finding and downloading games", "who": "Assembly64, CSDb, the Internet Archive, the page you give",
     "when": "when you search, and with automatic downloads on", "where": "internet",
     "files": ["services/assembly64.py", "services/imports.py", "services/amiga_games.py"]},
    {"what": "Covers and screen shots", "who": "libretro on GitHub, CSDb, itch.io", "when": "after a scan and for new games",
     "where": "internet", "files": ["services/boxart.py", "services/screenshots.py", "services/itch_art.py"]},
    {"what": "Adding an emulator", "who": "GitHub for the Amiga, npm for the C64 in the Windows app",
     "when": "once, when you press Download and add", "where": "internet",
     "files": ["services/amiga_play.py", "services/browser_play.py"]},
    {"what": "Magazines", "who": "the Internet Archive", "when": "weekly, and when you open or download one",
     "where": "internet", "files": ["services/magazines.py"]},
    {"what": "Shops and prices", "who": "eBay, hardware makers, game publishers, your catalog address",
     "when": "in the background and when you search", "where": "internet",
     "files": ["services/shop.py", "services/game_store.py"]},
    {"what": "Bulletin boards (BBS)", "who": "the board you call, board lists, each board's web page",
     "when": "when you call one, and for the checks you allowed", "where": "internet",
     "files": ["services/bbs_net.py", "services/bbs_sources.py", "services/bbs_art.py", "services/bbs_dial.py"]},
    {"what": "Web search for answers", "who": "Brave Search or Claude", "when": "when you ask a question",
     "where": "internet", "files": ["services/ask.py"]},
    {"what": "AI answers, pictures and Game Studio help", "who": "the AI you chose in Settings",
     "when": "when you use AI", "where": "both",
     "note": "Claude and other online services stop. An AI program on this computer or your home network keeps working.",
     "files": ["ai/providers.py", "ai/vision.py"]},
    {"what": "The emulator in your browser", "who": "emulatorjs.org, its maker", "when": "each time a game starts there",
     "where": "internet", "note": "It only asks whether there is a newer emulator. Games run without it.", "files": []},
    {"what": "New versions of RetroPilot", "who": "GitHub", "when": "once a day, and when you press Update",
     "where": "internet", "files": ["services/app_update.py"]},
    {"what": "Putting your game on the web", "who": "itch.io or Vercel", "when": "only when you press the button",
     "where": "internet", "files": ["services/web_publish.py"]},
    {"what": "Streaming live", "who": "YouTube, Twitch or the server you entered", "when": "only while you are live",
     "where": "both", "note": "Recording to a file keeps working.", "files": ["services/live.py"]},
    {"what": "Patches for games", "who": "GitHub, and your C64", "when": "when you ask for one", "where": "both",
     "files": ["services/softpatch.py"]},
    {"what": "Playing together over the internet", "who": "a Google server that helps two players find each other",
     "when": "when you open a room", "where": "both", "note": "Playing together inside your home keeps working.",
     "files": ["api/netplay_api.py"]},
    {"what": "Your C64 Ultimate", "who": "the C64 at the address in Settings", "when": "all the time", "where": "home",
     "files": ["ultimate/transport.py", "ultimate/finder.py", "ultimate/telnet.py", "ultimate/capabilities.py",
               "ultimate/streams.py", "ultimate/trom.py", "ultimate/joybridge.py", "ultimate/joybridge_fake.py",
               "services/storage.py"]},
    {"what": "Smart plug, and your other RetroPilot", "who": "devices in your home", "when": "when you use them",
     "where": "home", "files": ["services/power_plug.py", "services/library_sync.py",
                                                    "services/screen_share.py"]},
    {"what": "Phones, tablets and AI programs that use RetroPilot", "who": "devices in your home", "when": "when they connect",
     "where": "home", "files": ["services/network.py", "mcp/server.py", "gamestudio/emulator.py"]},
]


def places() -> list[dict[str, Any]]:
    off = offline()
    state = {"internet": "stopped" if off else "on", "both": "home only" if off else "on", "home": "on"}
    return [{**{k: v for k, v in p.items() if k != "files"}, "state": state[p["where"]]} for p in PLACES]
