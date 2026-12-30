"""Offline mode: nothing leaves the home network, and everything at home keeps working."""

from __future__ import annotations

import asyncio
import re
import socket
from pathlib import Path

import httpx
import pytest

from app import net
from app.ai.providers import make_provider
from app.config import Settings
from app.services.storage import StorageError

APP = Path(net.__file__).parent


@pytest.fixture
def switch():
    state = {"on": True}
    net.follow(lambda: state["on"])
    yield state
    net.follow(net._off)


@pytest.fixture
def lookups(monkeypatch):
    """Every name that is really looked up, with an answer from here."""
    asked: list[str] = []

    def lookup(host, port, *args, **kw):  # noqa: ANN001, ANN002, ANN003, ARG001
        asked.append(host)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8" if host == "trick" else "192.168.1.9", port or 0))]
    monkeypatch.setattr(net, "_lookup", lookup)
    monkeypatch.setattr(net, "_seen", {})
    return asked


HOME = ["", "localhost", "127.0.0.1", "::1", "[::1]", "192.168.1.64", "10.0.0.2", "172.20.1.1", "169.254.3.4", "100.101.102.103",
        "fd00::1", "fe80::1%eth0", "::ffff:192.168.1.2", "nas", "c64.local", "C64.LOCAL.", "box.lan", "x.home.arpa", b"nas"]
OUTSIDE = ["8.8.8.8", "172.32.0.1", "100.128.0.1", "2606:4700::1111", "::ffff:8.8.8.8", "github.com", "github.com.",
           "api.anthropic.com",
           "local.example.com", "192.168.1.64.example.com", b"csdb.dk"]


@pytest.mark.parametrize("host", HOME)
def test_the_home_network_is_home(host):
    assert net.is_home(host)


@pytest.mark.parametrize("host", OUTSIDE)
def test_everything_else_is_outside(host):
    assert not net.is_home(host)


def test_an_outside_name_is_refused_before_it_is_looked_up(switch, lookups):
    with pytest.raises(net.OfflineLookup):
        socket.getaddrinfo("github.com", 443)
    assert lookups == []
    with pytest.raises(net.OfflineLookup):               # looks like a name at home, points outside
        socket.getaddrinfo("trick", 80)
    with pytest.raises(net.OfflineLookup):
        socket.create_connection(("8.8.8.8", 21))        # what ftplib uses
    assert socket.getaddrinfo("nas", 80)
    switch["on"] = False
    assert socket.getaddrinfo("github.com", 443)


async def test_web_requests_stop_wherever_they_are_made(switch, lookups, monkeypatch):
    sent = []

    async def answer(self, request):  # noqa: ANN001, ARG001
        sent.append(str(request.url))
        if request.url.path == "/away":
            return httpx.Response(302, headers={"location": "https://example.com/"})
        return httpx.Response(200, text="ok")
    monkeypatch.setattr(net, "_send", answer)
    async with httpx.AsyncClient(follow_redirects=True) as http:
        for url in ("https://csdb.dk/", "http://8.8.8.8/", "http://trick/", "http://192.168.1.9/away"):
            with pytest.raises(httpx.ConnectError) as e:
                await http.get(url)
            assert net.why(e.value) == net.MESSAGE.rstrip(".")
        assert sent == ["http://192.168.1.9/away"]       # the device at home answered; where it pointed to was not asked
        assert (await http.get("http://nas:11434/")).text == "ok"
        switch["on"] = False
        assert (await http.get("https://csdb.dk/")).text == "ok"
    switch["on"] = True
    with pytest.raises(httpx.ConnectError), httpx.Client() as http:
        http.get("https://csdb.dk/")
    # a proxy in the environment is no way around it
    async with httpx.AsyncClient(proxy="http://127.0.0.1:9") as http:
        with pytest.raises(net.OfflineModeIsOn):
            await http.get("https://csdb.dk/")


