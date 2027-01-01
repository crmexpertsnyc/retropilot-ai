"""⬆ Update channel: release comparison, no-source message, and Update now needs an admin."""

from __future__ import annotations

import asyncio
import sys
import time
from datetime import datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest

from app.services import app_update
from app.services.app_update import AppUpdate, _version_tuple
from app.version import VERSION


def _upd(repo, handler):
    u = AppUpdate(lambda: SimpleNamespace(UPDATE_REPO=repo), "0.5.0")
    u.http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return u


def test_version_compare():
    assert _version_tuple("v0.6.0") > _version_tuple("0.5.0")
    assert _version_tuple("0.5.0") == _version_tuple("v0.5.0")
    assert _version_tuple("1.0") > _version_tuple("0.9.9")


def test_newer_release_found():
    u = _upd("owner/c64-console", lambda r: httpx.Response(200, json={
        "tag_name": "v0.6.0", "html_url": "https://github.com/owner/c64-console/releases/tag/v0.6.0", "body": "BBS!"}))
    st = asyncio.run(u.check())
    assert st["newer"] is True and st["latest"] == "v0.6.0" and st["source"] == "release" and st["error"] is None


def test_a_renamed_project_is_still_found():
    def github(r):
        if r.url.path.startswith("/repos/"):
            return httpx.Response(301, headers={"Location": "https://api.github.com/repositories/1/releases/latest"})
        return httpx.Response(200, json={"tag_name": "v0.6.0"})
    st = asyncio.run(_upd("owner/old-name", github).check())
    assert st["newer"] is True and st["error"] is None


def test_same_version_and_errors():
    assert asyncio.run(_upd("o/r", lambda r: httpx.Response(200, json={"tag_name": "v0.5.0"})).check())["newer"] is False
    st = asyncio.run(_upd("o/r", lambda r: httpx.Response(404)).check())
    assert "no published releases" in st["error"]
    bad = AppUpdate(lambda: SimpleNamespace(UPDATE_REPO="not a repo; rm -rf"), "0.5.0")
    assert bad.repo == ""                                   # only owner/name is ever used


def test_update_endpoints(app_client):
    with app_client() as client:
        st = client.get("/api/system/update").json()
        assert st["version"] == VERSION and "command" in st
        assert client.post("/api/system/update/apply").status_code == 403    # not this computer, no password


def test_the_page_learns_how_the_update_goes(tmp_path, monkeypatch):
    monkeypatch.setattr(app_update, "ROOT", tmp_path)
    u = AppUpdate(lambda: SimpleNamespace(UPDATE_REPO="o/r"), "0.5.0")
    assert u.last_run() is None
    u.log.parent.mkdir(parents=True)
    now = datetime.now()  # noqa: DTZ005

    def run(*lines, ago=0):
        at = (now - timedelta(seconds=ago)).isoformat(timespec="seconds")
        u.log.write_text("\ufeff" + "".join(f"[{at}] {x}\n" for x in lines), encoding="utf-8")
        r = u.last_run()
        return r and (r["state"], r["text"])

    assert run("something else") is None
    assert run("update started in C:\\x", "FAILED: no internet") == ("failed", "no internet")
    assert run("update started in C:\\x", "FAILED: no internet", app_update.ASKED)[0] == "running"    # asked again
    assert run("update started in C:\\x", "restarting the console") == ("running", "restarting the console")
    assert run("update started in C:\\x", "update finished: version 0.6.0")[0] == "finished"
    assert run(app_update.ASKED, ago=app_update.NO_ANSWER + 5) == ("failed", app_update.NOT_STARTED)
    late = run("update started in C:\\x", "unpacking v1", ago=app_update.STUCK + 5)
    assert late == ("failed", "The update stopped at: unpacking v1")
    run("update started in C:\\x")
    monkeypatch.setattr(u, "can_apply", lambda: True)
    with pytest.raises(RuntimeError, match="already"):
        u.apply()


def test_the_page_knows_where_the_button_works(app_client):
    with app_client() as client:
        assert client.get("/api/system/update").json()["mayApply"] is False      # the test client is another device
        here = {"host": "localhost:8064"}
        client._transport.client = ("127.0.0.1", 5000)
        assert client.get("/api/system/update", headers=here).json()["mayApply"] is True
        # the same computer under its address in the home network looks like any other device
        assert client.get("/api/system/update", headers={"host": "192.168.1.24:8064"}).json()["mayApply"] is False


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_update_now_really_runs_the_script(tmp_path, monkeypatch):
    """PowerShell started without any console exits at once, reporting success and running nothing."""
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "update.ps1").write_text(
        'Set-Content (Join-Path $PSScriptRoot "ran.txt") $env:C64_CONSOLE_REPO')
    monkeypatch.setattr(app_update, "ROOT", tmp_path)
    monkeypatch.setenv("PSModulePath", "nowhere")
    AppUpdate(lambda: SimpleNamespace(UPDATE_REPO="owner/name"), "0.5.0").apply()
    ran = tmp_path / "scripts" / "ran.txt"
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline and not (ran.exists() and ran.read_text().strip()):
        time.sleep(0.2)
    assert ran.exists() and ran.read_text().strip() == "owner/name"
