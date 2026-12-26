"""From the Tidy report to the library: only what is missing, only the picked version, and the originals stay."""

import hashlib
import io
import time
import zipfile
from pathlib import Path

import pytest
from helpers import make_d64
from test_tidy import _wait, answer, crt, d64, prg, put


def zipped(files) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


LARRY = {"D64/Moss Garden - Disk1.d64": d64("a1"), "D64/Moss Garden - Disk2.d64": d64("a2"),
         "SD2IEC/d64/moss d1.d64": d64("a1"), "SD2IEC/d64/moss d2.d64": d64("a2"),
         "Easyflash CRT/Moss Garden EF.crt": crt("MOSS", "ef"), "WiC64/portal-tool.prg": prg("tool"), "README.txt": b"hello"}


@pytest.fixture
def c(app_client, monkeypatch, tmp_path):
    monkeypatch.setattr("app.api.tidy_api.is_admin", lambda scope, c: True)
    with app_client() as client:
        client.src = tmp_path / "Downloads"
        client.src.mkdir()
        yield client


def _scan(c):
    assert c.post("/api/tidy/scan", json={"folders": [str(c.src)]}).status_code == 200
    _wait(c)
    return c.get("/api/tidy/library").json()


def _add(c, plan, *titles):
    ids = [m["id"] for m in plan["missing"] if m["title"] in titles]
    r = c.post("/api/tidy/library", json={"at": plan["at"], "ids": ids})
    assert r.status_code == 200, r.text
    end = time.monotonic() + 15
    while (st := c.get("/api/tidy/library/job").json())["running"]:
        assert time.monotonic() < end
        time.sleep(0.02)
    return st


def _library(c):
    return {g["title"]: c.get(f"/api/games/{g['id']}").json() for g in c.get("/api/library?limit=200").json()["items"]}


def test_missing_games_are_added_as_copies_and_the_originals_stay(c):
    put(c.src, **{"Harbor Quest (Side 1).d64": d64("h1"), "Harbor Quest (Side 2).d64": d64("h2"), "Comet Yard.prg": prg("c")})
    (c.src / "lantern.zip").write_bytes(zipped({"x/Brass Lantern.d64": d64("b")}))
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in c.src.iterdir()}
    plan = _scan(c)
    assert {m["title"] for m in plan["missing"] if m["suggested"]} == {"Harbor Quest", "Comet Yard", "Brass Lantern"}
    st = _add(c, plan, "Harbor Quest", "Comet Yard", "Brass Lantern")
    assert (st["done"], len(st["added"]), st["failed"]) == (3, 3, [])
    lib = _library(c)
    assert set(lib) == {"Harbor Quest", "Comet Yard", "Brass Lantern"}
    sides = {m["diskNumber"]: Path(m["path"]).read_bytes() for m in lib["Harbor Quest"]["media"]}
    assert sides == {n: d64(f"h{n}") for n in (1, 2)}
    assert lib["Comet Yard"]["rights"]["tag"] == "owned"
    assert all(str(c.src) not in m["path"] for g in lib.values() for m in g["media"])
    assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in c.src.iterdir()} == before
    again = c.get("/api/tidy/library").json()
    assert again["missing"] == [] and {x["how"] for x in again["inLibrary"].values()} == {"same"}
    for g in lib.values():
        job = c.post(f"/api/games/{g['id']}/play", json={"wait": True}).json()
        assert job["status"] == "done", job


def test_a_game_that_is_there_is_found_by_content_under_any_name(c):
    c.post("/api/library/import", params={"filename": "whatever.prg", "title": "Rusty Anchor: The Return"}, content=prg("r"))
    c.post("/api/library/import", params={"filename": "Comet Yard.prg"}, content=prg("old release"))
    put(c.src, **{"rusty.prg": prg("r"), "Comet Yard.prg": prg("another release")})
    plan = _scan(c)
    assert plan["missing"] == []
    assert sorted((x["title"], x["how"]) for x in plan["inLibrary"].values()) == [
        ("Comet Yard", "title"), ("Rusty Anchor: The Return", "same")]


def test_one_game_in_many_forms_is_not_suggested_many_times(c):
    (c.src / "Moss Garden - C64 - game files.zip").write_bytes(zipped(LARRY))
    (c.src / "my collection.zip").write_bytes(zipped({"Comet Yard.prg": prg("c"), "Brass Lantern.prg": prg("b")}))
    plan = _scan(c)
    got = {m["title"]: m["suggested"] for m in plan["missing"]}
    assert got.pop("Moss Garden") and got.pop("Comet Yard") and got.pop("Brass Lantern")
    assert got and not any(got.values())
    assert all("Moss Garden" in m["why"] for m in plan["missing"] if not m["suggested"])
    _add(c, plan, "Moss Garden")
    assert [m["diskNumber"] for m in _library(c)["Moss Garden"]["media"]] == [1, 2]
    still = {m["title"]: m["suggested"] for m in c.get("/api/tidy/library").json()["missing"]}
    assert not any(v for k, v in still.items() if k not in ("Comet Yard", "Brass Lantern")), "also once the main game is there"


