"""Game Studio: the platform game engine, its model of movement, its levels and its words."""

import hashlib
import json
import random
import re
import shutil
import subprocess

import pytest
from pydantic import ValidationError

from app.gamestudio import checks, engines, logic
from app.gamestudio.build import BuildError, assemble, build, trial
from app.gamestudio.engines import from_text, platformer, studio
from app.gamestudio.engines.platformer.design import PlatformLevel, PlatformSpec, auto_plan, change, theme_of
from app.gamestudio.engines.platformer.layout import PACE, make
from app.gamestudio.engines.platformer.model import at_ladder, explore, step
from app.gamestudio.engines.platformer.pilot import body, scene
from app.gamestudio.spec import Unsupported

ENGINE = engines.ENGINES["c64-platformer"]
FLOOR = ["." * 20] * 8 + [".P................E.", "#" * 20, "#" * 20]


def level(*rows, **more):
    """One screen; the last rows given, empty above."""
    return PlatformLevel(rooms=[["." * 20] * (11 - len(rows)) + list(rows)], **more)


def game(*levels, **more):
    return PlatformSpec(plan=list(levels), **more)


def machine(spec, pal=True):
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    m.frame()
    m.frame(logic.DOWN)  # any move ends GET READY
    m.frame()
    assert m.report().state == "play"
    return m


def run(m, stick, pictures):
    for _ in range(pictures):
        t = m.frame(stick)
    return t


# ------------------------------------------------------------------ the engine and its model
@pytest.mark.parametrize("pal", [True, False])
def test_the_example_can_be_played_to_its_end_without_losing_a_life(pal):
    spec = engines.load(ENGINE.example)
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    lives = spec.lives
    for _ in range(30000):
        t = m.frame(ENGINE.studio.pilot(m))
        assert t.lives >= lives, f"lost a life in level {t.level}"
        lives = t.lives
        if t.state == "win":
            break
    assert t.state == "win"
    assert m.way.steps > 2000 and m.way.missed <= 3  # the program did what the model said


@pytest.mark.parametrize("seed", range(4))
def test_the_model_moves_as_the_program_does(seed):
    r = random.Random(seed)
    rows = ("....................", "..o....==...........", "........##....^.....", ".PS.####..........E.", "#" * 20, "#" * 20)
    m = machine(game(level(*rows)))
    y, mem = m.symbols, m.memory
    seen = 0
    for _ in range(60):
        stick = r.choice([0, logic.LEFT, logic.RIGHT, logic.RIGHT])
        for _ in range(r.randrange(3, 25)):
            here = body(y, mem)
            # a button pressed in the air counts a moment later; the model leaves that out
            now = stick | (logic.FIRE if here.jumping or (here.ground and not here.joy & logic.FIRE and r.random() < 0.2) else 0)
            if mem[y["pdead"]] or mem[y["state"]] != 2:
                m.frame()
                continue
            mem[y["safe"]] = 5  # no enemy comes in between
            mem[y["time"]] = 90
            did = step(scene(y, mem).cells, here, now, (False, False))
            m.frame(now)
            if mem[y["pdead"]] or mem[y["state"]] != 2:
                continue
            assert body(y, mem) == did.body
            seen += 1
    assert seen > 300


ROOMS = {
    "ladders": (
        "....................",
        "....==H====.........",
        "......H....==.......",
        "......H...###..H....",
        ".P....H...###..H..E.",
        "######H#############",
        "######H.###########.",
        "######H.############",
    ),
    "side": (
        "..............==....",
        "....=...............",
        ".........m..........",
        "....................",
        ".P.......u........E.",
        "###..........#######",
        "###....m.....#######",
        "###..........#######",
    ),
    "lift": (
        "..........####......",
        "...===..............",
        "....................",
        "....................",
        ".P...u...........HE.",
        "###......#.u.####H##",
        "###......#...####H##",
    ),
}


@pytest.mark.parametrize("name", ROOMS)
def test_the_model_climbs_and_rides_as_the_program_does(name):
    r = random.Random(3)
    m = machine(game(level(*ROOMS[name])))
    y, mem = m.symbols, m.memory
    up, down, left, right, fire = logic.UP, logic.DOWN, logic.LEFT, logic.RIGHT, logic.FIRE
    seen = climbed = rode = 0
    for _ in range(250):
        stick = r.choice([0, left, right, left, right, up, down, up, down, up | left, up | right, down | left, down | right])
        for _ in range(r.randrange(3, 40)):
            if mem[y["pdead"]] or mem[y["state"]] != 2:
                m.frame()
                continue
            here, there = body(y, mem), scene(y, mem)
            free, now = here.ground or here.climb, stick
            if now & up and not here.joy & up and not free and not at_ladder(there.cells, here):
                now &= ~up  # a button pressed in the air counts a moment later; the model leaves that out
            if here.jumping and here.joy & fire or free and not here.joy & fire and r.random() < 0.05:
                now |= fire
            mem[y["safe"]], mem[y["time"]], mem[y["lives"]] = 5, 90, 5
            did = there.step(here, now)
            m.frame(now)
            if mem[y["pdead"]] or mem[y["state"]] != 2:
                continue
            after = body(y, mem)
            assert after == did.body
            where = [[(f.x, f.y, f.base, f.left) for f in fs] for fs in (scene(y, mem).foes, there._now)]
            assert where[0] == where[1]
            seen, climbed, rode = seen + 1, climbed + after.climb, rode + (after.ride > 0)
    assert seen > 2000 and (climbed if name == "ladders" else rode) > 10


@pytest.mark.parametrize("seed", [1, 7])
def test_rules_of_a_game_made_from_numbers(seed):
    spec = PlatformSpec(levels=4, layout_seed=seed, difficulty="hard")
    got = checks.logic_test(build(spec), spec)
    assert got["ok"], [c for c in got["checks"] if not c["ok"]]


def test_the_largest_design_fits():
    plan = [x.model_copy(update={"name": "W" * 24}) for x in auto_plan(PlatformSpec(levels=12, screens_per_level=5))]
    texts = {"tagline": "W" * 32, "presents": "W" * 38, "author": "W" * 28, "win_lines": ["W" * 38] * 4}
    spec = PlatformSpec(title="WWWWWWWWWW WWWWWWWWWW", plan=plan, lives=9, **texts)
    made = build(spec)
    assert made.symbols["playchars"] == 0x3800 and len(made.prg) < 0xB000


