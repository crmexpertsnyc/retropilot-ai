"""Two players of a space shooter who take turns."""

import pytest

from app.gamestudio import logic, release
from app.gamestudio.build import build
from app.gamestudio.engines.space_shooter import generate
from app.gamestudio.spec import GameSpec, change, from_text


def row(m, r):
    at = 0x400 + 40 * r
    return "".join(chr(c + 64) if 0 < c < 27 else chr(c) if 32 <= c < 64 else "?" for c in m.memory[at : at + 40])


def two(**fields):
    """A game for two that has just begun: the machine, where things stand, and what reads one of them."""
    b = build(GameSpec(two_players=True, **fields))
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(5):
        m.frame()
    assert "1 PLAYER" in row(m, 23)
    m.frame(logic.RIGHT)
    m.frame(logic.RIGHT)  # held: counts once
    m.frame()
    assert "2 PLAYERS" in row(m, 23)
    m.frame(logic.FIRE)
    return m, b.symbols, lambda name: m.memory[b.symbols[name]]


def until(m, *states, most=1500):
    for _ in range(most):
        t = m.frame()
        if t.state in states:
            return t
    raise AssertionError(f"still {t.state}")


def lose(m, y):
    """The ship is lost, and what comes after it."""
    m.memory[y["lives"]] -= 1
    m.memory[y["pdead"]] = 1
    return m.frame()


def test_two_players_take_turns_until_both_are_out():
    m, y, at = two(levels=2, lives=2)
    turns = []
    for turn in range(4):
        until(m, "play")
        turns.append((at("who"), at("lives")))
        assert row(m, 0).startswith(f"PLR {at('who') + 1}")
        m.memory[y["score"] + 2] = 3 + 4 * at("who")  # 3000 and 7000 points
        t = lose(m, y)
        if turn < 2:
            assert t.state == "ready" and f"PLAYER {2 - turn} - GET READY" in row(m, 13)
            continue
        assert t.state == "over" and "PLAYER 1 003000" in row(m, 19) and "PLAYER 2 007000" in row(m, 19)
        assert ("PLAYER 2 GOES ON" if turn == 2 else "PLAYER 2 WINS") in row(m, 21)
        for _ in range(1200 if turn == 2 else 70):  # the page stays until fire while somebody waits
            t = m.frame()
        assert t.state == "over"
        m.frame(logic.FIRE)
    assert turns == [(0, 2), (1, 2), (0, 1), (1, 1)]
    assert m.frame().state == "title" and "2 PLAYERS" in row(m, 23)  # the choice is kept


def test_a_level_goes_on_with_the_enemies_that_were_left():
    m, y, at = two(plan=[{"waves": [{"count": 6, "gap": 20}, {"count": 5, "gap": 20}]}])
    until(m, "play")
    m.memory[y["pinv"]] = 255
    while not (at("wave") == 0 and at("tospawn") == 4):
        m.frame()
    lose(m, y)
    until(m, "play")
    assert (at("who"), at("wave"), at("tospawn")) == (1, 0, 6)  # player 2 begins at the beginning
    m.memory[y["wave"]], m.memory[y["tospawn"]] = 2, 0  # all have come, two are still there
    for i in range(1, 7):
        m.memory[y["est"] + i] = int(i < 3)
    lose(m, y)
    until(m, "play")
    assert (at("who"), at("wave"), at("tospawn")) == (0, 0, 6)  # 4 to come and 2 on the screen
    lose(m, y)
    until(m, "play")
    assert (at("who"), at("wave"), at("tospawn")) == (1, 1, 2)


def test_a_boss_keeps_the_hits_he_took_and_the_next_level_has_a_new_one():
    m, y, at = two(levels=2, bosses=2, lives=9)

    def fight():
        until(m, "play")
        m.memory[y["tospawn"]] = 0
        for i in range(1, 7):
            m.memory[y["est"] + i] = 0
        while at("bossst") != 2:
            m.memory[y["pinv"]] = 100
            m.frame()
        return at("bosshp")

    full = fight()
    m.memory[y["bosshp"]] = 9
    lose(m, y)
    assert at("who") == 1 and fight() == full
    lose(m, y)
    assert at("who") == 0 and fight() == 9
    m.memory[y["bossst"]], m.memory[y["bosstm"]] = 3, 1  # beaten, but the ship is lost too: the level is done all the same
    m.memory[y["lives"]] -= 1
    m.memory[y["pdead"]] = 1
    until(m, "clear")
    assert at("who") == 0
    until(m, "ready")
    assert (at("who"), at("level")) == (1, 0)
    lose_after = until(m, "play")
    assert lose_after.state == "play"
    lose(m, y)
    assert (at("who"), at("level")) == (0, 1) and fight() > 9


@pytest.mark.parametrize("bosses", [0, 2])
def test_each_player_flies_through_all_levels(bosses):
    m, y, at = two(levels=2, bosses=bosses)
    seen = []
    for _ in range(4):
        t = until(m, "play")
        seen.append((at("who"), t.level))
        m.memory[y["state"]], m.memory[y["timer"]] = 3, 1
        if m.frame().state == "win":
            assert ("PLAYER 2 GOES ON" if len(seen) == 3 else "A DRAW!") in row(m, 21)
            for _ in range(70):
                m.frame()
            m.frame(logic.FIRE)
    assert seen == [(0, 1), (1, 1), (0, 2), (1, 2)]
    assert m.frame().state == "title"


def test_two_test_players_play_a_whole_game():
    """Nothing is put into the memory: the test player flies for both."""
    m, _, at = two(levels=2, bosses=1, enemies_per_level=8, difficulty="easy", lives=9)
    ends, who, last = 0, set(), "title"
    for n in range(60000):
        t = m.frame(logic.pilot(m) if m.report().state in ("ready", "play", "clear") else logic.FIRE * (n % 2))
        if t.state == "play":
            who.add(at("who"))
        ends += t.state in ("win", "over") and last not in ("win", "over")
        last = t.state
        if ends == 2 and t.state == "title":
            break
    assert ends == 2 and who == {0, 1}


def test_two_players_in_words_and_only_when_wanted():
    spec, _ = from_text("A space shooter with 3 levels")
    assert spec.two_players and "Two players" in release.manual(spec)
    assert not from_text("A space shooter, single player only")[0].two_players
    assert any("take turns" in n for n in from_text("A co-op space shooter")[1])
    old = GameSpec()  # a design from before
    assert not old.two_players and "Two players" not in release.manual(old) and "waiting:" not in generate(old)
    assert "waiting:" not in generate(spec, first=1)  # to try a level one player is enough
    new, done = change(old, "add a two player mode")
    assert new.two_players and done and not change(new, "no two player mode")[0].two_players


def test_the_largest_game_for_two_still_fits():
    build(GameSpec(two_players=True, levels=20, bosses=10, title="W" * 21, tagline="W" * 32, author="W" * 28))
