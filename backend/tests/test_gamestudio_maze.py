"""Game Studio: the engine for mazes seen from inside, its mazes and its words."""

import json
import shutil
import subprocess

import pytest
from pydantic import ValidationError

from app.gamestudio import assets, checks, engines, logic
from app.gamestudio.build import BuildError, assemble, build, trial
from app.gamestudio.engines import from_text, maze
from app.gamestudio.engines.maze.design import Maze, MazeSpec, auto_plan, change, look_of, problem
from app.gamestudio.engines.maze.layout import make
from app.gamestudio.engines.maze.model import SIZE, THINGS, look, reached, way
from app.gamestudio.engines.maze.pilot import Player, run
from app.gamestudio.spec import Unsupported

from . import maze_rules

ENGINE = engines.ENGINES["c64-maze-shooter"]
FULL = "#" * SIZE


def drawn(*rows, **more):
    """A maze from its first rows; the rest is wall."""
    return Maze(rows=[r.ljust(SIZE, "#") for r in rows] + [FULL] * (SIZE - len(rows)), **more)


HALL = drawn(FULL, "#P.............E")


def playing(*mazes, pal=True, **more):
    spec = MazeSpec(plan=list(mazes), **more)
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    for _ in range(3):
        m.frame()
    m.frame(logic.FIRE)
    return m, until(m, "play")


def until(m, state, stick=0, most=2000):
    for n in range(most):
        t = m.frame(stick(n) if callable(stick) else stick)
        if t.state == state:
            return t
    raise AssertionError(f"{t.state}, not {state}")


def at(m):
    y = m.symbols
    return m.memory[y["mx"]] + m.memory[y["fx"]] / 256, m.memory[y["my"]] + m.memory[y["fy"]] / 256


def tap(n):
    return logic.FIRE if n % 30 < 3 else 0


# ------------------------------------------------------------------ the engine and its rules
@pytest.mark.parametrize("n", range(1, 6))
def test_every_maze_of_the_example_can_be_finished(n):
    spec = engines.load(ENGINE.example).changed({"two_players": False})  # to try a maze, one player is enough
    symbols = build(spec).symbols
    m = logic.Machine(trial(spec, n), symbols, pal=n % 2 == 1)
    for _ in range(3):
        m.frame()
    me = Player(spec, symbols)
    while m.report().state not in ("over",) and not m.memory[symbols["done"]] and not me.wrong:
        run(m, me, 1, 2500)
    t = m.report()
    assert (me.wrong, t.bosses, t.level) == ([], 1, n)
    usual = sorted(me.used)[int(len(me.used) * 0.99)]
    assert usual < 64_000


def test_the_way_out_of_the_last_maze_wins_and_the_title_comes_again():
    m, _ = playing(HALL)
    t = until(m, "clear", logic.UP)
    assert t.score == 1000 + 10 * 100
    assert until(m, "win").bosses == 1
    until(m, "title", tap)


def test_walls_hold_from_every_side():
    m, _ = playing(drawn(FULL, "#P.#...........#", "#..............E"))
    for stick, pictures in ((logic.UP, 60), (logic.LEFT, 9), (logic.UP, 40), (logic.RIGHT, 20), (logic.DOWN, 60)):
        for _ in range(pictures):
            m.frame(stick)
            x, y = at(m)
            assert x > 1.2 and y > 1.2 and not m.memory[m.symbols["cmap"] + int(y) * SIZE + int(x)]


@pytest.mark.parametrize("letter, key, bit", [("R", "r", 1), ("B", "b", 2)])
def test_a_locked_door_needs_its_key(letter, key, bit):
    shut, free = drawn(FULL, f"#P.{letter}.......E", "#.#", f"#{key}#"), drawn(FULL, f"#P{key}{letter}.......E")
    m, _ = playing(shut)
    for _ in range(120):
        m.frame(logic.UP)
    assert at(m)[0] < 3 and m.report().state == "play"
    m, _ = playing(free)
    until(m, "clear", logic.UP)
    assert m.memory[m.symbols["keys"]] == bit


def test_things_help_and_health_is_left_when_nobody_needs_it():
    m, _ = playing(drawn(FULL, "#Poah..........E"))
    y = m.symbols
    for _ in range(90):
        m.frame(logic.UP)
    t = m.report()
    assert t.score == 250 and m.memory[y["ammo"]] == 35
    lying = [m.memory[y["ost"] + i] for i in range(3)]
    assert sum(map(bool, lying)) == 1  # the health
    m, _ = playing(drawn(FULL, "#Ph............E"))
    m.memory[m.symbols["health"]] = 40
    for _ in range(30):
        m.frame(logic.UP)
    assert m.memory[m.symbols["health"]] == 65


