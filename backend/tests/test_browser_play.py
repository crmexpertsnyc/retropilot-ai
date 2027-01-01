"""Adding the browser emulator to the Windows app, with a made-up emulator and no network."""

import base64
import gzip
import hashlib
import io
import json
import tarfile
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import ConfigStore, Settings
from app.main import create_app
from app.services import browser_play as mod

ROOT = Path(__file__).resolve().parents[2]
PLAYER = {"package/LICENSE": b"GPL", "package/data/loader.js": b"load()", "package/data/emulator.css": b"css",
          "package/data/src/emulator.js": b"one two", "package/data/../../evil.js": b"x", "package/index.html": b"no"}
CORE = {"package/vice_x64sc-wasm.data": b"core", "package/vice_x64sc-thread-wasm.data": b"threads",
        "package/reports/vice_x64sc.json": b"{}", "package/../../outside.txt": b"x", "/abs.txt": b"x"}


def tgz(files) -> bytes:
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        for name, data in files.items():
            m = tarfile.TarInfo(name)
            m.size = len(data)
            tar.addfile(m, io.BytesIO(data))
        link = tarfile.TarInfo("package/data/link.js")
        link.type, link.linkname = tarfile.SYMTYPE, "/etc/passwd"
        tar.addfile(link)
    return out.getvalue()


def sha(data: bytes) -> str:
    return base64.b64encode(hashlib.sha512(data).digest()).decode()


@pytest.fixture
def app(tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "emulator").mkdir(parents=True)
    (dist / "index.html").write_text("<html><head><title>x</title></head></html>")
    (dist / "emulator" / "fixes.json").write_text(
        json.dumps([{"file": "emulator.js", "what": "test", "edits": [["two", "three"]]}]))
    a, b = tgz(PLAYER), tgz(CORE)
    monkeypatch.setattr(mod, "PACKAGES", (("a.tgz", sha(a), len(a)), ("b.tgz", sha(b), len(b))))
    monkeypatch.setattr("app.api.browser_play_api.is_admin", lambda scope, c: True)
    cfg = ConfigStore(Settings(_env_file=None, DATA_DIR=str(tmp_path / "data"), SIMULATE_C64=True, CORS_ORIGINS="",
                               COVER_ART_ONLINE=False, NEWS_MONITOR=False, FRONTEND_DIST=str(dist)),
                      overrides_file=tmp_path / "data" / "settings.json")
    with TestClient(create_app(cfg)) as client:
        client.asked, client.files, client.dist = [], {"a.tgz": a, "b.tgz": b}, dist

        def answer(request):
            client.asked.append(str(request.url))
            data = client.files[request.url.path.rsplit("/", 1)[1]]
            return data if isinstance(data, httpx.Response) else httpx.Response(200, content=data)
        client.play = client.app.state.container.browser_play
        client.play.transport = httpx.MockTransport(answer)
        yield client


def test_added_only_when_asked_then_served_and_removed(app):
    assert app.get("/api/browser-play").json()["added"] is False
    assert app.get("/emulator/data/loader.js").status_code == 404
    assert '<head><script>window.browserPlay = "missing"</script>' in app.get("/library").text
    assert app.asked == []
    assert app.post("/api/browser-play").json()["added"] is True
    assert app.asked == [mod.REGISTRY + "a.tgz", mod.REGISTRY + "b.tgz"]
    assert app.get("/emulator/data/src/emulator.js").text == "one three"
    assert app.get("/emulator/data/cores/vice_x64sc-wasm.data").content == b"core"
    assert '<head><script>window.browserPlay = "added"</script>' in app.get("/library").text
    names = sorted(p.relative_to(app.play.root).as_posix() for p in app.play.root.rglob("*") if p.is_file())
    assert names == [f"{mod.VERSION}/{n}" for n in ("ABOUT.txt", "LICENSE", "cores/reports/vice_x64sc.json",
                                                   "cores/vice_x64sc-wasm.data", "emulator.css", "loader.js", "src/emulator.js")]
    assert app.post("/api/browser-play").json()["added"] and len(app.asked) == 2       # not fetched twice
    assert app.delete("/api/browser-play").json()["added"] is False
    assert app.get("/emulator/data/loader.js").status_code == 404 and '"missing"' in app.get("/library").text


def test_nothing_outside_its_folder_is_written_or_served(app):
    app.post("/api/browser-play")
    assert not [p for p in app.dist.parent.rglob("*") if p.name in ("evil.js", "outside.txt", "abs.txt", "link.js", "index.html")
                and app.dist not in p.parents]
    for path in ("../../c64console.db", "../ABOUT.txt", "", "src", "C:/Windows/win.ini"):
        assert app.play.file(path) is None
    assert app.get("/emulator/data/..%2F..%2Fc64console.db").status_code == 404


@pytest.mark.parametrize("bad", ["changed", "longer", "missing", "moved", "offline"])
def test_a_wrong_download_adds_nothing(app, bad):
    good = app.files["b.tgz"]
    app.files["b.tgz"] = {"changed": good[:-1] + b"?", "longer": good + b"x", "missing": httpx.Response(404),
                          "moved": httpx.Response(302, headers={"location": "https://example.com/b.tgz"}), "offline": good}[bad]
    if bad == "offline":
        def fail(request):
            raise httpx.ConnectError("no internet")
        app.play.transport = httpx.MockTransport(fail)
    r = app.post("/api/browser-play")
    assert r.status_code == 502 and "emulator" in r.json()["detail"]
    assert not app.get("/api/browser-play").json()["added"] and not app.get("/api/browser-play").json()["busy"]
    assert not [p for p in app.play.root.rglob("*") if p.is_file()] and all("example.com" not in u for u in app.asked)


def test_an_emulator_that_does_not_fit_the_fixes_is_not_added(app):
    (app.dist / "emulator" / "fixes.json").write_text(
        json.dumps([{"file": "emulator.js", "what": "t", "edits": [["nine", "x"]]}]))
    assert app.post("/api/browser-play").status_code == 502 and not app.play.added


def test_a_build_with_the_emulator_inside_downloads_nothing(app):
    (app.dist / "emulator" / "data").mkdir()
    (app.dist / "emulator" / "data" / "loader.js").write_text("own")
    assert app.post("/api/browser-play").json()["included"] is True
    assert app.asked == [] and app.get("/emulator/data/loader.js").text == "own" and "browserPlay" not in app.get("/library").text


def test_only_the_owner_may_add_or_remove(app, monkeypatch):
    monkeypatch.setattr("app.api.browser_play_api.is_admin", lambda scope, c: False)
    assert app.post("/api/browser-play").status_code == 403 and app.delete("/api/browser-play").status_code == 403


def test_too_much_is_not_unpacked(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "UNPACKED", 1000)
    big = gzip.compress(b"\0" * 5000)
    with pytest.raises(mod.PlayerError, match="too big"):
        mod.unpack(big, sha(big), tmp_path)


def test_the_same_version_as_a_normal_build():
    lock = json.loads((ROOT / "frontend" / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    for name, (path, digest, _) in zip(("emulatorjs", "core-vice_x64sc"), mod.PACKAGES, strict=True):
        entry = lock[f"node_modules/@emulatorjs/{name}"]
        assert entry["resolved"] == mod.REGISTRY + path and entry["integrity"] == "sha512-" + digest
