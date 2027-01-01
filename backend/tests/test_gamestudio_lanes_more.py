"""The lane game: more kinds of guests, endless play after the win, and the demonstration that plays itself."""

import pytest
from test_gamestudio_lanes import EXAMPLE, machine, put

from app.gamestudio import logic, release
from app.gamestudio.build import build, trial
from app.gamestudio.engines import from_text, service_lanes, studio
from app.gamestudio.engines.service_lanes import generate, levels
from app.gamestudio.engines.service_lanes.design import BASE, KINDS, MORE, LaneSpec, auto_plan, change

PROSPECT, LOYAL, GHOST, CREEPER, DODGER, RENEWAL = range(4, 10)


@pytest.fixture(scope="module")
def many():
    spec = LaneSpec(title="NINE KINDS", plan=[{"customers": 5, "who": [*MORE]}, {"customers": 5}], endless=True)
    return spec, build(spec)


def alone(many):
    """A game in its first level where nobody comes by himself."""
    m, y = machine(*many)
    m.memory[y["spawntm"]], m.memory[y["botm"]], m.memory[y["hztm"]] = 255, 255, 255
    for i in range(16):
        m.memory[y["cst"] + i] = 0
    return m, y


def until(m, seen, most=600, stick=0):
    for _ in range(most):
        t = m.frame(stick)
        if seen(t):
            return t
    raise AssertionError("it did not happen")


def quiet(m, y):
    m.memory[y["spawntm"]] = 255


# ------------------------------------------------------------------ who comes
def test_a_prospect_walks_away_and_costs_no_life(many):
    m, y = alone(many)
    left = m.memory[y["left"]]
    put(m, y, 5, at=74, kind=PROSPECT)  # another lane than the player's
    until(m, lambda t: m.memory[y["cst"] + 5] == 2)
    t = until(m, lambda t: not m.memory[y["cst"] + 5])
    assert (t.lives, t.kills, t.score, m.memory[y["left"]], m.memory[y["why"]]) == (3, 0, 0, left - 1, 0)


def test_a_prospect_waits_for_what_flies_to_it(many):
    m, y = alone(many)
    put(m, y, 0, at=72, kind=PROSPECT)
    m.frame(logic.FIRE)
    t = until(m, lambda t: t.kills)
    assert (t.score, t.lives) == (1500, 3)


def test_a_loyal_guest_comes_back_once(many):
    m, y = alone(many)
    left = m.memory[y["left"]]
    put(m, y, 0, at=60, kind=LOYAL)
    m.frame(logic.FIRE)
    until(m, lambda t: t.kills == 1)
    assert m.memory[y["left"]] == left  # not done yet
    until(m, lambda t: quiet(m, y) or m.memory[y["cst"]] == 1)
    assert m.memory[y["cty"]] == RENEWAL and m.memory[y["cx"]] >= 158
    m.memory[y["cx"]] = 60
    score = m.frame(logic.FIRE).score
    t = until(m, lambda t: t.kills == 2)
    assert m.memory[y["left"]] == left - 1 and t.score == score + 800
    until(m, lambda t: quiet(m, y) or not m.memory[y["cst"]])
    assert t.lives == 3


def test_a_ghost_is_not_always_seen_but_can_be_served(many):
    m, y = alone(many)
    seen = {}
    for at in (150, 130, 40):
        put(m, y, 0, at=at, kind=GHOST)
        m.frame()
        seen[at] = bool(m.memory[y["shen"]] & 16)
    assert seen == {150: False, 130: True, 40: True}
    put(m, y, 0, at=94, kind=GHOST)
    m.frame(logic.FIRE)
    assert until(m, lambda t: t.kills).score == 1500


def test_a_creeper_wants_three_things(many):
    spec = levels(many[0])[0]
    assert KINDS[spec["mix"][3]] == "creeper"
    m, y = machine(*many)
    for _ in range(3000):  # as the game sends them
        m.frame()
        m.memory[y["lives"]] = 3
        if any(m.memory[y["cst"] + i] and m.memory[y["cty"] + i] == CREEPER and m.memory[y["cneed"] + i] == 3 for i in range(16)):
            break
    else:
        raise AssertionError("none came")