@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass is not here")
def test_another_assembler_makes_the_same_bytes(tmp_path):
    source = ENGINE.generate(engines.load(ENGINE.example))
    (tmp_path / "g.asm").write_text(source)
    subprocess.run(["64tass", "-q", "-a", "-o", tmp_path / "g.prg", tmp_path / "g.asm"], check=True)  # noqa: S603, S607
    assert (tmp_path / "g.prg").read_bytes() == assemble(source)[0]


# ------------------------------------------------------------------ rules one by one
def test_coins_keys_and_the_door():
    m = machine(game(level(".P..o..E..K.........", *["#" * 20] * 2)))
    m.memory[m.symbols["time"]] = 100
    run(m, logic.RIGHT, 60)
    t = m.report()
    assert (t.state, t.score, t.kills) == ("play", 100, 1)  # past the door, which is closed
    t = run(m, logic.RIGHT, 30)
    assert (t.score, m.memory[m.symbols["keys"]]) == (600, 0)
    for _ in range(80):
        t = m.frame(logic.LEFT)
        if t.state != "play":
            break
    left = m.memory[m.symbols["time"]]
    assert t.state == "clear" and t.score == 600 + 10 * left + 5000  # every coin was found


def test_spikes_holes_and_enemies_take_a_life():
    spikes = (".P...^............E.", "#" * 20, "#" * 20)
    hole = (".P................E.", "####...#############", "####...#############")
    for rows in (spikes, hole):
        m = machine(game(level(*rows)))
        m.memory[m.symbols["safe"]] = 0
        lives = m.report().lives
        assert any(m.frame(logic.RIGHT).lives == lives - 1 for _ in range(130))
        run(m, 0, 80)
        assert m.report().state == "play" and m.memory[m.symbols["px"]] == 12  # again from where the screen was entered
    m = machine(game(level(".P...s............E.", "#" * 20, "#" * 20)))
    m.memory[m.symbols["safe"]] = 0
    assert any(m.frame(logic.RIGHT).lives == 3 for _ in range(160))


def test_an_enemy_is_beaten_from_above_but_not_a_spiky():
    for foe, beaten in (("w", 1), ("s", 0)):
        m = machine(game(level("..........." + "." * 9, ".P......." + foe + "........E.", "#" * 20, "#" * 20)))
        y, mem = m.symbols, m.memory
        mem[y["safe"]] = 0
        mem[y["px"]], mem[y["py"]], mem[y["ground"]] = mem[y["ex"]] + 3, mem[y["ey"]] - 20, 0
        t = run(m, 0, 30)
        assert (t.bosses, t.score, t.lives) == (beaten, 200 * beaten, 4 - (not beaten))


def test_the_time_ends_and_the_level_begins_again():
    m = machine(game(level(".Po...............E.", "#" * 20, "#" * 20)))
    y, mem = m.symbols, m.memory
    run(m, logic.RIGHT, 30)
    assert m.report().kills == 1
    mem[y["time"]], mem[y["ticks"]] = 1, 2
    run(m, 0, 80)
    t = m.report()
    assert (t.state, t.lives, mem[y["time"]], mem[y["px"]], mem[y["coins"]]) == ("play", 3, 150, 12, 0)


def test_screens_change_at_the_side_and_remember():
    one = ["." * 20] * 8 + [".P.................o", "#" * 20, "#" * 20]
    two = ["." * 20] * 8 + ["..................E.", "#" * 20, "#" * 20]
    m = machine(game(PlatformLevel(rooms=[one, two])))
    y, mem = m.symbols, m.memory
    run(m, logic.RIGHT, 215)
    assert mem[y["rm"]] == 1 and m.report().score == 100
    run(m, logic.LEFT, 40)
    assert mem[y["rm"]] == 0
    assert m.report().score == 100 and mem[0xC200 + 8 * 20 + 19] == 0


def test_a_short_press_jumps_lower_and_a_spring_higher():
    def top(rows, stick, hold):
        m = machine(game(level(*rows)))
        return min(m.frame(stick if i < hold else 0) and m.memory[m.symbols["py"]] for i in range(60))

    flat = (".P................E.", "#" * 20, "#" * 20)
    high, low = top(flat, logic.FIRE, 60), top(flat, logic.FIRE, 3)
    assert 144 - high in range(40, 48) and low > high + 15
    m = machine(game(level(".PS...............E.", "#" * 20, "#" * 20)))
    assert min(m.frame(logic.RIGHT if i < 10 else 0) and m.memory[m.symbols["py"]] for i in range(60)) < 144 - 80


def test_a_ladder_is_climbed_and_stood_on():
    m = machine(game(level("...==H==............", *[".....H.............."] * 3, ".P...H............E.", *["#" * 20] * 2)))
    y, mem = m.symbols, m.memory
    while mem[y["px"]] < 42:
        m.frame(logic.RIGHT)
    run(m, logic.UP, 30)
    assert mem[y["climb"]] and mem[y["py"]] < 125
    high = mem[y["py"]]
    run(m, 0, 20)
    assert mem[y["py"]] == high  # holds on
    run(m, logic.UP, 100)
    assert (mem[y["climb"]], mem[y["ground"]], mem[y["py"]]) == (0, 1, 64)  # up is not a jump here
    run(m, logic.DOWN, 100)
    assert (mem[y["climb"]], mem[y["ground"]], mem[y["py"]]) == (0, 1, 144)
    run(m, logic.UP, 20)
    m.frame(logic.FIRE)
    assert mem[y["jumping"]] and not mem[y["climb"]]


def test_a_moving_platform_takes_the_player_along():
    side = (".P................E.", "###......m......####", "###.............####")
    m = machine(game(level(*side)))
    y, mem = m.symbols, m.memory
    mem[y["px"]], mem[y["py"]], mem[y["ground"]] = 76, 130, 0
    run(m, 0, 20)
    assert mem[y["ride"]] == 1 and mem[y["ground"]]
    seen, apart = set(), set()
    for _ in range(400):
        m.frame()
        mem[y["time"]] = 90
        seen.add(mem[y["px"]])
        apart.add(mem[y["px"]] - mem[y["ex"]])
        assert mem[y["ride"]] == 1 and mem[y["py"]] == 144
    assert max(apart) - min(apart) <= 1  # one dot of the picture at most
    assert max(seen) - min(seen) > 60
    m = machine(
        game(level(*["." * 20] * 5, ".........u..........", "....................", ".P................E.", *["#" * 20] * 2))
    )
    y, mem = m.symbols, m.memory
    mem[y["px"]], mem[y["py"]], mem[y["ground"]] = 76, 60, 0
    seen = set()
    for _ in range(600):
        m.frame()
        mem[y["time"]] = 90
        seen.add(mem[y["py"]])
    assert mem[y["ride"]] == 1 and min(seen) == 32 and max(seen) == 136