def test_files_that_changed_or_went_away_are_named_and_the_rest_goes_on(c):
    put(c.src, **{"Comet Yard.prg": prg("c"), "Brass Lantern.prg": prg("b"), "Salt Iron.prg": prg("s")})
    plan = _scan(c)
    (c.src / "Comet Yard.prg").write_bytes(prg("other"))
    (c.src / "Brass Lantern.prg").unlink()
    st = _add(c, plan, "Comet Yard", "Brass Lantern", "Salt Iron")
    assert [x["title"] for x in st["added"]] == ["Salt Iron"]
    why = {x["title"]: x["why"] for x in st["failed"]}
    assert "changed" in why["Comet Yard"] and "can't be read" in why["Brass Lantern"]
    assert set(_library(c)) == {"Salt Iron"}


def test_an_old_list_adds_nothing(c):
    put(c.src, **{"Comet Yard.prg": prg("c")})
    plan = _scan(c)
    assert c.post("/api/tidy/library", json={"at": "2020", "ids": [0]}).status_code == 409
    assert c.post("/api/tidy/library", json={"at": plan["at"], "ids": [999]}).status_code == 409
    for g in c.app.state.container.tidy.report()["games"]:          # a report of an earlier version of the app
        for v in g["versions"]:
            del v["sha"]
    assert c.get("/api/tidy/library").json()["scanAgain"] is True
    assert c.post("/api/tidy/library", json={"at": plan["at"], "ids": [0]}).status_code == 409
    assert _library(c) == {}


def test_an_answer_makes_the_list_old(c):
    """An answer numbers the games anew. A list from before it must not add whatever has that number now."""
    put(c.src, **{"Silver Falcon.prg": prg("s1"), "Silver Falcom.prg": prg("s2"), "Zebra Run.prg": prg("z")})
    old = _scan(c)
    answer(c, ["Silver Falcon", "Silver Falcom"], "Silver Falcon")
    number = next(m["id"] for m in old["missing"] if m["title"] == "Zebra Run")
    assert c.post("/api/tidy/library", json={"at": old["at"], "ids": [number]}).status_code == 409
    plan = c.get("/api/tidy/library").json()
    assert plan["at"] != old["at"] and {m["title"] for m in plan["missing"]} >= {"Silver Falcon", "Zebra Run"}
    _add(c, plan, "Zebra Run")
    assert set(_library(c)) == {"Zebra Run"}


def test_strangers_may_not(app_client):
    with app_client() as client:
        for r in (client.get("/api/tidy/library"), client.get("/api/tidy/library/job"), client.post("/api/tidy/library/cancel"),
                  client.post("/api/tidy/library", json={"at": "x", "ids": [1]})):
            assert r.status_code == 403


# ---------------------------------------------------------------- a zip dropped on the library
def _drop(c, name, files):
    r = c.post("/api/library/import", params={"filename": name}, content=zipped(files)).json()
    return r, c.get(f"/api/games/{r['gameId']}").json()


def test_a_zip_with_one_game_in_many_forms_becomes_one_clean_game(c):
    r, g = _drop(c, "Moss Garden - C64 - game files.zip", LARRY)
    assert g["title"] == "Moss Garden" and r["leftOut"] >= 2
    assert [m["diskNumber"] for m in g["media"]] == [1, 2] and g["numDisks"] == 2
    assert len(_library(c)) == 1


def test_the_amiga_version_in_the_same_zip_stays(c):
    files = {"Moss Garden.d64": d64("1"), "Moss Garden.prg": prg("2"), "Moss Garden.adf": b"DOS\0" + bytes(901_116)}
    assert _drop(c, "moss garden.zip", files)[0]["leftOut"] == 1
    assert sorted(g["platform"] for g in _library(c).values()) == ["amiga", "c64"]


@pytest.mark.parametrize("files, count", [
    ({"Moss Garden PAL.prg": prg("1"), "Moss Garden NTSC.prg": prg("2")}, 2),               # both stay
    ({"Moss Garden.prg": prg("1"), "Moss Garden data.d64": make_d64("DATA", [])}, 2),       # the program needs its disk
    ({"moss.d64": d64("1"), "unrelated.prg": prg("2"), "other.crt": crt("X", "3")}, 3),     # not clear: as before
])
def test_when_it_is_not_clear_nothing_is_left_out(c, files, count):
    r, g = _drop(c, "release.zip", files)
    assert r["leftOut"] == 0 and len(g["media"]) == count
