"""Game Studio: a new kind of game needs a folder and a few names. Shown with a puzzle that is only here in the tests."""

import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from app.gamestudio import engines
from app.gamestudio.engines import adventure

from . import lamp_puzzle
from .lamp_puzzle import studio as lamps
from .test_gamestudio import URL, Model, ok, studio  # noqa: F401

FOLDER = Path(lamp_puzzle.__file__).parent


@pytest.fixture
def puzzle(studio, monkeypatch):  # noqa: F811
    """All that has to be told to the app: the studio's name, the page's editor for it, and the engine."""
    info = json.loads((FOLDER / "engine.json").read_text(encoding="utf-8"))
    monkeypatch.setitem(engines.STUDIOS, "puzzle", ("Puzzle Studio", "Only for tests."))
    monkeypatch.setattr(engines, "EDITORS", engines.EDITORS | {"boards"})
    more = dict(engines.ENGINES)
    engines.register(more, engines.Engine(info["id"], info, lamp_puzzle.generate, lamps))
    before = dict(engines.ENGINES)
    engines.ENGINES.update(more)  # the service holds the same list
    yield studio
    engines.ENGINES.clear()
    engines.ENGINES.update(before)


def test_a_new_studio_goes_from_a_sentence_to_a_package(puzzle):
    c = puzzle
    said = ok(c.get(URL))
    assert "puzzle" in {s["id"] for s in said["studios"]}
    assert ok(c.post(f"{URL}/match", json={"text": "a lamp puzzle"}))["matches"][0]["engine"] == "test-lamps"
    g = ok(c.post(f"{URL}/games", json={"text": 'a lamp puzzle called "Night Shift"', "studio": "puzzle"}))
    at = f"{URL}/games/{g['id']}"
    assert (g["spec"]["title"], g["spec"]["genre"]) == ("NIGHT SHIFT", "lamp-puzzle")
    assert next(x for x in ok(c.get(URL))["projects"] if x["id"] == g["id"])["studio"] == "puzzle"
    # changes in words and by hand, checked by the engine's own design
    assert ok(c.post(f"{at}/change", json={"text": "add a board"}))["version"] == 2
    assert c.put(f"{at}/design", json={"plan": [{"name": "BAD", "presses": [25]}]}).status_code == 400
    assert c.put(f"{at}/design", json={"shell": "x"}).status_code == 400
    assert ok(c.post(f"{at}/revert", json={"version": 1}))["spec"]["plan"] == g["spec"]["plan"]
    g = ok(c.put(f"{at}/design", json={"plan": [{"name": "ONE", "presses": [12]}, {"name": "TWO", "presses": [0, 7, 24]}]}))
    # build, checks, gates and package are those of every other game
    assert "approve" in c.post(f"{at}/builds").json()["detail"]
    ok(c.post(f"{at}/approve-design", json={"version": g["version"]}))
    b = ok(c.post(f"{at}/builds"))["builds"][0]
    assert b["ok"], b
    b = ok(c.post(f"{at}/builds/{b['id']}/test/logic"))["builds"][0]
    assert b["tests"]["logic"]["ok"] and [x["seen"] for x in b["tests"]["logic"]["checks"]] == ["win", "win"]
    gates = {x["id"]: x["ok"] for x in b["gates"]}
    assert gates["build"] and gates["logic"] and not gates["playtest"] and not gates["approval"] and not gates["emulator"]
    p = ok(c.post(f"{at}/builds/{b['id']}/package", json={"draft": True, "version": "0.1.0"}))
    made = p["builds"][0]["packages"][-1]
    raw = c.get(f"{at}/builds/{b['id']}/files/{made['file']}").content
    names = {n.split("/", 1)[1] for n in zipfile.ZipFile(io.BytesIO(raw)).namelist()}
    assert {"night-shift.prg", "night-shift.d64", "MANUAL.md", "cover.png", "SHA256SUMS"} <= names


def test_an_ai_only_fills_in_the_fields_of_the_new_design(puzzle):
    c = puzzle
    box = c.app.state.container
    box.provider = Model(True, {"design": {"title": "Dark House", "evil": 1}, "set_levels": [{"level": 1, "presses": [3, 9]}]})
    g = ok(c.post(f"{URL}/games", json={"text": "a lamp puzzle", "ai": True}))
    assert g["spec"]["title"] == "DARK HOUSE" and g["spec"]["plan"][0]["presses"] == [3, 9]
    box.provider = Model(True, {"set_levels": [{"level": 1, "presses": [99]}]})
    r = c.post(f"{URL}/games/{g['id']}/change", json={"text": "another board", "ai": True})
    assert r.status_code == 400 and "does not fit" in r.json()["detail"]


def test_the_app_does_not_know_the_test_puzzle(studio):  # noqa: F811
    assert "test-lamps" not in engines.ENGINES and "puzzle" not in engines.STUDIOS
    assert "puzzle" not in {s["id"] for s in ok(studio.get(URL))["studios"]}


def test_conversations_and_rules_work_without_the_adventure_engine():
    """What a role-playing game could use: the data and the rules alone, without pictures, C64 source, editor or service."""
    folder = Path(adventure.__file__).parent
    world = json.loads((folder / "example-last-ferry.json").read_text(encoding="utf-8"))["world"]
    code = f"""
import importlib, json, sys, types
home = types.ModuleType("rules"); home.__path__ = [{str(folder)!r}]; sys.modules["rules"] = home
model, world = importlib.import_module("rules.model"), importlib.import_module("rules.world")
w = world.World(**json.load(sys.stdin))
g = model.Game(model.Rulebook(w))
met = 0
for who in g.book.actors:
    n = g.copy(); n.room = next(a.room for a in w.actors if a.id == who); n.act("talk", who); met += bool(n.node and n.said)
found = model.explore(g.book)
print(met, len(found["endings"]), found["dead"], [m for m in sys.modules if m.startswith("app") or m == "PIL"])
"""
    r = subprocess.run([sys.executable, "-c", code], input=json.dumps(world), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-600:]
    assert r.stdout.split(" ", 3) == ["2", "2", "0", "[]\n"]