ARENA = level("...===.......===....", ".P..........B.....E.", "#" * 20, "#" * 20, boss_hits=2)


@pytest.mark.parametrize("pal", [True, False])
def test_the_boss_guards_the_door_and_is_beaten_from_above(pal):
    m = machine(game(ARENA), pal)
    y, hits, lives = m.symbols, [], m.report().lives
    for _ in range(5000):
        t = m.frame(ENGINE.studio.pilot(m))
        hits.append(m.memory[y["bhp"]])
        if t.state != "play":
            break
    assert (t.state, t.bosses, t.lives) == ("clear", 1, lives) and sorted(set(hits)) == [0, 1, 2]
    assert m.way.missed == 0  # it moved as the model said


def test_the_door_stays_closed_and_the_boss_hurts():
    m = machine(game(ARENA))
    y = m.symbols
    m.memory[y["safe"]], m.memory[y["bstun"]] = 0, 200
    m.memory[y["px"]] = 18 * 8 + 4  # in front of the door
    assert run(m, 0, 20).state == "play"
    m.memory[y["bhp"]] = 0
    assert run(m, 0, 20).state == "clear"
    m = machine(game(ARENA))
    lives = m.report().lives
    m.memory[y["safe"]] = 0
    m.memory[y["bx"]] = m.memory[y["px"]] + 14  # it walks into the player
    run(m, 0, 400)
    assert m.report().lives < lives and m.memory[y["bhp"]] == 2


@pytest.mark.parametrize("seed", range(4))
def test_the_model_moves_the_boss_as_the_program_does(seed):
    r = random.Random(seed)
    m = machine(game(level("...............#....", ".P.........B...#..E.", "######.#############", "######.#############")))
    y, stick = m.symbols, 0
    m.memory[y["px"]] = 20
    for n in range(1200):
        m.memory[y["safe"]] = 200
        if n % 20 == 0:
            stick = r.choice([0, logic.LEFT, logic.RIGHT, logic.FIRE | logic.RIGHT])
        if m.memory[y["pdead"]] or m.report().state != "play":
            break
        there = scene(y, m.memory)
        before = m.memory[y["bstun"]]
        m.frame(stick)
        if m.memory[y["bstun"]] <= before:
            assert (m.memory[y["bx"]], m.memory[y["by"]]) == there.boss_at(1)[:2]
    assert n > 50


def test_the_boss_in_words_and_where_it_may_stand():
    spec, _ = from_text("platform game with 3 levels and a boss")
    assert spec.boss and [any("B" in x for x in r["rooms"][-1]) for r in studio(spec).levels(spec)] == [False, False, True]
    assert not from_text("platform game with 3 levels")[0].boss
    assert not from_text("platform game with 3 levels and no boss")[0].boss
    more, said = change(from_text("platform game with 3 levels")[0], "add a boss")
    assert more.boss and said
    hard, _ = change(more, "the boss in level 3 needs 5 hits")
    assert hard.plan[2].boss_hits == 5
    assert not change(hard, "remove the boss")[0].boss
    for rows in (
        ("B" + "." * 19, "#" * 20),
        (".B..B...............", "#" * 20),
        ("....B...............", "###.################"),
    ):
        with pytest.raises(ValidationError):
            level(*[x.replace(".", "P", 1) if i == 0 and "P" not in x else x for i, x in enumerate(rows)])
    assert "The boss" in ENGINE.studio.manual(more) and "a boss" in ENGINE.studio.listing(more)["content"]


def test_a_level_can_be_tried_alone():
    m = logic.Machine(trial(engines.load(ENGINE.example), 3), build(engines.load(ENGINE.example)).symbols)
    m.frame()
    m.frame(logic.FIRE)
    assert m.report().level == 3


# ------------------------------------------------------------------ levels
def test_levels_made_from_numbers_can_be_finished():
    for seed in range(5):
        spec = PlatformSpec(levels=6, screens_per_level=4, layout_seed=seed, difficulty="hard", enemies=150)
        for x in auto_plan(spec):
            assert explore(x.rooms) == []
            assert sum(r.count("K") for room in x.rooms for r in room) >= 1
    assert make(3, 1, 3, 0.5, 100) == make.__wrapped__(3, 1, 3, 0.5, 100)
    assert make(3, 1, 3, 0.5, 100) != make(4, 1, 3, 0.5, 100)


def test_ladders_and_moving_platforms_come_only_when_asked_for():
    """A design from before they existed keeps its levels, whatever is changed in the search."""
    old = [PlatformSpec(layout_seed=s, levels=6, difficulty=d) for s, d in ((1, "easy"), (9, "normal"), (77, "hard"))]
    rooms = "".join(repr([x.rooms for x in auto_plan(spec)]) for spec in old)
    assert hashlib.sha256(rooms.encode()).hexdigest() == "99d2d8a7b30794ab19b3f02c1aa395c9100a8ac0dfe55ed4543f33ca8441ccff"
    spec = PlatformSpec(layout_seed=11, levels=5, ladders=True, moving_platforms=True)
    cells = "".join("".join(r) for x in auto_plan(spec) for r in x.rooms)
    assert all(x in cells for x in "Hmu")
    for x in auto_plan(spec):
        assert explore(x.rooms) == []


def test_a_door_high_up_needs_a_ladder_or_a_lift():
    def high(put, at):
        rows = [list(x) for x in ["." * 20] * 2 + ["................E..."] + [".............======="] + ["." * 20] * 4]
        rows += [list(x) for x in (".P..................", "#" * 20, "#" * 20)]
        for row, col in at:
            rows[row][col] = put
        return ["".join(x) for x in rows]

    assert explore([high(".", [])]) == ["screen 1: the door can't be reached"]
    assert explore([high("H", [(y, 13) for y in range(3, 9)])]) == []
    assert explore([high("u", [(7, 10)])]) == []


