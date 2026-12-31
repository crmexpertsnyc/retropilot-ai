"""Game Studio: designs, builds, evidence, gates and limits. Everything runs on this computer with the simulated C64."""

import asyncio
import hashlib
import io
import json
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from app.ai import costs
from app.gamestudio import checks, emulator, engines, logic, release
from app.gamestudio.agents import AGENTS, Agent, AgentStopped, Runner
from app.gamestudio.build import BuildError, assemble, build, sha256
from app.gamestudio.engines import ENGINES, load
from app.gamestudio.engines.space_shooter import levels
from app.gamestudio.platforms import PLATFORMS
from app.gamestudio.spec import GameSpec, Unsupported, auto_plan, change, from_text
from app.library.media import DiskImage

ASK = (
    "Create a Commodore 64 space shooter with ten levels, joystick support, original SID music, three boss battles, power-ups "
    "and a high-score system."
)


@pytest.fixture(scope="module")
def small():
    spec = GameSpec(title="TINY WAR", levels=2, bosses=1, enemies_per_level=5)
    return spec, build(spec)


# ------------------------------------------------------------------ design
def test_a_sentence_becomes_a_design():
    spec, notes = from_text(ASK)
    assert (spec.levels, spec.bosses, spec.music, spec.genre) == (10, 3, True, "space-shooter")
    assert "D64" in notes[0]  # says where the high score is saved
    assert from_text(ASK) == (spec, notes)
    spec, _ = from_text('A hard red shooter called "Ember Run" with 2 lives, no music and port 1, 5 bosses in 3 levels')
    assert (spec.title, spec.difficulty, spec.palette, spec.lives, spec.music, spec.joystick_port, spec.bosses) == (
        "EMBER RUN",
        "hard",
        "ember",
        2,
        False,
        1,
        3,
    )


def test_what_can_not_be_made_is_said():
    for text in ("a tetris game", "a soccer game", "a space shooter for the Amiga"):
        with pytest.raises(Unsupported):
            from_text(text)
    assert any("20 levels" in n for n in from_text("space shooter with 50 levels")[1])


def test_wishes_change_the_design():
    old = GameSpec()
    for text, field, value in (
        ("Make the enemies faster", "enemy_speed", 125),
        ("Make the ship slower", "player_speed", 75),
        ("Add another boss... add 2 bosses", "bosses", 3),
        ("remove the music", "music", False),
        ("make it harder", "difficulty", "hard"),
        ("rename it to Nova Nine", "title", "NOVA NINE"),
        ("change the colors to green", "palette", "toxic"),
        ("add 3 more levels", "levels", 8),
        ("use joystick port 1", "joystick_port", 1),
    ):
        new, done = change(old, text)
        assert getattr(new, field) == value and done, text
    assert change(old, "please paint my house") == (old, [])
    with pytest.raises(ValueError):
        GameSpec(title="X", run="rm -rf /")


# ------------------------------------------------------------------ build
def test_the_registry_is_complete():
    for e in ENGINES.values():
        assert {"id", "version", "license", "parameters", "limitations", "platforms", "genres"} <= set(e.info)
        folder = checks.logic.__file__.rsplit("logic", 1)[0] + "engines/" + e.generate.__module__.rsplit(".", 1)[-1]
        assert "$0340" in Path(folder, "README.md").read_text(encoding="utf-8")
        example = load(json.loads(Path(folder, "example.json").read_text(encoding="utf-8")))
        assert build(example).d64
        assert set(e.info["parameters"]) <= set(e.studio.Spec.model_fields)


def _tiny(ident="test-tiny", genre="tiny", **more):
    """An engine that is only for these tests: it borrows the rules of the shooter and has a genre of its own."""
    from app.gamestudio.engines import Engine

    old = ENGINES["c64-space-shooter"]
    info = {**old.info, "id": ident, "genres": [genre], "studio": "arcade", "ask": "tiny game", **more}
    return Engine(ident, info, old.generate, old.studio)


def test_a_new_engine_needs_no_change_of_the_page_or_the_service(monkeypatch):
    more = dict(ENGINES)
    engines.register(more, _tiny())
    monkeypatch.setattr(engines, "ENGINES", more)
    arcade = next(x for x in engines.catalog() if x["id"] == "arcade")
    assert arcade["engines"] == ["c64-service-lanes", "c64-space-shooter", "test-tiny"]
    assert engines.choose("c64", "tiny").id == "test-tiny"
    assert "adventure" not in {x["id"] for x in engines.catalog()} or any(e.info["studio"] == "adventure" for e in more.values())
    assert load({"title": "OLD GAME"}).genre == "space-shooter"  # a design from the first days has no genre


@pytest.mark.parametrize(
    "wrong",
    [
        {"ident": "c64-platformer"},
        {"genre": "platformer"},
        {"studio": "dance"},
        {"editor": "../../evil"},
        {"input": "mind"},
        {"actions": ["shell"]},
    ],
)
def test_an_engine_that_is_in_the_way_is_refused(wrong):
    more = dict(ENGINES)
    with pytest.raises(ValueError):
        engines.register(more, _tiny(**wrong))
    assert more == ENGINES


