"""Amiga disks: in the library, in their own browser emulator (made-up files, no network), and never on a C64."""

import hashlib
import io
import zipfile
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import ConfigStore, Settings
from app.library.scanner import scan_root
from app.main import create_app
from app.services import amiga_play as mod

ROOT = Path(__file__).resolve().parents[2]
SRC = {"vAmiga.js": b"js()", "vAmiga.wasm": b"\0asm", "roms/aros-rom-20260820.bin": b"rom", "roms/aros-ext-20260820.bin": b"ext"}
ADF = b"DOS\0" + bytes(901_116)
H = {"Origin": "http://testserver"}


@pytest.fixture
def app(tmp_path, monkeypatch):
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.html").write_text("<html><head></head></html>")
    names = {p: n for p, n, _, _ in mod.FILES}
    monkeypatch.setattr(mod, "FILES", tuple((p, names[p], hashlib.sha256(d).hexdigest(), len(d)) for p, d in SRC.items()))
    monkeypatch.setattr("app.api.browser_play_api.is_admin", lambda scope, c: True)
    cfg = ConfigStore(Settings(_env_file=None, DATA_DIR=str(tmp_path / "data"), SIMULATE_C64=True, CORS_ORIGINS="",
                               COVER_ART_ONLINE=False, NEWS_MONITOR=False, FRONTEND_DIST=str(tmp_path / "dist")),
                      overrides_file=tmp_path / "data" / "settings.json")
    with TestClient(create_app(cfg)) as client:
        client.asked, client.files = [], dict(SRC)

        def answer(request):
            client.asked.append(str(request.url))
            data = client.files[str(request.url).removeprefix(mod.SITE)]
            return data if isinstance(data, httpx.Response) else httpx.Response(200, content=data)
        client.play = client.app.state.container.amiga_play
        client.play.transport = httpx.MockTransport(answer)
        yield client


def add(app, name, data):
    r = app.post("/api/library/import", params={"filename": name}, content=data, headers=H)
    assert r.status_code == 200, r.text
    return r.json()["gameId"]


def test_added_only_when_asked_then_served_and_removed(app):
    assert app.get("/api/browser-play/amiga").json()["added"] is False
    assert app.get("/emulator/amiga/vAmiga.js").status_code == 404 and app.asked == []
    assert app.post("/api/browser-play/amiga").json()["added"] is True
    assert app.asked == [mod.SITE + p for p in SRC]
    r = app.get("/emulator/amiga/vAmiga.wasm")
    assert r.content == b"\0asm" and r.headers["content-type"] == "application/wasm" and r.headers["cache-control"] == "no-cache"
    assert app.get("/emulator/amiga/aros-rom.bin").content == b"rom"
    assert "GPL" in (app.play.folder / "ABOUT.txt").read_text() and app.get("/emulator/amiga/ABOUT.txt").status_code == 404
    for path in ("../../c64console.db", "", "C:/Windows/win.ini"):
        assert app.play.file(path) is None
    assert app.post("/api/browser-play/amiga").json()["added"] and len(app.asked) == 4       # not fetched twice
    c64 = app.play.root / "4.2.3"
    c64.mkdir()
    assert app.delete("/api/browser-play/amiga").json()["added"] is False
    assert not app.play.folder.exists() and c64.is_dir()                                     # the C64 emulator stays


@pytest.mark.parametrize("bad", ["changed", "longer", "missing", "moved", "offline"])
def test_a_wrong_download_adds_nothing(app, bad):
    app.files["vAmiga.wasm"] = {"changed": b"\0asn", "longer": b"\0asm!", "missing": httpx.Response(404),
                                "moved": httpx.Response(302, headers={"location": "https://example.com/x"}), "offline": b""}[bad]
    if bad == "offline":
        def fail(request):
            raise httpx.ConnectError("no internet")
        app.play.transport = httpx.MockTransport(fail)
    r = app.post("/api/browser-play/amiga")
    assert r.status_code == 502 and "Amiga emulator" in r.json()["detail"]
    s = app.get("/api/browser-play/amiga").json()
    assert not s["added"] and not s["busy"] and all("example.com" not in u for u in app.asked)
    assert not [p for p in app.play.root.rglob("*") if p.is_file()]


