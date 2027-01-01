"""Steps to the side in a game seen from inside."""

import pytest

from app.gamestudio import logic, release
from app.gamestudio.build import build
from app.gamestudio.engines import maze
from app.gamestudio.engines.maze.design import Maze, MazeSpec, change, from_text
from app.gamestudio.engines.maze.model import SIZE

FULL = "#" * SIZE
ROOM = [FULL, *["#" + "." * 14 + "#"] * 6, "#......P.......E", *["#" + "." * 14 + "#"] * 7, FULL]
SIDES = {0: (0, 1), 128: (-1, 0), 256: (0, -1), 384: (1, 0)}  # heading: where the right hand points to, x and y


def playing(pal=True, **more):
    b = build(MazeSpec(plan=[Maze(rows=ROOM)], **more))
    m = logic.Machine(b.prg, b.symbols, pal=pal)
    for n in range(2000):
        if m.report().state == "play":
            return m
        m.frame(logic.FIRE if n % 30 < 3 else 0)
    raise AssertionError("it did not begin")


def at(m):
    y = m.symbols
    v = [m.memory[y[n]] for n in ("mx", "fx", "my", "fy", "hdl", "hdh")]
    return v[0] + v[1] / 256, v[2] + v[3] / 256, v[4] | v[5] << 8


def face(m, head):
    m.memory[m.symbols["hdl"]], m.memory[m.symbols["hdh"]] = head & 255, head >> 8


@pytest.mark.parametrize("pal", [True, False])
@pytest.mark.parametrize("head", SIDES)
def test_down_with_a_side_steps_there_without_turning(head, pal):
    for stick, sign in ((logic.RIGHT, 1), (logic.LEFT, -1)):
        m = playing(pal, sidestep=True)
        face(m, head)
        x, y, _ = at(m)
        for _ in range(40):
            m.frame(stick | logic.DOWN)
        a, b, now = at(m)
        dx, dy = (v * sign for v in SIDES[head])
        assert now == head and (a - x) * dx + (b - y) * dy > 0.4 and abs((a - x) * dy) + abs((b - y) * dx) < 0.05


def test_walls_hold_and_turning_works_as_before():
    m = playing(sidestep=True)
    face(m, 0)
    for _ in range(900):
        m.frame(logic.RIGHT | logic.DOWN)
    x, y, _ = at(m)
    assert 14 < y < 15 and m.memory[m.symbols["cmap"] + int(y) * SIZE + int(x)] == 0
    for _ in range(20):
        m.frame(logic.RIGHT | logic.FIRE)  # to aim while shooting
    assert at(m)[2] > 0 and at(m)[:2] == (x, y)


def test_a_game_without_it_walks_back_in_a_curve():
    m = playing()
    face(m, 0)
    x = at(m)[0]
    for _ in range(20):
        m.frame(logic.RIGHT | logic.DOWN)
    assert at(m)[2] > 0 and at(m)[0] < x


def test_steps_to_the_side_in_words():
    spec, notes = from_text("A first-person shooter with strafing and mouse")
    assert spec.sidestep and any("the mouse" in n and "side" not in n for n in notes)
    assert "steps to that side" in release.manual(spec)
    assert not from_text("a first-person shooter without strafing")[0].sidestep
    old = MazeSpec(levels=1)  # a design from before
    assert not old.sidestep and "ms1:" not in maze.generate(old) and "that side" not in release.manual(old)
    new, done = change(old, "add sidesteps")
    assert new.sidestep and done and not change(new, "no sidestepping")[0].sidestep


def test_the_check_still_sees_a_program_that_writes_into_itself():
    b = build(MazeSpec(plan=[Maze(rows=ROOM)], sidestep=True))
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(3):
        m.frame()
    at_ = b.symbols["runstate"]
    spot = b.symbols["sfxsave"] + 1
    assert spot < m.code_end
    m.memory[at_ : at_ + 3] = bytes([0x8D, spot & 255, spot >> 8])
    with pytest.raises(logic.Crash, match="wrote into the program itself"):
        for _ in range(3):
            m.frame()
