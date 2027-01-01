"""Platform games in which the player can throw something."""

import json

import pytest
from test_gamestudio_platformer import ARENA, ENGINE, game, level, machine, run

from app.gamestudio import engines, logic
from app.gamestudio.build import build
from app.gamestudio.engines import platformer
from app.gamestudio.engines.platformer.design import PlatformLevel, PlatformSpec, change, from_text

FLOOR = ("#" * 20, "#" * 20)


def thrower(*levels, pal=True, **more):
    m = machine(game(*levels, throwing=True, **more), pal)
    m.frame()
    return m, m.symbols, m.memory


def throw(m, wait=30):
    m.frame(logic.DOWN)
    return run(m, 0, wait)


@pytest.mark.parametrize("scroll", [False, True])
@pytest.mark.parametrize("pal", [True, False])
@pytest.mark.parametrize("foe", ["w", "f", "s"])
def test_what_is_thrown_beats_every_enemy(foe, pal, scroll):
    m, y, mem = thrower(level(f".P......{foe}.........E.", *FLOOR), pal=pal, scroll=scroll)
    t = throw(m)
    assert (t.bosses, t.score, t.lives) == (1, 100, 4) and mem[y["tht"]] == 0
    assert m.report().state == "play"


def test_one_at_a_time_and_only_so_far():
    m, y, mem = thrower(level(".P................E.", *FLOOR))
    m.frame(logic.DOWN)
    seen = []
    for i in range(40):
        m.frame(logic.DOWN if i % 4 == 2 else 0)
        seen.append(mem[y["thx"]] if mem[y["tht"]] else 0)
    first = seen[: seen.index(0)]
    run(m, 0, 60)
    assert [mem[y["shon"] + i] for i in range(8)] == [1, *[0] * 7]  # nothing is left behind in the picture
    assert first == sorted(first) and first[-1] - 12 in range(63, 73)  # one flight, nothing thrown between
    held, m2 = [], thrower(level(".P................E.", *FLOOR))[0]
    for _ in range(90):
        m2.frame(logic.DOWN)
        held.append(m2.memory[y["tht"]] > 0)
    assert sum(a < b for a, b in zip([False, *held], held, strict=False)) == 1  # holding down throws once


def test_ground_stops_it_and_it_goes_where_the_player_looks():
    m, y, mem = thrower(level(".P.#..w...........E.", *FLOOR))
    assert throw(m).bosses == 0
    m, y, mem = thrower(level("..w......P........E.", *FLOOR))
    run(m, logic.LEFT, 2)
    assert throw(m, 25).bosses == 1


def test_down_still_climbs_at_a_ladder():
    m, y, mem = thrower(level(".P..H.............E.", "####H###############", "####H###############", "#" * 20))
    mem[y["px"]] = 4 * 8 + 4
    run(m, logic.DOWN, 6)
    assert mem[y["climb"]] == 1 and mem[y["tht"]] == 0


@pytest.mark.parametrize("scroll", [False, True])
def test_the_boss_takes_hits_and_the_door_opens(scroll):
    m, y, mem = thrower(ARENA, scroll=scroll)
    hits = []
    for _ in range(2):
        mem[y["bstun"]] = 0
        mem[y["bx"]], mem[y["bt"]], mem[y["by"]] = 60, 0, mem[y["byb"]]
        mem[y["safe"]] = 200
        throw(m, 25)
        hits.append(mem[y["bhp"]])
    assert hits == [1, 0]
    assert m.report().score == 2 * 500 + 2000 and m.report().bosses == 1


def test_it_does_not_follow_into_the_next_screen():
    one = ["." * 20] * 8 + [".P..................", *FLOOR]
    two = ["." * 20] * 8 + ["......w...........E.", *FLOOR]
    m, y, mem = thrower(PlatformLevel(rooms=[one, two]))
    mem[y["px"]] = 156
    m.frame(logic.RIGHT | logic.DOWN)
    for _ in range(6):
        m.frame(logic.RIGHT)
    assert mem[y["rm"]] == 1 and mem[y["tht"]] == 0


def test_it_stays_at_its_place_when_the_picture_scrolls():
    rows = ["." * 20] * 8
    m, y, mem = thrower(
        PlatformLevel(rooms=[[*rows, ".P..................", *FLOOR], [*rows, "..................E.", *FLOOR]]), scroll=True
    )
    run(m, logic.RIGHT, 120)
    m.frame(logic.RIGHT | logic.DOWN)
    at, cams = [], set()
    while mem[y["tht"]]:
        m.frame(logic.RIGHT)
        if mem[y["tht"]]:
            at.append(mem[y["cam"]] * 8 + mem[y["thx"]])
            cams.add(mem[y["cam"]])
    assert len(cams) > 1 and {b - a for a, b in zip(at, at[1:], strict=False)} == {3}


def test_it_finds_a_sprite_also_when_all_are_taken():
    m, y, mem = thrower(level(".P......wwwwww....E.", *FLOOR))
    m.frame(logic.DOWN)
    m.frame()
    first = 160 + 2 * len(platformer.PICTURES)
    assert mem[y["shp"] + 7] in (first, first + 1) and mem[y["shon"] + 7]
    assert mem[y["shy"] + 7] == mem[y["thy"]] + 56
    m.frame()
    assert mem[0xD017] == 0  # not of double height, as the boss is there


def test_throwing_only_when_wanted():
    old = PlatformSpec()
    assert not old.throwing and "shots:" not in platformer.generate(old)
    assert not from_text("A platform game in a cave")[0].throwing
    spec, notes = from_text("A platform game in a cave where the player can shoot")
    assert spec.throwing and any("joystick down" in n for n in notes) and not any("can't do" in n for n in notes)
    assert not from_text("A platform game in a cave without weapons")[0].throwing
    new, done = change(old, "let the player throw things")
    assert new.throwing and done and "throw" in ENGINE.studio.manual(new) and "Pull" not in ENGINE.studio.manual(old)
    assert not change(new, "no weapons")[0].throwing
    names = [p["id"] for p in platformer.drawings(new)["pictures"]]
    assert "throw0" in names and "throw0" not in [p["id"] for p in platformer.drawings(old)["pictures"]]


@pytest.mark.parametrize("name", ["example.json", "example-super-crm-brothers.json"])
def test_the_largest_games_have_room_for_it(name):
    path = platformer.HERE / name
    spec = PlatformSpec(**{**json.loads(path.read_text(encoding="utf-8")), "throwing": True})
    made = build(spec)
    assert made.symbols["chars"] == 0x2000 and made.symbols["playchars"] == 0x3800 and len(made.prg) < 0xB000
    assert engines.load(ENGINE.example).throwing