def test_a_machine_in_the_middle_is_hit_and_stands_in_the_way_until_then():
    m, _ = playing(drawn(FULL, "#P....g........E"))
    y = m.symbols
    for _ in range(4):
        m.frame()
    assert m.memory[y["aimed"]] == 0 and m.memory[y["oseen"]]
    until_kill = [m.frame(logic.FIRE if n % 6 < 3 else 0).kills for n in range(120)]
    assert until_kill[-1] == 1 and m.report().score == maze.ENEMIES["g"][6] * 100
    assert m.memory[y["ammo"]] < 25


def test_who_only_stands_there_loses_all_lives():
    m, t = playing(drawn(FULL, "#P..w..........E"), lives=2)
    assert t.lives == 2
    t = until(m, "ready", most=4000)
    assert t.lives == 1
    assert until(m, "over", most=6000).lives == 0


def test_a_machine_behind_a_wall_is_not_seen():
    m, _ = playing(drawn(FULL, "#P..#.g........E", "#..............#"))
    for _ in range(10):
        m.frame()
    assert not m.memory[m.symbols["oseen"]] and m.memory[m.symbols["aimed"]] == 255


@pytest.mark.parametrize("pal", [True, False])
def test_the_pause_shows_the_map_and_changes_nothing(pal):
    m, _ = playing(drawn(FULL, "#P.o.+.R.......E", "#r.............#"), pal=pal)
    for _ in range(20):
        m.frame(logic.UP)
    y = m.symbols
    kept = bytes(m.memory[y["score"] : y["score"] + 6]), at(m), m.memory[y["health"]], m.memory[y["ammo"]]
    m.stop_key = True
    t = m.frame()
    assert t.state == "pause"
    for _ in range(10):
        assert m.frame().state == "pause"
    row = m.memory[0x4000 + 40 * 2 + 12 : 0x4000 + 40 * 2 + 28]  # the second row of the maze
    assert 42 in row and len(set(row)) >= 4
    m.stop_key = False
    m.frame()
    m.stop_key = True
    m.frame()
    m.stop_key = False
    assert m.frame().state == "play"
    assert kept == (bytes(m.memory[y["score"] : y["score"] + 6]), at(m), m.memory[y["health"]], m.memory[y["ammo"]])


@pytest.mark.parametrize("pal", [True, False])
def test_the_clock_of_the_title_goes_on(pal):
    """On NTSC the work after the picture once lasted beyond its end, and the clock stood still."""
    spec = MazeSpec(plan=[HALL])
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    before = m.memory[made.symbols["frame"]]
    for _ in range(50):
        m.frame()
    assert 40 <= (m.memory[made.symbols["frame"]] - before) & 255 <= 110


# ------------------------------------------------------------------ mazes
def test_the_page_and_the_studio_agree_about_mazes():
    assert json.loads(maze_rules.FILE.read_text(encoding="utf-8")) == maze_rules.rules()


@pytest.mark.parametrize("seed", range(6))
def test_mazes_by_lot_can_be_finished_and_use_what_they_should(seed):
    for enemies, locks in (("gcw", True), ("c", False)):
        rows = make(seed, seed, seed / 5, enemies, locks)
        cells = "".join(rows)
        assert rows == make(seed, seed, seed / 5, enemies, locks) and not look(rows).wrong
        assert not set(cells) & (set("gcw") - set(enemies)) and bool(set(cells) & set("RB")) == locks
        assert sum(c in THINGS for c in cells) <= 24
        if locks:
            assert way(cells.replace("r", ".").replace("b", "."), cells.index("P"), "E") is None  # the key is needed


def test_later_mazes_are_harder():
    plan = auto_plan(MazeSpec(levels=8, layout_seed=5))
    foes = ["".join(x.rows) for x in plan]
    count = [sum(c in "gcw" for c in x) for x in foes]
    assert count[-1] > count[0] and len(set(foes)) == 8 and all(not problem(x) for x in plan)


