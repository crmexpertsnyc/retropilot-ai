"""Game Studio: the racing engine, its rules, its tracks and its words."""

import json
import shutil
import subprocess

import pytest
from pydantic import ValidationError

from app.gamestudio import checks, engines, logic
from app.gamestudio.build import BuildError, assemble, build, trial
from app.gamestudio.engines import from_text, racing
from app.gamestudio.engines.racing.design import ALL_ROWS, RacingSpec, Track, auto_plan, change, look_of, problem
from app.gamestudio.engines.racing.layout import PIECES, make, with_fuel
from app.gamestudio.engines.racing.model import COLS, Race, drive, line_of, race
from app.gamestudio.engines.racing.pilot import Player, run, state_of
from app.gamestudio.spec import Unsupported

from . import racing_rules

ENGINE = engines.ENGINES["c64-racing"]
ROAD = ["......--------......"] * 60


def track(rows=None, **more):
    return Track(**{"rows": rows or ROAD, "laps": 1, "rivals": 1, "pace": 1, "goal": 1, **more})


def machine(*tracks, pal=True, first=0, **more):
    """The game at the beginning of a race. The tracks are not looked at first: some of these could not be built."""
    spec = RacingSpec(plan=list(tracks), **more)
    prg, symbols = assemble(ENGINE.generate(spec), ENGINE)[:2]
    m = logic.Machine(trial(spec, first) if first else prg, symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    until(m, 2)
    return m, Player(spec, symbols)


def until(m, state, stick=0, most=2000):
    """Pictures until the game is in this state: 2 a race, 3 its end, 4 over, 5 won."""
    for n in range(most):
        if m.memory[m.symbols["state"]] == state:
            return m.report()
        m.frame(stick(n) if callable(stick) else stick)
    raise AssertionError(f"state {m.memory[m.symbols['state']]}, not {state}")


def late(n):
    return logic.UP if n > 400 else 0


def tap(n):
    return logic.FIRE if n % 8 < 2 else 0


# ------------------------------------------------------------------ the engine and its rules
@pytest.mark.parametrize("pal", [True, False])
def test_the_example_can_be_raced_to_its_end(pal):
    spec = engines.load(ENGINE.example)
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    me = Player(spec, made.symbols)
    run(m, me, 5)
    t = until(m, 5, tap)
    places = [race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank).place for x in spec.plan]
    assert (me.wrong, t.state, t.kills, t.lives) == ([], "win", 5, spec.tries)
    assert t.score == sum(racing.POINTS[p - 1] * 100 for p in places)
    assert max(me.used) < (17000 if pal else 14400)


@pytest.mark.parametrize("n", range(12))
def test_the_program_keeps_the_rules_where_everything_is_next_to_everything(n):
    x = racing_rules.rules()[n]
    m, me = machine(track(x["rows"], laps=x["laps"], rivals=x["rivals"], pace=x["pace"], tank=x["tank"]))
    r, y = me.read(m.memory), m.symbols
    for joy in racing_rules.sticks(n):
        was = m.memory[y["rtime"]]
        while m.memory[y["rtime"]] == was:
            m.frame(joy)
        r.step(joy)
        assert state_of(me.read(m.memory)) == state_of(r), f"step {r.steps}"
    assert m.memory[y["joylog"] + (m.memory[y["rtime"]] & 63)] == joy


def test_the_page_and_the_studio_have_the_same_rules():
    assert json.loads(racing_rules.FILE.read_text(encoding="utf-8")) == json.loads(json.dumps(racing_rules.rules()))


def test_who_comes_in_too_late_loses_a_try_and_races_again():
    x = track(pace=9)
    m, _ = machine(x, tries=2)
    t = until(m, 3, late)
    assert (t.lives, t.kills, t.score) == (1, 0, 0)
    until(m, 2, tap)
    assert until(m, 3, late).lives == 0
    assert until(m, 4, tap).state == "over"


