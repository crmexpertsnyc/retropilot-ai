"""Two players of a racing game who take turns."""

import pytest

from app.gamestudio import logic, release
from app.gamestudio.build import build
from app.gamestudio.engines import racing
from app.gamestudio.engines.racing.design import RacingSpec, Track, change, from_text
from app.gamestudio.engines.racing.pilot import Player, drive

PANEL = 0x3000  # the rows below the road
ROAD = ["....------------...."] * 60


def row(m, r, screen=0x400):
    line = m.memory[screen + 40 * r : screen + 40 * r + 40]
    return "".join(chr(c + 64) if 0 < c < 27 else chr(c) if 32 <= c < 64 else "?" for c in line)


def two(count=2, **fields):
    plan = [Track(rows=ROAD, laps=1, rivals=1, pace=1, goal=1, name=f"ROAD {n}") for n in "ABC"[:count]]
    spec = RacingSpec(plan=plan, two_players=True, **fields)
    b = build(spec)
    m = logic.Machine(b.prg, b.symbols)
    m.frame()
    assert "1 PLAYER" in row(m, 16)
    m.frame(logic.DOWN)
    m.frame(logic.DOWN)  # held: counts once
    m.frame()
    assert "2 PLAYERS" in row(m, 16)
    m.frame(logic.FIRE)
    return m, spec, lambda name: m.memory[b.symbols[name]]


def until(m, *states, stick=0, most=2500):
    for n in range(most):
        t = m.report()
        if t.state in states:
            return t
        m.frame(stick(n) if callable(stick) else stick)
    raise AssertionError(f"still {t.state}")


def go(m, spec, at, well):
    """The race is driven to its end: by the studio's driver, or by one who sleeps at the start."""
    until(m, "play")
    me = Player(spec, m.symbols)
    if not well:
        until(m, "clear", stick=lambda n: logic.UP if n > 500 else 0)
    while m.report().state == "play":
        m.frame(drive(me.read(m.memory)))


def tap(n):
    return logic.FIRE if n % 8 < 2 else 0


def test_each_player_races_every_track_with_points_of_their_own():
    m, spec, at = two()
    seen = []
    for n in range(4):
        until(m, "ready")
        assert f"PLAYER {n % 2 + 1} - GET READY" in row(m, 23, PANEL)
        until(m, "play")
        seen.append((at("who"), at("level")))
        go(m, spec, at, True)
        t = until(m, "ready", "win", stick=tap)
        if n >= 2:
            assert t.state == "win" and "PLAYER 1 " in row(m, 14) and "PLAYER 2 " in row(m, 16)
            assert ("PLAYER 2 GOES ON" if n == 2 else "A DRAW!") in row(m, 22), row(m, 22)
            for _ in range(1500 if n == 2 else 80):  # the page stays until fire while somebody waits
                t = m.frame()
            assert t.state == "win"
            m.frame(logic.FIRE)
    assert seen == [(0, 0), (1, 0), (0, 1), (1, 1)]
    assert m.frame().state == "title" and "2 PLAYERS" in row(m, 16)


def test_who_is_out_waits_for_nobody():
    m, spec, at = two(count=1, tries=1)
    go(m, spec, at, False)
    t = until(m, "over", stick=tap)
    assert t.state == "over" and at("who") == 0 and "PLAYER 2 GOES ON" in row(m, 22)
    for _ in range(70):
        m.frame()
    m.frame(logic.FIRE)
    until(m, "play")
    assert (at("who"), at("lives")) == (1, 1)
    me = Player(spec, m.symbols)
    for _ in range(120):
        m.frame(drive(me.read(m.memory)))
    assert "PLR 2 000000" in row(m, 23, PANEL)
    go(m, spec, at, True)
    until(m, "win", stick=tap)
    assert "PLAYER 2 WINS!" in row(m, 22) and "000000" in row(m, 14) and "003000" in row(m, 16)


def test_two_players_in_words_and_only_when_wanted():
    spec, notes = from_text("A racing game with two players on the same screen, split-screen")
    assert spec.two_players and any("take turns" in n for n in notes) and "Two players" in release.manual(spec)
    assert not from_text("A racing game, single player only")[0].two_players
    old = RacingSpec(levels=1)  # a design from before
    assert not old.two_players and "Two players" not in release.manual(old) and "waiting:" not in racing.generate(old)
    assert "waiting:" not in racing.generate(spec, first=1)
    new, done = change(old, "add a two player mode")
    assert new.two_players and done and not change(new, "no two player mode")[0].two_players


@pytest.mark.parametrize("palette", list(racing.PALETTES))
def test_the_second_car_looks_like_no_other(palette):
    spec = RacingSpec(palette=palette)
    assert racing.second_color(spec) not in {racing.colors(spec)["player"], *racing.rival_colors(spec)}