@pytest.mark.parametrize(
    "rows, why",
    [
        ((FULL, "#..............E"), "one start"),
        ((FULL, "#P.............#"), "a way out"),
        ((FULL, "#P.R...........E"), "can't be reached"),
        ((FULL, "#P.............E", FULL, "#g.............#"), "nobody can get to the sentry"),
        (("#" * 15 + ".", "#P.............E"), "closed"),
    ],
)
def test_a_maze_that_can_not_be_finished_is_not_built(rows, why):
    spec = MazeSpec(plan=[HALL, drawn(*rows)])
    found = maze.problems(spec)
    assert len(found) == 1 and why in found[0] and "2" in found[0]
    with pytest.raises(BuildError):
        build(spec)


def test_what_does_not_fit_is_refused():
    crowd = "#" + "g" * 14 + "#"
    for rows in ([FULL] * 15, [FULL + "#"] * 16, ["?" * 16] * 16, [crowd, crowd, *[FULL] * 14]):
        with pytest.raises(ValidationError):
            Maze(rows=rows)
    for bad in ({"plan": [HALL] * 9}, {"plan": [{"rows": HALL.rows, "code": "JMP"}]}, {"shell": "x"}, {"enemies": ["dragon"]}):
        with pytest.raises(ValidationError):
            MazeSpec(**bad)


@pytest.mark.parametrize("wall", "#234")
def test_a_hidden_door_looks_like_its_wall_and_opens(wall):
    m, _ = playing(drawn(FULL, "#P......E#######", "#." + wall * 14, f"#S{wall * 14}", "#..............#"))
    y = m.symbols
    door = 3 * SIZE + 1
    assert m.memory[y["cmap"] + door] == 8 + (1 if wall == "#" else int(wall))
    for _ in range(20):
        m.frame(logic.RIGHT)
    while (m.memory[y["hdl"]] | m.memory[y["hdh"]] << 8) < 124:
        m.frame(logic.RIGHT)
    for _ in range(4):
        m.frame()
    for _ in range(120):
        t = m.frame(logic.UP)
    assert t.score == 500 and not m.memory[y["cmap"] + door] and at(m)[1] > 4


def test_nobody_needs_a_hidden_door_to_get_out():
    assert "hidden door" in problem(drawn(FULL, "#P.S...........E"))
    assert "hidden door" in problem(drawn(FULL, "#P.R...........E", "#S#", "#r#"))
    assert not problem(drawn(FULL, "#P.............E", "#S#", "#o#"))


def test_hidden_rooms_by_lot_and_by_wish():
    there = 0
    for n in range(12):
        plain, rows = (make(n, n % 8, n / 12, "gcw", True, h) for h in (False, True))
        assert not look(rows).wrong and look(rows).steps == look(plain).steps
        there += "S" in "".join(rows)
        assert rows == plain or "S" in "".join(rows)
    assert there >= 8
    assert from_text("a first-person shooter with 3 mazes")[0].hidden
    assert not from_text("a first-person shooter without secret rooms")[0].hidden
    old = engines.load(ENGINE.example)
    without, said = change(old, "no hidden doors")
    assert said and not without.hidden and all("S" not in "".join(x.rows) for x in without.plan)
    new, said = change(without, "add hidden doors")
    assert new.hidden and any("S" in "".join(x.rows) for x in new.plan) and not any(problem(x) for x in new.plan)
    assert "nobody can see" in ENGINE.studio.manual(new) and "nobody can see" not in ENGINE.studio.manual(without)
    assert not MazeSpec().hidden  # games saved before stay as they were


def _against(m, hits):
    """Shoots what is ahead until it took so many hits."""
    y = m.symbols
    was = m.memory[y["ohp"]]
    for n in range(3000):
        m.memory[y["health"]], m.memory[y["ammo"]] = 100, 50
        m.frame(tap(n))
        if was - m.memory[y["ohp"]] >= hits:
            return
    raise AssertionError("no hits")


@pytest.mark.parametrize("pal", [True, False])
def test_the_boss_keeps_the_way_out_shut_until_it_falls(pal):
    hall = drawn("#####E##########", "#....P....K....#", "#..............#")
    m, _ = playing(hall, pal=pal, boss_name="Big Bertha", boss_hits=8)
    y, mem = m.symbols, m.memory

    def line(row):
        return "".join(chr(c + 64) if 0 < c < 27 else chr(c) for c in mem[0x4000 + 40 * row : 0x4000 + 40 * row + 40]).strip()

    assert mem[y["chief"]] == 0 and mem[y["okind"]] == 3 and mem[y["ohp"]] == 8
    seen = set()
    for _ in range(60):
        m.frame()
        seen.add(line(0))
    assert "BIG BERTHA IS AWAKE" in seen and line(24) == "*" * 8
    _against(m, 3)
    assert line(24) == "*" * 5
    _against(m, 5)
    m.frame()
    assert mem[y["chief"]] == 255 and line(24) == "" and m.report().score == 2000 and line(0) == "THE WAY OUT IS FREE"
    assert mem[y["lkills"]] == 1


