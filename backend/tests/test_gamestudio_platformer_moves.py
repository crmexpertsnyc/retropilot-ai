"""What only one hero can do: down and fire together, in platform games that scroll."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.gamestudio import logic
from app.gamestudio.build import build
from app.gamestudio.engines.platformer import studio
from app.gamestudio.engines.platformer.design import PlatformLevel, PlatformSpec

EMPTY, GROUND = "." * 20, "#" * 20
FIRST = [EMPTY] * 4 + ["....o..o.........o.."] + [EMPTY, "........K...........", EMPTY, ".....P.........w...."] + [GROUND] * 2
LAST = [EMPTY] * 8 + [".........o....E....."] + [GROUND] * 2
DOWN, FIRE, RIGHT = 2, 16, 8


def playing(move, rooms=(FIRST, LAST), **more):
    spec = {"plan": [PlatformLevel(rooms=[list(r) for r in rooms])] * 2, "scroll": True, "moves": [move]} | more
    made = build(PlatformSpec(**spec))
    m = logic.Machine(made.prg, made.symbols)
    for _ in range(20):
        m.frame()
    m.frame(FIRE)
    while m.report().state != "play":
        m.frame()
    m.frame()
    return m


def sign(m):
    return chr(m.memory[0x42A])


def go(m):
    m.frame(DOWN)
    m.frame(DOWN | FIRE)


def test_slow_time_halves_the_enemies_and_nothing_else():
    def way(move):
        m, y = playing(move), None
        y = m.symbols
        go(m)
        before = m.memory[y["ex"]] * 256 + m.memory[y["exf"]]
        for _ in range(60):
            m.frame()
        return abs(m.memory[y["ex"]] * 256 + m.memory[y["exf"]] - before)

    assert way("slow") == pytest.approx(way("reveal") / 2, rel=0.05)


def test_helpers_bring_what_is_near_and_leave_the_rest():
    m = playing("agents")
    y, score = m.symbols, m.report().score
    assert (m.memory[y["coins"]], m.memory[y["keys"]]) == (4, 1)
    go(m)
    for _ in range(100):
        m.frame()
    assert (m.memory[y["coins"]], m.memory[y["keys"]]) == (2, 0)
    assert m.report().score == score + 700  # two coins and a key, as always


def test_discovery_points_to_the_nearest_thing():
    far = [EMPTY] * 8 + [".P.................."] + [GROUND] * 2
    m = playing("reveal", (far, LAST))
    go(m)
    seen = [sign(m) for _ in range(120) if m.frame()]
    assert set(seen[60:]) == {">"}
    nothing = [EMPTY] * 8 + ["..............E....."] + [GROUND] * 2
    m = playing("reveal", (far, nothing))
    go(m)
    for _ in range(200):
        m.frame()
    assert sign(m) == " "


def test_hidden_doors_blink_and_look_the_same_afterwards():
    with_door = [*FIRST[:8], ".....P....D....w....", *FIRST[9:]]
    m = playing("reveal", (with_door, LAST))
    at = slice(0x3800 + 27 * 8, 0x3800 + 31 * 8)
    shape = bytes(m.memory[at])
    go(m)
    seen = {bytes(m.memory[at]) for _ in range(40) if m.frame()}
    assert seen == {shape, bytes(b ^ 255 for b in shape)}
    for _ in range(260):
        m.frame()
    assert bytes(m.memory[at]) == shape


def test_it_is_no_jump_and_has_to_rest():
    m = playing("slow", ([r.replace("w", ".") for r in FIRST], LAST))  # nobody who could hurt the player meanwhile
    y = m.symbols
    assert sign(m) == "*"
    go(m)
    assert m.memory[y["mvt"]] and m.memory[y["ground"]]
    for _ in range(300):
        m.frame()
    assert not m.memory[y["mvt"]] and sign(m) == " "
    go(m)
    assert not m.memory[y["mvt"]]  # only a jump now
    n = 300
    while sign(m) != "*":
        m.frame()
        n += 1
    assert 740 <= n <= 760


def test_each_hero_has_its_own():
    for right, move in enumerate(("SLOW TIME", "HELPERS", "")):
        three = {"heroes": ["ONE", "TWO", "THREE"], "moves": ["slow", "agents", "none"]}
        made = build(PlatformSpec(plan=[PlatformLevel(rooms=[FIRST, LAST])], scroll=True, **three))
        m = logic.Machine(made.prg, made.symbols)
        for _ in range(20):
            m.frame()
        for _ in range(right):
            m.frame(RIGHT)
            m.frame()
        row = bytes(m.memory[0x400 + 14 * 40 : 0x400 + 15 * 40])
        name = "".join(chr(c + 64) if 1 <= c <= 26 else chr(c) for c in row).strip()
        assert name == ["ONE", "TWO", "THREE"][right] + (f": {move}" if move else "")
        m.frame(FIRE)
        while m.report().state != "play":
            m.frame()
        go(m)
        assert bool(m.memory[m.symbols["mvt"]]) == bool(move)


def test_only_in_games_that_scroll_and_want_it():
    flip = PlatformSpec(plan=[PlatformLevel(rooms=[FIRST, LAST])], moves=["slow"])
    plain = PlatformSpec(plan=[PlatformLevel(rooms=[FIRST, LAST])], scroll=True)
    assert all("mvt" not in build(x).symbols for x in (flip, plain))
    assert "special move" not in studio.manual(flip) + studio.manual(plain)
    assert "Helpers" in studio.manual(plain.changed({"moves": ["agents"]}))
    with pytest.raises(ValidationError):
        PlatformSpec(moves=["fly"])
