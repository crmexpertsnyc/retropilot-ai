"""One C64, two copies of RetroPilot. The fake Ultimate does what the real firmware does (data_streamer.cc): one destination
per stream, the last one who asks gets it, and a stop ends it for everybody. Everything runs on this computer, over real sockets.
"""

import asyncio
import contextlib
import json
import socket
import time

import pytest
import uvicorn
from websockets.asyncio.client import connect

from app.config import ConfigStore, Settings
from app.main import create_app
from app.services.device import DeviceService
from app.services.library_sync import LibrarySync
from app.services.screen_share import ScreenShare
from app.ultimate.client import UltimateError
from app.ultimate.simulator import SimulatedUltimate
from app.ultimate.streams import VIDEO_HEADER, WIDTH


def free_port(kind=socket.SOCK_STREAM) -> int:
    with socket.socket(socket.AF_INET, kind) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def until(what, seconds=6.0):
    end = time.monotonic() + seconds
    while not what():
        assert time.monotonic() < end, "did not happen in time"
        await asyncio.sleep(.02)


@contextlib.asynccontextmanager
async def serving(app, port):
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_config=None, timeout_graceful_shutdown=1))
    task = asyncio.create_task(server.serve())
    await until(lambda: server.started or task.done(), 20)
    try:
        yield server
    finally:
        server.should_exit = True
        await task


