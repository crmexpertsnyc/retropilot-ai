"""Game Studio: the puzzle engine, its rules, its boards and its words."""

import json
import random
import shutil
import subprocess

import pytest
from pydantic import ValidationError

from app.gamestudio import checks, engines, logic
from app.gamestudio.build import BuildError, assemble, build, trial
from app.gamestudio.engines import from_text, puzzle
from app.gamestudio.engines.puzzle.design import Board, PuzzleSpec, auto_plan, change, look_of
from app.gamestudio.engines.puzzle.layout import PIECES, make
from app.gamestudio.engines.puzzle.model import COLS, EXIT, ROWS, cells_of, ready, solved, turn
from app.gamestudio.engines.puzzle.pilot import Player, run, steps_of
from app.gamestudio.spec import Unsupported

from . import puzzle_rules

ENGINE = engines.ENGINES["c64-puzzle"]
STICKS = (logic.UP, logic.DOWN, logic.LEFT, logic.RIGHT)


def board(*rows, **more):
    """The rows given, walls around and below."""
    full = ["#" * COLS] + [f"#{r}".ljust(COLS, "#") for r in rows]
    return Board(rows=full + ["#" * COLS] * (ROWS - len(full)), **more)


def machine(*boards, pal=True, first=0, **more):
    made = build(PuzzleSpec(plan=list(boards), **more))
    m = logic.Machine(trial(PuzzleSpec(plan=list(boards), **more), first) if first else made.prg, made.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    m.frame()
    return m


def push(m, stick, most=200):
    """One short push, then everything comes to rest."""
    begun = m.memory[m.symbols["rtime"]]
    while m.memory[m.symbols["rtime"]] == begun:
        t = m.frame(stick)
        if t.state != "play":
            return t
    for _ in range(most):
        t = m.frame()
        if t.state != "play" or not m.memory[m.symbols["busy"]]:
            return t
    raise AssertionError("it never comes to rest")


def seen(m):
    at = m.symbols["cells"]
    return bytes(m.memory[at : at + COLS * ROWS]), m.memory[m.symbols["place"]]


# ------------------------------------------------------------------ the engine and its rules
@pytest.mark.parametrize("pal", [True, False])
def test_the_example_can_be_played_to_its_end_with_all_stars(pal):
    spec = engines.load(ENGINE.example)
    made = build(spec)
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    m.frame()
    m.frame(logic.FIRE)
    me = Player(spec, made.symbols)
    run(m, me, 14)
    for _ in range(20):
        m.frame()
    m.memory[m.symbols["timer"]] = 5
    for n in range(40):
        t = m.frame(logic.FIRE if n % 4 == 0 else 0)
        if t.state == "win":
            break
    assert (t.state, t.kills, t.score, me.wrong) == ("win", 14, 42000, [])
    assert len(me.trace) == sum(len(solved(tuple(b.rows)).moves) for b in spec.plan) - 14


@pytest.mark.parametrize("part", range(4))
def test_the_program_keeps_the_rules_where_everything_is_next_to_everything(part):
    for n, rows in list(enumerate(puzzle_rules.boards()))[part::4]:
        # such a board often can't be finished, so it is put in place of a good one
        m = machine(board("P..E", "#.m."))  # with an enemy, so the program has what they need
        cells, at = cells_of(rows)
        y = m.symbols
        m.memory[y["ld0"] : y["ld0"] + 220] = cells
        m.memory[y["lvstart"]] = at
        m.frame(0)
        m.frame(logic.FIRE)  # the board again: pause, up
        m.memory[y["state"]] = 6
        m.frame(0)
        m.frame(logic.UP)
        m.frame(0)
        assert seen(m) == (cells, at)
        m.frame(logic.FIRE)
        m.frame()
        r, past = random.Random(n), []
        for _ in range(40):
            way = r.randrange(4)
            new = turn(cells, at, way)
            t = push(m, STICKS[way])
            if new and new[0][new[1]] == EXIT and ready(new[0]):
                assert t.state == "clear"
                break
            assert t.state == "play"
            if new:
                past.append((cells, at))
                cells, at = new
            assert seen(m) == (cells, at), f"board {n}, {way}"
        else:
            for before in reversed(past):  # and everything can be taken back
                push(m, logic.FIRE)
                assert seen(m) == before
            t = push(m, logic.FIRE)
            assert (t.weapon, seen(m)) == (0, cells_of(rows))


def test_the_page_and_the_studio_have_the_same_rules():
    assert json.loads(puzzle_rules.FILE.read_text(encoding="utf-8")) == puzzle_rules.rules()


def test_a_long_try_forgets_its_oldest_moves_and_goes_on():
    m = machine(board("P..E", "...", "..."))
    for i in range(1300):  # one note for each move
        push(m, STICKS[(1, 0)[i % 2]])
    y = m.symbols
    assert m.memory[y["lnh"]] * 256 + m.memory[y["lnl"]] < 1024
    assert m.memory[y["movesh"]] * 256 + m.memory[y["movesl"]] == 1300
    kept = m.memory[y["lnh"]] * 256 + m.memory[y["lnl"]]
    for _ in range(kept + 5):
        push(m, logic.FIRE)
    assert m.memory[y["movesh"]] * 256 + m.memory[y["movesl"]] == 1300 - kept
    assert seen(m)[1] in (21, 41)


def test_stars_need_few_moves():
    rows = board("P........E", "..........")
    assert len(solved(tuple(rows.rows)).moves) == 9 and puzzle.stars(9) == 13
    for more, score in ((0, 3000), (2, 2000), (4, 2000), (6, 1000)):
        m = machine(rows)
        for i in range(more):
            push(m, STICKS[(1, 0)[i % 2]])
        for _ in range(9):
            t = push(m, logic.RIGHT)
        assert (t.state, t.score, t.kills) == ("clear", score, 1)


def test_a_try_begins_at_its_board_and_the_title_chooses_one():
    three = [board("P.E", name=f"BOARD {n}") for n in "ABC"]
    assert machine(*three, first=3).report().level == 3
    made = build(PuzzleSpec(plan=three))
    m = logic.Machine(made.prg, made.symbols, pal=True)
    m.frame()
    for stick in (logic.LEFT, 0, logic.LEFT, 0, logic.FIRE, 0):
        t = m.frame(stick)
    assert t.level == 2


def test_steps_are_counted_for_sliding():
    cells, at = cells_of(board("PiiiiE").rows)
    assert steps_of(cells, at, 3) == 8 + 4 * 4 and steps_of(cells, at, 0) == 1


def test_a_teleporter_leads_to_the_other_one_and_back():
    x = board("P.@#iB", "###.@E")
    m = machine(x)
    cells, at = cells_of(x.rows)
    pads = [i for i, c in enumerate("".join(x.rows)) if c == "@"]
    push(m, logic.RIGHT)
    push(m, logic.RIGHT)
    assert seen(m) == (cells, pads[1])
    push(m, logic.LEFT)  # off it and on again: back to the first
    push(m, logic.RIGHT)
    assert seen(m) == (cells, pads[0])
    for _ in range(4):
        push(m, logic.FIRE)
    assert seen(m) == (cells, at)
    cells, at = cells_of(board("Pii@iE", "..@i").rows)  # one slides onto it and stops at the other, on ice or not
    assert turn(cells, at, 3) == (cells, at + 22)
    cells, at = cells_of(board("PB@E", "@..").rows)  # a crate can't go there
    assert turn(cells, at, 3) is None
    for bad in ("P@E", "P@@@E"):
        with pytest.raises(ValidationError, match="two teleporters"):
            board(bad)


def test_boards_by_lot_need_their_teleporters():
    for seed in range(3):
        cells, at = cells_of(list(rows := make(seed, 3, 0.4, ("crates", "pads"))))
        on = []
        for way in solved(rows).moves:
            cells, at = turn(cells, at, way)
            on.append(cells[at] == 15)
        assert any(on)
    spec = change(PuzzleSpec(levels=12, pieces=["ice"]), "add teleporters")[0]
    assert spec.pieces == ["ice", "pads"] and any("@" in "".join(b.rows) for b in auto_plan(spec))
    assert from_text("a puzzle game with portals")[0].pieces == ["pads"]
    old = PuzzleSpec(levels=8, pieces=["ice", "crates", "cracks", "gates", "arrows"])  # a design from before
    assert not any("@" in "".join(b.rows) for b in auto_plan(old))


@pytest.mark.parametrize("pal", [True, False])
def test_an_enemy_goes_to_and_fro_and_who_is_caught_gets_the_move_back(pal):
    x = board("P..m.#", "E#####")
    m = machine(x, pal=pal)
    y, (cells, at) = m.symbols, cells_of(x.rows)
    foe = "".join(x.rows).index("m")
    push(m, logic.RIGHT)
    now = seen(m)
    assert now[1] == at + 1 and now[0][foe] == 0 and now[0][foe + 1] == 19 and turn(cells, at, 3) == now
    push(m, logic.RIGHT)  # it turned at the wall, came back, and now they meet
    before = seen(m)
    assert before[0][foe] == 18 and turn(*before, 3) is None  # it stands there like a wall
    push(m, logic.RIGHT)
    assert seen(m) == before
    moves = m.memory[y["movesl"]]
    assert turn(*turn(*before, 2), 3) is None  # it follows
    push(m, logic.LEFT)
    between = seen(m)
    push(m, logic.RIGHT)
    assert seen(m) == between and m.memory[y["movesl"]] == moves + 1
    for _ in range(4):
        push(m, logic.FIRE)
    assert seen(m) == (cells, at)


def test_being_caught_is_told_and_the_move_comes_back():
    x = board("P.M###", "E#####")
    m = machine(x, seconds=5)
    y, start = m.symbols, seen(m)
    assert turn(*start, 3) is None  # both want the same cell
    m.frame(logic.RIGHT)
    for _ in range(60):
        m.frame()
        if m.memory[y["caught"]]:
            break
    shown = bytes(m.memory[0x400 + 40 : 0x400 + 80])
    assert m.memory[y["caught"]] and seen(m)[0][start[1] + 1] == 18
    for _ in range(70):
        m.frame(logic.FIRE)  # a button that is still held takes nothing more back
    assert seen(m) == start and not m.memory[y["busy"]] and m.memory[y["movesl"]] == 0
    assert bytes(m.memory[0x400 + 40 : 0x400 + 80]) != shown and m.memory[0x400 + 76] == 58


def test_an_enemy_goes_over_floor_only_and_the_way_out_is_safe():
    for row, to in (("m.", 1), ("mi", 0), ("mo", 0), ("mB", 0), ("m>", 0), ("mx", 0)):
        cells, at = cells_of(board("P...E", "#####", f"#{row}#").rows)
        foe = cells.index(19)
        now = turn(cells, at, 3)[0]
        assert now[foe + to] in (18, 19) and sum(16 <= k < 20 for k in now) == 1
    cells, at = cells_of(board("P.", "#E", "#m").rows)  # shut in on all sides, it waits
    assert turn(*turn(cells, at, 3), 1)[1] == at + 1 + COLS
    with pytest.raises(ValidationError, match="at most 6 enemies"):
        board("PE", "mmmmmmm")


def test_boards_by_lot_with_enemies():
    for seed in range(3):
        rows = make(seed, 3, 0.4, ("crates", "enemies"))
        flat = "".join(rows)
        assert set(flat) & set("mw")
        without = solved(tuple(r.replace("m", ".").replace("w", ".") for r in rows)).moves
        assert len(solved(rows).moves) != len(without)  # they matter
    assert "enemies" not in PuzzleSpec().pieces  # only in games that ask for them
    spec = change(PuzzleSpec(levels=12, pieces=["ice"]), "add enemies")[0]
    assert spec.pieces == ["ice", "enemies"] and any("m" in "".join(b.rows) or "w" in "".join(b.rows) for b in auto_plan(spec))
    assert change(spec, "without enemies")[0].pieces == ["ice"]
    assert from_text("a puzzle game with enemies")[0].pieces == list(PIECES)
    assert from_text("a puzzle game with crates and ghosts")[0].pieces == ["crates", "enemies"]
    assert "Goes one cell" in ENGINE.studio.manual(PuzzleSpec(plan=[board("P..E", "#.m.")]))


# ------------------------------------------------------------------ boards
@pytest.mark.parametrize("use", [(), *((p,) for p in PIECES), PIECES])
def test_boards_by_lot_can_be_solved_and_use_what_they_should(use):
    for seed in range(3):
        rows = make(seed, 0, 0.3, use)
        x = Board(rows=list(rows))
        moves = solved(tuple(rows)).moves
        assert 5 <= len(moves) <= 60
        letters = {"ice": "ib*", "crates": "BbXTO", "cracks": "x", "gates": "G", "arrows": "^v<>", "pads": "@", "enemies": "WwMm"}
        for p, some in letters.items():
            if p not in use and not (p == "crates" and "gates" in use):
                assert not set("".join(x.rows)) & set(some)
        assert rows == make(seed, 0, 0.3, use)


def test_later_boards_need_more_moves():
    plan = auto_plan(PuzzleSpec(levels=12, layout_seed=5))
    many = [len(solved(tuple(b.rows)).moves) for b in plan]
    assert sum(many[6:]) > sum(many[:6]) and len({tuple(b.rows) for b in plan}) == 12
    assert plan[0].hint and [b.name for b in plan][0]


def test_a_board_that_can_not_be_finished_is_not_built():
    cases = ((board("P.#E"), "no way"), (board("P.E", "Bo#", "#"), None), (board("PoE", "T.."), "no way"))
    for rows, why in cases:
        spec = PuzzleSpec(plan=[board("P.E"), rows])
        found = puzzle.problems(spec)
        assert bool(found) is bool(why) and all(x.startswith("Board 2 ") and why in x for x in found)
        if found:
            with pytest.raises(BuildError):
                build(spec)


def test_a_wide_room_full_of_gems_has_a_way_too():
    x = board("P" + "." * 16 + "E", *["o" * 18] * 3)
    found = solved(tuple(x.rows))
    cells, at = cells_of(x.rows)
    for way in found.moves:
        cells, at = turn(cells, at, way)
    assert ready(cells) and cells[at] == EXIT and not found.sure and len(found.moves) < 90


def test_what_does_not_fit_is_refused():
    good = board("P.E").rows
    without, odd = ([x.replace(*to) for x in good] for to in (("P", "."), ("E", "?")))
    for rows in (good[:-1], [*good[:-1], "short"], ["." * COLS, *good[1:]], without, odd):
        with pytest.raises(ValidationError):
            Board(rows=rows)
    with pytest.raises(ValidationError):
        PuzzleSpec(plan=[{"rows": good, "code": "JMP"}])
    with pytest.raises(ValidationError):
        PuzzleSpec(shell="x")


# ------------------------------------------------------------------ the clock
def clock(m):
    return "".join(chr(c) for c in m.memory[0x0400 + 75 : 0x0400 + 79])


@pytest.mark.parametrize("pal", [True, False])
def test_when_the_time_is_up_the_board_begins_again(pal):
    m = machine(board("P.....E"), pal=pal, seconds=3)  # six moves: 28 seconds, in steps of five 30
    assert clock(m) == "0:30"
    begun = push(m, logic.RIGHT)
    assert begun.state == "play"
    frames = 1
    while (t := m.frame()).state == "play":
        frames += 1
    hz = 50 if pal else 60
    assert t.state == "over" and abs(frames - 30 * hz) < hz
    for _ in range(300):
        t = m.frame()
    assert t.state == "play" and clock(m) in ("0:30", "0:29", "0:28", "0:27")
    assert seen(m)[1] == cells_of(list(board("P.....E").rows))[1]


def test_the_clock_stands_still_in_a_pause_and_turns_red_at_the_end():
    m = machine(board("P.....E"), seconds=3)
    push(m, logic.RIGHT)
    m.memory[m.symbols["tone"]], m.memory[m.symbols["tten"]] = 5, 1
    for _ in range(50):
        m.frame()
    assert clock(m) == "0:14" and m.memory[0xD800 + 78] & 15 == 7
    m.memory[m.symbols["state"]] = 6
    for _ in range(500):
        m.frame()
    m.frame(logic.FIRE)
    assert clock(m) == "0:14"
    for _ in range(260):
        m.frame()
    assert clock(m) == "0:09" and m.memory[0xD800 + 78] & 15 == 2


def test_a_game_without_a_clock_shows_none_and_never_ends():
    m = machine(board("P.....E"))
    push(m, logic.RIGHT)
    for _ in range(3000):
        t = m.frame()
    assert t.state == "play" and clock(m) == "    "


def test_a_game_with_a_clock_can_be_won_in_time():
    spec = PuzzleSpec(plan=engines.load(ENGINE.example).plan[:4], seconds=3)
    found = checks.logic_test(build(spec), spec)
    assert found["ok"], [c for c in found["checks"] if not c["ok"]]


def test_words_about_time():
    assert from_text("a puzzle game with crates and a time limit")[0].seconds == 6
    assert from_text("a puzzle game against the clock, 10 seconds for each move")[0].seconds == 10
    assert from_text("a puzzle game with ice and no time limit")[0].seconds == 0
    assert from_text('a puzzle game called "The Old Clock" with ice')[0].seconds == 0
    assert from_text("a puzzle game in the clock tower, with an old clock and crates")[0].seconds == 0
    spec = engines.load(ENGINE.example)
    assert spec.seconds == 0
    timed, said = change(spec, "add a time limit")
    assert timed.seconds == 6 and len(said) == 1 and timed.plan == spec.plan
    assert change(timed, "give me more time")[0].seconds == 8
    assert change(timed, "4 seconds per move")[0].seconds == 4
    assert change(timed, "no time limit")[0].seconds == change(timed, "remove the clock")[0].seconds == 0
    assert PuzzleSpec(seconds=1).seconds == 3
    assert "the board begins again" in ENGINE.studio.manual(timed) and "no time limit" in ENGINE.studio.manual(spec)


# ------------------------------------------------------------------ words
def test_a_sentence_becomes_a_puzzle():
    text = 'A hard puzzle game called "Cold Crates" with 6 boards in a frozen palace: ice and crates, no music'
    spec, notes = from_text(text)
    assert (spec.genre, spec.title, spec.levels, spec.look) == ("puzzle", "COLD CRATES", 6, "frost")
    assert spec.pieces == ["ice", "crates"]
    assert (spec.difficulty, spec.music, notes) == ("hard", False, [])
    assert from_text("push crates onto plates in a puzzle without ice")[0].pieces == ["crates"]
    assert "enemies" in from_text("a puzzle game with monsters")[0].pieces
    assert "avoided" in from_text("a puzzle game where I shoot monsters")[1][0]
    assert from_text("a platform game with crates")[0].genre == "platformer"
    assert from_text("a space shooter with ice")[0].genre == "space-shooter"
    for text in ("a tetris game", "a puzzle game for the Amiga"):
        with pytest.raises(Unsupported):
            from_text(text)


def test_wishes_change_boards():
    spec = engines.load(ENGINE.example)

    def moves(s, n):
        return len(solved(tuple(s.plan[n - 1].rows)).moves)

    new, said = change(spec, "make board 3 harder")
    assert moves(new, 3) > moves(spec, 3) and len(said) == 1
    new, _ = change(spec, "board 6 is too hard")
    assert moves(new, 6) < moves(spec, 6)
    assert change(spec, "rename board 1 to WARM FEET")[0].plan[0].name == "WARM FEET"
    assert len(change(spec, "remove the last board")[0].plan) == 13
    assert len(change(spec, "add 2 boards")[0].plan) == 16
    new, said = change(spec, "make it look like a garden")
    assert {look_of(new, b, i) for i, b in enumerate(new.plan)} == {"garden"} and len(said) == 1
    assert change(spec, "without cracks")[0].pieces == ["ice", "crates", "gates", "arrows", "pads"]
    assert change(spec, "tell me a joke") == (spec, [])
    # a board made by a person is never replaced by something nobody asked for
    assert change(spec, "no music")[0].plan == spec.plan


def test_the_texts_of_a_release_give_nothing_away():
    spec = engines.load(ENGINE.example)
    text = ENGINE.studio.manual(spec)
    assert "Crate" in text and "Arrow" in text and "solution" not in text.lower()
    small = ENGINE.studio.manual(PuzzleSpec(plan=[board("P.o.E")]))
    assert "Gem" in small and "Crate" not in small and "| Ice" not in small
    assert "14 boards" in ENGINE.studio.listing(spec)["content"]


@pytest.mark.parametrize("rows", ["PiE", "PE", "P.E"])
def test_the_checks_work_for_very_small_games(rows):
    spec = PuzzleSpec(plan=[board(rows)])
    found = checks.logic_test(build(spec), spec)
    assert found["ok"], [c for c in found["checks"] if not c["ok"]]


def test_the_checks_find_a_game_that_breaks_the_rules():
    spec = PuzzleSpec(plan=[board("PiiE", "o.."), board("P.B.TE", "......")])
    made = build(spec)
    assert checks.logic_test(made, spec)["ok"]
    at = made.symbols["enter"] - 0x0801 + 2
    bad = bytearray(made.prg)
    bad[at + 2] = 1  # nobody can step on ice any more
    object.__setattr__(made, "prg", bytes(bad))
    assert not checks.logic_test(made, spec)["ok"]


@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass is not here")
def test_another_assembler_makes_the_same_bytes(tmp_path):
    source = ENGINE.generate(engines.load(ENGINE.example))
    (tmp_path / "g.asm").write_text(source)
    subprocess.run(["64tass", "-q", "-a", "-o", tmp_path / "g.prg", tmp_path / "g.asm"], check=True)  # noqa: S603, S607
    assert (tmp_path / "g.prg").read_bytes() == assemble(source)[0]


def test_the_largest_game_fits_and_every_text_can_be_empty():
    text = "W" * 38
    plan = [board("P" + "." * 16 + "E", *["o" * 18] * 3, name="N" * 24, hint=text) for _ in range(20)]
    words = {"title": "W" * 21, "tagline": "W" * 32, "presents": text, "author": "W" * 28}
    big = PuzzleSpec(plan=plan, win_lines=[text] * 4, joystick_port=1, music=False, sound_effects=False, **words)
    assert build(big).d64 and big.levels == 20
    small = PuzzleSpec(plan=[board("P.E")], title="A", tagline="", author="", win_lines=[""])
    assert checks.logic_test(build(small), small)["ok"]


def test_the_high_score_goes_onto_the_disk():
    spec = PuzzleSpec(plan=[board("P.E")])
    assert "$CD00" in ENGINE.generate(spec) and ENGINE.disk_files(spec)[0][1]