def test_a_dodger_pays_at_the_door(many):
    m, y = alone(many)
    put(m, y, 0, at=60, kind=DODGER)
    m.frame(logic.FIRE)
    until(m, lambda t: t.kills)
    assert not any(m.memory[y["ist"] + i] for i in range(3))
    until(m, lambda t: quiet(m, y) or not m.memory[y["cst"]])
    assert [(m.memory[y["ist"] + i], m.memory[y["ix"] + i] > 150) for i in range(3)].count((2, True)) == 1
    t = until(m, lambda t: t.bosses)
    assert t.lives == 3
    m, y = alone(many)  # and when there is no place for it, it waits for one
    put(m, y, 0, at=170, kind=DODGER, state=2)
    for i, at in enumerate((60, 100, 140)):
        m.memory[y["ist"] + i], m.memory[y["ix"] + i] = 2, at
    until(m, lambda t: t.bosses == 4)
    assert not m.memory[y["cst"]] and m.memory[y["lives"]] == 3


def test_all_go_home_when_the_boss_is_beaten():
    spec = LaneSpec(plan=[{"customers": 3, "gap": 200, "boss": True, "who": ["loyal", "dodger"]}])
    m, y = machine(spec, build(spec))
    for i, kind in ((4, LOYAL), (8, DODGER)):
        put(m, y, i, at=150, kind=kind, state=2)
    m.memory[y["left"]] = 0
    until(m, lambda t: not m.memory[y["cst"] + 4] and not m.memory[y["cst"] + 8], 40)
    assert not any(m.memory[y["ist"] + i] == 2 for i in range(12))


def test_the_new_guests_have_a_page_and_stand_in_the_manual(many):
    spec, b = many
    m, y = logic.Machine(b.prg, b.symbols), b.symbols
    while m.memory[y["page"]] != 3:
        m.frame()
    lines = ["".join(chr(c + 64) if c < 27 else chr(c) for c in m.memory[0x400 + 40 * r : 0x428 + 40 * r]) for r in range(25)]
    assert lines[3].split() == ["IMPULSE", "FAITHFUL"] and "PAYS LATE" in lines[14] and "200 THEN 800" in lines[5]
    assert [m.memory[y["shen"] + i] for i in range(4)] == [3, 3, 1, 0]
    text = release.manual(spec)
    assert "| Ghost | 1,500 |" in text and "## Without end" in text and "Ghost" not in release.manual(LaneSpec())
    drawn = {x["id"] for x in service_lanes.drawings(spec)["pictures"]}
    assert {"ghost", "ghostglad"} <= drawn and not {x["id"] for x in service_lanes.drawings(LaneSpec())["pictures"]} & set(MORE)


# ------------------------------------------------------------------ endless play
def win(many):
    m, y = machine(*many)
    m.memory[y["level"]], m.memory[y["state"]], m.memory[y["timer"]] = 1, 3, 1
    assert until(m, lambda t: t.state != "clear").state == "win"
    for _ in range(80):  # not at once
        m.frame()
    return m, y


def speeds(m, y):
    return [m.memory[y["spdlo"] + i] + 256 * m.memory[y["spdhi"] + i] for i in range(10)]


def test_play_goes_on_after_the_win_and_gets_faster(many):
    m, y = machine(*many)
    first, gap = speeds(m, y), m.memory[y["spgap"]]
    m, y = win(many)
    m.memory[y["score"]] = 1
    m.frame(logic.FIRE)
    t = m.frame()
    assert (t.state, t.level, t.lives, t.score) == ("ready", 3, 3, 100000 + t.score % 100000)
    assert all(a * 1.1 < b <= a * 1.126 for a, b in zip(first, speeds(m, y), strict=True))
    assert gap * 0.87 <= m.memory[y["spgap"]] < gap * 0.9
    for tour in (2, 60):  # after the last level of a round the next one begins
        m.memory[y["tour"]], m.memory[y["level"]] = tour, 1
        m.memory[y["state"]], m.memory[y["timer"]] = 3, 1
        t = until(m, lambda t: t.state == "ready")
        assert (m.memory[y["tour"]], m.memory[y["level"]], t.level) == (tour + 1, 0, min(99, (tour + 1) * 2 + 1))
        until(m, lambda t: t.state == "play")
    assert max(speeds(m, y)) < 2.1 * max(first) and m.memory[y["spgap"]] > 12