def test_only_an_admin_may_add_or_remove(app, monkeypatch):
    monkeypatch.setattr("app.api.browser_play_api.is_admin", lambda scope, c: False)
    assert app.post("/api/browser-play/amiga").status_code == 403 and app.delete("/api/browser-play/amiga").status_code == 403
    assert app.asked == []


def test_an_amiga_disk_plays_in_the_browser_and_never_on_the_c64(app):
    game = add(app, "Blue Test.adf", ADF)
    g = app.get(f"/api/games/{game}").json()
    assert (g["format"], g["platform"]) == ("adf", "amiga")
    info = app.get(f"/api/games/{game}/emulator").json()
    assert info["platform"] == "amiga" and info["bundleUrl"] is None and [f["format"] for f in info["files"]] == ["adf"]
    assert app.get(info["files"][0]["url"]).content == ADF
    for path in ("play", "mount"):
        r = app.post(f"/api/games/{game}/{path}", json={}, headers=H)
        assert r.status_code >= 400 and "Amiga" in r.text, (path, r.status_code, r.text)
    other = add(app, "Blue C64.prg", b"\x01\x08" + bytes(50))
    assert app.get(f"/api/games/{other}").json()["platform"] == "c64"


def test_the_disks_of_a_zip_become_one_game(app):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for n in (1, 2, 3):
            z.writestr(f"Green Test (Disk {n} of 3).adf", ADF[:-1] + bytes([n]))
        z.writestr("readme.txt", "hello")
    game = add(app, "Green Test.zip", buf.getvalue())
    files = app.get(f"/api/games/{game}/emulator").json()["files"]
    assert [f["disk"] for f in files] == [1, 2, 3] and app.get(files[1]["url"]).content[-1] == 2


def test_a_folder_with_both_kinds_keeps_them_apart(app, tmp_path):
    lib = tmp_path / "games"
    lib.mkdir()
    (lib / "Red Test (Disk 1).adf").write_bytes(ADF)
    (lib / "Red Test (Disk 2).adf").write_bytes(ADF[:-1] + b"2")
    (lib / "Red Test (Disk 1).d64").write_bytes(bytes(174_848))
    with app.app.state.container.sf() as s:
        scan_root(s, str(lib))
        s.commit()
    games = [g for g in app.get("/api/library", params={"q": "Red Test"}).json()["items"]]
    assert sorted((g["format"], g["numDisks"]) for g in games) == [("adf", 2), ("d64", 1)]


def test_a_saved_state_keeps_which_system_it_needs(app):
    game = add(app, "Blue Test.adf", ADF)
    r = app.put(f"/api/games/{game}/save", content=b"state", headers={**H, "X-Save-Core": "vAmiga 6.0.1 AROS"})
    assert r.status_code == 200
    info = app.get(f"/api/games/{game}/save/info").json()
    assert info["exists"] and info["core"] == "vAmiga 6.0.1 AROS" and app.get(f"/api/games/{game}/save").content == b"state"


def test_no_emulator_or_rom_is_in_the_project():
    page = (ROOT / "frontend" / "public" / "emulator" / "amiga.html").read_text(encoding="utf-8")
    assert "SAVE_ROMS', 'false'" in page                    # a person's own ROM never travels with a save
    # previews/*.bin are saved states of Game Studio's own games
    left = [p for p in (ROOT / "frontend" / "public").rglob("*")
            if p.is_file() and "data" not in p.parts and p.parent.name != "previews"
            and p.suffix.lower() in (".wasm", ".rom", ".bin", ".adf")]
    assert left == [] and not (ROOT / "frontend" / "public" / "emulator" / "amiga").exists()