def test_the_way_out_says_who_keeps_it_shut():
    m, _ = playing(drawn(FULL, "#P..E###########", "#.##############", "#......K.......#"))
    for _ in range(200):
        t = m.frame(logic.UP)
    assert t.state == "play" and not m.memory[m.symbols["out"]] and at(m)[0] > 3
    m.memory[m.symbols["chief"]] = 255
    until(m, "clear", logic.UP)


def test_at_half_of_its_strength_the_boss_wakes_the_others():
    m, _ = playing(drawn(FULL, "#P....K.......E#", "#+##############", "#......g.......#"), boss_hits=4)
    y = m.symbols
    assert [m.memory[y["ost"] + i] for i in range(2)][1] == 1
    _against(m, 1)
    assert m.memory[y["ost"] + 1] == 1
    _against(m, 1)
    assert m.memory[y["ost"] + 1] == 2


def test_a_boss_by_wish_and_what_is_wrong_with_one():
    spec, notes = from_text('a first-person shooter called "Iron Cellar" with 3 mazes and a boss called The Warder')
    assert (spec.title, spec.boss, spec.boss_name, notes) == ("IRON CELLAR", True, "THE WARDER", [])
    assert ["K" in "".join(x.rows) for x in auto_plan(spec)] == [False, False, True]
    assert not from_text("a 3d shooter without a boss")[0].boss and not MazeSpec().boss
    for seed in range(8):
        last = auto_plan(MazeSpec(levels=2, boss=True, hidden=True, layout_seed=seed))[-1]
        assert "".join(last.rows).count("K") == 1 and not problem(last)
        assert sum(c in THINGS for c in "".join(last.rows)) <= 24
    old = engines.load(ENGINE.example)
    without, _ = change(old, "no boss")
    assert all("K" not in "".join(x.rows) for x in without.plan)
    assert "K" in "".join(change(without, "add a boss")[0].plan[-1].rows)
    assert "K" in "".join(change(without, "add a boss to maze 2")[0].plan[1].rows)
    assert change(old, "the boss takes 8 hits")[0].boss_hits == 8
    assert "one boss" in problem(drawn(FULL, "#P.K.K.........E"))
    assert "get to the boss" in problem(drawn(FULL, "#P.............E", "#S#", "#K#"))
    with_one = change(without, "add a boss")[0]
    assert "The stars" in ENGINE.studio.manual(with_one) and "The stars" not in ENGINE.studio.manual(without)


@pytest.mark.parametrize("pal", [True, False])
def test_the_heavy_blaster_makes_hits_count_twice_until_a_life_is_lost(pal):
    m, _ = playing(drawn(FULL, "#PH...w........#", "#..............E"), pal=pal, shots=85)
    y, mem = m.symbols, m.memory
    assert mem[y["okind"]] == 9 and not mem[y["heavy"]]
    for _ in range(40):
        m.frame(logic.UP)
    assert mem[y["heavy"]] == 1 and mem[y["ammo"]] == 90 and mem[y["ost"]] == 0
    hits, was = [], mem[y["ohp"] + 1]
    for n in range(3000):
        mem[y["health"]] = 100
        m.frame(tap(n))
        if (now := mem[y["ohp"] + 1]) != was:
            hits.append(was - now)
            was = now
        if not was:
            break
    assert hits == [2, 2, 1] and m.report().kills == 1 and mem[y["lkills"]] == 1
    mem[y["health"]] = 0
    until(m, "ready")
    assert not mem[y["heavy"]]


def test_the_boss_wakes_the_others_also_when_hits_count_twice():
    m, _ = playing(drawn(FULL, "#P....K.......E#", "#+##############", "#......g.......#"), boss_hits=6)
    y = m.symbols
    m.memory[y["heavy"]] = 1
    _against(m, 2)
    assert m.memory[y["ost"] + 1] == 1
    _against(m, 2)  # from 4 over 3, the half, to 2
    assert m.memory[y["ost"] + 1] == 2 and m.memory[y["ohp"]] == 2
    _against(m, 2)
    m.frame()
    assert m.memory[y["chief"]] == 255


