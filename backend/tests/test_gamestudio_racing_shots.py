"""Shots in racing games."""

import pytest

from app.gamestudio import logic, release
from app.gamestudio.build import build
from app.gamestudio.engines import racing
from app.gamestudio.engines.racing.design import RacingSpec, Track, change, from_text
from app.gamestudio.engines.racing.pilot import Player, drive

ROAD = ["....------------...."] * 60


def begun(pal=True, rivals=1, **fields):
    """A race on a straight road, and a way to read and write the memory by name."""
    b = build(RacingSpec(plan=[Track(rows=ROAD, laps=2, rivals=rivals, pace=5, goal=1)], **fields))
    m = logic.Machine(b.prg, b.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    while m.report().state != "play":
        m.frame(logic.FIRE)  # held all the time
    return m, lambda name, i=0: m.memory[b.symbols[name] + i]


def line(m, r):
    cells = m.memory[0x3000 + 40 * r : 0x3028 + 40 * r]
    return "".join(chr(c + 64) if 0 < c < 27 else chr(c) if 32 <= c < 64 else "?" for c in cells)


@pytest.mark.parametrize("pal", [True, False])
def test_a_rival_that_is_hit_spins_and_falls_back(pal):
    m, at = begun(pal, shots=2)
    for _ in range(10):
        m.frame(logic.FIRE)
    assert at("ammo") == 2 and "SHOTS 2" in line(m, 22) and at("sph") == 0  # the held button neither shoots nor drives
    m.memory[m.symbols["rx"]] = m.memory[m.symbols["px"]]  # the rival straight ahead
    m.memory[m.symbols["rlane"]] = 0
    m.frame()
    for _ in range(3):
        m.frame(logic.FIRE)
    assert at("ammo") == 1 and at("shoty") and at("shon") == 1
    most = 0
    for _ in range(60):
        m.frame(logic.FIRE)
        most = max(most, at("rwait"))
    assert most >= 79 and at("shoty") == 0 and at("ammo") == 1 and "SHOTS 1" in line(m, 22)
    far = at("rdl")
    m.frame()
    assert at("rdl") == far and at("rwait")
    for _ in range(100):
        m.frame()
    assert at("rdl") != far and at("rwait") == 0


def test_a_shot_beside_a_rival_misses_and_the_last_one_is_the_last():
    m, at = begun(shots=1)
    m.memory[m.symbols["px"]] = 100
    for _ in range(3):
        m.frame()
    for n in range(300):
        m.frame(logic.FIRE if n % 50 < 5 else 0)
        assert at("rwait") == 0
    assert at("ammo") == 0 and at("shoty") == 0


def test_nobody_shoots_while_spinning():
    m, at = begun(shots=3)
    m.frame()
    m.memory[m.symbols["spin"]] = 20
    for _ in range(4):
        m.frame(logic.FIRE)
    assert at("ammo") == 3 and at("shoty") == 0


def test_each_race_begins_with_all_of_them():
    spec = RacingSpec(plan=[Track(rows=ROAD, laps=1, rivals=3, pace=3, goal=3)] * 2, shots=9)
    b = build(spec)
    m = logic.Machine(b.prg, b.symbols)
    me, used = Player(spec, b.symbols), []
    for n in range(9000):
        t = m.report()
        if t.state == "play":
            m.frame(drive(me.read(m.memory)) | (logic.FIRE if n % 20 < 3 else 0))
        else:
            if t.state == "ready":
                used.append(m.memory[b.symbols["ammo"]])
            m.frame(logic.FIRE if n % 8 < 2 else 0)
        if t.state == "win":
            break
    assert t.state == "win" and set(used) == {9}


def test_shots_in_words_and_only_when_wanted():
    spec, notes = from_text("A racing game with weapons in the desert")
    assert (spec.genre, spec.shots) == ("racing", 3) and not any("weapons" in n for n in notes)
    assert from_text("a car race with 5 shots and fuel")[0].shots == 5 and from_text("a car race without weapons")[0].shots == 0
    assert any("rivals that shoot" in n for n in from_text("a car race where rivals shoot")[1])
    old = RacingSpec(levels=1)
    assert old.shots == 0 and "shoot" not in release.manual(old) and "shoot:" not in racing.generate(old)
    new, done = change(old, "add missiles")
    assert new.shots == 3 and done and "**Fire** shoots" in release.manual(new)
    for words, many in (("more shots", 4), ("fewer shots", 2), ("no weapons", 0), ("7 shots", 7)):
        assert change(new, words)[0].shots == many