def test_the_choice_of_a_person_is_stronger_than_words():
    find = engines.from_text
    assert find("run and jump through a cave, 3 levels", "platform")[0].genre == "platformer"
    assert find("three levels, very hard", engine="c64-space-shooter")[0].genre == "space-shooter"
    assert find("serve customers at four counters", "arcade")[0].genre == "service-lanes"
    assert find("a space shooter with aliens", "arcade")[0].genre == "space-shooter"
    with pytest.raises(engines.Conflict) as e:
        find("a space shooter with aliens", "platform")
    assert e.value.offers[0] == "c64-space-shooter" and "Arcade Studio" in str(e.value)
    assert find("a space shooter with aliens", "platform", sure=True)[0].genre == "platformer"
    with pytest.raises(engines.Conflict, match="Which kind"):
        find("something nice and blue", "arcade")
    with pytest.raises(Unsupported):
        find("anything", "sports")


def test_the_same_design_gives_the_same_files(small):
    spec, b = small
    again = build(GameSpec(**spec.model_dump()))
    assert (again.prg, again.d64, again.provenance) == (b.prg, b.d64, b.provenance)
    assert b.prg[:2] == b"\x01\x08" and b.provenance["prg_sha256"] == hashlib.sha256(b.prg).hexdigest()
    assert build(spec.model_copy(update={"lives": 5})).prg != b.prg


