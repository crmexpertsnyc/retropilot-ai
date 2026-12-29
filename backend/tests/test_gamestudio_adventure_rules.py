"""Game Studio: stories of adventures that work and that don't, and random play on the C64 against the rules in Python."""

import copy
import json
import random

import pytest

from app.gamestudio import checks, engines, logic
from app.gamestudio.build import BuildError, build
from app.gamestudio.engines.adventure import MOST_TILES, art
from app.gamestudio.engines.adventure.model import Game, Rulebook, explore
from app.gamestudio.engines.adventure.pilot import Player, run
from app.gamestudio.engines.adventure.review import review, story, wrong
from app.services.gamestudio import GameStudio

ENGINE = engines.ENGINES["c64-adventure"]


def example(change):
    data = copy.deepcopy(ENGINE.example)
    change(data["world"])
    return engines.load(data)


def thing(w, name):
    return next(o for r in w["rooms"] for o in r["objects"] if o["id"] == name)


def rule(verb, what, *then, other="", when=(), **more):
    return {"verb": verb, "what": what, "other": other, "when": list(when), "then": list(then), **more}


def do(kind, what="", value="", text="", **more):
    return {"do": kind, "what": what, "value": value, "text": text, **more}


def lab(w):
    """Every kind of test and deed, two people, two endings, and things that are put together."""
    w["flags"] += ["lamp_on", "warned"]
    w["counters"] = ["knocks"]
    w["items"] += [
        {"id": "wire", "name": "Wire", "carried": True},
        {"id": "bulb", "name": "Bulb", "carried": True},
        {"id": "torch", "name": "Torch", "room": "hall", "at": [16, 2], "takes": False, "stand": {"at": [15, 9]}, "alone": True},
    ]
    w["actors"].append({"id": "cat", "name": "Cat", "room": "archive", "place": {"at": [9, 9]}, "present": False, "hair": "bald"})
    w["rules"][:0] = [
        rule("use", "wire", do("lose", "wire"), do("lose", "bulb"), do("take", "torch"), do("say", text="Light!"), other="bulb"),
        rule("use", "torch", do("flag", "lamp_on"), do("sound", value="machine"), when=[{"test": "not_flag", "what": "lamp_on"}]),
        rule("use", "torch", do("clear", "lamp_on"), when=[{"test": "flag", "what": "lamp_on"}]),
        rule("push", "door", do("add", "knocks", 1), do("wait", value=3), when=[{"test": "below", "what": "knocks", "value": 3}]),
        rule("push", "door", do("say", "guard", text="Stop that. Go home."), do("end", "thrown_out"),
             when=[{"test": "least", "what": "knocks", "value": 3}, {"test": "here", "what": "guard"}]),
        rule("look", "cabinet", do("show", "cat"), do("add", "knocks", -2), do("say", text="A cat jumps out."),
             when=[{"test": "away", "what": "cat"}], once=True),
        rule("give", "torch", do("hide", "cat"), do("walk", at=[6, 9], face="left"), do("place", "torch"), other="cat"),
        rule("pull", "desk", do("go", "archive", at=[5, 9]), when=[{"test": "visited", "what": "archive"},
             {"test": "lacks", "what": "torch"}, {"test": "not_state", "what": "door", "value": "locked"}]),
        rule("take", "torch", do("take", "torch"), when=[{"test": "placed", "what": "torch"}]),
    ]  # fmt: skip
    w["endings"].append({"id": "thrown_out", "title": "Out in the rain", "text": "The guard is stronger.", "good": False})


# ------------------------------------------------------------------ stories that can't be finished
def lock_in_itself(w):
    """The pass lies behind the door that it opens."""
    i = w["items"][0]
    i.update(room="archive", at=[10, 5], stand={"at": [10, 9]})


def used_up(w):
    """The only pass can be thrown away."""
    w["rules"].insert(0, rule("give", "pass", do("lose", "pass"), do("say", text="He eats it."), other="guard"))


def no_way_out(w):
    """A conversation that goes round and round."""
    w["talks"][0]["nodes"] = [
        {"id": "a", "say": "What?", "choices": [{"say": "Nothing.", "to": "b"}]},
        {"id": "b", "say": "Why?", "choices": [{"say": "Because.", "to": "a"}]},
    ]


def cut_off(w):
    """A wall stands between the player and the door."""
    floor = w["rooms"][0]["floor"]
    w["rooms"][0]["floor"] = [x[:12] + "." + x[13:] for x in floor]


def test_a_key_behind_its_own_lock():
    spec = example(lock_in_itself)
    assert wrong(spec) == []  # every part is fine; only the story is not
    r = story(spec)
    assert r["verdict"] == "broken" and not r["endings"]
    assert {f["where"] for f in r["findings"]} == {"endings.home", "rooms.archive"}


def test_a_thing_that_is_needed_can_be_lost():
    r = story(example(used_up))
    assert r["verdict"] == "broken" and r["endings"] and r["dead"]  # one good way proves nothing about the others
    assert r["dead_way"][-1] == "Give Pass to Guard"
    assert "Give Pass to Guard" in r["findings"][0]["message"]


def test_the_same_loss_is_fine_as_an_ending():
    def meant(w):
        used_up(w)
        w["rules"][0]["then"][1] = do("end", "hungry")
        w["endings"].append({"id": "hungry", "title": "No pass, no page", "good": False})

    r = story(example(meant))
    assert r["verdict"] == "solvable" and {(e["id"], e["good"]) for e in r["endings"]} == {("home", True), ("hungry", False)}