async def test_plain_connections(switch, lookups):
    from app.services import bbs_net
    for host in ("8.8.8.8", "bbs.example.com", "trick"):
        with pytest.raises(net.OfflineLookup):
            await net.open_connection(host, 23)
    with pytest.raises(bbs_net.DestinationError) as e:
        await bbs_net.connect_pinned("8.8.8.8", 23)
    assert e.value.step == "offline" and "Offline mode" in str(e.value)
    with pytest.raises(net.OfflineLookup):
        await bbs_net.system_resolve("bbs.example.com", 23)
    assert "bbs.example.com" not in lookups


async def test_ai_on_this_computer_goes_on_and_ai_elsewhere_stops(switch, monkeypatch):
    async def answer(self, request):  # noqa: ANN001, ARG001
        return httpx.Response(200, json={"message": {"content": "hello"}, "choices": [{"message": {"content": "hello"}}]})
    monkeypatch.setattr(net, "_send", answer)

    def ai(**kw):  # noqa: ANN003, ANN202
        return make_provider(Settings(_env_file=None, **kw))
    here = ai(AI_PROVIDER="ollama", AI_BASE_URL="http://127.0.0.1:11434", AI_MODEL="llama3")
    assert await here.complete("a", "b") == "hello" and not here.describe()["stopped"] and here.describe()["local"]
    claude = ai(AI_PROVIDER="anthropic", AI_API_KEY="test-key")
    assert claude.describe()["stopped"]
    with pytest.raises(Exception, match="Offline mode is on"):
        await claude.complete("a", "b")
    for kind in ("ollama", "openai"):                    # asked here, but answered on somebody's servers
        cloud = ai(AI_PROVIDER=kind, AI_BASE_URL="http://127.0.0.1:11434", AI_MODEL="gpt-oss:120b-cloud")
        assert cloud.describe()["stopped"] and not cloud.describe()["local"]
        with pytest.raises(Exception, match="Offline mode is on"):
            await cloud.complete("a", "b")


