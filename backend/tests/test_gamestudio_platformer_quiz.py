"""A question after a level: choosing, a wrong and a right answer, waiting, and games that don't ask."""

from __future__ import annotations

import hashlib

import pytest
from pydantic import ValidationError

from app.gamestudio import logic
from app.gamestudio.build import build
from app.gamestudio.engines import ENGINES, load
from app.gamestudio.engines.platformer.design import PlatformLevel, PlatformSpec, Quiz, level_changes, unnamed
from app.gamestudio.logic import DOWN, FIRE, UP

ROOM = ["." * 20] * 8 + [".P................E.", "#" * 20, "#" * 20]
ASK = {"ask": ["WHAT IS A TAP FOR?"], "answers": ["DANCING", "WATER", "SLEEPING"], "right": 1}


def spec_of(quiz, two=False, scroll=False):
    plan = [PlatformLevel(rooms=[ROOM], quiz=quiz), PlatformLevel(rooms=[ROOM])]
    return PlatformSpec(plan=plan, two_players=two, scroll=scroll)


def line(m, row):
    at = 0x400 + row * 40
    return "".join(chr(c + 64) if 1 <= c <= 26 else chr(c) if 32 <= c < 64 else "." for c in m.memory[at : at + 40]).strip()


def cleared(spec):
    """The first level is done, and the page with its result is left with the button."""
    built = build(spec)
    m = logic.Machine(built.prg, built.symbols)
    for _ in range(20):
        m.frame()
    m.frame(FIRE)
    for _ in range(3000):
        state = m.report().state
        if state == "clear":
            break
        m.frame(ENGINES["c64-platformer"].studio.pilot(m) if state == "play" else 0)
    assert m.report().state == "clear"
    while m.memory[built.symbols["timer"]] >= 199:
        m.frame()
    m.frame(FIRE)
    m.frame()
    return m


def after(m, most=1500):
    n = 0
    while m.frame().state == "clear" and n < most:
        n += 1
    return n


@pytest.mark.parametrize("scroll", [False, True])
def test_a_right_answer_gives_points_and_the_next_level(scroll):
    m = cleared(spec_of(ASK, scroll=scroll))
    assert line(m, 5) == "WHAT IS A TAP FOR?"
    assert [line(m, r) for r in (11, 13, 15)] == ["> DANCING", "WATER", "SLEEPING"]
    assert m.memory[0xD800 + 11 * 40 + 5] & 15 == 1  # the arrow is white: it was black on black at first
    assert any(m.memory[0x2000 + 62 * 8 : 0x2000 + 63 * 8])  # and the letters of the games have none
    before = m.report().score
    m.frame(DOWN)
    m.frame()
    assert [line(m, r) for r in (11, 13, 15)] == ["DANCING", "> WATER", "SLEEPING"]
    m.frame(FIRE)
    assert line(m, 18) == "RIGHT! 1000 POINTS" and m.report().score == before + 1000
    assert after(m) < 150 and m.report().level == 2 and m.report().state == "ready"


def test_a_wrong_answer_can_be_tried_again_but_gives_no_points():
    m = cleared(spec_of(ASK))
    before = m.report().score
    for stick in (UP, 0, FIRE, 0):  # up does nothing at the first answer
        m.frame(stick)
    assert line(m, 18) == "NOT QUITE. TRY AGAIN"
    for stick in (DOWN, 0, DOWN, 0, DOWN, 0):  # and down nothing at the last one
        m.frame(stick)
    assert line(m, 15) == "> SLEEPING"
    for stick in (UP, 0, FIRE, 0):
        m.frame(stick)
    assert line(m, 18) == "RIGHT!" and m.report().score == before


def test_nobody_is_held_up():
    m = cleared(spec_of(ASK))
    assert 900 < after(m) < 1100 and m.report().level == 2


def test_two_players_the_one_who_finished_is_asked():
    m = cleared(spec_of(ASK, two=True))
    assert line(m, 2) == "ONE QUESTION"
    m.frame(DOWN)
    m.frame()
    m.frame(FIRE)
    after(m)
    assert m.report().level == 2


def test_a_level_without_a_question_goes_on_at_once():
    m = cleared(PlatformSpec(plan=[PlatformLevel(rooms=[ROOM]), PlatformLevel(rooms=[ROOM], quiz=ASK)]))
    assert m.report().state == "ready" and m.report().level == 2


def test_the_studio_refuses_questions_nobody_can_answer():
    answers = [["ONE"], ["ONE", ""], ["X" * 29, "Y"]]
    for wrong in ({"right": 3}, {"ask": [""]}, {"ask": ["X" * 39]}, *({"answers": x} for x in answers)):
        with pytest.raises(ValidationError):
            Quiz(**{**ASK, **wrong})
    a, b = spec_of(None), spec_of(ASK)
    assert level_changes(a, b) == ["Level 1: another question"] and level_changes(b, a) == ["Level 1: no question"]
    assert all(x["quiz"] is None for x in unnamed(b)["plan"])


def test_the_shipped_game_asks_after_each_level():
    spec = load(ENGINES["c64-platformer"].examples["super-crm-brothers"])
    assert all(x.quiz and x.lesson for x in spec.plan)
    assert len({x.quiz.right for x in spec.plan}) == 3  # not always the same place


def test_other_games_did_not_change():
    """The bytes of CAVERN KEYS as version 1.7.0 of the engine made them."""
    built = build(load(ENGINES["c64-platformer"].example))
    assert hashlib.sha256(built.prg).hexdigest() == "1db7eb799031351d25275aa7d1291816c62efc4da30ddba786aa88f111c10cea"