def test_a_car_that_hits_a_tree_goes_on_from_the_road():
    rows = [*ROAD[:20], "TTTTTTTTT---TTTTTTTT", *ROAD[21:]]
    m, me = machine(track(rows))
    r = me.read(m.memory)
    m.memory[m.symbols["px"]] = 60
    for _ in range(600):
        m.frame(logic.UP)
        if (now := me.read(m.memory)).crash:
            break
    assert now.crash and m.report().bosses == 1
    for _ in range(80):
        m.frame()
    now = me.read(m.memory)
    assert not now.crash and now.safe and now.x >> 8 == r.line[now.row]


def test_a_try_begins_at_its_track_and_the_title_chooses_one():
    three = [track(name=f"ROAD {n}") for n in "ABC"]
    m, _ = machine(*three, first=3)
    assert m.report().level == 3
    made = build(RacingSpec(plan=three))
    m = logic.Machine(made.prg, made.symbols, pal=True)
    m.frame()
    for stick in (logic.LEFT, 0, logic.LEFT, 0, logic.FIRE, 0):
        t = m.frame(stick)
    assert t.level == 2


# ------------------------------------------------------------------ tracks
@pytest.mark.parametrize("use", [(), *((p,) for p in PIECES), PIECES])
def test_tracks_by_lot_can_be_raced_and_use_what_they_should(use):
    letters = {"oil": "o", "boosts": "+", "ice": "i", "water": "w"}
    for seed in range(4):
        rows = make(seed, seed, seed / 4, 90, use)
        assert len(rows) == 90 and not line_of(rows).bad and rows == make(seed, seed, seed / 4, 90, use)
        assert race(rows, 1, 3, 1).steps < 2000
        assert not set("".join(rows)) & {x for p, x in letters.items() if p not in use}


def test_later_tracks_are_longer_and_their_rivals_faster():
    plan = auto_plan(RacingSpec(levels=8, layout_seed=5))
    assert len(plan[-1].rows) > len(plan[0].rows) and plan[-1].pace > plan[0].pace
    assert len({tuple(x.rows) for x in plan}) == 8 and all(not problem(x) for x in plan)


def test_a_track_that_can_not_be_raced_is_not_built():
    gap = [*ROAD[:30], "." * COLS, *ROAD[31:]]
    for x, why in ((track(gap), "row 31"), (track(pace=9), "too hard")):
        spec = RacingSpec(plan=[track(), x])
        assert [why in p and p.startswith("Track 2 ") for p in racing.problems(spec)] == [True]
        with pytest.raises(BuildError):
            build(spec)


def test_what_does_not_fit_is_refused():
    for rows in (ROAD[:-1], ["short", *ROAD], ["?" * COLS, *ROAD], ROAD * 3):
        with pytest.raises(ValidationError):
            track(rows)
    long = track(ROAD * 2 + ROAD[:40])
    for bad in ({"plan": [long] * 8}, {"plan": [{"rows": ROAD, "code": "JMP"}]}, {"shell": "x"}):
        with pytest.raises(ValidationError):
            RacingSpec(**bad)
    assert track(rivals=2, goal=5).goal == 2  # with more nobody could miss it


def test_a_driver_who_brakes_and_steers_finishes_where_the_rules_say():
    r = Race(tuple(ROAD), 1, 6, 9)
    while not r.finished:
        r.step(drive(r))
    end = race(tuple(ROAD), 1, 6, 9)
    assert (r.place, r.steps, r.crashes) == (end.place, end.steps, end.crashes) and r.crashes == 0


# ------------------------------------------------------------------ fuel
PUMPS = [*ROAD[:30], *["......-fff----......"] * 2, *ROAD[32:]]


