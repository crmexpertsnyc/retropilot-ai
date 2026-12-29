"""One build in every kind of file, and copying it to the storage of the (simulated) C64. The files are read back by the
parsers of the library, which were written for other people's files. They were started in VICE by hand, see
docs/retropilot/PROGRESS.md."""

import time

import pytest
from test_gamestudio import URL, ok
from test_storage import _sim, _volume

from app.gamestudio import formats
from app.gamestudio.build import build
from app.gamestudio.engines import choose
from app.gamestudio.spec import GameSpec
from app.library.media import DiskImage, t64_extract_prg

BIG = b"\x01\x08" + bytes(range(256)) * 150


@pytest.fixture(scope="module")
def small():
    spec = GameSpec(title="TINY WAR", levels=2, bosses=1, enemies_per_level=5)
    return spec, build(spec), choose("c64", spec.genre).disk_files(spec)


@pytest.mark.parametrize("kind", ["d64", "d71", "d81"])
def test_disks_hold_the_program_and_its_files(small, kind):
    _, b, files = small
    for prg in (b.prg, BIG):
        data = formats.disk(kind, "TINY WAR", prg, files)
        assert data == formats.disk(kind, "TINY WAR", prg, files)
        image = DiskImage(data, kind)
        assert image.disk_name == "TINY WAR" and image.boot_prg()[1] == prg
        seen = [(e.name, e.type, e.closed) for e in image.directory()]
        assert seen == [("TINY WAR", "PRG", True), *((n, "SEQ", True) for n, _ in files)]
    assert len(data) == {"d64": 174848, "d71": 349696, "d81": 819200}[kind]


def test_a_full_disk_is_refused():
    with pytest.raises(ValueError, match="does not fit"):
        formats.disk("d64", "X", b"\x01\x08" + bytes(170_000))
    # the second side and the tracks on both sides of the directory are used, and no sector is used twice
    parts = [(f"PART{n}", bytes([n]) * 38_000) for n in range(7)]
    for kind in ("d71", "d81"):
        image = DiskImage(formats.disk(kind, "X", BIG, parts), kind)
        entries = image.directory()
        assert len(entries) == 8 and max(e.track for e in entries) > (35 if kind == "d71" else 40)
        assert [image.read_file(e) for e in entries] == [BIG, *(d for _, d in parts)]


def test_t64(small):
    _, b, _ = small
    assert t64_extract_prg(formats.t64("TINY WAR", b.prg))[1] == b.prg


def test_tap_reads_back_as_the_kernal_reads_it(small):
    _, b, _ = small
    raw = formats.tap("TINY WAR", b.prg)
    assert raw[:13] == b"C64-TAPE-RAW\x01" and int.from_bytes(raw[16:20], "little") == len(raw) - 20
    blocks, now, i, body = [], None, 0, raw[20:]
    while i < len(body):
        if body[i] == formats.LONG and body[i + 1] == formats.MIDDLE:
            pairs = [(body[i + 2 + 2 * k], body[i + 3 + 2 * k]) for k in range(9)]
            assert all(set(p) == {formats.SHORT, formats.MIDDLE} for p in pairs)
            bits = [int(p[0] == formats.MIDDLE) for p in pairs]
            assert sum(bits) % 2 == 1
            now = [] if now is None else now
            now.append(sum(v << k for k, v in enumerate(bits[:8])))
            i += 20
            continue
        if now:
            blocks.append(bytes(now))
            now = None
        i += 4 if body[i] == 0 else 1
    assert [x[:9] for x in blocks] == [bytes(range(0x89, 0x80, -1)), bytes(range(9, 0, -1))] * 2
    head, _, data, again = (x[9:] for x in blocks)
    assert data == again and data[:-1] == b.prg[2:] and head[1:3] == b.prg[:2]
    check = 0
    for v in data:
        check ^= v
    assert check == 0


def test_crt(small):
    _, b, _ = small
    raw = formats.crt("TINY WAR", b.prg)
    assert raw[:16] == b"C64 CARTRIDGE   " and raw[0x16:0x1A] == b"\x00\x13\x00\x01"  # Magic Desk, 8 KB
    chips, at = [], 0x40
    while at < len(raw):
        assert raw[at : at + 4] == b"CHIP" and raw[at + 11] == len(chips)
        chips.append(raw[at + 16 : at + 0x2010])
        at += 0x2010
    assert chips[0][4:9] == b"\xc3\xc2\xcd80" and b"".join(chips[1:]).startswith(b.prg[2:])
    for bad in (b"\x00\xc0" + bytes(50), b"\x01\x08" + bytes(50), b.prg.ljust(0xC900, b"\0")):
        with pytest.raises(ValueError):
            formats.crt("X", bad)