class FakeUltimate:
    """HTTP in front of the simulator, and what the simulator does not do: sending the streams."""

    def __init__(self):
        self.sim, self.calls, self.port, self.number = SimulatedUltimate(), [], free_port(), 0

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return
        body = b""
        while (m := await receive()).get("more_body"):
            body += m["body"]
        body += m.get("body", b"")
        params = dict(x.split("=", 1) for x in scope["query_string"].decode().replace("%3A", ":").split("&") if "=" in x)
        if "/streams/" in scope["path"]:
            self.calls.append((scope["path"].rsplit("/", 1)[1], params.get("ip")))
        status, content, ctype = await self.sim.handle(scope["method"], scope["path"], params, body,
                                                        json.loads(body) if body[:1] == b"{" else None)
        data = json.dumps(content).encode() if isinstance(content, (dict, list)) else content or b""
        await send({"type": "http.response.start", "status": status, "headers": [(b"content-type", ctype.encode())]})
        await send({"type": "http.response.body", "body": data})

    async def stream(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            def to(kind, data):
                if self.sim.streams[kind]:
                    host, port = self.sim.streams[kind].split(":")
                    with contextlib.suppress(OSError):
                        s.sendto(data, (host, int(port)))
            while True:
                self.number += 1
                colour = self.number % 16
                for line in (0, 4 | 0x8000):            # a picture of eight lines in one colour
                    to("video", VIDEO_HEADER.pack(0, self.number, line, WIDTH, 4, 4, 0) + bytes([colour * 17]) * (WIDTH * 2))
                to("audio", b"\0\0" + bytes([colour]) * 768)
                await asyncio.sleep(.02)

    def starts(self, kind="video"):
        return [ip for call, ip in self.calls if call == f"{kind}:start" and ip]

    def stops(self, kind="video"):
        return [1 for call, _ in self.calls if call == f"{kind}:stop"]


class Copy:
    def __init__(self, app, port, server):
        self.port, self.server, self.box = port, server, app.state.container
        self.dev, self.share = self.box.device, self.box.screen_share
        self.udp = f"127.0.0.1:{self.dev.streams.video_port}"

    async def sees(self, kind="video"):
        """New data arrives, whichever way."""
        n = (lambda: self.dev.streams.video.frames) if kind == "video" else (lambda: self.dev.streams.audio.packets)
        before = n()
        await until(lambda: n() > before + 3)


@pytest.fixture
async def world(tmp_path, monkeypatch):
    async def nobody(self):  # noqa: ANN001, ARG001 - the copies a person really runs on this computer are left alone
        return []
    monkeypatch.setattr(LibrarySync, "nearby", nobody)

    async def closed(host, port, timeout=0):  # noqa: ANN001, ARG001, ASYNC109 - no FTP or Telnet; Windows takes 2 s to say so
        return "unsupported", "closed"
    monkeypatch.setattr("app.ultimate.capabilities._tcp_probe", closed)
    monkeypatch.setattr(DeviceService, "start", lambda self: None)     # the tests decide when it looks after the streams
    monkeypatch.setattr(DeviceService, "STREAM_STALL_SECONDS", .3)
    monkeypatch.setattr(DeviceService, "STREAM_LINGER_SECONDS", .1)
    for name, seconds in {"BEAT": .1, "DEAD": 1.0, "AGAIN": .1, "GRACE": .2}.items():
        monkeypatch.setattr(ScreenShare, name, seconds)
    c64 = FakeUltimate()
    async with contextlib.AsyncExitStack() as stack:
        await stack.enter_async_context(serving(c64, c64.port))
        sender = asyncio.create_task(c64.stream())
        stack.callback(sender.cancel)

        async def start(name, **more):
            port, folder = free_port(), tmp_path / name
            cfg = ConfigStore(Settings(_env_file=None, **{
                "DATA_DIR": str(folder), "SIMULATE_C64": False, "C64_ULTIMATE_HOST": "127.0.0.1", "C64_ULTIMATE_PORT": c64.port,
                "STREAM_VIDEO_PORT": free_port(socket.SOCK_DGRAM), "STREAM_AUDIO_PORT": free_port(socket.SOCK_DGRAM),
                "CORS_ORIGINS": "", "COVER_ART_ONLINE": False, "NEWS_MONITOR": False, **more}),
                overrides_file=folder / "settings.json")
            app = create_app(cfg)
            server = await stack.enter_async_context(serving(app, port))
            copy = Copy(app, port, server)
            assert copy.dev.connected and copy.dev.caps.usable("videoStream")
            return copy
        c64.copy = start
        yield c64


async def pair(a, b):
    """a connects to b, as the Windows app on the laptop would."""
    code = b.box.library_sync.new_code()["code"]
    await a.box.library_sync.connect(f"http://127.0.0.1:{b.port}", code)
    await until(lambda: a.share.links and b.share.links and a.share.links[0].same and b.share.links[0].same)


async def test_connecting_a_second_copy_does_not_end_the_picture(world):
    a = await world.copy("a")
    await a.dev.join_stream("video")
    await a.sees()
    b = await world.copy("b")
    await b.dev.connect()
    assert world.sim.streams["video"] == a.udp and not world.stops()
    await a.sees()


@pytest.mark.parametrize("first", ["the one that connected", "the other one"])
async def test_connected_copies_both_show_picture_and_sound(world, first):
    a, b = await world.copy("a"), await world.copy("b")
    await pair(a, b)
    one, two = (a, b) if first == "the one that connected" else (b, a)
    for kind in ("video", "audio"):
        await one.dev.join_stream(kind)
        await one.sees(kind)
        await until(lambda kind=kind: kind in two.share.links[0].have)
        await two.dev.join_stream(kind)
        await two.sees(kind)
        await one.sees(kind)
        assert len(world.starts(kind)) == 1, "the C64 was asked once"
    assert two.share.via("video") and two.share.reason("video") is None
    v = two.dev.streams.video
    assert v.height == 8 and len(v.frame) == WIDTH * 8 and len(set(v.frame)) == 1, "exactly the picture that the C64 drew"
    q = two.dev.streams.audio.subscribe()
    assert len(await asyncio.wait_for(q.get(), 2)) == 768

    await one.dev.leave_stream("video")                 # the first page closes: the other copy still gets it
    await asyncio.sleep(.3)
    await two.sees()
    assert not world.stops()
    await two.dev.leave_stream("video")
    await until(lambda: world.stops())                  # nobody left
    assert len(world.stops()) == 1 and world.sim.streams["video"] is None


async def test_the_other_copy_goes_on_when_the_first_one_quits(world):
    a, b = await world.copy("a"), await world.copy("b")
    await pair(a, b)
    await b.dev.join_stream("video")
    await until(lambda: "video" in a.share.links[0].have)
    await a.dev.join_stream("video")
    await a.sees()
    b.server.should_exit = True
    await until(lambda: world.sim.streams["video"] == a.udp, 10)
    await a.sees()


async def test_both_open_the_screen_at_the_same_moment(world):
    a, b = await world.copy("a"), await world.copy("b")
    await pair(a, b)
    await asyncio.gather(a.dev.join_stream("video"), b.dev.join_stream("video"))
    await until(lambda: a.dev.owns("video") != b.dev.owns("video"))
    await a.sees()
    await b.sees()
    await asyncio.sleep(.3)
    asked = len(world.starts())
    for _ in range(4):
        await asyncio.sleep(.2)
        await a.dev.revive_streams()
        await b.dev.revive_streams()
    assert len(world.starts()) == asked, "they agree"


async def test_copies_that_connect_while_both_have_it_open_stop_competing(world):
    a, b = await world.copy("a"), await world.copy("b")
    await a.dev.join_stream("video")
    await a.sees()
    await b.dev.join_stream("video")
    await pair(a, b)
    await a.sees()
    await b.sees()


async def test_another_c64_is_not_shared(world):
    a = await world.copy("a")
    b = await world.copy("b")
    b.dev.info.unique_id = "ANOTHER"
    code = b.box.library_sync.new_code()["code"]
    await a.box.library_sync.connect(f"http://127.0.0.1:{b.port}", code)
    await until(lambda: a.share.links and a.share.links[0].me)
    await b.dev.join_stream("video")
    await asyncio.sleep(.3)
    assert not a.share.links[0].same and not a.share.links[0].have and not a.share.borrow("video")


async def test_a_disconnected_copy_gets_no_picture(world):
    a, b = await world.copy("a"), await world.copy("b")
    with pytest.raises(Exception, match="403"):
        async with connect(f"ws://127.0.0.1:{b.port}/api/sync/v1/screen", proxy=None):
            pass
    await pair(a, b)
    await b.box.library_sync.remove(b.share.links[0].peer_id)
    await until(lambda: not a.share.links and not b.share.links)


async def test_copies_that_are_not_connected_stop_fighting(world):
    a, b = await world.copy("a"), await world.copy("b")
    await a.dev.join_stream("video")
    await a.sees()
    await b.dev.join_stream("video")
    await b.sees()
    for _ in range(12):                                 # what the poll loop does every few seconds
        await asyncio.sleep(.2)
        await a.dev.revive_streams()
        await b.dev.revive_streams()
    asked = len(world.starts())
    assert asked <= 4, "each side took it back once at most"
    assert (a.dev.held("video"), b.dev.held("video")) == ("taken", None), "the one opened last has it"
    await b.sees()
    note = await a.share.notice("video")
    assert note["reason"] == "taken" and "Another copy of RetroPilot" in note["text"] and note["canTake"]
    assert a.dev.streams.latest_jpeg() is None, "an old picture does not pass for the current one"
    with pytest.raises(RuntimeError, match="no picture"):
        await a.box.screenshots.grab_png(timeout=.2)

    await a.dev.leave_stream("video")                   # closing this page does not end it for the other
    await asyncio.sleep(.4)
    assert not world.stops()
    await b.sees()
    await a.dev.join_stream("video")                    # opening it again later is asking for it
    await a.sees()


async def test_closing_just_after_another_copy_took_it_does_not_end_it(world):
    a, b = await world.copy("a"), await world.copy("b")
    await a.dev.join_stream("video")
    await a.sees()
    await b.dev.join_stream("video")
    await asyncio.sleep(1.1)
    await a.dev.leave_stream("video")
    await asyncio.sleep(.3)
    assert not world.stops()
    await b.sees()


async def test_a_cover_picture_never_takes_it_back_from_a_person(world):
    a, b = await world.copy("a"), await world.copy("b")
    await a.dev.join_stream("video", quiet=True)
    await a.sees()
    await b.dev.join_stream("video")
    await b.sees()
    await asyncio.sleep(.4)
    await a.dev.revive_streams()
    assert len(world.starts()) == 2 and a.share.reason("video") is None
    await a.dev.join_stream("video")                    # a person here is a different matter
    await a.sees()


async def test_nothing_arrives(world):
    """A firewall: asking for ever would take the picture from a copy that does receive it."""
    a = await world.copy("a")
    await a.dev.join_stream("video")
    await a.sees()
    a.dev.streams.unbind("video")
    a.dev._stream_asked["video"] = time.time()
    for _ in range(6):
        await asyncio.sleep(.35)
        a.dev.streams._transports["video"] = None       # type: ignore[assignment] - bound, but nothing comes through
        await a.dev.revive_streams()
    assert len(world.starts()) == 3 and a.dev.held("video") == "silent"
    assert "firewall" in (await a.share.notice("video"))["text"]
    a.dev.streams._transports.clear()
    await a.dev.streams.bind("video")
    await a.sees()
    assert a.dev.held("video") is None and await a.share.notice("video") is None


async def test_two_copies_on_one_computer(world):
    a = await world.copy("a")
    b = await world.copy("b", STREAM_VIDEO_PORT=a.dev.streams.video_port)
    await a.dev.join_stream("video")
    with pytest.raises(UltimateError):
        await b.dev.join_stream("video")
    note = await b.share.notice("video")
    assert note["reason"] == "port" and "second RetroPilot" in note["text"] and not note["canTake"]
    await a.sees()
    await pair(b, a)
    await until(lambda: "video" in b.share.links[0].have)
    await b.dev.join_stream("video")                    # connected, the same port does not matter
    await b.sees()
    assert await b.share.notice("video") is None


async def test_the_page_is_told_and_where_to_look(world, monkeypatch):
    a = await world.copy("a")

    async def nearby(self):  # noqa: ANN001, ARG001
        return [{"url": "http://127.0.0.1:1", "name": "RetroPilot on desk"}]
    monkeypatch.setattr(LibrarySync, "nearby", nearby)
    async with connect(f"ws://127.0.0.1:{a.port}/ws/video", proxy=None) as ws:
        assert isinstance(await asyncio.wait_for(ws.recv(), 5), bytes)
        a.dev.give_way("video")

        async def told():
            while not isinstance(m := await ws.recv(), str):
                pass
            return json.loads(m)
        m = await asyncio.wait_for(told(), 5)
        assert m["type"] == "notice" and m["notice"]["reason"] == "taken"
        assert m["notice"]["others"] == [{"url": "http://127.0.0.1:1", "name": "RetroPilot on desk"}]
        await a.dev.start_stream("video")               # "Show it here instead"
        assert (await asyncio.wait_for(told(), 5))["notice"] is None
        assert isinstance(await asyncio.wait_for(ws.recv(), 5), bytes)
