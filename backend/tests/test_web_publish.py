"""Publishing browser games. Vercel and itch.io are played by stand-ins; nothing leaves this computer."""

from __future__ import annotations

import base64
import io
import json
import os
import sys
import zipfile

import httpx
import pytest

from .test_gamestudio import URL, ok, studio  # noqa: F401 - the fixture

PAGE = '<!DOCTYPE html><html><script id="game" type="application/json">{}</script>' + "x" * 100
KEY = "secret-key-123"


class Vercel:
    def __init__(self):
        self.projects, self.sent, self.taken, self.status = {}, [], set(), 0

    def __call__(self, r: httpx.Request) -> httpx.Response:
        assert r.url.host == "api.vercel.com" and r.headers["authorization"] == f"Bearer {KEY}"
        if self.status:
            return httpx.Response(self.status, json={"error": {"message": "no"}})
        if r.url.path == "/v11/projects":
            d = json.loads(r.content)
            if d["name"] in self.taken:
                return httpx.Response(409, json={"error": {"message": "exists"}})
            self.projects[f"prj_{d['name']}"] = d
            self.taken.add(d["name"])
            return httpx.Response(200, json={"id": f"prj_{d['name']}"})
        if r.url.path.startswith("/v9/projects/"):
            return httpx.Response(200 if r.url.path[13:] in self.projects else 404, json={})
        if r.method == "POST":
            self.sent.append(json.loads(r.content))
            return httpx.Response(200, json={"id": "dpl_1", "readyState": "QUEUED", "url": "x-1.vercel.app"})
        return httpx.Response(
            200, json={"id": "dpl_1", "readyState": "READY", "alias": ["my-game-team.vercel.app", "my-game.vercel.app"]}
        )


@pytest.fixture
def web(studio, monkeypatch):  # noqa: F811
    monkeypatch.setattr("app.api.bbs_api.is_local", lambda scope: True)
    w = studio.app.state.container.web_publish
    w.wait = 0
    studio.app.state.container.config.update({"ITCH_API_KEY": KEY, "VERCEL_TOKEN": KEY})
    return studio, w


def push(c, place, target, status=200, **more):  # noqa: ANN001, ANN003, ANN201
    r = c.post(f"{URL}/web/publish/{place}", json={"page": PAGE, "game": "my-game", "target": target, "agreed": True, **more})
    assert r.status_code == status, r.text
    assert KEY not in r.text
    return r.json()


def test_vercel_gets_one_page_and_the_same_project_again(web):
    c, w = web
    v = Vercel()
    w.transport = httpx.MockTransport(v)
    assert push(c, "vercel", "my-game")["url"] == "https://my-game.vercel.app/"
    push(c, "vercel", "my-game")
    assert len(v.projects) == 1 and [d["project"] for d in v.sent] == ["prj_my-game"] * 2
    assert v.projects["prj_my-game"]["ssoProtection"] is None and v.sent[0]["target"] == "production"
    assert [f["file"] for f in v.sent[0]["files"]] == ["index.html"]
    assert base64.b64decode(v.sent[0]["files"][0]["data"]).decode() == PAGE
    seen = ok(c.get(f"{URL}/web/places"))
    assert seen["vercel"] is True and seen["games"]["my-game"]["vercel"]["target"] == "my-game"
    assert KEY not in json.dumps(seen) and KEY not in c.get("/api/settings").text
    v.taken.add("shop")  # a project of the owner that has nothing to do with this
    assert "not made here" in push(c, "vercel", "shop", 400)["detail"] and len(v.sent) == 2
    v.status = 403
    assert "refused the token" in push(c, "vercel", "my-game", 400)["detail"]


def test_nothing_goes_out_without_a_yes_a_key_and_a_game(web):
    c, w = web
    w.transport = httpx.MockTransport(lambda r: pytest.fail("asked the internet"))
    assert "your yes" in push(c, "vercel", "my-game", 400, agreed=False)["detail"]
    assert "not a game" in push(c, "vercel", "my-game", 400, page="<!doctype html>" + "x" * 100)["detail"]
    for bad in ("My Game", "../x", "a/b", "-a", "a---b"):
        push(c, "vercel", bad, 400)
    for bad in ("nogame", "a/b/c", "a/b:win", "--x/y", "https://evil.com/a"):
        push(c, "itch", bad, 400)
    r = c.post(
        f"{URL}/web/publish/vercel",
        headers={"X-C64-Source": "mcp"},
        json={"page": PAGE, "game": "g", "target": "g", "agreed": True},
    )
    assert r.status_code == 403  # an AI agent can't
    c.app.state.container.config.update({"CLEAR_VERCEL_TOKEN": True, "CLEAR_ITCH_API_KEY": True})
    assert (
        "token first" in push(c, "vercel", "my-game", 400)["detail"] and "key first" in push(c, "itch", "me/game", 400)["detail"]
    )


@pytest.mark.skipif(sys.platform == "win32", reason="the stand-in for butler is a shell script")
def test_itch_uses_its_own_tool_and_keeps_the_key_secret(web, tmp_path, monkeypatch):
    c, w = web
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    monkeypatch.setattr("app.services.web_publish.platform.machine", lambda: "x86_64")
    seen = tmp_path / "seen"
    script = f'#!/bin/sh\necho "$@" > {seen}\ncat "$2/index.html" > {seen}.html\necho "$BUTLER_API_KEY" > {seen}.key\n'
    script += 'case "$3" in me/gone*) echo "bad key $BUTLER_API_KEY: no such game"; exit 1;; esac\n'
    blob, asked = io.BytesIO(), []
    with zipfile.ZipFile(blob, "w") as z:
        z.writestr("butler", script)
        z.writestr("../../evil.so", "x")

    def give(r: httpx.Request) -> httpx.Response:
        asked.append(str(r.url))
        return httpx.Response(200, content=blob.getvalue())

    w.transport = httpx.MockTransport(give)
    done = push(c, "itch", "https://me.itch.io/my-game")
    assert done["url"] == "https://me.itch.io/my-game" and "played in the browser" in done["note"]
    args = seen.read_text().split()
    assert args[0] == "push" and args[2] == "me/my-game:html5" and KEY not in args
    assert (tmp_path / "seen.html").read_text() == PAGE and (tmp_path / "seen.key").read_text().strip() == KEY
    assert not os.path.exists(args[1]), "the copy for the upload is gone"
    assert (w._folder / "butler" / "evil.so").exists() and not (w._folder.parent / "evil.so").exists()
    said = push(c, "itch", "me/gone", 400)["detail"]
    assert "•••" in said and "no such game" in said and len(asked) == 1  # the tool is fetched once


def test_a_broken_download_leaves_no_tool(web, monkeypatch):
    c, w = web
    monkeypatch.setenv("PATH", "/nowhere")
    monkeypatch.setattr("app.services.web_publish.platform.machine", lambda: "x86_64")
    for answer in (httpx.Response(200, content=b"<html>"), httpx.Response(503)):
        w.transport = httpx.MockTransport(lambda r, a=answer: a)
        assert "could not be fetched" in push(c, "itch", "me/game", 400)["detail"]
    assert not (w._folder / "butler").exists()


def test_another_computer_without_the_password_can_not_publish(web, monkeypatch):
    c, w = web
    w.transport = httpx.MockTransport(lambda r: pytest.fail("asked the internet"))
    monkeypatch.setattr("app.api.bbs_api.is_local", lambda scope: False)
    assert "password" in push(c, "vercel", "my-game", 403)["detail"] and ok(c.get(f"{URL}/web/places"))["allowed"] is False