def test_a_second_weapon_by_wish():
    spec, _ = from_text("a first-person shooter with 3 mazes")
    assert spec.blaster and ["H" in "".join(x.rows) for x in auto_plan(spec)] == [False, True, False]
    assert not from_text("a first-person shooter without a second weapon")[0].blaster and not MazeSpec().blaster
    for seed in range(8):
        one = auto_plan(MazeSpec(levels=1, boss=True, hidden=True, blaster=True, layout_seed=seed))[0]
        cells = "".join(one.rows)
        assert cells.count("H") == cells.count("K") == 1 and not problem(one) and sum(c in THINGS for c in cells) <= 24
        assert cells.index("H") in reached(cells, cells.index("P"))
    old = engines.load(ENGINE.example)
    without, said = change(old, "no heavy blaster")
    assert said and all("H" not in "".join(x.rows) for x in without.plan)
    assert "H" in "".join(change(without, "add a second weapon")[0].plan[2].rows)
    assert "H" in "".join(change(without, "add a heavy blaster to maze 2")[0].plan[1].rows)
    assert "Heavy blaster" in ENGINE.studio.manual(old) and "Heavy blaster" not in ENGINE.studio.manual(without)


# ------------------------------------------------------------------ words
def test_a_sentence_becomes_a_maze():
    text = 'A hard first-person shooter called "Iron Cellar" with 4 mazes, no wardens, 5 lives, 40 shots and no music'
    spec, notes = from_text(text)
    assert (spec.genre, spec.title, spec.levels, spec.difficulty) == ("first-person-shooter", "IRON CELLAR", 4, "hard")
    assert (spec.enemies, spec.lives, spec.shots, spec.music, notes) == (["sentry", "crawler"], 5, 40, False, [])
    spec, notes = from_text("a 3d shooter like doom in a space station with two players and rocket launchers")
    assert (spec.genre, spec.look) == ("first-person-shooter", "station") and "DOOM" not in spec.title
    assert any("weapon" in n and "player" not in n for n in notes) and spec.two_players and any("own" in n for n in notes)
    for text, genre in (
        ("a space shooter in a maze of asteroids", "space-shooter"),
        ("a platform game in a dungeon", "platformer"),
        ("a puzzle game in a maze", "puzzle"),
        ("a point-and-click adventure in a vault", "point-and-click-adventure"),
    ):
        assert from_text(text)[0].genre == genre
    with pytest.raises(Unsupported):
        from_text("a first-person shooter for the Amiga")


def test_wishes_change_mazes():
    spec = engines.load(ENGINE.example)
    new, said = change(spec, "make maze 2 harder")
    assert new.plan[1].rows != spec.plan[1].rows and new.plan[0] == spec.plan[0] and len(said) == 1
    assert change(spec, "call the first maze THE OLD BANK")[0].plan[0].name == "THE OLD BANK"
    assert change(spec, "rename maze 2 to MAIN HALL")[0].plan[1].name == "MAIN HALL"
    assert len(change(spec, "remove the last maze")[0].plan) == 4
    assert len(change(spec, "add 2 mazes")[0].plan) == 7
    assert change(spec, "make maze 3 look like ruins")[0].plan[2].look == "ruins"
    assert change(spec, "5 lives")[0].lives == 5
    assert change(spec, "tell me a joke") == (spec, [])
    # a maze made by a person is never replaced by something nobody asked for
    for text in ("no music", "without wardens", "no locked doors"):
        new, said = change(spec, text)
        assert said and new.plan == spec.plan


def test_the_look_follows_the_name():
    about = ({"name": "OLD TEMPLE"}, {"name": "MOON BASE"}, {"look": "lab", "name": "MINE"}, {})
    spec = MazeSpec(plan=[HALL.model_copy(update=x) for x in about])
    assert [look_of(spec, x, i) for i, x in enumerate(spec.plan)] == ["ruins", "station", "lab", "ruins"]


def test_the_texts_of_a_release_tell_how_to_play():
    text = ENGINE.studio.manual(engines.load(ENGINE.example))
    assert all(x in text for x in ("Sentry", "Crawler", "Warden", "Red and blue keys", "RUN/STOP"))
    small = ENGINE.studio.manual(MazeSpec(plan=[HALL]))
    assert "| Sentry |" not in small and "| Crystal |" not in small
    assert "5 mazes" in ENGINE.studio.listing(engines.load(ENGINE.example))["content"]