def test_without_endless_play_fire_leads_to_the_title():
    spec = LaneSpec(levels=2)
    m, y = win((spec, build(spec)))
    m.frame(logic.FIRE)
    assert m.frame().state == "title"
    assert not LaneSpec(title="FROM BEFORE").endless


def test_the_score_stays_at_its_highest(many):
    m, y = alone(many)
    for i, d in enumerate((9, 9, 9, 9, 0, 0)):
        m.memory[y["score"] + i] = d
    put(m, y, 0, at=60, kind=LOYAL)
    m.frame(logic.FIRE)
    assert until(m, lambda t: t.kills).score == 999999


# ------------------------------------------------------------------ the demonstration
def test_the_title_shows_how_the_game_is_played(many):
    m, y = logic.Machine(many[1].prg, many[1].symbols), many[1].symbols
    high = bytes(m.memory[y["hiscore"] : y["hiscore"] + 6])
    t = until(m, lambda t: m.memory[y["demo"]], 2600)
    t = until(m, lambda t: t.state == "play")
    t = until(m, lambda t: t.kills >= 3, 1400)
    assert t.score and m.memory[y["demo"]]
    until(m, lambda t: t.state == "title", 1800)
    assert not m.memory[y["demo"]] and bytes(m.memory[y["hiscore"] : y["hiscore"] + 6]) == high
    until(m, lambda t: m.memory[y["demo"]], 2600)
    until(m, lambda t: t.state == "play")
    m.stop_key = True  # RUN/STOP ends it too, and nothing stays halted
    until(m, lambda t: t.state == "title", 5)
    m.stop_key = False
    until(m, lambda t: m.memory[y["demo"]], 2600)
    until(m, lambda t: t.score, 1400)
    m.frame(logic.FIRE)  # a person wants to play
    t = m.frame()
    assert (t.state, t.score, t.level, m.memory[y["demo"]], m.memory[y["tour"]]) == ("ready", 0, 1, 0, 0)


def test_a_demonstration_can_be_left_out_and_is_not_in_a_trial():
    off = LaneSpec(demo=False)
    assert "DEMOON    = 0" in generate(off) and "DEMOON    = 1" in generate(LaneSpec())
    assert "DEMOON    = 0" in generate(LaneSpec(), first=1)
    m = logic.Machine((b := build(off)).prg, b.symbols)
    assert all(m.frame().state == "title" for _ in range(2000))


# ------------------------------------------------------------------ words and designs
def test_words_for_guests_endless_play_and_the_demonstration():
    spec, notes = from_text("A lane game in a shop with 4 levels, endless mode and more kinds of customers, without a demo")
    assert spec.endless and spec.more_guests and not spec.demo and not notes
    assert not from_text("A lane game in a shop without endless mode")[0].endless
    old = LaneSpec(levels=6)
    assert not {k for x in auto_plan(old) for k in x.who} - set(BASE)
    new, done = change(old, "add endless play and add more kinds of people")
    assert new.endless and new.more_guests and done
    plan = auto_plan(new)
    assert set(MORE) <= {k for x in plan for k in x.who} and plan[0].who == ["easy"]
    assert not change(new, "remove the demo")[0].demo
    drawn = LaneSpec(plan=[x.model_dump() for x in auto_plan(old)])
    on = drawn.changed({"more_guests": True})
    assert on.more_guests and not on.changed({"more_guests": False}).more_guests
    assert "ghost" in change(old, "level 2 should be all ghosts")[0].plan[1].who
    text = """# THE LONG DESK
Customers come in four lanes.
## Customer types
### Slowpoke
Slow and common.
### Maybe Not
Fast, may vanish.
### Old Friend
Comes back with renewals.
### Fog
Disappears and returns.
### One More
Wants more and more.
### Next Month
Pays late.
"""
    spec, notes = from_text(text)
    assert spec.extra_names == ["MAYBE NOT", "OLD FRIEND", "FOG", "ONE MORE", "NEXT MONTH"]
    spec, notes = from_text(text.replace("Maybe Not", "Maybe Later"))  # a letter too many is said, not hidden
    assert spec.extra_names[0] == "IMPULSE" and any("Left out: Maybe Later" in n for n in notes)
    assert spec.more_guests