def test_the_switch(app_client, monkeypatch, tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<!doctype html><title>x</title>")
    started = []
    monkeypatch.setattr("subprocess.Popen", lambda *a, **k: started.append(a))
    with app_client(NEWS_MONITOR=False, FRONTEND_DIST=str(dist), LIVE_RTMP_URL="rtmp://a.rtmp.youtube.com/live2",
                    LIVE_STREAM_KEY="k", BRAVE_API_KEY="k", UPDATE_REPO="a/b") as http:
        c = http.app.state.container
        assert "content-security-policy" not in http.get("/").headers and http.get("/api/health").json()["offline"] is False
        assert {p["state"] for p in http.get("/api/offline").json()["places"]} == {"on"}
        assert http.put("/api/settings", json={"OFFLINE_MODE": True}).json()["OFFLINE_MODE"] is True
        assert http.get("/api/health").json()["offline"] is True

        rule = http.get("/", headers={"host": "192.168.1.24:8064"}).headers["content-security-policy"]
        assert "http:" not in rule and "https:" not in rule and " ws://192.168.1.24:8064 " in rule
        assert "ws:" not in http.get("/", headers={"host": "a b;c"}).headers["content-security-policy"]
        assert "content-security-policy" not in http.get("/api/health").headers
        assert "internet" in http.get("/docs").text

        jobs = {j["key"]: j for j in http.get("/api/updates").json()["jobs"]}
        assert jobs["news"]["blocked"] == net.WAITS and jobs["news"]["nextAt"] is None
        assert jobs["backup"]["blocked"] != net.WAITS and jobs["saves-folder"]["blocked"] != net.WAITS
        assert "news" not in c.scheduler._due()
        r = http.post("/api/updates/news/run")
        assert r.status_code == 409 and "Offline mode" in r.json()["detail"]

        assert "Offline mode" in http.post("/api/system/update/check").json()["error"]
        monkeypatch.setattr(c.app_update, "can_apply", lambda: True)
        with pytest.raises(RuntimeError, match="Offline mode"):
            c.app_update.apply()
        with pytest.raises(StorageError, match="Offline mode"):
            asyncio.run(c.web_publish.publish("itch", "x", "a/b", '<!doctype html><script id="game"></script>'))
        monkeypatch.setattr("app.services.live.find_ffmpeg", lambda *_: "ffmpeg")
        with pytest.raises(RuntimeError, match="Offline mode"):
            asyncio.run(c.live.start("live"))
        assert started == []
        assert c.ask.engine == "off" and not c.ask.web_search_on
        room = http.post("/api/netplay/rooms", json={"gameId": 1})
        assert room.status_code != 200 or room.json()["stun"] == []

        # another device at home may go offline, but not switch the internet back on
        monkeypatch.setattr("app.api.bbs_api.is_admin", lambda *_: False)
        assert http.put("/api/settings", json={"OFFLINE_MODE": True}).status_code == 200
        assert http.put("/api/settings", json={"OFFLINE_MODE": False}).status_code == 403
        monkeypatch.setattr("app.api.bbs_api.is_admin", lambda *_: True)
        assert http.put("/api/settings", json={"OFFLINE_MODE": False}).status_code == 200
        assert http.get("/api/health").json()["offline"] is False and not net.offline()


async def test_a_job_at_work_stops_and_leaves_its_last_result(make_config):
    from app.container import Container
    from app.services.scheduler import DAY, Job
    c = Container(make_config())
    ran = []

    async def slow() -> str:
        ran.append("start")
        await asyncio.sleep(30)
        return "done"
    c.scheduler.add(Job("slow", "Slow", "news", DAY, slow))
    c.scheduler.add(Job("mine", "Mine", "system", DAY, slow, home=True))
    c.scheduler._now_requests = ["news", "backup"]
    work = asyncio.create_task(c.scheduler.run_job("slow"))
    await asyncio.sleep(0.05)
    await c.apply_settings({"OFFLINE_MODE": True})
    r = await asyncio.wait_for(work, 5)
    assert ran == ["start"] and not r["ok"] and c.scheduler.running is None and c.scheduler._now_requests == ["backup"]
    assert next(j for j in c.scheduler.status() if j["key"] == "slow")["lastAt"] is None
    work = asyncio.create_task(c.scheduler.run_job("mine"))         # a job at home is left alone
    await asyncio.sleep(0.05)
    c.scheduler.drop_internet()
    await asyncio.sleep(0.05)
    assert not work.done()
    work.cancel()                                                   # and stopping the console still works
    with pytest.raises(asyncio.CancelledError):
        await work
    await c.apply_settings({"OFFLINE_MODE": False})


# ------------------------------------------------------------------ nobody forgets the switch
NETWORK = re.compile(r"httpx\.(?:Async)?Client\(|httpx\.(?:get|post|put|stream|request)\(|open_connection\(|create_connection\(|"
                     r"ftplib\.FTP\(|smtplib|urllib\.request|import requests|aiohttp|websockets\.connect|"
                     r"create_datagram_endpoint\(|socket\.socket\(|create_subprocess_\w+\(|subprocess\.(?:run|Popen|check_\w+|call)\b|NETPLAY_STUN\"")


def test_every_file_that_uses_the_network_is_on_the_list():
    listed = [f for p in net.PLACES for f in p["files"]]
    assert all((APP / f).is_file() for f in listed)
    found = {f.relative_to(APP).as_posix() for f in APP.rglob("*.py") if NETWORK.search(f.read_text(encoding="utf-8"))}
    missing = found - set(listed) - {"net.py"}
    assert not missing, f"these use the network but not app/net.py's list (does offline mode stop them?): {missing}"


def test_plain_connections_go_through_the_gate():
    direct = {f.name for f in APP.rglob("*.py") if "asyncio.open_connection(" in f.read_text(encoding="utf-8")}
    assert direct == {"net.py"}