# ------------------------------------------------------------------ the checks and the limits
def test_the_checks_find_a_game_whose_way_out_does_not_work():
    spec = MazeSpec(plan=[HALL])
    made = build(spec)
    found = checks.logic_test(made, spec)
    assert found["ok"], [c for c in found["checks"] if not c["ok"]]
    bad = bytearray(made.prg)
    bad[made.symbols["touch"] - 0x0801 + 2] = 0x60  # RTS: nothing happens at doors and at the way out
    object.__setattr__(made, "prg", bytes(bad))
    assert not checks.logic_test(made, spec)["ok"]


@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass is not here")
def test_another_assembler_makes_the_same_bytes(tmp_path):
    source = ENGINE.generate(engines.load(ENGINE.example))
    (tmp_path / "g.asm").write_text(source)
    subprocess.run(["64tass", "-q", "-a", "-o", tmp_path / "g.prg", tmp_path / "g.asm"], check=True)  # noqa: S603, S607
    assert (tmp_path / "g.prg").read_bytes() == assemble(source, ENGINE)[0]


def test_the_largest_game_fits_and_every_text_can_be_empty():
    text = "W" * 38
    full = drawn(FULL, "#P" + "w" * 13 + "#", "#" + "g" * 11 + "...E", name="N" * 24)
    words = {"title": "W" * 21, "tagline": "W" * 32, "presents": text, "author": "W" * 28}
    big = MazeSpec(plan=[full] * 8, two_players=True, win_lines=[text] * 4, joystick_port=1, **words)
    made = build(big)
    assert made.d64 and len(made.prg) <= ENGINE.studio.MOST_BYTES + 2
    small = MazeSpec(plan=[HALL], title="A", tagline="", author="", win_lines=[""], music=False, sound_effects=False)
    assert checks.logic_test(build(small), small)["ok"]


def test_the_high_score_goes_onto_the_disk():
    spec = MazeSpec(plan=[HALL])
    assert "$CD00" in ENGINE.generate(spec) and ENGINE.disk_files(spec)[0][1]


# ------------------------------------------------------------------ a processor whose speed can be chosen
@pytest.mark.parametrize("pal", [True, False])
def test_a_fast_processor_draws_one_picture_for_each_of_the_television(pal):
    spec = MazeSpec(plan=[HALL])
    made = build(spec)
    done = {}
    for turbo in (0, 6):
        m = logic.Machine(made.prg, made.symbols, pal=pal, turbo=turbo)
        for _ in range(3):
            m.frame()
        text = bytes(c & 127 for c in m.memory[0x4000 + 23 * 40 : 0x4000 + 24 * 40])
        assert (bytes(assets.codes("FULL SPEED")) in text) == bool(turbo)
        m.frame(logic.FIRE)
        until(m, "play")
        began, at_first = m.cycles / m.budget, m.frames
        until(m, "clear", logic.UP)
        done[turbo] = (m.cycles / m.budget - began, m.frames - at_first)
        assert m.memory[m.symbols["fast"]] == bool(turbo)
    (usual, pictures), (quick, more) = done[0], done[6]
    assert abs(usual - quick) < usual * 0.05  # walking takes as long as before
    assert more > quick * 0.95 and pictures < usual / 2


def test_the_owners_half_of_the_speed_register_stays_and_the_drive_gets_the_usual_speed():
    spec = MazeSpec(plan=[HALL], lives=1)
    made = build(spec)
    disk = dict(ENGINE.disk_files(spec))
    before = dict(disk)
    m = logic.Machine(made.prg, made.symbols, disk=disk, turbo=6)  # it stops if the drive is used at full speed
    assert m.memory[0xD031] == 0x7F
    for _ in range(3):
        m.frame()
    m.memory[m.symbols["hiscore"] : m.symbols["hiscore"] + 6] = bytes(6)
    m.frame(logic.FIRE)
    until(m, "play")
    until(m, "win", lambda n: logic.UP if m.report().state == "play" else tap(n))
    assert disk != before and m.memory[0xD031] == 0x7F


def test_turning_gets_faster_at_the_same_pace_on_a_fast_processor():
    far = {}
    for turbo in (0, 6):
        made = build(spec := MazeSpec(plan=[HALL]))
        assert spec.plan
        m = logic.Machine(made.prg, made.symbols, turbo=turbo)
        for _ in range(3):
            m.frame()
        m.frame(logic.FIRE)
        until(m, "play")
        began, first = m.cycles / m.budget, m.report().x
        while m.cycles / m.budget - began < 20:
            m.frame(logic.RIGHT)
        far[turbo] = (m.report().x - first) / (m.cycles / m.budget - began)
    assert abs(far[0] - far[6]) < far[0] * 0.3