@pytest.mark.parametrize(
    "change, where, said",
    [(no_way_out, "talks.guard_talk.a", "left"), (cut_off, "rooms.hall.floor", "separate")],
)
def test_faults_that_stop_a_build(change, where, said):
    spec = example(change)
    found = wrong(spec)
    assert any(f["where"] == where and said in f["message"] and f["fix"] for f in found), found
    assert review(spec)["story"] is None
    with pytest.raises(BuildError):
        build(spec)


def broken_reference(w):
    w["rules"][0]["then"][1]["what"] = "gate"


def two_names(w):
    w["items"][1]["id"] = "pass"


def in_the_wall(w):
    w["place"]["at"] = [0, 0]


def covered(w):
    d = thing(w, "door")
    w["rooms"][0]["objects"].append({**copy.deepcopy(d), "id": "copy", "to": "", "size": d["size"]})


@pytest.mark.parametrize("change", [broken_reference, two_names, in_the_wall, covered])
def test_each_fault_names_its_place_and_a_repair(change):
    found = wrong(example(change))
    assert found and all(f["where"] and f["message"] and f["fix"] for f in found)


def test_what_is_too_big_is_refused_with_counts():
    def long(w):
        w["rules"] += [rule("push", "sign", do("say", text=f"{n} " + "word and " * 40)) for n in range(150)]

    found = wrong(example(long))
    assert "bytes" in found[0]["message"] and "Save" in found[0]["fix"] and "texts" in found[0]["fix"]

    letters = list(art.starter()[0])

    def colorful(w):
        for n, x in enumerate(letters[:60]):
            row = w["rooms"][0]["blocks"][n // 20]
            w["rooms"][0]["blocks"][n // 20] = row[: n % 20] + x + row[n % 20 + 1 :]

    found = wrong(example(colorful))
    assert f"at most {MOST_TILES}" in found[0]["message"] and found[0]["where"] == "rooms.hall.blocks"


@pytest.mark.parametrize("change", [lambda w: None, lab])
def test_the_counted_bytes_are_those_of_the_program(change):
    spec = example(change)
    made = build(spec)
    assert review(spec)["sizes"]["bytes"] == len(made.prg) - 2 - (0x4000 - 0x801)


def test_too_many_states_are_called_inconclusive():
    r = story(example(lab), most=50)
    assert r["verdict"] == "inconclusive" and r["findings"] == [] and r["states"] == 50


# ------------------------------------------------------------------ the C64 against the rules
def test_every_kind_of_rule_and_both_endings():
    spec = example(lab)
    kinds = json.dumps(spec.model_dump()["world"])
    deeds = "say take lose place state flag clear add show hide go walk wait sound end"
    for d in deeds.split(" "):
        assert f'"do": "{d}"' in kinds
    for t in ("has", "lacks", "placed", "state", "not_state", "flag", "not_flag", "least", "below", "visited", "here", "away"):
        assert f'"test": "{t}"' in kinds
    assert set(explore(Rulebook(spec.world))["endings"]) == {"home", "thrown_out"}
    seen = checks.logic_test(build(spec), spec)
    assert seen["ok"], [c for c in seen["checks"] if not c["ok"]]


@pytest.mark.parametrize("seed", range(4))
def test_random_play_is_the_same_on_the_c64(seed):
    r = random.Random(seed)
    spec = example(lab)
    made = build(spec)
    g, moves = Game(Rulebook(spec.world)), []
    while len(moves) < 60:
        can = g.moves()
        n = g.copy()
        move = r.choice(can)
        n.play(move)
        if n.ended:
            if len(can) == 1:
                break
            continue
        g = n
        moves.append(move)
    player = Player(spec, made.symbols, moves)
    m = logic.Machine(made.prg, made.symbols, pal=bool(seed % 2))
    for stick in (*[0] * 20, logic.FIRE, logic.FIRE, 0):
        m.frame(stick)
    run(m, player, most=60_000)
    assert not player.wrong, player.wrong
    assert player.done and len({t["move"] for t in player.trace}) > 8


# ------------------------------------------------------------------ over the web
@pytest.fixture
def web(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def test_unsaved_rooms_are_looked_over_and_nothing_is_kept(web):
    g = web.post("/api/gamestudio/examples/c64-adventure").json()
    at = f"/api/gamestudio/games/{g['id']}"
    assert web.post(f"{at}/review", json={}).json()["story"]["verdict"] == "solvable"
    world = copy.deepcopy(g["spec"]["world"])
    lock_in_itself(world)
    r = web.post(f"{at}/review", json={"world": world}).json()
    assert r["story"]["verdict"] == "broken" and r["sizes"]["bytes"] < r["sizes"]["most_bytes"]
    broken_reference(world)
    r = web.post(f"{at}/review", json={"world": world}).json()
    assert r["story"] is None and "gate" in r["faults"][0]["message"]
    assert web.post(f"{at}/review", json={"world": {"rooms": "x"}}).status_code == 400
    assert web.get(at).json()["version"] == g["version"]
    other = web.post("/api/gamestudio/examples/c64-platformer").json()
    assert web.post(f"/api/gamestudio/games/{other['id']}/review", json={}).status_code == 400


def test_a_game_that_cannot_be_read_does_not_hide_the_others(web):
    g = web.post("/api/gamestudio/examples/c64-adventure").json()
    store = GameStudio(web.app.state.container)
    d = store._load(g["id"])
    d["versions"][-1]["spec"]["from_the_future"] = 1
    store._store(d)
    all_ = web.get("/api/gamestudio").json()
    assert [x["id"] for x in all_["unreadable"]] == [g["id"]] and g["id"] not in {x["id"] for x in all_["projects"]}
