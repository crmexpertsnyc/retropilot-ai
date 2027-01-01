"""One way to start a game, wherever it runs: a simulated C64 Ultimate and the browser. Also with the C64 off."""

import time

import httpx
import pytest
from helpers import make_d64

from app.library.scanner import scan_root
from app.models.db import Game
from app.services.play_targets import PlayTarget

SMALL = b"\x01\x08" + b"\xea" * 20


@pytest.fixture
def c(app_client, tmp_path):
    root = tmp_path / "games"
    root.mkdir()
    (root / "Moss Runner.prg").write_bytes(SMALL)
    for n in (1, 2):
        (root / f"Harbor Quest (Disk {n}).d64").write_bytes(make_d64(f"HARBOR{n}", [("HARBOR", SMALL + bytes([n]))]))
    (root / "Lagoon.adf").write_bytes(b"DOS\0" + bytes(901_116))
    (root / "Tape Tale.tap").write_bytes(b"C64-TAPE-RAW\x01" + bytes(60))
    with app_client() as client:
        client.box = client.app.state.container
        with client.box.sf() as s:
            scan_root(s, root)
            client.ids = {g.title: g.id for g in s.query(Game)}
        client.root = root
        yield client


def _off(c, monkeypatch, error="GET /v1/version failed with HTTP 0: timeout: "):
    monkeypatch.setattr(c.box.device, "connected", False)
    monkeypatch.setattr(c.box.device, "last_error", error)


def _done(c):
    end = time.monotonic() + 15
    while c.box.launcher.current_job():
        assert time.monotonic() < end
        time.sleep(0.02)
    return c.get("/api/current-session").json()


def _targets(c, title):
    return c.get(f"/api/games/{c.ids[title]}/targets").json()


def _calls(c):
    return len(c.box.device.simulator.calls)


def test_a_program_starts_on_the_c64(c):
    r = c.post(f"/api/games/{c.ids['Moss Runner']}/play", json={"target": "c64u"})
    assert r.status_code == 200 and r.json()["method"] == "run_prg"         # the answer other programs know
    got = _done(c)
    assert got["job"]["status"] == "done" and got["session"]["title"] == "Moss Runner"
    assert c.box.device.simulator.running


def test_a_game_on_two_disks_starts_and_the_disk_changes_without_a_restart(c):
    assert c.post(f"/api/games/{c.ids['Harbor Quest']}/play").status_code == 200       # no target: the C64, as before
    got = _done(c)
    assert got["job"]["status"] == "done", got["job"]
    assert (got["session"]["diskCount"], got["session"]["currentDisk"]) == (2, 1)
    resets = c.box.device.simulator.reset_count
    assert c.post("/api/session/disk/2").json()["currentDisk"] == 2
    assert c.box.device.simulator.reset_count == resets
    assert c.box.device.simulator.drives["a"]["image_file"]


def test_the_browser_only_names_its_page_and_never_asks_the_c64(c, monkeypatch):
    _off(c, monkeypatch)
    before = _calls(c)
    for title, target in (("Moss Runner", "browser-c64"), ("Harbor Quest", "browser-c64"), ("Lagoon", "browser-amiga")):
        r = c.post(f"/api/games/{c.ids[title]}/play", json={"target": "browser"})
        assert r.json() == {"target": target, "open": f"/emulate/{c.ids[title]}"}
        info = c.get(f"/api/games/{c.ids[title]}/emulator").json()          # what that page needs
        assert c.get(info["bundleUrl"] or info["files"][0]["url"]).status_code == 200
    assert _calls(c) == before


@pytest.mark.parametrize("error, says", [
    ("lost contact: drives failed with HTTP 0: timeout: ", "Check that it is on"),
    ("GET /v1/version failed with HTTP 403: Forbidden", "password"),
    ("authentication failed (check password)", "password"),
])
def test_with_the_c64_off_a_start_says_so_and_sends_nothing(c, monkeypatch, error, says):
    _off(c, monkeypatch, error)
    before = _calls(c)
    r = c.post(f"/api/games/{c.ids['Moss Runner']}/play")
    assert r.status_code == 503 and r.json()["kind"] == "not_ready"
    assert says in r.json()["detail"] and "Play in browser" in r.json()["detail"] and "HTTP" not in r.json()["detail"]
    for way in ("disk/2", "next-disk", "previous-disk"):
        assert c.post(f"/api/session/{way}").status_code == 503
    assert _calls(c) == before and not c.box.launcher.jobs
    assert says in c.get("/api/device").json()["problem"]