def test_the_finished_game_has_them_all():
    spec = LaneSpec(**EXAMPLE)
    assert spec.endless and spec.demo and set(KINDS) == {k for x in spec.plan for k in x.who}
    y = build(spec).symbols
    assert y["pics2"] == 0x3800 and y["logochars"] == 0x3000


# ------------------------------------------------------------------ bonus rounds with rules of their own
def _round(kind):
    spec = LaneSpec(boosts=False, plan=[{"customers": 3, "bonus": kind}, {}])
    m = logic.Machine(*(lambda b: (b.prg, b.symbols))(build(spec)))
    play = studio(spec).pilot
    m.frame(logic.FIRE)
    while m.frame(play(m)).state != "bonus":
        assert m.frames < 9000
    return m, m.symbols


def _lines(m, row=2):
    return bytes(m.memory[0x400 + 40 * row : 0x428 + 40 * row]).decode("latin1").strip()


def test_the_wrong_one_of_four_ends_the_turn_and_gives_nothing():
    m, y = _round("find")
    mem, turns = m.memory, []
    for _ in range(4000):
        there = [i for i in range(16) if mem[y["cst"] + i]]
        if there and mem[y["bncnt"]] not in turns:
            turns.append(mem[y["bncnt"]])
            kinds = [mem[y["cty"] + i] for i in there]
            assert len(there) == 4 and sorted(map(kinds.count, kinds)) == [1, 3, 3, 3]
            assert kinds.count(kinds[mem[y["bnlane"]]]) == 1
        wrong = (mem[y["bnlane"]] + 1) % 4
        free = there and not any(mem[y["ist"] + i] for i in range(12))
        stick = 0 if not free else (logic.DOWN if mem[y["lane"]] != wrong else 0 if m.joystick & 16 else logic.FIRE)
        if m.frame(stick).state != "bonus":
            break
    assert turns == [9, 8, 7, 6, 5, 4, 3, 2, 1, 0] and mem[y["bngot"]] == 0
    assert _lines(m).endswith("00 \x0f\x06 10")  # screen codes: OF


def test_a_wrong_counter_ends_only_this_order():
    m, y = _round("order")
    mem, left = m.memory, []
    while m.report().state == "bonus":
        phase, goal = mem[y["bphase"]], mem[y["bseq"] + mem[y["bidx"]]]
        order = bytes(mem[y["bseq"] : y["bseq"] + mem[y["blen"]]])
        assert phase == 0 or all(a != b and a < 4 for a, b in zip(order, order[1:], strict=False))
        if left[-1:] != [mem[y["bncnt"]]]:
            left.append(mem[y["bncnt"]])
        if phase == 2 and mem[y["blen"]] == 3:  # the second order: right once, then wrong
            goal = goal if mem[y["bidx"]] == 0 else (goal + 1) % 4
        to = logic.DOWN if mem[y["lane"]] != goal else 0 if m.joystick & 16 else logic.FIRE
        m.frame(to if phase == 2 else 0)
    assert left == [20, 19, 18, 17, *range(15, -1, -1)] and mem[y["bngot"]] == 18 and m.report().lives == 3


def test_words_find_the_new_rounds():
    text = """# THE LONG DAY
Customers wait in four lanes. 6 levels.
# BONUS ROUNDS
## Copy Shop
Identify the duplicate among them.
## Switch Board
Remember the order of the lights.
## Coin Rain
Collect the coins.
"""
    text += "\nMore words about the shop and its lanes. " * 12
    spec, notes = from_text(text)
    assert [x.bonus for x in spec.plan if x.bonus != "none"] == ["find", "order", "catch"]
    assert any("COPY SHOP (who is not like the others)" in n for n in notes)


