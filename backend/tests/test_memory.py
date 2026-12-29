"""The server stays small: the MCP server loads on its first use only, and memory is given back."""
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.mcp import mount
from app.services import memory as m

BODY = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
    "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}}
HDRS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json", "Host": "localhost:8064"}


def test_starting_the_app_does_not_load_the_mcp_package():
    pytest.importorskip("mcp")
    code = "import sys, app.main; app.main.create_app(); print('mcp' in sys.modules, 'app.mcp.server' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=90, env=dict(os.environ))
    assert out.stdout.split()[-2:] == ["False", "False"], out.stderr[-800:]


async def test_the_tool_names_from_the_source_are_the_real_ones():
    pytest.importorskip("mcp")
    from app.mcp.server import mcp
    assert mount.tool_names() == sorted(t.name for t in await mcp.list_tools())


def test_a_refused_request_does_not_load_it_and_an_allowed_one_does(app_client):
    pytest.importorskip("mcp")
    with TestClient(app_client().app, client=("127.0.0.1", 5000), base_url="http://localhost") as c:
        lazy = next(r for r in c.app.router.routes if getattr(r, "path", "") == "/mcp").endpoint.app
        assert c.post("/mcp", json=BODY, headers={**HDRS, "Host": "10.0.0.5:8064"}).status_code == 403
        assert not lazy.loaded
        assert c.post("/mcp", json=BODY, headers=HDRS).status_code == 200
        assert lazy.loaded
        assert c.post("/mcp", json=BODY, headers=HDRS).status_code == 200


def test_it_opens_again_after_a_restart(app_client):
    pytest.importorskip("mcp")
    for _ in range(2):
        with TestClient(app_client().app, client=("127.0.0.1", 5000), base_url="http://localhost") as c:
            assert c.post("/mcp", json=BODY, headers=HDRS).status_code == 200


def test_memory_is_reported_and_given_back(app_client):
    with app_client() as c:
        s = c.get("/api/memory").json()
        assert s["last"] is None
        if s["known"]:
            assert 20 < s["now"] <= s["peak"]
        got = c.post("/api/memory/free").json()
        assert c.app.state.container.memory.busy() is False
        assert got["last"]["by"] == "person" and (got["last"]["freed"] is None or got["last"]["freed"] >= 0)


def test_it_tidies_up_only_when_use_has_grown_and_nothing_runs(monkeypatch):
    use = [100 * m.MB]
    monkeypatch.setattr(m, "in_use", lambda: (use[0], use[0]))
    job = SimpleNamespace(status="done")
    streams = SimpleNamespace(active={})
    mem = m.Memory(SimpleNamespace(launcher=SimpleNamespace(jobs={"a": job}), device=SimpleNamespace(streams=streams)))
    assert not mem.look()                       # the first look only remembers
    use[0] = 110 * m.MB
    assert not mem.look()
    use[0] = 140 * m.MB
    job.status = "running"
    assert not mem.look()
    job.status, streams.active = "done", {"video": "x"}
    assert not mem.look()
    streams.active = {}
    assert mem.look() and mem.last["by"] == "RetroPilot"
    assert not mem.look()


def test_every_cache_it_empties_exists():
    import importlib
    for module, name in m.CACHES:
        assert hasattr(getattr(importlib.import_module(module), name), "cache_clear"), (module, name)
