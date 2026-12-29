"""Game Studio: the finished adventure "LAST FERRY AT MIDNIGHT", and a second story with nothing in common with it."""

import io
import json
import zipfile
from functools import cache
from pathlib import Path

import pytest

from app.gamestudio import checks, engines, logic, release
from app.gamestudio.build import build, sha256
from app.gamestudio.engines.adventure import studio
from app.gamestudio.engines.adventure.model import Game, Rulebook, explore
from app.gamestudio.engines.adventure.pilot import Player, run
from app.gamestudio.engines.adventure.review import review

HERE = Path(__file__).parent
STORIES = {
    "ferry": engines.ENGINES["c64-adventure"].examples["last-ferry"],
    "snail": json.loads((HERE / "data" / "adventure-snail-mail.json").read_text(encoding="utf-8")),
}


@cache
def spec_of(name):
    return engines.load(json.loads(json.dumps(STORIES[name])))


def after(name, *moves):
    """A game after some moves. Each has to be one that somebody wrote."""
    g = Game(Rulebook(spec_of(name).world))
    for m in moves:
        if m[0] == "say":  # by its words
            n = next(k for k, c in enumerate(g.book.talks[g.node].choices) if c.say == m[1])
            m = ("say", n)
            assert m in g.moves(), f"{m} is not possible"
            g.choose(n)
            continue
        g.said = []
        assert g.act(*m), f"nothing was written for {m}"
    return g


def do(verb, what, other=""):
    return verb, what, other


PUNCH = [do("walk", "to_booth"), do("talk", "clerk"), ("say", "May I borrow a punch?"), ("say", "HL-7"), ("say", "Thank you.")]
PASS = [*PUNCH, do("walk", "booth_exit"), do("take", "slip"), do("use", "punch", "slip"), do("use", "pass", "shop_door")]
FUSE = [*PASS, do("walk", "shop_door"), do("talk", "mechanic"), ("say", "Here is my pass."), ("say", "Thank you.")]
PIER = [do("walk", "shop_exit"), do("walk", "to_pier")]
PRINTED = [*FUSE, do("use", "fuse", "terminal"), *PIER]
LABEL = [*FUSE, do("take", "log"), *PIER, do("look", "switch"), do("walk", "pier_exit"), do("walk", "shop_door")]
SIGNED = [*LABEL, do("talk", "mechanic"), ("say", "The switch wants your signature."), ("say", "Thank you."), *PIER]


def has(g, item):
    return g.vars[g.book.var(item)] == 1


# ------------------------------------------------------------------ both stories
@pytest.mark.parametrize("name", STORIES)
def test_a_story_works_and_nobody_gets_stuck(name):
    seen = review(spec_of(name))
    assert seen["faults"] == [] and seen["story"]["findings"] == [] and seen["story"]["never"] == []
    assert seen["story"]["verdict"] == "solvable" and len(seen["story"]["endings"]) == 2 and seen["story"]["dead"] == 0


@pytest.mark.parametrize("name", STORIES)
def test_the_c64_plays_both_endings_and_remembers_the_same(name):
    """Every ending with the joystick on PAL and NTSC, two useless moves first, and all states against the rules."""
    spec = spec_of(name)
    seen = checks.logic_test(build(spec), spec)
    assert seen["ok"], [c for c in seen["checks"] if not c["ok"]]


@pytest.mark.parametrize("name", STORIES)
def test_what_is_published_speaks_of_a_story_and_gives_nothing_away(name):
    spec = spec_of(name)
    page, book = release.listing(spec, []), studio.manual(spec)
    said = " ".join([page, book, *map(str, studio.listing(spec).values())]).lower()
    assert "adventure" in said and "2 endings" in said
    for word in ("score", "boss", "wave", "lives", "enem", "shoot"):
        assert word not in said, word
    names = [i.name.lower() for i in spec.world.items if len(i.name) > 4]
    for secret in names + [e.text[:20].lower() for e in spec.world.endings]:
        assert secret not in said, secret


# ------------------------------------------------------------------ the ferry
def test_two_ways_through_the_ferry_story():
    assert after("ferry", *PRINTED, do("give", "manifest", "ferry")).ended == "printed"
    assert after("ferry", *SIGNED, do("use", "signed", "switch")).ended == "by_hand"


def test_both_endings_stay_open_until_the_last_step():
    first = Game(Rulebook(spec_of("ferry").world))
    states, leads, line = {first.key: first}, {}, [first]
    while line:
        g = line.pop()
        for m in g.moves():
            n = g.copy()
            n.play(m)
            leads.setdefault(n.ended or n.key, set()).add(g.key)
            if not n.ended and n.key not in states:
                states[n.key] = n
                line.append(n)
    for ending in ("printed", "by_hand"):
        good, line = set(), [ending]
        while line:
            for k in leads.get(line.pop(), ()):
                if k not in good:
                    good.add(k)
                    line.append(k)
        assert good == set(states), ending


def test_a_wrong_code_gives_a_clue_and_can_be_tried_again():
    ask = [do("walk", "to_booth"), do("talk", "clerk"), ("say", "May I borrow a punch?"), ("say", "MK-4")]
    g = after("ferry", *ask)
    assert not has(g, "punch") and "board" in g.book.talks[g.node].say
    assert has(after("ferry", *ask, ("say", "Let me try again."), ("say", "HL-7"), ("say", "Thank you.")), "punch")