def test_what_cant_be_reached_is_said_before_the_build():
    walled = level(".P......#.........E.", "#" * 20, "#" * 20)
    walled.rooms[0][:8] = ["........#..........."] * 8
    high = level("..........K.........", *["." * 20] * 5, ".P................E.", "#" * 20, "#" * 20)
    spec = game(level(*FLOOR[8:]), walled, high)
    told = studio(spec).problems(spec)
    assert told == ["Level 2, screen 1: the door can't be reached", "Level 3, screen 1: a key can't be reached"]
    with pytest.raises(BuildError) as e:
        build(spec)
    assert [p["message"] for p in e.value.problems] == [f"{x}." for x in told]
    assert studio(spec).problems(PlatformSpec()) == []


def test_the_example_can_be_finished_with_its_enemies():
    for x in engines.load(ENGINE.example).plan:
        assert explore(x.rooms, speeds=tuple(round(p * x.speed / 100) for p in PACE)) == []


@pytest.mark.parametrize(
    "rows",
    [
        FLOOR[:-1],
        [*FLOOR[:-1], "#" * 19],
        [*FLOOR[:-1], "?" + "#" * 19],
        [*FLOOR[:8], "..................E.", *FLOOR[9:]],
        [*FLOOR[:8], ".P..................", *FLOOR[9:]],
        [*FLOOR[:8], ".P.P..............E.", *FLOOR[9:]],
        [*FLOOR[:8], ".Pwwwwwww.........E.", *FLOOR[9:]],
        [*FLOOR[:8], ".PKKKKKKKKKK......E.", *FLOOR[9:]],
    ],
)
def test_wrong_screens_are_refused(rows):
    with pytest.raises(ValidationError):
        PlatformLevel(rooms=[rows])


# ------------------------------------------------------------------ words
@pytest.mark.parametrize("row", ["m...................", "...................u", "....#m..............", "....uH.............."])
def test_a_moving_platform_needs_room(row):
    with pytest.raises(ValidationError, match="3 blocks wide"):
        level(row, *FLOOR[8:])


def test_ladders_and_moving_platforms_in_words():
    assert not from_text("A platform game without ladders, 3 levels")[0].ladders
    spec = PlatformSpec(levels=3, screens_per_level=2)
    assert change(spec, "add ladders and moving platforms")[1] == ["Ladders: off to on", "Moving platforms: off to on"]
    new, done = change(spec, "add moving platforms to level 2")
    assert "moving platform" in done[0] and [x.rooms for x in new.plan][::2] == [x.rooms for x in auto_plan(spec)][::2]
    mine = PlatformSpec(plan=auto_plan(spec))
    new, done = change(mine, "add ladders")
    assert done == ["Ladders were added"] and new.plan != mine.plan and new.ladders
    with pytest.raises(Unsupported, match="no room"):
        change(game(level(*["#" * 20] * 6, *FLOOR[8:])), "add ladders")


def test_a_platform_game_from_words():
    spec, notes = from_text(
        'A platform game called "Frost Peak" with four levels of two screens on icy hills, 6 lives, ladders and a boss, hard'
    )
    assert isinstance(spec, PlatformSpec)
    assert (spec.title, spec.levels, spec.screens_per_level, spec.lives, spec.difficulty) == ("FROST PEAK", 4, 2, 6, "hard")
    assert spec.theme == "snow" and {x["theme"] for x in studio(spec).levels(spec)} == {"snow"}
    assert spec.ladders and spec.moving_platforms and spec.boss and not any("boss" in n or "ladder" in n for n in notes)
    for text in ("a platformer for the C64", "jump and run in a cave", "Run and jump over spikes and find the keys"):
        assert from_text(text)[0].genre == "platformer"
    assert from_text("a space shooter with ten levels")[0].genre == "space-shooter"
    assert from_text("serve customers at four counters")[0].genre == "service-lanes"
    with pytest.raises(Unsupported):
        from_text("a platformer for the Amiga")


def test_names_of_levels_from_a_long_text():
    spec, _ = from_text("# Game: Deep Down\nA platformer.\n## Level 1: The Frozen Gate\n## Level 2: Robot Works\n")
    assert [(x.name, x.theme) for x in spec.plan] == [("THE FROZEN GATE", "snow"), ("ROBOT WORKS", "works")]


def test_changes_in_words():
    spec = PlatformSpec(levels=3)
    for text, field, value in (
        ("add 2 levels", "levels", 5),
        ("give it 7 lives, set to 7 lives", "lives", 7),
        ("fewer enemies", "enemies", 50),
        ("no enemies", "enemies", 0),
        ("make the enemies faster", "enemy_speed", 125),
        ("four screens in a level, with 4 screens", "screens_per_level", 4),
        ("make it look like a castle", "theme", "castle"),
        ("rename it to Snow Day", "title", "SNOW DAY"),
        ("make it harder", "difficulty", "hard"),
    ):
        new, told = change(spec, text)
        assert getattr(new, field) == value and told, text
    assert change(spec, "rename it to Snow Day")[0].theme == "auto"
    assert change(spec, "something nice")[1] == []


def test_changes_of_single_levels():
    spec = PlatformSpec(levels=3)
    new, told = change(spec, "level 2 should look like snow")
    assert [theme_of(new, x, i) for i, x in enumerate(new.plan)] == ["woods", "snow", "castle"] and "Level 2" in told[0]
    new, _ = change(spec, 'call level 1 "The Old Mine"')
    assert new.plan[0].name == "THE OLD MINE"
    new, _ = change(spec, "new layout for level 3")
    assert new.plan[2].rooms != auto_plan(spec)[2].rooms and new.plan[0] == auto_plan(spec)[0]
    assert explore(new.plan[2].rooms) == []
    new, _ = change(spec, "remove level 1")
    assert new.levels == 2


def test_levels_drawn_by_a_person_are_kept():
    mine = level("....................", ".P..w..w..w..w....E.", "#" * 20, "#" * 20, name="MINE")
    spec = game(mine)
    assert change(spec, "add 2 levels")[0].plan[0] == mine
    new, told = change(spec, "set it to 5 screens")
    assert new.plan == [mine] and any("stay as they are" in x for x in told)
    assert sum(r.count("w") for r in change(spec, "fewer enemies")[0].plan[0].rooms[0]) == 2
    assert change(spec, "make new levels")[0].plan == []