# ------------------------------------------------------------------ two players
def row(m, r):
    at = 0x400 + 40 * r
    return "".join(chr(c + 64) if 0 < c < 27 else chr(c) if 32 <= c < 64 else "?" for c in m.memory[at : at + 40])


def two(spec):
    """A game for two that has just begun."""
    b = build(spec)
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(5):
        m.frame()
    assert "1 PLAYER" in row(m, 23)
    m.frame(logic.RIGHT)
    m.frame(logic.RIGHT)  # held: counts once
    m.frame()
    assert "2 PLAYERS" in row(m, 23) and m.memory[b.symbols["twop"]] == 1
    m.frame(logic.FIRE)
    return m, b.symbols


def test_two_players_take_turns_until_both_are_out():
    m, y = two(LaneSpec(levels=2, customers_per_level=5, lives=2))
    who = lambda: m.memory[y["who"]]  # noqa: E731
    turns = []
    for turn in range(4):
        until(m, lambda t: t.state == "play")
        turns.append((who(), m.memory[y["lives"]], m.memory[y["left"]]))
        assert row(m, 0).startswith(f"PLR {who() + 1}")
        m.memory[y["score"] + 2] = 3 + 4 * who()  # 3000 and 7000 points
        m.memory[y["left"]] = 4  # one was served
        m.memory[y["why"]] = 1
        t = until(m, lambda t: t.state != "play")
        if turn > 1:
            assert t.state == "over" and "PLAYER 1 003000" in row(m, 0) and "PLAYER 2 007000" in row(m, 0)
            assert ("PLAYER 2 GOES ON" if turn == 2 else "PLAYER 2 WINS") in row(m, 19)
            for _ in range(1200 if turn == 2 else 70):  # nobody waits in vain: the page stays until fire
                t = m.frame()
            assert t.state == "over"
            m.frame(logic.FIRE)
    assert turns == [(0, 2, 5), (1, 2, 5), (0, 1, 4), (1, 1, 4)]
    assert m.frame().state == "title" and "2 PLAYERS" in row(m, 23)  # the choice is kept


@pytest.mark.parametrize("endless", [False, True])
def test_two_players_each_have_their_own_levels(endless):
    m, y = two(LaneSpec(levels=2, customers_per_level=5, bonus=False, endless=endless))
    seen = []
    for _ in range(4):
        t = until(m, lambda t: t.state == "play")
        seen.append((m.memory[y["who"]], t.level))
        m.memory[y["left"]] = m.memory[y["tospawn"]] = 0
        for i in range(16):
            m.memory[y["cst"] + i] = 0
        until(m, lambda t: t.state == "clear")
        for _ in range(80):
            t = m.frame()
        t = m.frame(logic.FIRE)
        if t.state == "win":
            for _ in range(80):
                m.frame()
            m.frame(logic.FIRE)
    assert seen == [(0, 1), (1, 1), (0, 2), (1, 2)]
    if endless:
        t = until(m, lambda t: t.state == "play")
        assert (m.memory[y["who"]], m.memory[y["tour"]], t.level) == (0, 1, 3)
    else:
        assert m.frame().state == "title"


def test_one_player_games_and_trials_say_nothing_about_two():
    spec, _ = from_text("A lane game in a shop, single player only")
    assert not spec.two_players and "Two players" not in release.manual(spec) and "Two players" in release.manual(LaneSpec())
    assert change(spec, "add a two player mode")[0].two_players
    assert "TWOON     = 0" in generate(spec) and "TWOON     = 0" in generate(LaneSpec(), first=1)
    m, y = machine(LaneSpec(), build(LaneSpec()))
    assert not m.memory[y["twop"]] and row(m, 0).startswith("SCORE")
    assert any("same time" in n for n in from_text("A lane game in a shop where two people play at the same time")[1])


