"""Hidden doors and the secret rooms behind them."""

from __future__ import annotations

import pytest
from pydantic import ValidationError
from test_gamestudio_platformer_quiz import line

from app.gamestudio import logic
from app.gamestudio.build import BuildError, build
from app.gamestudio.engines import ENGINES, load
from app.gamestudio.engines.platformer import SECRET_ROOMS, way_to
from app.gamestudio.engines.platformer.design import PlatformLevel, PlatformSpec, describe, doors_of
from app.gamestudio.engines.platformer.model import explore_wide
from app.gamestudio.logic import DOWN, FIRE, LEFT, RIGHT

FLOOR = ["#" * 20, "#" * 20]
ROOMS = [["." * 20] * 8 + [".P..D..o........D..."] + FLOOR, ["." * 20] * 8 + ["....K.....w.......E."] + FLOOR]
CARDS = [["FIRST CARD", "WATER IS WET"], ["SECOND CARD"]]


def game(**more):
    level = PlatformLevel(rooms=ROOMS, secrets=CARDS)
    return PlatformSpec(**{"plan": [level, level], "scroll": True, **more})


def playing(spec):
    built = build(spec)
    m = logic.Machine(built.prg, built.symbols)
    for _ in range(20):
        m.frame()
    m.frame(FIRE)
    while m.report().state != "play":
        m.frame()
    return m


def value(m, name):
    return m.memory[m.symbols[name]]


def walk(m, column, stick=RIGHT):
    """To this column of the picture, and stand still."""
    for _ in range(400):
        x = value(m, "px") // 8
        if x == column:
            break
        m.frame(stick)
    m.frame()
    assert value(m, "px") // 8 == column


def pull(m):
    m.frame(DOWN)
    m.frame()


def test_in_and_out_again():
    m = playing(game())
    pull(m)
    assert not value(m, "insec")  # no door here
    walk(m, 4)
    before, coins, time = m.report().score, value(m, "coins"), value(m, "time")
    pull(m)
    assert value(m, "insec") == 1 and m.report().score == before + 1000
    assert line(m, 1).startswith("SECRET FOUND!")
    assert line(m, 4).strip("#. ") == "FIRST CARD" and line(m, 6).strip("#. ") == "WATER IS WET"
    for _ in range(300):
        m.frame()
    assert value(m, "time") == time  # it stands still
    walk(m, 17)
    assert m.report().score > before + 1000  # coins on the way
    pull(m)
    assert not value(m, "insec") and value(m, "coins") == coins and value(m, "px") // 8 == 4 and value(m, "keys") == 1
    pull(m)
    assert not value(m, "insec")  # it opens once
    for _ in range(120):
        m.frame()
    assert value(m, "time") < time


def test_the_second_door_and_the_rest_of_the_level():
    m = playing(game())
    for _ in range(400):
        if value(m, "cam") + value(m, "px") // 8 == 16:
            break
        m.frame(RIGHT)
    m.frame()
    pull(m)
    assert value(m, "insec") and line(m, 4).strip("#. ") == "SECOND CARD" and value(m, "secf") == 2
    walk(m, 17)
    pull(m)
    assert not value(m, "insec") and value(m, "cam") + value(m, "px") // 8 == 16
    for _ in range(3000):
        if m.report().state == "clear":
            break
        m.frame(ENGINES["c64-platformer"].studio.pilot(m))
    assert m.report().state == "clear" and m.way.missed == 0


def test_a_lost_life_does_not_open_it_again():
    m = playing(game())
    walk(m, 4)
    pull(m)
    walk(m, 17)
    pull(m)
    m.memory[m.symbols["safe"]] = 0
    m.memory[m.symbols["pdead"]], lives = 1, value(m, "lives")
    for _ in range(5):
        m.frame()
    assert value(m, "lives") == lives and value(m, "secf") == 1
    walk(m, 4, LEFT if value(m, "px") // 8 > 4 else RIGHT)
    pull(m)
    assert not value(m, "insec")


@pytest.mark.parametrize("more", [{"two_players": True}, {"throwing": True}, {"heroes": ["ONE", "TWO"]}])
def test_with_the_other_parts(more):
    m = playing(game(**more))
    walk(m, 4)
    pull(m)
    assert value(m, "insec") == 1
    assert not more.get("throwing") or not value(m, "tht")  # nothing is thrown at the door
    walk(m, 17)
    pull(m)
    assert not value(m, "insec")


def test_what_the_studio_refuses():
    high = [["." * 20] * 2 + ["....D" + "." * 15, "...===" + "." * 14] + ["." * 20] * 4 + [".P" + "." * 16 + "E."] + FLOOR]
    with pytest.raises(BuildError, match="hidden door can't be reached"):
        build(PlatformSpec(plan=[PlatformLevel(rooms=high)], scroll=True))
    with pytest.raises(ValidationError, match="at most 2 hidden doors"):
        PlatformLevel(rooms=[["." * 20] * 8 + [".PD.D.D...........E."] + FLOOR])
    with pytest.raises(ValidationError, match="36 letters"):
        PlatformLevel(rooms=ROOMS, secrets=[["X" * 37]])
    quiz = {"ask": ["A", "B"], "answers": ["A", "B", "C"]}
    full = PlatformLevel(rooms=ROOMS, secrets=[["A"] * 4] * 2, lesson=["A"] * 4, quiz=quiz)
    with pytest.raises(BuildError, match="180 fit"):
        build(PlatformSpec(plan=[full] * 12, scroll=True))
    assert "2 hidden doors" in describe(PlatformLevel(rooms=ROOMS))


def test_a_game_that_does_not_scroll_has_none():
    level = PlatformLevel(rooms=ROOMS)
    without = PlatformLevel(rooms=[[x.replace("D", ".") for x in r] for r in ROOMS])
    assert build(PlatformSpec(plan=[level])).prg == build(PlatformSpec(plan=[without])).prg


def test_the_secret_rooms_can_be_walked_through():
    for room in SECRET_ROOMS:
        assert len(room) == 11 and all(len(x) == 20 for x in room)
        drawn = [list(room)]
        drawn[0][8] = "#.P" + room[8][3:]
        assert not explore_wide([list(x) for x in way_to(drawn, [0, 17, 8])])


def test_the_shipped_game_has_two_in_each_level():
    spec = load(ENGINES["c64-platformer"].examples["super-crm-brothers"])
    assert all(len(doors_of(x.rooms)) == 2 == len(x.secrets) for x in spec.plan)