def test_the_list_says_why_not(small):
    _, b, files = small
    got = {f["id"]: f for f in formats.about("TINY WAR", b.prg, files)}
    assert set(got) == {"d71", "d81", "t64", "tap", "crt"} and not any(f["why"] for f in got.values())
    assert "High scores" in got["crt"]["note"] and not got["d81"]["note"] and "minutes" in got["tap"]["note"]
    assert "too large" in {f["id"]: f for f in formats.about("X", b.prg.ljust(0xC900, b"\0"), ())}["crt"]["why"]


# ------------------------------------------------------------------ through the API
@pytest.fixture
def made(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, HARDWARE_WRITES=True, APP_PASSWORD_HASH="") as c:
        g = ok(c.post(f"{URL}/games", json={"text": "space shooter with 2 levels and one boss"}))
        ok(c.post(f"{URL}/games/{g['id']}/approve-design", json={"version": 1}))
        b = ok(c.post(f"{URL}/games/{g['id']}/builds"))["builds"][0]
        yield c, {"game": g["id"], "build": b["id"]}


def _copy(c, body):
    job = ok(c.post("/api/transfers", json=body))["id"]
    end = time.monotonic() + 15
    while (got := ok(c.get(f"/api/transfers/{job}")))["state"] in ("queued", "running"):
        assert time.monotonic() < end
        time.sleep(0.02)
    return got


def test_download_and_copy(made):
    c, ref = made
    at = f"{URL}/games/{ref['game']}/builds/{ref['build']}"
    kinds = [f["id"] for f in ok(c.get(f"{at}/formats"))["formats"]]
    assert [f["id"] for f in ok(c.get(f"{at}/formats"))["formats"] if f["saves"]] == ["d64", "d71", "d81"]
    assert kinds == ["prg", "d64", "d71", "d81", "crt", "t64", "tap"]
    vol = _volume(c)["id"]
    files = {}
    for k in kinds:
        r = c.get(f"{at}/as/{k}")
        assert r.status_code == 200 and r.headers["content-disposition"].endswith(f'.{k}"')
        files[k] = r.content
        body = {"volumeId": vol, "folder": "C64Console", "build": {**ref, "format": k}}
        plan = ok(c.post("/api/transfers/plan", json=body))
        assert plan["files"] == 1 and plan["bytes"] == len(r.content) and plan["items"][0]["state"] == "new"
        job = _copy(c, body)
        item = job["items"][0]
        assert (job["state"], item["state"], item["verified"]) == ("completed", "completed", "hash")
        assert _sim(c).files[f"/Usb0/{item['path']}"] == r.content
        r = c.post(f"/api/transfers/{job['id']}/start")
        if k == "tap":
            assert r.status_code == 400 and "menu" in r.json()["detail"]
            continue
        assert r.status_code == 200, r.text
        end = time.monotonic() + 15
        while c.app.state.container.launcher.current_job():
            assert time.monotonic() < end
            time.sleep(0.02)
        assert ok(c.get("/api/current-session"))["job"]["status"] == "done", k
    assert files["prg"] == c.get(f"{at}/files/game.prg").content and files["d64"] == c.get(f"{at}/files/game.d64").content
    assert c.get(f"{at}/as/exe").status_code == 400


def test_a_copy_never_replaces_another_file(made):
    c, ref = made
    body = {"volumeId": _volume(c)["id"], "folder": "C64Console", "build": {**ref, "format": "crt"}}
    first = _copy(c, body)["items"][0]
    assert _copy(c, body)["items"][0]["state"] == "skipped"
    there = f"/Usb0/{first['path']}"
    _sim(c).files[there] = b"something else"
    assert ok(c.post("/api/transfers/plan", json=body))["items"][0]["state"] == "conflict"
    assert c.post("/api/transfers", json=body).status_code == 400
    second = _copy(c, {**body, "rename": True})["items"][0]
    assert second["path"].endswith(" (2).crt") and _sim(c).files[there] == b"something else"
    assert c.post("/api/transfers/plan", json={**body, "build": {**ref, "format": "xyz"}}).status_code == 400
    r = c.post("/api/transfers/plan", json={**body, "build": {**ref, "format": "crt", "game": "../../x"}})
    assert r.status_code == 400 and "no such game" in r.json()["detail"]