# ------------------------------------------------------------------ what the boss leaves behind
def boss_moves(trick, people=(), **more):
    """A boss that goes to another lane now. Gives the machine, its symbols and the lane it was in."""
    spec = LaneSpec(plan=[{"customers": 9, "gap": 250, "boss": True}], **{"boss_tricks": True, **more})
    m, y = machine(spec, build(spec))
    mem = m.memory
    for i in range(16):
        if mem[y["cst"] + i] == 1:
            mem[y["cst"] + i] = 0
    for i in range(12):
        mem[y["ist"] + i] = 0
    for place, kind in people:
        mem[y["cst"] + place], mem[y["cty"] + place], mem[y["cneed"] + place], mem[y["cx"] + place] = 1, kind, 1, 90
    mem[y["spawntm"]], mem[y["hztm"]], mem[y["botm"]] = 250, 250, 250
    was = mem[y["bosslot"]]
    mem[y["trick"]], mem[y["bosstm"]] = trick, 1
    while mem[y["bosslot"]] == was:
        mem[y["spawntm"]] = 250
        m.frame()
    return m, y, was // 4


def test_the_boss_leaves_one_more_of_those_who_are_here():
    m, y, lane = boss_moves(0, [(9, 1)])
    new = [i for i in range(16) if m.memory[y["cst"] + i] == 1 and i != 9]
    assert [(i // 4, m.memory[y["cty"] + i]) for i in new] == [(lane, 1)] and m.memory[y["trick"]] == 1
    assert "COPY MACHINE: ONE MORE CUSTOMER" in row(m, 2)


def test_the_boss_mixes_up_who_comes_but_not_those_with_ways_of_their_own():
    m, y, _ = boss_moves(1, [(0, 0), (4, 3), (8, 6)])
    assert [m.memory[y["cty"] + i] for i in (0, 4, 8)] == [1, 0, 6]
    assert m.memory[y["cneed"]] == m.memory[y["tyneed"] + 1]


def test_what_the_boss_throws_back_has_to_be_caught():
    for stay in (True, False):
        m, y, lane = boss_moves(2)
        things = [i for i in range(12) if m.memory[y["ist"] + i] == 2]
        assert [i // 3 for i in things] == [lane] and m.memory[y["trick"]] == 0
        before = m.report()
        m.memory[y["bosstm"]] = m.memory[y["spawntm"]] = 250
        m.memory[y["lane"]] = lane if stay else (lane + 1) % 4
        while m.memory[y["ist"] + things[0]] and not m.memory[y["pdead"]]:
            t = m.frame()
        assert (t.score > before.score) == stay and bool(m.memory[y["pdead"]]) != stay


def test_the_line_about_it_goes_and_a_boss_without_it_leaves_nothing():
    m, y, _ = boss_moves(0)
    for _ in range(160):
        m.memory[y["spawntm"]] = m.memory[y["hztm"]] = m.memory[y["botm"]] = m.memory[y["bosstm"]] = 200
        m.memory[y["why"]] = 0
        m.frame()
    assert not row(m, 2).strip()
    m, y, _ = boss_moves(0, boss_tricks=False)
    assert not any(m.memory[y["cst"] + i] == 1 for i in range(16)) and m.memory[y["trick"]] == 0


@pytest.mark.parametrize("pal", [True, False])
def test_the_last_level_of_the_finished_game_can_be_won(pal):
    spec = LaneSpec(**EXAMPLE)
    assert spec.boss_tricks
    b = build(spec)
    m = logic.Machine(trial(spec, len(spec.plan)), b.symbols, pal=pal)
    y, tricks, used = b.symbols, set(), []
    t = m.frame()
    for n in range(12_000):
        t = m.frame(logic.FIRE if t.state in ("title", "ready") and n % 20 == 0 else studio(spec).pilot(m))
        tricks.add(m.memory[y["trick"]])
        if t.state == "play":
            used.append(m.used[-1])
        if t.state in ("win", "over", "clear"):
            break
    assert t.state in ("win", "clear") and tricks == {0, 1, 2}
    assert sorted(used)[-8] < 15_000  # the television needs the rest of 17,095 on NTSC


def test_words_for_what_the_boss_leaves():
    spec, _ = from_text("A lane game about a diner with a boss called The Big Till")
    assert spec.boss and spec.boss_tricks
    spec, done = change(spec, "remove the boss problems")
    assert spec.boss and not spec.boss_tricks and done
    assert change(spec, "add boss problems")[0].boss_tricks
    assert not LaneSpec().boss_tricks  # games that are there stay as they were