@pytest.mark.parametrize(
    "way, wrong, kept",
    [
        ([do("take", "slip")], do("use", "slip", "shop_door"), "slip"),
        ([], do("walk", "shop_door"), None),
        ([do("walk", "to_pier")], do("use", "switch"), None),
        ([do("take", "slip"), do("walk", "to_booth")], do("give", "slip", "clerk"), "slip"),
        (PASS, do("use", "pass", "shop_door"), "pass"),
        (FUSE, do("give", "pass", "mechanic"), "pass"),
        ([*FUSE, do("take", "log")], do("give", "log", "mechanic"), "log"),
        (PRINTED, do("use", "manifest", "switch"), "manifest"),
        (SIGNED, do("give", "signed", "ferry"), "signed"),
    ],
)
def test_a_wrong_try_says_why_and_takes_nothing_away(way, wrong, kept):
    before, g = after("ferry", *way), after("ferry", *way, wrong)
    things = [i.id for i in g.book.world.items]
    assert g.said and [has(g, i) for i in things] == [has(before, i) for i in things]
    assert kept is None or has(g, kept)
    assert g.room == before.room and not g.ended


@pytest.mark.parametrize("pal", [True, False])
def test_a_thing_can_be_given_to_the_ship_on_the_c64_too(pal):
    """The way to the first ending, with GIVE instead of USE: the C64 and the rules in Python have to agree."""
    spec, g, moves = spec_of("ferry"), Game(Rulebook(spec_of("ferry").world)), []
    for m in [*PRINTED, do("give", "manifest", "ferry")]:
        if m[0] == "say":
            m = ("say", next(k for k, c in enumerate(g.book.talks[g.node].choices) if c.say == m[1]))
        g.play(m)
        moves.append(m)
    made = build(spec)
    player, c64 = Player(spec, made.symbols, moves), logic.Machine(made.prg, made.symbols, pal=pal)
    for stick in (*[0] * 20, logic.FIRE, logic.FIRE, 0):
        c64.frame(stick)
    run(c64, player)
    assert player.done and not player.wrong and c64.report().state == "win" and c64.report().bosses == 1


def test_nobody_stands_on_the_text_of_an_ending_after_a_pause():
    spec = spec_of("ferry")
    made = build(spec)
    way = next(e for e in explore(Rulebook(spec.world))["endings"].items() if e[0] == "by_hand")[1]
    c64 = logic.Machine(made.prg, made.symbols)
    for stick in (*[0] * 20, logic.FIRE, logic.FIRE, 0):
        c64.frame(stick)
    run(c64, Player(spec, made.symbols, way))
    for _ in range(4):
        c64.frame()
    shown = c64.memory[made.symbols["shon"] : made.symbols["shon"] + 8]
    assert c64.report().state == "win" and not any(shown[1:7])


def test_beginning_again_forgets_everything():
    spec = spec_of("ferry")
    made = build(spec)
    c64, player = logic.Machine(made.prg, made.symbols), None
    for _ in range(2):  # the second game begins after the ending of the first one
        for stick in (*[0] * 20, logic.FIRE, 0, 0, 0, logic.FIRE, 0):
            c64.frame(stick)
        for _ in range(400):
            if c64.report().state == "play":
                break
            c64.frame(logic.FIRE if _ % 8 < 3 else 0)
        way = explore(Rulebook(spec.world))["endings"]["printed"]
        player = Player(spec, made.symbols, way)
        run(c64, player)
        assert player.done and not player.wrong, player.wrong  # the first state of each game is compared as well


def test_the_pier_is_open_from_the_beginning_and_the_pass_stays():
    assert after("ferry", do("walk", "to_pier")).room == "pier"
    assert has(after("ferry", *PRINTED), "pass") and has(after("ferry", *PRINTED), "punch")


def test_the_engine_knows_nothing_about_these_stories():
    here = Path(studio.__file__).parent
    code = "\n".join(f.read_text(encoding="utf-8").lower() for f in (*here.glob("*.py"), here / "engine.asm"))
    for word in ("last ferry", "last-ferry", "hl-7", "manifest", "snail", "mechanic"):
        assert word not in code, word


# ------------------------------------------------------------------ from the shelf to the release, as every other game
@pytest.fixture
def web(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def test_a_fresh_copy_makes_the_same_program_and_a_package(web):
    ok = lambda r: r.json() if r.status_code == 200 else pytest.fail(r.text)  # noqa: E731
    first = ok(web.post("/api/gamestudio/examples/last-ferry"))
    assert first["spec"]["title"] == "LAST FERRY AT MIDNIGHT" and first["builds"][0]["ok"]
    second = ok(web.post(f"/api/gamestudio/games/{first['id']}/copy"))
    assert second["id"] != first["id"] and second["spec"]["world"] == first["spec"]["world"]
    same = ok(web.put(f"/api/gamestudio/games/{second['id']}/design", json={**second["spec"], "title": first["spec"]["title"]}))
    assert sha256(build(engines.load(same["spec"])).prg) == first["builds"][0]["sha256"]
    at = f"/api/gamestudio/games/{first['id']}/builds/{first['builds'][0]['id']}"
    pack = ok(web.post(f"{at}/package", json={"version": "1.0.0"}))["builds"][0]["packages"][0]
    files = web.get(f"{at}/files/{pack['file']}")
    assert files.status_code == 200, pack
    files = zipfile.ZipFile(io.BytesIO(files.content))
    words = " ".join(files.read(n).decode().lower() for n in files.namelist() if n.endswith(".md"))
    assert "adventure" in words and "walkthrough" not in words and "hl-7" not in words and "highest score" not in words
    assert "nobody gets stuck" in json.dumps(ok(web.get(f"/api/gamestudio/games/{first['id']}")))
