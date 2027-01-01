"""Two players of a game seen from inside who take turns."""

from app.gamestudio import logic, release
from app.gamestudio.build import build
from app.gamestudio.engines import maze
from app.gamestudio.engines.maze.design import Maze, MazeSpec, change, from_text
from app.gamestudio.engines.maze.model import SIZE
from app.gamestudio.engines.maze.pilot import Player

FULL = "#" * SIZE
HALL = [FULL, "#P..H...o......E", *[FULL] * 14]


def row(m, r, screen=0x4000):
    line = m.memory[screen + 40 * r : screen + 40 * r + 40]
    return "".join(chr(c + 64) if 0 < c < 27 else chr(c) if 32 <= c < 64 else "?" for c in line)


def two(count=2, **fields):
    spec = MazeSpec(plan=[Maze(rows=HALL, name=f"HALL {n}") for n in "ABC"[:count]], two_players=True, **fields)
    b = build(spec)
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(3):
        m.frame()
    assert "1 PLAYER " in row(m, 18)
    for stick in (logic.DOWN, logic.DOWN, 0):  # held: counts once
        m.frame(stick)
    assert "2 TAKE TURNS" in row(m, 18)
    m.frame(logic.FIRE)
    return m, spec, lambda name: m.memory[b.symbols[name]]


def until(m, *states, stick=0, most=2500):
    for n in range(most):
        t = m.report()
        if t.state in states:
            return t
        m.frame(stick(n) if callable(stick) else stick)
    raise AssertionError(f"still {t.state}")


def tap(n):
    return logic.FIRE if n % 30 < 3 else 0


def walk(m, spec):
    until(m, "play", stick=tap)
    me = Player(spec, m.symbols)
    while m.report().state == "play":
        m.frame(me.stick(m.memory)[0])
    assert not me.wrong


def die(m):
    until(m, "play", stick=tap)
    m.memory[m.symbols["health"]] = 0
    for _ in range(3):
        m.frame()


def test_each_player_goes_through_every_maze_with_points_of_their_own():
    m, spec, at = two()
    seen = []
    for n in range(4):
        until(m, "ready", stick=tap)
        assert f"PLAYER {n % 2 + 1} - GET READY" in row(m, 5)
        until(m, "play")
        assert row(m, 20).endswith(f"PLAYER {n % 2 + 1}") and row(m, 20, 0x4400) == row(m, 20)
        seen.append((at("who"), at("level"), at("heavy"), m.report().score > 0))
        walk(m, spec)
        t = until(m, "ready", "win", stick=tap)
        if n >= 2:
            assert t.state == "win" and "PLAYER 1 0" in row(m, 13) and "PLAYER 2 0" in row(m, 14)
            assert ("PLAYER 2 GOES ON" if n == 2 else "A DRAW!") in row(m, 21)
            for _ in range(900 if n == 2 else 80):  # the page stays until fire while somebody waits
                t = m.frame()
            assert t.state == "win"
            m.frame(logic.FIRE)
    assert seen == [(0, 0, 0, False), (1, 0, 0, False), (0, 1, 1, True), (1, 1, 1, True)]
    for _ in range(2):
        t = m.frame()
    assert t.state == "title" and "2 TAKE TURNS" in row(m, 18)


def test_a_lost_life_hands_the_joystick_over_and_who_is_out_waits():
    m, spec, at = two(count=1, lives=2)
    die(m)
    until(m, "play")
    assert (at("who"), at("lives")) == (1, 2)
    walk(m, spec)  # player 2 is through
    assert "PLAYER 1 GOES ON" in row(m, 21) if until(m, "win", stick=tap) else False
    for _ in range(80):
        m.frame()
    m.frame(logic.FIRE)
    until(m, "play")
    assert (at("who"), at("lives")) == (0, 1)
    die(m)
    until(m, "over")
    assert "PLAYER 2 WINS!" in row(m, 21) and "PLAYER 1 000000" in row(m, 13) and "PLAYER 2 00" in row(m, 14)


def test_who_plays_alone_sees_nothing_of_it():
    b = build(MazeSpec(plan=[Maze(rows=HALL)], two_players=True))
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(3):
        m.frame()
    m.frame(logic.FIRE)
    until(m, "play")
    assert "SCORE" in row(m, 20) and "PLAYER" not in row(m, 20)
    die(m)
    until(m, "play")
    assert m.memory[b.symbols["who"]] == 0 and m.report().lives == 2


def test_the_line_about_fire_goes_on_and_off():
    b = build(MazeSpec(plan=[Maze(rows=HALL)]))
    m = logic.Machine(b.prg, b.symbols)
    seen = set()
    for _ in range(80):
        m.frame()
        seen.add("PRESS FIRE" in row(m, 21))
    assert seen == {True, False}


def test_two_players_in_words_and_only_when_wanted():
    spec, notes = from_text("A first-person shooter with two players, split-screen")
    assert spec.two_players and any("take turns" in n for n in notes) and "Two players" in release.manual(spec)
    assert not from_text("A first-person shooter, single player only")[0].two_players
    old = MazeSpec(levels=1)  # a design from before
    assert not old.two_players and "Two players" not in release.manual(old) and "waiting:" not in maze.generate(old)
    assert "waiting:" not in maze.generate(spec, first=1)
    new, done = change(old, "add a two player mode")
    assert new.two_players and done and not change(new, "no two player mode")[0].two_players