def test_without_a_c64_set_up_the_wizard_is_named(app_client):
    with app_client(SIMULATE_C64=False, C64_ULTIMATE_HOST="") as c:
        assert "setup wizard" in c.app.state.container.device.problem


def test_each_place_answers_honestly(c, monkeypatch):
    def short(title):
        got = _targets(c, title)
        return [(t["id"], t["runs"]) for t in got["targets"]], got["best"]
    assert short("Moss Runner") == ([("c64u", True), ("browser-c64", True)], "c64u")
    assert short("Lagoon") == ([("c64u", False), ("browser-amiga", True)], "browser-amiga")
    assert short("Tape Tale") == ([("c64u", False), ("browser-c64", True)], "browser-c64")
    assert "one-time download" in _targets(c, "Lagoon")["targets"][1]["message"]
    _off(c, monkeypatch)
    assert short("Moss Runner")[1] == "browser-c64"
    (c.root / "Moss Runner.prg").unlink()
    got = _targets(c, "Moss Runner")
    assert got["best"] is None and "not where it was" in got["targets"][1]["message"]
    assert c.post(f"/api/games/{c.ids['Moss Runner']}/play", json={"target": "browser"}).status_code == 409
    assert c.get("/api/games/9999/targets").status_code == 404


def test_what_a_c64_cannot_run_is_refused_whether_it_is_on_or_off(c, monkeypatch):
    before = _calls(c)
    for title, says in (("Lagoon", "Amiga"), ("Tape Tale", "TAP")):
        r = c.post(f"/api/games/{c.ids[title]}/play")
        assert r.status_code == 409 and says in r.json()["detail"] and r.json()["detail"].count("Play in browser") == 1
    assert _calls(c) == before
    _off(c, monkeypatch)
    assert "Amiga" in c.post(f"/api/games/{c.ids['Lagoon']}/play").json()["detail"]


def test_a_c64_that_goes_off_during_the_start_is_explained(c, monkeypatch):
    transport = c.box.device.client.transport

    async def gone(*a, **k):
        raise httpx.ConnectTimeout("")
    monkeypatch.setattr(transport, "request", gone)
    c.post(f"/api/games/{c.ids['Harbor Quest']}/play")
    job = _done(c)["job"]
    assert job["status"] == "failed" and job["error"].startswith("The C64 stopped answering while Harbor Quest")
    assert "HTTP 0" in job["steps"][-1]["detail"]                            # the exact answer is still there
    monkeypatch.undo()
    assert c.post(f"/api/games/{c.ids['Moss Runner']}/play").status_code == 200        # and it can be started again
    assert _done(c)["job"]["status"] == "done"


def test_the_command_bar_plays_in_the_browser_with_the_c64_off(c, monkeypatch):
    _off(c, monkeypatch)
    say = lambda text: c.post("/api/command", json={"text": text}).json()  # noqa: E731
    got = say("play moss runner in the browser")
    assert got["ok"] and got["data"]["navigate"] == f"/emulate/{c.ids['Moss Runner']}"
    got = say("play moss runner")
    assert not got["ok"] and "not connected" in got["message"] and "in the browser" in got["message"]
    got = say("reset")
    assert not got["ok"] and "in the browser" not in got["message"]


def test_a_catalog_game_is_not_downloaded_for_a_c64_that_is_off(c, monkeypatch):
    _off(c, monkeypatch)

    async def fetch(*a, **k):
        raise AssertionError("downloaded")
    monkeypatch.setattr(c.box.catalog, "fetch", fetch)
    assert c.post("/api/catalog/play", json={"id": "1", "category": 0}).status_code == 503


def test_a_new_kind_of_machine_only_needs_the_interface_and_none_is_shown(c):
    assert PlayTarget.__abstractmethods__ == {"why_not", "state", "start"}
    ids = {t["id"] for title in c.ids for t in _targets(c, title)["targets"]}
    assert ids == {"c64u", "browser-c64", "browser-amiga"}