# ------------------------------------------------------------------ what goes with it
def test_the_package_tells_what_is_in_the_game():
    spec = engines.load(ENGINE.example)
    text = ENGINE.studio.manual(spec)
    assert "Walker" in text and "Spiky" in text and "spring" in text
    calm = PlatformSpec(enemies=0)
    assert "Who is in your way" not in ENGINE.studio.manual(calm) and "enem" not in ENGINE.studio.listing(calm)["content"]
    assert ENGINE.studio.cover(spec)[:4] == b"\x89PNG"


def test_the_page_gets_what_it_needs_to_draw_levels():
    got = platformer.drawings(PlatformSpec(colors={"player": 3}))
    assert set(got["looks"]) == {"woods", "cave", "castle", "snow", "works", "city", "harbor"}
    assert set(got["skylines"]) == {"city", "harbor"}
    assert all(len(t) == 16 and all(len(r) == 8 for r in t) for t in got["tiles"].values())
    assert {"walker0", "hero0"} <= {p["id"] for p in got["pictures"]} and set(got["things"]) <= set(got["tiles"])
    json.dumps(got)


@pytest.fixture
def web(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def test_the_studio_says_when_a_level_cant_be_finished(web):
    g = web.post("/api/gamestudio/games", json={"text": "a platform game with 2 levels"}).json()
    at = f"/api/gamestudio/games/{g['id']}"
    assert g["problems"] == [] and g["spec"]["genre"] == "platformer" and len(g["plan"]) == 2
    plan = g["plan"]
    plan[1]["rooms"][0] = [r[:9] + "#" + r[10:] for r in plan[1]["rooms"][0]]
    r = web.put(f"{at}/design", json={"plan": plan})
    assert r.status_code == 200, r.text
    told = r.json()["problems"]
    assert told and told[0].startswith("Level 2, screen 1: ")
    web.post(f"{at}/approve-design", json={"version": 2})
    b = web.post(f"{at}/builds").json()["builds"][0]
    assert not b["ok"] and b["problems"][0]["message"] == f"{told[0]}."


# ------------------------------------------------------------------ levels that scroll
def wide_level(*screens, **more):
    return PlatformLevel(rooms=[["." * 20] * (11 - len(x)) + list(x) for x in screens], **more)


WALK = (
    (".P......o...........", "#" * 20, "#" * 20),
    ("......w.........m...", "##############......", "##############......"),
    ("...o......f......E..", "#" * 20, "#" * 20),
)


@pytest.mark.parametrize("pal", [True, False])
def test_a_game_that_scrolls_is_played_to_its_end(pal):
    spec = PlatformSpec(levels=2, screens_per_level=4, layout_seed=3, scroll=True, ladders=True, moving_platforms=True)
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    y, mem, most = m.symbols, m.memory, 0
    for _ in range(6000):
        t = m.frame(ENGINE.studio.pilot(m))
        assert t.lives >= spec.lives
        if t.state == "play" and 0 < mem[y["cam"]] < mem[y["camax"]]:
            at = mem[y["px"]] - mem[y["camf"]]
            assert 40 < at < 120  # the picture keeps up with the player
        most = max(most, mem[y["cam"]])
        if t.state == "win":
            break
    assert t.state == "win" and most == 61
    assert m.way.steps > 1500 and m.way.missed == 0
    assert t.worst_lines < m.lines


def picture(m):
    """The 23 rows the player sees below the numbers, and what they have to be."""
    y, mem = m.symbols, m.memory
    base = 0x3400 if mem[y["bufsel"]] else 0x400
    return bytes(mem[base + 80 : base + 1000]), bytes(mem[0xD850:0xDBE8])


@pytest.mark.parametrize("seed", range(3))
def test_the_picture_that_scrolls_is_the_one_drawn_at_once(seed):
    """To and fro with coins in between: then the same place is drawn again, and nothing may be different."""
    r = random.Random(seed)
    m = machine(PlatformSpec(plan=[wide_level(*WALK)], scroll=True))
    y, mem = m.symbols, m.memory
    checked = 0
    for _ in range(40):
        stick = r.choice([logic.LEFT, logic.RIGHT, logic.RIGHT, logic.RIGHT, 0])
        for _ in range(r.randrange(5, 70)):
            mem[y["safe"]], mem[y["time"]] = 9, 90
            m.frame(stick | (logic.FIRE if mem[y["px"]] and r.random() < 0.3 else 0))
        if mem[y["pdead"]] or mem[y["state"]] != 2 or mem[y["commit"]]:
            continue
        chars, colors = picture(m)
        cam, half = mem[y["cam"]], mem[y["camf"]] >> 2
        first, tiles = y["rooms"], {}
        for n in range(40):  # every place shows a part of its cell: the same cell and side always look alike
            cell = cam + (n + half >> 1)
            for row in range(11):
                what = mem[first + cell * 11 + row]
                got = [(chars[(2 * row + d) * 40 + n], colors[(2 * row + d) * 40 + n] & 15) for d in (0, 1)]
                if what == 1 and row == 9:
                    assert tiles.setdefault((n + half) & 1, got) == got and got[0][0] >= 96
                elif what in (4, 6):
                    lead = mem[y["tileat"] + what]
                    assert [c for c, _ in got] == [lead + ((n + half) & 1) + d for d in (0, 2)]
                elif what == 0 and row > 8:
                    assert all(c == 32 or c >= 96 for c, _ in got)
        checked += 1
    assert checked > 10


@pytest.mark.parametrize("seed", range(3))
def test_the_model_moves_as_the_program_does_when_it_scrolls(seed):
    r = random.Random(seed)
    m = machine(PlatformSpec(plan=[wide_level(*WALK)], scroll=True))
    y, mem = m.symbols, m.memory
    seen = far = 0
    for _ in range(80):
        stick = r.choice([0, logic.LEFT, logic.RIGHT, logic.RIGHT, logic.RIGHT])
        for _ in range(r.randrange(3, 40)):
            here, there = body(y, mem), scene(y, mem)
            now = stick | (logic.FIRE if here.jumping or (here.ground and not here.joy & logic.FIRE and r.random() < 0.1) else 0)
            if mem[y["pdead"]] or mem[y["state"]] != 2:
                m.frame()
                continue
            mem[y["safe"]], mem[y["time"]], mem[y["lives"]] = 5, 90, 5
            beaten = mem[y["beaten"]]
            did = there.step(here, now)
            m.frame(now)
            if mem[y["pdead"]] or mem[y["state"]] != 2 or mem[y["beaten"]] != beaten:
                continue  # jumping on an enemy is not in the model
            assert body(y, mem) == did.body
            where = [[(f.x, f.y, f.base, f.left) for f in fs] for fs in (scene(y, mem).foes, there._now)]
            assert where[0] == where[1]
            seen, far = seen + 1, max(far, here.x >> 8)
    assert seen > 1000 and far > 200


HOLE = ("....................", "####...#############", "####...#############")


def test_after_a_fall_the_player_goes_on_in_the_screen_they_had_reached():
    m = machine(PlatformSpec(plan=[wide_level(WALK[0], HOLE, WALK[2])], scroll=True))
    y, mem = m.symbols, m.memory
    for _ in range(400):
        mem[y["safe"]] = 0
        t = m.frame(logic.RIGHT)
        if t.lives < 4:
            break
    assert t.lives == 3
    run(m, 0, 90)
    assert m.report().state == "play" and mem[y["rm"]] == 1 and 160 <= body(y, mem).x >> 8 < 175


def test_a_boss_waits_at_the_end_of_a_level_that_scrolls():
    arena = ("....................",) * 5 + ("............B.....E.", "#" * 20, "#" * 20)
    spec = PlatformSpec(plan=[wide_level(WALK[0], arena, boss_hits=2)], scroll=True)
    assert platformer.problems(spec) == []
    m = machine(spec)
    beaten = False
    for _ in range(5000):
        t = m.frame(ENGINE.studio.pilot(m))
        beaten = beaten or t.bosses == 1
        if t.state in ("win", "over"):
            break
    assert t.state == "win" and beaten


def test_what_a_level_that_scrolls_may_have():
    walkers = ("....w..w..w..w......", "#" * 20, "#" * 20)
    start, end = (".P..................", "#" * 20, "#" * 20), ("..w.w.w..........E..", "#" * 20, "#" * 20)
    PlatformSpec(plan=[wide_level(start, walkers, start_free(end))], scroll=True)
    with pytest.raises(ValidationError, match="neighboring"):
        PlatformSpec(plan=[wide_level(start, walkers, end)], scroll=True)
    long = [start, *[tuple(x.replace("P", ".") for x in start)] * 6, start_free(end)]
    assert platformer.problems(PlatformSpec(plan=[wide_level(*long)], scroll=True)) == []
    with pytest.raises(ValidationError, match="only a game that scrolls"):
        PlatformSpec(plan=[wide_level(*long)])
    gap = ("....................", "###..............###", "###..............###")
    assert "no way on" in platformer.problems(PlatformSpec(plan=[wide_level(start, gap, start_free(end))], scroll=True))[0]


def start_free(rows):
    return tuple(x.replace("w", ".") for x in rows)


def test_scrolling_in_words():
    spec, notes = from_text("A side-scrolling platform game in a castle with 2 levels")
    assert spec.scroll and not any("scroll" in n for n in notes)
    assert not from_text("A platform game without scrolling")[0].scroll and not from_text("A platform game")[0].scroll
    drawn = PlatformSpec(plan=[wide_level(*WALK)])
    new, done = change(drawn, "make it scroll")
    assert new.scroll and new.plan[0].rooms == drawn.plan[0].rooms and any("Scrolling" in x for x in done)


# ------------------------------------------------------------------ skylines, signs and heroes
CREW = ["JP", "MICHAL", "DARIA", "GWEN", "PRINCESS", "NANDINI", "AGUSTIN", "HESHAM", "FERNANDO", "JULIEN", "LIAM", "OMER"]


def crm():
    return PlatformSpec(**ENGINE.examples["super-crm-brothers"])


def test_every_finished_game_that_comes_along_can_be_won_as_it_is():
    assert list(ENGINE.examples) == ["c64-platformer", "super-crm-brothers"]
    spec = crm()
    assert platformer.problems(spec) == [] and spec.heroes == CREW
    assert build(spec).prg == build(spec).prg


@pytest.mark.parametrize(("pal", "who"), [(True, 4), (False, 11)])
def test_the_crm_quest_is_played_to_its_end(pal, who):
    spec = crm()
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    y, mem = m.symbols, m.memory
    m.frame()
    for _ in range(who):
        run(m, logic.RIGHT, 3)
        run(m, 0, 3)
    assert mem[y["hero"]] == who
    run(m, logic.FIRE, 2)
    for _ in range(20000):
        t = m.frame(ENGINE.studio.pilot(m))
        assert t.lives >= spec.lives
        if t.state == "win":
            break
    assert t.state == "win" and t.bosses == 1 and m.way.missed == 0
    assert t.worst_lines < m.lines - 5


def test_the_crm_quest_keeps_its_id_under_its_own_name():
    spec = crm()
    assert spec.title == "CRM QUEST: PIPELINE RUN" and platformer.assets.logo_lines(spec.title) == ["CRM QUEST:", "PIPELINE RUN"]
    with pytest.raises(ValueError):
        PlatformSpec(title="X" * 25)


def test_the_chosen_hero_has_their_own_pictures_and_color():
    spec = crm()
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols)
    y, mem = m.symbols, m.memory
    m.frame()
    art = platformer.assets.with_own(platformer.HERE / "art.txt", None, spec.sprites, platformer.COPIES)
    for n in (*range(12), 0):
        assert mem[y["hero"]] == n and mem[y["hcol"]] == platformer.colors(spec)[platformer.HERO_COLORS[n]]
        for name, own in zip(platformer.HERO_PICTURES, platformer.hero_pictures(n), strict=True):
            for left in (0, 1):
                at = 0x2800 + 64 * (platformer.PICTURES.index(name) + left * len(platformer.PICTURES))
                want = platformer.assets.sprite([x[::-1] if left else x for x in art[own]])
                assert bytes(mem[at : at + 63]) == want[:63]
        run(m, logic.RIGHT, 2)
        run(m, 0, 2)
    run(m, logic.LEFT, 2)  # it is the second now, and to the left comes the first
    assert mem[y["hero"]] == 0