def test_the_disk_holds_the_program(small):
    spec, b = small
    disk = DiskImage(b.d64, "d64")
    files = disk.directory()
    assert len(b.d64) == 174848 and [f.name.strip() for f in files] == ["TINY WAR", "HISCORE"]
    # follow the chain by hand, as a 1541 does
    sectors = [0] + [21] * 17 + [19] * 7 + [18] * 6 + [17] * 5
    at = lambda t, s: (sum(sectors[:t]) + s) * 256  # noqa: E731
    entry = b.d64[at(18, 1) : at(18, 1) + 32]
    t, s, out = entry[3], entry[4], b""
    while t:
        block = b.d64[at(t, s) : at(t, s) + 256]
        t, s = block[0], block[1]
        out += block[2:] if t else block[2 : s + 1]
    assert out == b.prg and entry[2] == 0x82 and entry[5:13] == b"TINY WAR"
    bam = b.d64[at(18, 0) : at(18, 0) + 256]
    assert sum(bam[4 + 4 * i] for i in range(35)) == 683 - 2 - -(-len(b.prg) // 254) - 1


@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass is not installed")
def test_another_assembler_gives_the_same_bytes(small, tmp_path):
    (tmp_path / "g.asm").write_text(small[1].source)
    subprocess.run(["64tass", "-q", "-a", "--cbm-prg", "-o", "g.prg", "g.asm"], cwd=tmp_path, check=True, capture_output=True)
    assert (tmp_path / "g.prg").read_bytes() == small[1].prg


def test_a_broken_source_is_explained():
    with pytest.raises(BuildError) as e:
        assemble("* = $0801\nhere:   LDA nowhere\n")
    assert e.value.problems[0]["near"] == "here" and e.value.problems[0]["hint"]


@pytest.mark.parametrize(
    "fields",
    [
        {
            "levels": 1,
            "bosses": 0,
            "power_ups": [],
            "music": False,
            "sound_effects": False,
            "joystick_port": 1,
            "extra_life": False,
        },
        {
            "levels": 20,
            "bosses": 10,
            "difficulty": "hard",
            "enemies_per_level": 60,
            "enemy_speed": 250,
            "enemy_fire": 250,
            "palette": "ice",
        },
        {"title": "I", "tagline": "", "author": "", "palette": "violet", "lives": 9, "mood": "calm"},
        {"title": "WWWWWWWWWWWWWWWWWWWWW", "palette": "toxic"},
        {"title": "MISSION TO THE OUTER", "palette": "ember"},
    ],
)
def test_every_corner_of_the_design_builds_and_starts(fields):
    spec = GameSpec(**{"title": "CORNERS", **fields})
    b = build(spec)
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(20):
        t = m.frame()
    assert t.state == "title"
    m.frame(logic.FIRE)
    for _ in range(400):
        t = m.frame(logic.pilot(m))
    assert t.state in ("play", "clear", "win", "over") and t.score > 0


def test_the_rules_hold_on_both_tv_standards(small):
    got = checks.logic_test(small[1], small[0])
    assert got["ok"], [c for c in got["checks"] if not c["ok"]]
    assert not checks.logic_test(small[1], small[0].model_copy(update={"lives": 4}))["ok"]  # it can fail


def test_the_emulator_report_is_judged():
    def tele(**x):
        return {"telemetry": {"state": 2, "pal": True, "x": 80, "kills": 0, "score": 0, **x}}

    steps = [
        {"do": "find", "sameProgram": True},
        {"id": "begun", "do": "hold", **tele(state=1)},
        {"id": "ready", "do": "until", "met": True, **tele()},
        {"id": "left", "do": "hold", **tele(x=50)},
        {"id": "right", "do": "hold", **tele(x=90)},
        {"id": "pause", "do": "stopkey", **tele(state=6)},
        {"id": "resume", "do": "stopkey", **tele()},
        {"id": "played", "do": "play", **tele(kills=3, score=150)},
    ]
    assert emulator.judge({"ok": True, "steps": steps, "fps": 50}, True)["ok"]
    assert not emulator.judge({"ok": True, "steps": steps, "fps": 50}, False)["ok"]
    assert not emulator.judge({"ok": True, "steps": steps, "fps": 30}, True)["ok"]
    assert not emulator.judge({"ok": True, "steps": [{**steps[0], "sameProgram": False}, *steps[1:]], "fps": 50}, True)["ok"]
    assert not emulator.judge({}, True)["ok"]


# ------------------------------------------------------------------ release
def evidence(spec, b):
    ok = {"ok": True, "at": "2026-01-01", "checks": [{"id": k, "ok": True} for k in ("fire", "left", "right", "pause")]}
    return {
        "id": "b1",
        "version": 1,
        "ok": True,
        "sha256": sha256(b.prg),
        "provenance": b.provenance,
        "hardware": [],
        "approved": "x",
        "tests": {"logic": ok, "emulator-pal": ok, "emulator-ntsc": ok},
        "playtests": [{"verdict": "good", "serious": False, "target": "vice-pal", "at": "2026-01-02"}],
    }


def test_built_is_not_tested_and_simulated_is_not_hardware(small):
    spec, b = small
    targets = PLATFORMS["c64"].to_dict()["targets"]
    e = evidence(spec, b)
    state = lambda e: {t["id"]: t["state"] for t in release.compatibility(e, targets)}  # noqa: E731
    assert state({**e, "tests": {}, "playtests": []}) == {t["id"]: "not tested" for t in targets}
    assert state(e) == {"vice-pal": "human playtested", "vice-ntsc": "emulator validated", "c64-ultimate": "not tested"}
    run = {"simulated": True, "verified": False, "at": ""}
    assert state({**e, "hardware": [run]})["c64-ultimate"] == "not tested"
    assert state({**e, "hardware": [{**run, "simulated": False, "verified": True}]})["c64-ultimate"] == "hardware validated"
    assert state({**e, "hardware": [{**run, "simulated": False}]})["c64-ultimate"] == "failed"


def test_each_gate_can_stop_a_release(small):
    spec, b = small
    e, project = evidence(spec, b), {"nameChecked": spec.title}
    open_ = lambda e, p=project: {g["id"] for g in release.gates(spec, e, p) if not g["ok"]}  # noqa: E731
    assert open_(e) == set()
    assert open_(e, {"nameChecked": "OTHER"}) == {"name"}
    assert open_({**e, "approved": None}) == {"approval"}
    assert open_({**e, "playtests": []}) == {"playtest", "defects"}
    assert open_({**e, "tests": {}}) == {"logic", "emulator", "controls"}
    assert "defects" in open_(
        {**e, "playtests": [*e["playtests"], {"verdict": "bad", "serious": True, "target": "vice-pal", "at": ""}]}
    )


def test_the_package_is_complete_and_repeatable(small):
    spec, b = small
    files = {"game.prg": b.prg, "game.d64": b.d64, "source.asm": b.source.encode(), "screenshots/title.png": b"x"}
    args = (spec, files, evidence(spec, b), {"nameChecked": spec.title}, PLATFORMS["c64"].to_dict()["targets"], "1.0.0")
    name, data, sums = release.package(*args, False)
    assert name == "tiny-war-1.0.0.zip" and release.package(*args, False)[1] == data
    z = zipfile.ZipFile(io.BytesIO(data))
    inside = {n.split("/", 1)[1]: z.read(n) for n in z.namelist()}
    assert {
        "tiny-war.prg",
        "tiny-war.d64",
        "cover.png",
        "MANUAL.md",
        "LICENSES.md",
        "COMPATIBILITY.md",
        "store/LISTING.md",
        "SHA256SUMS",
        "source/game.asm",
        "PROVENANCE.json",
    } <= set(inside)
    assert all(hashlib.sha256(inside[k]).hexdigest() == h for k, h in sums.items()) and len(sums) == len(inside) - 1
    assert b"not tested" in inside["COMPATIBILITY.md"] and b"Permission is hereby granted" in inside["LICENSES.md"]
    name, data, _ = release.package(*args, True, False)
    assert name == "tiny-war-1.0.0-draft.zip"
    assert not any("source/" in n for n in zipfile.ZipFile(io.BytesIO(data)).namelist())


# ------------------------------------------------------------------ agents
async def test_agents_keep_their_limits(tmp_path, monkeypatch):
    r, seen = Runner(lambda: tmp_path), []
    monkeypatch.setitem(AGENTS, "build", Agent("build", "Build", "", "", "", (), seconds=0.05))
    with pytest.raises(AgentStopped, match="longer than"):
        await r.run("build", lambda: asyncio.sleep(5), seen.append)
    assert seen[-1]["state"] == "timed out" and not r._tasks

    async def nested():
        await r.run("qa", lambda: asyncio.sleep(0), seen.append)

    with pytest.raises(AgentStopped, match="another agent"):
        await r.run("design", nested, seen.append)

    count = []

    async def shaky():
        count.append(1)
        if len(count) < 2:
            raise OSError("browser crashed")
        return "fine"

    assert await r.run("emulator", shaky, seen.append) == "fine" and seen[-1]["tries"] == 2
    with pytest.raises(AgentStopped, match="not built"):
        await r.run("market", shaky, seen.append)


async def test_the_switch_stops_what_runs(tmp_path):
    r, seen = Runner(lambda: tmp_path), []
    job = asyncio.create_task(r.run("qa", lambda: asyncio.sleep(30), seen.append))
    await asyncio.sleep(0.05)
    r.set_control(stopped=True)
    with pytest.raises(AgentStopped):
        await job
    assert seen[-1]["state"] == "stopped"
    with pytest.raises(AgentStopped):
        await r.run("build", lambda: asyncio.sleep(0), seen.append)
    r.set_control(stopped=False, agent="build", on=False)
    with pytest.raises(AgentStopped, match="switched off"):
        await r.run("build", lambda: asyncio.sleep(0), seen.append)
    (tmp_path / "control.json").write_text("{broken")
    assert r.control()["stopped"]


# ------------------------------------------------------------------ the whole way
URL = "/api/gamestudio"


def test_off_until_someone_switches_it_on(app_client):
    with app_client() as c:
        assert c.get(URL).json() == {"enabled": False}
        assert c.post(f"{URL}/games", json={"text": "space shooter"}).status_code == 409
        c.put("/api/settings", json={"GAME_STUDIO_ENABLED": True})
        assert c.get(URL).json()["enabled"]


@pytest.fixture
def studio(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def test_from_a_sentence_to_a_package(studio, monkeypatch):
    c = studio
    g = ok(c.post(f"{URL}/games", json={"text": "space shooter with 2 levels and one boss"}))
    at = f"{URL}/games/{g['id']}"
    assert g["stage"] == "DESIGN" and g["usd"] == 0
    assert "approve" in c.post(f"{at}/builds").json()["detail"]
    g = ok(c.post(f"{at}/change", json={"text": "make the enemies faster"}))
    assert g["understood"] and g["version"] == 2 and g["answer"] == ["Enemy speed: 100 to 125"]
    assert not ok(c.post(f"{at}/change", json={"text": "hello there"}))["understood"]
    assert c.put(f"{at}/design", json={"levels": 99}).status_code == 400
    assert c.put(f"{at}/design", json={"shell": "x"}).status_code == 400
    g = ok(c.post(f"{at}/revert", json={"version": 1}))
    assert g["version"] == 3 and g["spec"]["enemy_speed"] == 100 and len(g["versions"]) == 3
    assert c.post(f"{at}/approve-design", json={"version": 2}).status_code == 400
    ok(c.post(f"{at}/approve-design", json={"version": 3}))
    b = ok(c.post(f"{at}/builds"))["builds"][0]
    to = f"{at}/builds/{b['id']}"
    assert b["ok"] and hashlib.sha256(c.get(f"{to}/files/game.prg").content).hexdigest() == b["sha256"]
    assert c.get(f"{to}/files/cover.png").content[:4] == b"\x89PNG"
    for bad in ("symbols.json", "../../project.json", "%2e%2e/%2e%2e/project.json", "emulator-pal/../../../project.json"):
        assert c.get(f"{to}/files/{bad}").status_code in (400, 404)
    g = ok(c.post(f"{to}/test/logic"))
    assert g["builds"][0]["tests"]["logic"]["ok"] and g["stage"] == "TEST"

    # the simulated C64 is never evidence for a real one
    h = ok(c.post(f"{to}/hardware"))["builds"][0]
    assert h["hardware"][0]["simulated"] and not h["hardware"][0]["verified"]
    assert {x["id"]: x["state"] for x in h["compatibility"]}["c64-ultimate"] == "not tested"

    # a draft can be packed early, a release can't be approved early
    p = ok(c.post(f"{to}/package", json={"version": "1.0.0"}))["builds"][0]["packages"][0]
    assert p["draft"] and p["file"].endswith("-draft.zip")
    monkeypatch.setattr("app.api.bbs_api.is_local", lambda scope: False)
    assert c.post(f"{to}/approve").status_code == 403  # another computer on the network, no password set
    monkeypatch.setattr("app.api.bbs_api.is_local", lambda scope: True)
    assert "Still open" in c.post(f"{to}/approve").json()["detail"]

    async def fake(files, out, *, pal=True, port=2, spec=None):
        out.mkdir(parents=True, exist_ok=True)
        (out / "title.png").write_bytes(b"\x89PNG")
        return {
            "kind": "emulator",
            "ok": True,
            "checks": [{"id": k, "ok": True} for k in ("fire", "left", "right", "pause")],
            "screenshots": ["title.png"],
            "facts": {},
        }

    monkeypatch.setattr(emulator, "run", fake)
    monkeypatch.setattr(emulator, "available", lambda: {"ok": True, "why": None})
    ok(c.post(f"{to}/test/emulator-pal"))
    assert ok(c.post(f"{to}/test/emulator-ntsc"))["stage"] == "HUMAN PLAYTEST"
    assert c.post(f"{to}/playtest", json={"verdict": "good", "serious": True, "target": "vice-pal"}).status_code == 400
    assert ok(c.post(f"{to}/playtest", json={"verdict": "good", "target": "vice-pal", "minutes": 9}))["stage"] == "APPROVAL"
    assert "trademarks" in c.post(f"{to}/approve").json()["detail"]
    ok(c.post(f"{at}/name-checked", json={"title": g["spec"]["title"]}))
    assert ok(c.post(f"{to}/approve"))["stage"] == "RELEASE"
    p = ok(c.post(f"{to}/package", json={"version": "1.0.0"}))["builds"][0]["packages"][-1]
    z = zipfile.ZipFile(io.BytesIO(c.get(f"{to}/files/{p['file']}").content))
    assert not p["draft"] and any(n.endswith("screenshots/title.png") for n in z.namelist())

    game_id = ok(c.post(f"{to}/library"))["builds"][0]["gameId"]
    assert game_id and ok(c.get(f"/api/games/{game_id}/input-profile"))["joystickOnly"] is True
    pid = ok(c.post(f"{to}/editor"))["projectId"]
    assert ok(c.get(f"/api/projects/{pid}"))["check"] == []
    n = ok(c.get(URL))["numbers"]
    assert (n["games"], n["builds"], n["emulator"], n["hardware"], n["approved"]) == (1, 1, 1, 0, 1)

    # a changed design starts again, and its evidence does not carry over
    assert ok(c.post(f"{at}/change", json={"text": "add 1 level"}))["stage"] == "DESIGN"


def test_the_page_can_ask_before_a_game_is_made(studio):
    got = ok(studio.post(f"{URL}/match", json={"text": "jump over aliens in a platform game in space"}))["matches"]
    assert {x["engine"] for x in got} == {"c64-platformer", "c64-space-shooter"}
    r = studio.post(f"{URL}/games", json={"text": "a space shooter with aliens", "studio": "platform"})
    assert r.status_code == 400 and "Arcade Studio" in r.json()["detail"]
    assert ok(studio.get(URL))["projects"] == []
    made = ok(studio.post(f"{URL}/games", json={"text": "a space shooter with aliens", "studio": "arcade"}))
    assert made["engine"]["studio"] == "arcade" and made["engine"]["editor"] == "waves"
    seen = ok(studio.get(URL))
    assert seen["projects"][0]["studio"] == "arcade"
    assert all(e in [x["id"] for x in seen["engines"]] for s in seen["studios"] for e in s["engines"])


def test_a_changed_build_is_noticed(studio):
    c = studio
    g = ok(c.post(f"{URL}/games", json={"text": "space shooter with 1 level"}))
    at = f"{URL}/games/{g['id']}"
    ok(c.post(f"{at}/approve-design", json={"version": 1}))
    b = ok(c.post(f"{at}/builds"))["builds"][0]
    f = c.app.state.container.gamestudio.root / g["id"] / "builds" / b["id"] / "game.prg"
    f.write_bytes(f.read_bytes()[:-1] + b"\x00\x00")
    assert "were changed" in c.post(f"{at}/builds/{b['id']}/test/logic").json()["detail"]


def test_only_people_decide(studio):
    c = studio
    g = ok(c.post(f"{URL}/games", json={"text": "space shooter"}))
    mcp = {"X-C64-Source": "mcp"}
    assert c.get(f"{URL}/games/{g['id']}", headers=mcp).status_code == 200
    for path, body in (
        ("approve-design", {"version": 1}),
        ("builds", None),
        ("change", {"text": "faster"}),
        ("name-checked", {"title": "X"}),
    ):
        assert c.post(f"{URL}/games/{g['id']}/{path}", json=body, headers=mcp).status_code == 403, path
    assert c.put(f"{URL}/agents", json={"stopped": False}, headers=mcp).status_code == 403


class Model:
    model = "claude-opus-5-6"

    def __init__(self, local, reply):
        self.local, self.reply, self.asked = local, reply, []

    def describe(self):
        return {
            "provider": "ollama" if self.local else "anthropic",
            "model": self.model,
            "baseUrl": "",
            "configured": True,
            "local": self.local,
        }

    configured = True

    async def complete(self, system, user, max_tokens=None, timeout=None, **_):  # noqa: ANN001, ANN003
        self.asked.append(user)
        if not self.local:
            costs.claude_used(self.model, {"input_tokens": 1000, "output_tokens": 500})
        return json.dumps(self.reply)


def test_ai_only_fills_in_checked_fields_and_only_when_allowed(studio):
    c = studio
    box = c.app.state.container
    good = {
        "design": {"title": "Cold Orbit", "levels": 7, "joystick_port": 1, "platform": "amiga", "evil": "x"},
        "notes": ["No story."],
    }
    box.provider = Model(True, good)
    g = ok(c.post(f"{URL}/games", json={"text": "a moody space shooter", "ai": True}))
    assert (g["spec"]["title"], g["spec"]["levels"], g["spec"]["platform"], g["usd"]) == ("COLD ORBIT", 7, "c64", 0)
    assert g["notes"] == ["No story."] and g["versions"][0]["by"] == "ai"

    box.provider = cloud = Model(False, good)
    r = c.post(f"{URL}/games", json={"text": "a moody space shooter", "ai": True})
    assert r.status_code == 400 and "may not send" in r.json()["detail"] and not cloud.asked

    at = f"{URL}/games/{g['id']}/change"
    c.app.state.container.config.update({"GAME_STUDIO_CLOUD_AI": True, "GAME_STUDIO_USD_LIMIT": 0.07})
    box.provider = cloud
    assert ok(c.post(at, json={"text": "make it better", "ai": True}))["usd"] == pytest.approx(0.014)
    assert "limit is reached" in c.post(at, json={"text": "make it better", "ai": True}).json()["detail"]
    assert len(cloud.asked) == 1

    # single levels: only what is given changes, and it is checked like everything else
    row = {"enemies": ["hunter"], "count": 4, "formation": "row"}
    box.provider = Model(True, {"set_levels": [{"level": 3, "boss": True, "waves": [row]}]})
    before = ok(c.get(f"{URL}/games/{g['id']}"))
    g3 = ok(c.post(at, json={"text": "a row of hunters in level 3", "ai": True}))
    assert g3["answer"] == ["Bosses: 1 to 2", "Level 3: 4 hunters in a row, and a boss"]
    assert g3["plan"][2]["speed"] == before["plan"][2]["speed"] and g3["plan"][3] == before["plan"][3]
    for wrong in (
        [{"level": 99}],
        ["x"],
        [{"level": 1, "waves": [{**row, "count": 7}]}],
        [{"level": 1, "shell": 1}],
        [{"level": 1, "speed": "x"}],
    ):
        box.provider = Model(True, {"design": {}, "set_levels": wrong})
        assert "does not fit" in c.post(at, json={"text": "a row of hunters", "ai": True}).json()["detail"]
    assert ok(c.get(f"{URL}/games/{g['id']}"))["version"] == g3["version"]

    box.provider = Model(True, {"design": {"levels": 400}})
    r = c.post(at, json={"text": "more levels", "ai": True})
    assert "does not fit" in r.json()["detail"]
    assert ok(c.get(f"{URL}/games/{g['id']}"))["runs"][0]["state"] == "failed"


# ------------------------------------------------------------------ the high score on disk
def _finish(m, y, score):
    """A game that ends with this score."""
    for _ in range(5):
        m.frame()
    m.frame(logic.FIRE)
    for _ in range(140):
        m.frame()
    m.memory[y["score"] : y["score"] + 6] = bytes(int(d) for d in f"{score:06d}")
    m.memory[y["lives"]], m.memory[y["state"]], m.memory[y["pdead"]] = 0, 2, 1
    assert m.frame().state == "over"


def test_the_high_score_stays_on_the_disk(small):
    spec, b = small
    y = b.symbols
    ((name, first),) = ENGINES["c64-space-shooter"].disk_files(spec)
    assert name == "HISCORE" and first in b.d64
    disk = {name: first}

    def shown(m):
        return int("".join(map(str, m.memory[y["hiscore"] : y["hiscore"] + 6])))

    m = logic.Machine(b.prg, y, disk=disk)
    assert shown(m) == 5000
    _finish(m, y, 4999)
    assert disk == {name: first}  # no record, nothing written
    m = logic.Machine(b.prg, y, disk=disk)
    _finish(m, y, 12340)
    assert len(disk[name]) == 13 and disk[name] != first
    for _ in range(300):  # the game goes on as if nothing had happened
        t = m.frame()
    assert t.state == "over"
    m = logic.Machine(b.prg, y, disk=disk)
    assert shown(m) == 12340


def test_only_the_games_own_disk_is_written(small):
    spec, b = small
    ((name, first),) = ENGINES["c64-space-shooter"].disk_files(spec)
    other = ENGINES["c64-space-shooter"].disk_files(GameSpec(title="ANOTHER"))[0][1]
    broken = first[:-1] + bytes((first[-1] ^ 1,))
    for disk in (None, {}, {name: other}, {name: broken}, {name: first[:-1]}, {"LETTER": b"dear"}):
        before = None if disk is None else dict(disk)
        m = logic.Machine(b.prg, b.symbols, disk=disk)
        _finish(m, b.symbols, 99990)
        assert disk == before
        assert m.memory[b.symbols["hiscore"] : b.symbols["hiscore"] + 6] == bytes((0, 9, 9, 9, 9, 0))
    # the free Open ROMs KERNAL hangs when it writes a file: only read with it
    prg = b.prg + bytes(0xE4B9 - 0x0801 - len(b.prg) + 2) + b"OR"
    disk = {name: first}
    m = logic.Machine(prg, b.symbols, disk=disk)
    _finish(m, b.symbols, 99990)
    assert disk == {name: first} and m.memory[b.symbols["hsok"]] == 2


# ------------------------------------------------------------------ levels made by hand
WAVES = [
    {"enemies": ["drifter"], "count": 6, "formation": "row", "pause": 5},
    {"enemies": ["hunter"], "count": 5, "formation": "sides", "gap": 10, "pause": 10},
    {"enemies": ["weaver"], "count": 7, "formation": "stairs-right", "gap": 12},
    {"enemies": ["bruiser"], "count": 8, "formation": "stairs-left", "gap": 12, "wait": True},
    {"enemies": ["drifter", "bruiser"], "count": 4, "formation": "left", "gap": 5},
    {"enemies": ["weaver"], "count": 3, "formation": "right", "gap": 20, "pause": 250},
    {"enemies": ["drifter", "weaver", "hunter", "bruiser"], "count": 5, "gap": 5},
]
STARTS = [  # in steps of 2 dots
    [23, 48, 73, 98, 123, 148],
    [22, 149, 22, 149, 22],
    [54, 66, 78, 90, 102, 114, 102],
    [149, 124, 99, 74, 49, 24, 49, 74],
    [22] * 4,
    [117] * 3,
]


def test_waves_come_as_they_were_drawn():
    spec = GameSpec(plan=[{"waves": [{"count": 1}]}, {"boss": True, "waves": WAVES}, {"waves": WAVES[::-1]}])
    assert (spec.levels, spec.bosses) == (3, 1)
    b = build(spec)
    y, m = b.symbols, logic.Machine(b.prg, b.symbols)
    for _ in range(5):
        m.frame()
    m.frame(logic.FIRE)
    m.memory[y["level"]], m.memory[y["state"]], m.memory[y["timer"]] = 0, 3, 1  # on to the second level
    seen, before = [], [0] * 7
    for n in range(4000):
        m.memory[y["pinv"]] = 100  # nothing hits the ship
        wave = m.memory[y["wave"]]
        t = m.frame()
        now = list(m.memory[y["est"] : y["est"] + 7])
        for i in range(6, 0, -1):
            if now[i] and not before[i]:
                seen.append((wave, m.memory[y["ebx"] + i], m.memory[y["ety"] + i], n))
        if n % 3 == 0 and sum(map(bool, now)) == 6 or n > 1200:  # makes room, as a good player would
            m.memory[y["est"] + 1 : y["est"] + 7] = bytes(6)
            now = [0] * 7
        before = now
        if t.state != "play" and seen:
            break
    waves = [[s for s in seen if s[0] == w + 1] for w in range(7)]  # the first level has wave 0
    assert [len(w) for w in waves] == [w["count"] for w in WAVES]
    for w, starts in zip(waves, STARTS, strict=False):  # a hunter has already made its first step to the ship
        assert all(abs(s[1] - x) <= (s[2] == 2) for s, x in zip(w, starts, strict=True)), (w, starts)
    assert {s[2] for s in waves[0]} == {0} and {s[2] for s in waves[1]} == {2} and {s[2] for s in waves[4]} <= {0, 3}
    assert len({s[3] for s in waves[0]}) == 1  # a row comes all at once
    assert m.memory[y["bossst"]]  # and then the boss


def test_levels_made_by_hand_are_kept_when_numbers_change():
    auto = GameSpec(levels=4, bosses=1)
    spec = GameSpec(**{**auto.model_dump(), "plan": [x.model_dump() for x in auto_plan(auto)]})
    assert levels(spec) == levels(auto)  # written down, they are the same levels
    longer = change(spec, "add 2 levels")[0]
    assert longer.levels == len(longer.plan) == 6 and longer.plan[:4] == spec.plan
    assert change(spec, "add 2 bosses")[0].bosses == 3
    assert [x.waves[0].count for x in change(spec, "more enemies")[0].plan] == [22, 25, 28, 30]
    assert change(spec, "make the enemies faster")[0].plan == spec.plan
    assert spec.changed({"levels": 2, "bosses": 0}).levels == 2 and spec.changed({"plan": []}).plan == []


def test_a_level_has_limits(studio):
    c = studio
    g = ok(c.post(f"{URL}/games", json={"text": "a space shooter with 2 levels"}))
    at = f"{URL}/games/{g['id']}/design"
    wave = {"count": 3}
    for plan, words in (
        ([{"waves": []}], "Level 1"),
        ([{"waves": [wave]}, {"waves": [wave, {"count": 7, "formation": "row"}]}], "Level 2, wave 2: a row has at most 6"),
        ([{"waves": [{"count": 99, "gap": 250}]}], "Level 1: a level lasts at most 3 minutes"),
        ([{"waves": [wave], "boss": True}] * 11, "at most 10 bosses"),
        ([{"waves": [{"count": 3, "shell": "x"}]}], "Level 1, wave 1, shell"),
    ):
        r = c.put(at, json={"plan": plan})
        assert r.status_code == 400 and words in r.json()["detail"], r.text
    g2 = ok(c.put(at, json={"plan": [g["plan"][0], {"boss": True, "waves": [wave]}]}))
    changes = g2["versions"][0]["changes"]
    assert g2["version"] == 2 and "Level 2: 3 drifters, and a boss; speed 140 to 100; fire 157 to 100" in changes
    assert g2["levels"][1]["enemies"] == 3 and g2["plan"] == g2["spec"]["plan"]
    assert ok(c.put(at, json={"plan": []}))["plan"] == g["plan"]


def test_a_level_can_be_tried_before_it_is_saved(studio):
    c = studio
    g = ok(c.post(f"{URL}/games", json={"text": "a space shooter with 3 levels"}))
    at = f"{URL}/games/{g['id']}"
    assert c.get(f"{at}/try.prg").status_code == 400
    plan = [g["plan"][0], {"waves": [{"enemies": ["hunter"], "count": 2, "gap": 5, "pause": 1}]}]
    got = ok(c.post(f"{at}/try", json={"level": 2, "plan": plan}))
    prg = c.get(f"{at}/try.prg").content
    assert hashlib.sha256(prg).hexdigest() == got["sha256"] and got["joystickPort"] == 2
    assert g["spec"]["two_players"]  # to try a level, one player is enough
    b = build(GameSpec(**g["spec"]).changed({"plan": plan, "two_players": False}))
    assert len(prg) == len(b.prg) and sum(x != y for x, y in zip(prg, b.prg, strict=True)) == 1  # only where it begins
    m = logic.Machine(prg, b.symbols)
    for _ in range(5):
        m.frame()
    m.frame(logic.FIRE)
    for _ in range(200):
        t = m.frame()
    assert t.level == 2 and t.state == "play"
    assert m.memory[b.symbols["ety"] + 6] == 2
    now = ok(c.get(at))
    assert now["version"] == 1 and now["builds"] == [] and now["approved"] is None and now["runs"] == g["runs"]
    assert c.post(f"{at}/try", json={"level": 3, "plan": plan}).status_code == 400
    assert "Level 1" in c.post(f"{at}/try", json={"level": 1, "plan": [{"waves": []}]}).json()["detail"]
    ok(c.put(f"{URL}/agents", json={"stopped": True}))
    assert c.post(f"{at}/try", json={"level": 1}).status_code == 409


@pytest.mark.parametrize(
    ("text", "answer"),
    [
        ("level 3 should be all hunters from both sides", ["Level 3: 20 hunters from both sides"]),
        (
            "levels 2 and 4 much harder",
            ["Level 2: speed 76 to 106; fire 80 to 112", "Level 4: speed 119 to 167; fire 119 to 167"],
        ),
        ("add a boss to level 3", ["Level 3: 20 mixed enemies, and a boss"]),
        ("no boss in the last level", ["Level 5: 24 mixed enemies"]),
        (
            "level 2: 5 hunters, then a row of drifters, then 8 bruisers as stairs to the left",
            ["Level 2: 5 hunters, then 6 drifters in a row, then 8 bruisers as stairs to the left"],
        ),
        ("two rows of 4 hunters in level 1", ["Level 1: 2 times 4 hunters in a row"]),
        ("start level 2 with a row of 5 bruisers", ["Level 2: 5 bruisers in a row, then 18 mixed enemies"]),
        ("level 4 without hunters", ["Level 4: 22 weavers and bruisers"]),
        ("add 5 enemies to level 1", ["Level 1: 21 drifters and weavers"]),
        ("the first 2 levels only drifters", ["Level 1: 16 drifters", "Level 2: 18 drifters"]),
        ("remove level 2", ["Levels: 5 to 4"]),
        ("level 2 all weavers. Make the ship faster", ["Level 2: 18 weavers", "Ship speed: 100 to 125"]),
        ("all levels faster", ["Enemy speed: 100 to 125"]),
        ("set levels to 8", ["Levels: 5 to 8"]),
        ("level 1 hello", []),
    ],
)
def test_wishes_for_single_levels(text, answer):
    spec = GameSpec(levels=5)
    new, told = change(spec, text)
    assert told == answer and (new != spec) == bool(answer)
    assert GameSpec(**new.model_dump()) == new


def test_a_first_sentence_can_name_levels():
    text = "space shooter with 4 levels and 2 bosses. The last level has 3 rows of bruisers. No boss in level 2"
    spec, _ = from_text(text)
    assert (spec.levels, spec.bosses) == (4, 1) and [w.formation for w in spec.plan[3].waves] == ["row"] * 3
    with pytest.raises(Unsupported, match="no level 9"):
        change(spec, "level 9 with hunters")