@pytest.mark.parametrize("pal", [True, False])
def test_a_car_needs_fuel_and_crawls_without_it(pal):
    """Every step is compared by ``run``; here the tank is too small on purpose, so the car runs dry and is filled again."""
    x = track(PUMPS, tank=20, laps=2, rivals=1, goal=1)
    m, me = machine(x, pal=pal)
    y, seen, low = m.symbols, set(), set()
    r = me.read(m.memory)
    assert r.tank == m.memory[y["tank"]] == 20
    while m.memory[y["state"]] == 2:
        was = m.memory[y["rtime"]]
        stick = drive(r)
        while m.memory[y["rtime"]] == was and m.memory[y["state"]] == 2:
            m.frame(stick)
        r.step(stick)
        if not r.finished:
            assert state_of(me.read(m.memory)) == state_of(r)
        seen.add(r.tank)
        low.add(bytes(m.memory[0x3000 + 920 : 0x3000 + 960]))
    assert r.finished and seen == set(range(21)) and r.dry == 21
    texts = {"".join(chr(c + 64) if 0 < c < 27 else chr(c) for c in row).strip() for row in low}
    assert {"FUEL IS LOW!", "OUT OF FUEL"} <= texts
    assert any("FUEL 012 SPEED" in t for t in texts), sorted(texts)[:9]


def test_tracks_by_lot_with_fuel_can_be_raced():
    for seed in (1, 2, 3):
        plan = auto_plan(RacingSpec(fuel=True, levels=4, layout_seed=seed))
        assert all(x.tank and any("fff" in r for r in x.rows) and not problem(x) for x in plan)
        assert all(not race(tuple(x.rows), x.laps, x.rivals, x.pace, x.tank).dry for x in plan)
    rows, tank = with_fuel(PUMPS)
    assert rows == PUMPS and tank == 90
    assert "ran out of fuel at row" in problem(track(PUMPS, tank=20, laps=3))


def test_words_about_fuel():
    assert from_text("a racing game with fuel")[0].fuel and from_text("a racing game with pit stops")[0].fuel
    assert not from_text("a racing game")[0].fuel and not from_text("a racing game without fuel")[0].fuel
    spec = engines.load(ENGINE.example)
    full, said = change(spec, "add fuel")
    assert full.fuel and all(x.tank for x in full.plan) and "Fuel: off to on" in said and not racing.problems(full)
    none = change(full, "no fuel")[0]
    assert not none.fuel and not any(x.tank or "f" in "".join(x.rows) for x in none.plan)
    one = change(none, "add fuel to track 2")[0]
    assert [bool(x.tank) for x in one.plan] == [False, True, False, False, False]
    assert change(one, "a bigger tank on track 2")[0].plan[1].tank == one.plan[1].tank + 20
    assert change(one, "make track 2 longer")[0].plan[1].tank
    assert change(one, "no fuel on track 2")[0].plan == none.plan


def test_a_game_without_fuel_has_nothing_of_it():
    source = ENGINE.generate(RacingSpec(plan=[track()]))
    assert "tank" not in source and "FUEL IS LOW" not in source
    mixed = RacingSpec(plan=[track(), track(PUMPS, tank=90)])
    assert checks.logic_test(build(mixed), mixed)["ok"]
    assert "fill the tank" in ENGINE.studio.manual(mixed)


# ------------------------------------------------------------------ words
def test_a_sentence_becomes_a_race():
    text = 'A hard racing game called "Cold Corners" with 4 tracks in the snow, 2 laps and 3 rivals, without oil, no music'
    spec, notes = from_text(text)
    assert (spec.genre, spec.title, spec.levels, spec.look) == ("racing", "COLD CORNERS", 4, "snow")
    assert (spec.laps, spec.rivals, spec.difficulty, spec.music, notes) == (2, 3, "hard", False, [])
    assert "oil" not in spec.pieces and "ice" in spec.pieces
    assert from_text("a space shooter where you race through asteroids")[0].genre == "space-shooter"
    assert from_text("a puzzle game about cars and crates")[0].genre == "puzzle"
    for text in ("a tetris game", "a racing game for the Amiga"):
        with pytest.raises(Unsupported):
            from_text(text)
    assert any("8 tracks" in n for n in from_text("a racing game with 20 tracks")[1])