def letters(m):
    y, mem = m.symbols, m.memory
    base = 0x3400 if mem[y["bufsel"]] else 0x400
    return ["".join(chr(c + 64) if 1 <= c <= 26 else chr(c) if 32 <= c < 64 else "." for c in mem[at : at + 40])
            for at in range(base + 80, base + 1000, 40)]


def test_signs_stand_behind_the_level_and_scroll_with_it():
    screens = [list(x) for x in wide_level(*WALK).rooms]
    signs = [
        {"screen": 1, "row": 3, "col": 4, "text": "NEW YORK|CITY", "color": 7},
        {"screen": 1, "row": 8, "col": 7, "text": "ABCD"},
    ]
    level = PlatformLevel(rooms=screens, theme="city", signs=signs)
    m = machine(PlatformSpec(plan=[level], scroll=True))
    y, mem = m.symbols, m.memory
    seen = letters(m)
    assert seen[6][8:16] == "NEW YORK" and seen[7][10:14] == "CITY"
    assert mem[0xD850 + 40 * 6 + 8] & 15 == 7
    assert seen[16][14:18] == "AB.."  # a coin stands in front of the other two letters
    for _ in range(200):
        mem[y["safe"]] = 9
        m.frame(logic.RIGHT)
        if mem[y["cam"]] == 2 and mem[y["camf"]] < 4 and not mem[y["commit"]]:
            break
    assert letters(m)[6][4:12] == "NEW YORK"


