"""Game Studio: the platform game engine, its model of movement, its levels and its words."""

import json
import random
import shutil
import subprocess

import pytest
from pydantic import ValidationError

from app.gamestudio import checks, engines, logic
from app.gamestudio.build import BuildError, assemble, build, trial
from app.gamestudio.engines import from_text, platformer, studio
from app.gamestudio.engines.platformer.design import PlatformLevel, PlatformSpec, auto_plan, change, theme_of
from app.gamestudio.engines.platformer.layout import PACE, make
from app.gamestudio.engines.platformer.model import explore, step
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
def test_a_platform_game_from_words():
    spec, notes = from_text(
        'A platform game called "Frost Peak" with four levels of two screens on icy hills, 6 lives, ladders and a boss, hard'
    )
    assert isinstance(spec, PlatformSpec)
    assert (spec.title, spec.levels, spec.screens_per_level, spec.lives, spec.difficulty) == ("FROST PEAK", 4, 2, 6, "hard")
    assert spec.theme == "snow" and {x["theme"] for x in studio(spec).levels(spec)} == {"snow"}
    assert any("ladders" in n and "boss" in n for n in notes)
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
    assert set(got["looks"]) == {"woods", "cave", "castle", "snow", "works"}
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