def test_wishes_change_tracks():
    spec = engines.load(ENGINE.example)
    new, said = change(spec, "make track 2 longer")
    assert len(new.plan[1].rows) > len(spec.plan[1].rows) and len(said) == 1
    assert change(spec, "rename track 1 to MAIN STREET")[0].plan[0].name == "MAIN STREET"
    assert len(change(spec, "remove the last track")[0].plan) == 4
    assert len(change(spec, "add 2 tracks")[0].plan) == 7
    assert {x.laps for x in change(spec, "4 laps")[0].plan} == {4}
    assert change(spec, "make track 3 look like a desert")[0].plan[2].look == "desert"
    assert change(spec, "without oil")[0].pieces == ["boosts", "ice", "water", "islands"]
    assert change(spec, "tell me a joke") == (spec, [])
    # a track made by a person is never replaced by something nobody asked for
    assert change(spec, "no music")[0].plan == spec.plan


def test_the_look_follows_the_name():
    spec = RacingSpec(plan=[track(name="RED CANYON"), track(name="SNOWY BEACH"), track(look="city", name="SNOW"), track()])
    assert [look_of(spec, x, i) for i, x in enumerate(spec.plan)][:3] == ["desert", "snow", "city"]


def test_the_texts_of_a_release_tell_how_to_play():
    spec = engines.load(ENGINE.example)
    assert "Oil" in ENGINE.studio.manual(spec)
    small = ENGINE.studio.manual(RacingSpec(plan=[track()]))
    assert "| Oil" not in small
    assert "5 tracks" in ENGINE.studio.listing(spec)["content"]


# ------------------------------------------------------------------ the checks and the limits
def test_the_checks_work_for_a_very_small_game_and_find_one_that_breaks_the_rules():
    spec = RacingSpec(plan=[track()])
    made = build(spec)
    found = checks.logic_test(made, spec)
    assert found["ok"], [c for c in found["checks"] if not c["ok"]]
    bad = bytearray(made.prg)
    bad[made.symbols["lvspl"] - 0x0801 + 2] ^= 16  # another speed of the rivals
    object.__setattr__(made, "prg", bytes(bad))
    assert not checks.logic_test(made, spec)["ok"]


@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass is not here")
def test_another_assembler_makes_the_same_bytes(tmp_path):
    source = ENGINE.generate(engines.load(ENGINE.example))
    (tmp_path / "g.asm").write_text(source)
    subprocess.run(["64tass", "-q", "-a", "-o", tmp_path / "g.prg", tmp_path / "g.asm"], check=True)  # noqa: S603, S607
    assert (tmp_path / "g.prg").read_bytes() == assemble(source)[0]


def test_the_largest_game_fits_and_every_text_can_be_empty():
    text, looks = "W" * 38, ("country", "desert", "snow", "city", "coast")
    most = {"name": "N" * 24, "laps": 5, "rivals": 6, "goal": 6}
    plan = [track(list(make(i, i, 1, ALL_ROWS // 8, PIECES)), look=looks[i % 5], **most) for i in range(8)]
    words = {"title": "W" * 21, "tagline": "W" * 32, "presents": text, "author": "W" * 28}
    big = RacingSpec(plan=plan, win_lines=[text] * 4, joystick_port=1, music=False, sound_effects=False, **words)
    made = build(big)
    assert made.d64 and big.levels == 8 and len(made.prg) < 0xCC00 - 0x0801
    small = RacingSpec(plan=[track()], title="A", tagline="", author="", win_lines=[""])
    assert checks.logic_test(build(small), small)["ok"]


def test_the_high_score_goes_onto_the_disk():
    spec = RacingSpec(plan=[track()])
    assert "$CD00" in ENGINE.generate(spec) and ENGINE.disk_files(spec)[0][1]