def test_what_signs_heroes_and_looks_may_be():
    room = [list(x) for x in wide_level(*WALK).rooms]
    with pytest.raises(ValidationError, match="over the edge"):
        PlatformLevel(rooms=room, signs=[{"col": 18, "text": "TOO LONG"}])
    with pytest.raises(ValidationError, match="one or two lines"):
        PlatformLevel(rooms=room, signs=[{"text": "A|B|C"}])
    with pytest.raises(ValidationError, match="1 to 12"):
        PlatformSpec(heroes=["A NAME THAT IS TOO LONG"])
    looks = ("city", "woods", "cave", "castle", "snow")
    with pytest.raises(ValidationError, match="different looks"):
        PlatformSpec(plan=[PlatformLevel(rooms=room, theme=t) for t in looks], scroll=True)
    looks = ("city", "harbor", "cave", "castle")
    assert build(PlatformSpec(plan=[PlatformLevel(rooms=room, theme=t) for t in looks], scroll=True))
    assert build(PlatformSpec(plan=[wide_level(*WALK, theme="harbor")]))  # the look alone does not need scrolling


def test_the_city_in_words_and_a_copy_without_names():
    assert from_text("A side-scrolling platform game in New York")[0].theme == "city"
    assert from_text("A platform game about a ferry")[0].theme == "harbor"
    assert {x.theme for x in auto_plan(PlatformSpec(levels=12))} == {"woods", "cave", "castle", "snow", "works"}
    fresh = crm().changed(ENGINE.studio.unnamed(crm()))
    assert fresh.heroes == [f"HERO {n}" for n in range(1, 13)] and fresh.plan[0].name == "LEVEL 1"
    assert not any(x.signs or x.lesson for x in fresh.plan)
    assert fresh.sprites and build(fresh)
    text = ENGINE.studio.manual(crm())
    assert "Jp" not in text and "JP, Michal, Daria" in text and "Liam or Omer" in text and "goes with you" in text
    names, alone = ({p["id"] for p in ENGINE.studio.drawings(x)["pictures"]} for x in (crm(), PlatformSpec()))
    assert {"hero0", "hero0_2", "heroclimb_3"} <= names and "hero0_2" not in alone
    assert ENGINE.studio.cover(crm())[:4] == b"\x89PNG"


def test_the_pictures_to_the_left_are_there_even_when_the_game_starts_at_once():
    spec = crm()
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols)
    m.frame()
    run(m, logic.RIGHT | logic.FIRE, 1)  # another player and the start in the same moment
    art = platformer.assets.with_own(platformer.HERE / "art.txt", None, spec.sprites, platformer.COPIES)
    at = 0x2800 + 64 * (platformer.PICTURES.index("hero0") + len(platformer.PICTURES))
    n = m.memory[m.symbols["hero"]]
    assert n == 1 and bytes(m.memory[at : at + 63]) == platformer.assets.sprite([x[::-1] for x in art[f"hero0_{n + 1}"]])[:63]


def screen(m, row):
    line = m.memory[0x400 + row * 40 : 0x428 + row * 40]
    return "".join(chr(c + 64) if 1 <= c <= 26 else chr(c) if 32 <= c < 64 else "." for c in line)


def test_a_level_tells_what_it_teaches_when_it_is_done():
    lesson = ["SAVE WATER", "CLOSE THE TAP", "WHILE YOU BRUSH"]
    walk = [list(x) for x in wide_level(*WALK).rooms]
    seen = {}
    for told in (lesson, []):
        spec = PlatformSpec(plan=[PlatformLevel(rooms=walk, lesson=told), PlatformLevel(rooms=walk)], scroll=True)
        m = machine(spec)
        for _ in range(3000):
            if m.frame(ENGINE.studio.pilot(m)).state == "clear":
                break
        rows, n = [screen(m, r).strip() for r in (16, 18, 19, 20)], 0
        assert rows == ([*lesson, ""] if told else [""] * 4)
        while m.frame(0).state == "clear":
            n += 1
        seen[bool(told)] = n
    assert seen[True] > 1.9 * seen[False]  # time to read
    with pytest.raises(ValidationError, match="at most 38"):
        PlatformLevel(rooms=walk, lesson=["X" * 39])


def test_the_largest_game_still_fits():
    """Twelve heroes, twelve levels of eight screens, everything a game can have, and as many lines of text as are allowed."""
    plan = []
    for x in crm().plan[:4] * 3:
        plain = [[r.replace("D", ".") for r in q] for q in x.rooms]
        rooms = [list(q) for q in (plain[:1] + plain[1:-1] * 8)[:7] + plain[-1:]]
        for n in (0, 7):  # two hidden doors on the ground, beside the start and the exit
            at = rooms[n][8].index("P") + 1 if n == 0 else rooms[n][8].index("E") - 1
            rooms[n][8] = rooms[n][8][:at] + "D" + rooms[n][8][at + 1 :]
        own = {"signs": [], "rooms": rooms, "picture": "", "lesson": ["A" * 38] * 3, "secrets": [["B" * 36] * 3] * 2}
        plan.append({**x.model_dump(), **own})
    d = {**crm().model_dump(), "plan": plan, "levels": 12, "heroes": CREW, "two_players": True, "throwing": True}
    assert len(CREW) == 12  # as many as the engine takes
    made = build(PlatformSpec(**d))
    assert 0x9800 < len(made.prg) < 0xB800  # it goes on behind the BASIC ROM
    texts = [k for k in made.symbols if re.fullmatch(r"tx\d+", k)]
    assert 200 < len(texts) <= 256  # a number of a text is one byte
    shown = [{**x, "picture": y.picture} for x, y in zip(plan, crm().plan[:4] * 3, strict=True)]
    assert build(PlatformSpec(**d | {"plan": shown[:2] + plan[2:]}))  # two pictures still fit
    with pytest.raises(BuildError, match=r"need 8,\d{3} bytes, most of them the one after level 3\. Take one out"):
        build(PlatformSpec(**d | {"plan": shown}))


# ------------------------------------------------------------------ two players
def for_two(spec, second=0):
    """A game for two that has just begun. ``second``: how far to the right player 2 goes to choose."""
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols)
    run(m, 0, 2)
    assert "1 PLAYER" in screen(m, 21)
    run(m, logic.UP, 3)  # held: counts once
    run(m, 0, 2)
    assert "2 PLAYERS" in screen(m, 21)
    run(m, logic.FIRE, 1)
    if len(spec.heroes) > 1:
        assert m.report().state == "title" and "PLAYER 2" in screen(m, 13)
        for _ in range(second):
            run(m, 0, 2)
            run(m, logic.RIGHT, 1)
        run(m, 0, 2)
        run(m, logic.FIRE, 1)
    return m, m.symbols, m.memory


def playing(m):
    for _ in range(400):
        if m.frame().state == "play":
            return
    raise AssertionError("the level did not begin")


def lose_a_life(m):
    y, mem = m.symbols, m.memory
    mem[y["lives"]] -= 1
    mem[y["pdead"]] = 2
    run(m, 0, 3)


@pytest.mark.parametrize("scroll", [False, True])
def test_each_of_two_players_finds_the_level_as_they_left_it(scroll):
    spec = crm().changed({"lives": 2}) if scroll else PlatformSpec(**ENGINE.examples["c64-platformer"]).changed({"lives": 2})
    m, y, mem = for_two(spec, second=2)
    kept = {}
    for turn in range(4):
        playing(m)
        who = turn % 2
        assert mem[y["who"]] == who and screen(m, 0)[1:6] == f"PLR {who + 1}"
        if scroll:
            assert mem[y["hero"]] == 2 * who
            name = platformer.hero_pictures(2 * who)[0]
            art = platformer.assets.with_own(platformer.HERE / "art.txt", None, spec.sprites, platformer.COPIES)
            at = 0x2800 + 64 * platformer.PICTURES.index("hero0")
            assert bytes(mem[at : at + 63]) == platformer.assets.sprite(art[name])[:63]
        if turn > 1:
            assert (mem[y["coins"]], mem[0xC205], mem[y["score"] + 2], mem[y["lives"]]) == (kept[who], 90 + who, 3 + who, 1)
        else:
            assert mem[0xC205] < 90 and mem[y["score"] + 2] == 0
            mem[y["coins"]] -= 1 + who
            mem[0xC205], mem[y["score"] + 2], mem[y["time"]] = 90 + who, 3 + who, 60
            kept[who] = mem[y["coins"]]
        lose_a_life(m)
        if turn > 1:
            assert "PLAYER 1 003000" in screen(m, 0) and "PLAYER 2 004000" in screen(m, 0)
            assert ("PLAYER 2 GOES ON" if turn == 2 else "PLAYER 2 WINS") in screen(m, 18)
            assert run(m, 0, 900 if turn == 2 else 70).state == "over"  # nobody waits in vain
            run(m, logic.FIRE, 1)
    assert run(m, 0, 2).state == "title" and "2 PLAYERS" in screen(m, 21)


def test_after_the_time_was_over_a_player_begins_the_level_again():
    m, y, mem = for_two(PlatformSpec(**ENGINE.examples["c64-platformer"]))
    playing(m)
    mem[y["safe"]], mem[y["time"]], mem[y["ticks"]] = 200, 1, 2
    while mem[y["who"]] == 0:
        m.frame()
    playing(m)
    lose_a_life(m)
    playing(m)
    assert mem[y["who"]] == 0 and mem[y["time"]] > 50 and not mem[y["late"]]


def test_two_players_play_level_by_level_until_both_have_won():
    walk = [list(x) for x in wide_level(*WALK).rooms]
    spec = PlatformSpec(plan=[PlatformLevel(rooms=walk), PlatformLevel(rooms=walk)], scroll=True, two_players=True)
    m, y, mem = for_two(spec)
    seen = []
    for _ in range(9000):
        t = m.frame(ENGINE.studio.pilot(m))
        now = (mem[y["who"]], t.level, t.state)
        if t.state in ("play", "win") and now not in seen:
            seen.append(now)
        if t.state == "win":
            run(m, 0, 80)
            assert ("PLAYER 2 GOES ON" in screen(m, 18)) == (now[0] == 0)
            m.frame(logic.FIRE)
        if t.state == "title":
            break
    assert seen == [(0, 1, "play"), (1, 1, "play"), (0, 2, "play"), (0, 2, "win"), (1, 2, "play"), (1, 2, "win")]


def test_two_players_in_words_and_only_when_wanted():
    assert from_text("A platform game in a cave")[0].two_players
    assert not from_text("A platform game in a cave, single player only")[0].two_players
    old = PlatformSpec()  # a design from before
    assert not old.two_players and "Two players" not in ENGINE.studio.manual(old) and "waiting:" not in platformer.generate(old)
    new, done = change(old, "add a two player mode")
    assert new.two_players and done and "Two players" in ENGINE.studio.manual(new)
    assert not change(new, "no two player mode")[0].two_players
    assert "waiting:" in platformer.generate(new) and "waiting:" not in platformer.generate(new, first=1)
