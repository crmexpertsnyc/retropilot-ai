"""Game Studio: the point-and-click engine, its rules on the C64 and in Python, and its words."""

import copy

import pytest

from app.gamestudio import checks, engines, logic
from app.gamestudio.build import build, trial
from app.gamestudio.engines import adventure, from_text, studio
from app.gamestudio.engines.adventure import art
from app.gamestudio.engines.adventure.design import AdventureSpec
from app.gamestudio.engines.adventure.model import Rulebook, explore
from app.gamestudio.engines.adventure.pilot import Player, route, run
from app.gamestudio.engines.adventure.world import VERBS, World, faults
from app.gamestudio.spec import Unsupported

BLOCKS, STAMPS = art.starter()
ENGINE = engines.ENGINES["c64-adventure"]
COMMAND, WALK, TEXT, CHOICE = range(4)
# the middle of a verb's place on the screen, in the C64's own units (x 0-159, y 0-199)
VERB = {v: (n[1] * 4 + 8, n[0] * 8 + 4) for v, n in {
    "look": (18, 1), "take": (18, 10), "use": (18, 19), "talk": (20, 1), "open": (20, 10), "push": (22, 10), "walk": (24, 1),
}.items()}  # fmt: skip
DOOR, DESK, PASS, GUARD = (128, 60), (76, 70), (84, 72), (60, 70)


def example(change=None):
    data = copy.deepcopy(ENGINE.example)
    if change:
        change(data["world"])
    return engines.load(data)


class Table:
    """A C64 with a mouse on it: the mailbox that the browser page writes into."""

    def __init__(self, spec=None, pal=True, begin=True):
        self.spec = spec or example()
        made = build(self.spec)
        self.m = logic.Machine(made.prg, made.symbols, pal=pal)
        self.y, self.book = made.symbols, Rulebook(self.spec.world)
        self.wait(20)
        if begin:
            self.click((80, 100), 10)
            while self.mode == TEXT:
                self.click((80, 100), 10)

    def __getattr__(self, name):
        return self.m.memory[self.y[name]]

    def var(self, name):
        return self.m.memory[self.y["vars"] + self.book.names.index(name)]

    def wait(self, pictures=1, stick=0):
        for _ in range(pictures):
            self.m.frame(stick)

    def click(self, at, after=1):
        mem = self.m.memory
        mem[0x361], mem[0x362] = at
        mem[0x360] = mem[0x360] + 1 & 255
        mem[0x363] = mem[0x363] + 1 & 255
        self.wait(after)

    def rest(self, most=600):
        """Until the player can choose again."""
        for _ in range(most):
            if self.mode == COMMAND:
                return self
            if self.mode == TEXT:
                self.click((80, 100), 3)
            self.wait()
        raise AssertionError(f"still in mode {self.mode}")


# ------------------------------------------------------------------ the example, on the C64 and in Python
@pytest.mark.parametrize("pal", [True, False])
def test_the_example_can_be_played_to_its_ending(pal):
    spec = example()
    made = build(spec)
    player = Player(spec, made.symbols, route(spec))
    m = logic.Machine(made.prg, made.symbols, pal=pal)
    for stick in (*[0] * 20, logic.FIRE, logic.FIRE, 0):
        m.frame(stick)
    run(m, player)
    assert player.done and not player.wrong
    assert m.report().state == "win" and m.report().bosses == 1  # the first ending
    assert len(player.trace) == len(player.moves)  # the state before each move
    assert {t["room"] for t in player.trace} == {"hall", "archive"}


def test_every_check_of_the_studio_passes():
    spec = example()
    seen = checks.logic_test(build(spec), spec)
    assert seen["ok"], [c for c in seen["checks"] if not c["ok"]]


def test_the_story_has_no_dead_end():
    spec = example()
    assert faults(spec.world, STAMPS, set(BLOCKS)) == []
    found = explore(Rulebook(spec.world))
    assert found["complete"] and not found["dead"] and not found["missing"] and set(found["endings"]) == {"home"}


# ------------------------------------------------------------------ pointing
def test_a_closed_way_a_thing_taken_and_the_next_room():
    t = Table()
    t.click(DOOR)
    t.rest()
    assert t.rm == 0 and t.var("door") == 0 + t.book.state("door", "locked")  # it stayed closed
    t.click(VERB["take"])
    t.click(PASS)
    t.rest()
    assert t.var("pass") == 1 and t.invn == 1
    t.click(VERB["use"])
    t.click((116, 148))  # the first thing carried
    t.click(DOOR)
    t.rest()
    assert t.var("door") == t.book.state("door", "open") and t.var("pass") == 0
    t.click(DOOR)
    t.rest()
    assert t.rm == 1


def test_another_choice_on_the_way_changes_the_mind():
    t = Table()
    t.click(DOOR, 25)
    assert t.mode == WALK
    t.click((20, 110))  # the floor at the left
    t.rest()
    assert t.pcell % 20 < 5 and t.deeds == 0  # nothing was done with the door


def test_two_clicks_in_a_row_are_one_command():
    t = Table()
    t.click(VERB["take"])
    t.click(PASS)
    t.click(PASS)
    t.rest()
    assert t.var("pass") == 1 and t.invn == 1 and t.deeds <= 2


def test_clicks_while_the_room_changes_are_harmless():
    for wait in range(0, 60, 7):
        t = Table(example(lambda w: w["rooms"][0]["objects"][_index(w, "door")].update(state="open")))
        t.click(DOOR)
        while t.mode == WALK:
            t.wait()
        t.wait(wait)
        t.click(DESK)
        t.click(DESK)
        t.wait(80)
        t.rest()
        assert t.rm == 1 and t.m.report().state == "play"


def test_use_can_be_taken_back():
    t = Table()
    t.click(VERB["take"])
    t.click(PASS)
    t.rest()
    t.click(VERB["use"])
    t.click((116, 148))
    assert t.firstt  # "USE PASS WITH"
    t.click((116, 148))
    t.wait(3)
    assert not t.firstt and t.var("pass") == 1 and t.mode == COMMAND


def test_a_thing_too_far_away_is_only_looked_at():
    def far(w):
        w["rooms"][0]["objects"][_index(w, "sign")]["stand"] = None

    spec = example(far)
    sign = next(o for o in spec.world.rooms[0].objects if o.id == "sign")
    at = (sign.at[0] * 8 + 4, sign.at[1] * 16 + 8)
    t = Table(spec)
    here = t.pcell
    t.click(VERB["push"])
    t.click(at, 5)
    assert t.mode == TEXT and t.pcell == here
    t.rest()
    assert t.pcell == here


def test_more_things_than_the_list_shows():
    def many(w):
        w["items"] += [{"id": f"coin{n}", "name": f"Coin {n}", "carried": True} for n in range(9)]

    t = Table(example(many))
    assert t.invn == 9 and t.invtop == 0
    first = t.invtop
    t.click((140, 196), 4)  # MORE, at the lower right
    assert t.invtop != first
    for _ in range(4):
        t.click((140, 196), 4)
    assert t.invtop < 9 and t.mode == COMMAND


def test_nothing_happens_without_the_mark_of_the_page():
    """The joystick alone is enough: the page's five bytes stay untouched."""
    t = Table(begin=False)
    t.wait(1, logic.FIRE)
    t.wait(20)
    assert t.m.report().state == "play"
    x = t.cx
    t.wait(1, logic.FIRE)
    t.wait(10)
    t.wait(12, logic.RIGHT)
    assert t.cx > x and t.m.memory[0x360] == 0


# ------------------------------------------------------------------ trying a room, and the design
def test_a_room_can_be_tried_without_the_way_there():
    spec = example()
    m = logic.Machine(trial(spec, 2), build(spec).symbols)
    for _ in range(20):
        m.frame()
    m.frame(logic.FIRE)
    for _ in range(40):
        m.frame()
    assert m.memory[0x340 + 8] == 2 and m.report().state == "play"


def test_a_design_survives_saving_and_unknown_parts_are_refused():
    spec = example()
    assert engines.load(spec.model_dump()) == spec
    bad = spec.model_dump()
    bad["world"]["rules"][0]["code"] = "JMP $0000"
    with pytest.raises(ValueError):
        engines.load(bad)
    with pytest.raises(ValueError):
        World.model_validate({**spec.world.model_dump(), "room": "../etc"})


def test_the_rules_find_what_does_not_fit():
    def broken(w):
        w["rules"][0]["what"] = "lantern"
        w["rooms"][0]["objects"][_index(w, "door")]["to"] = "cellar"

    spec = example(broken)
    said = " ".join(f["message"] for f in faults(spec.world, STAMPS, set(BLOCKS)))
    assert "lantern" in said and "cellar" in said
    assert studio(spec).problems(spec)


def test_page_and_letters_fit_the_screen():
    long = "A very long sentence about the old harbor and its lamps. " * 7
    for page in adventure.pages(long):
        assert len(page) <= 6 and all(len(x) <= 38 for x in page)


def _index(w, name):
    return next(n for n, o in enumerate(w["rooms"][0]["objects"]) if o["id"] == name)


# ------------------------------------------------------------------ words
@pytest.mark.parametrize(
    "text, genre",
    [
        ("make an adventure", "point-and-click-adventure"),
        ("An adventure game in a lighthouse", "point-and-click-adventure"),
        ("a detective mystery on a train platform with clues", "point-and-click-adventure"),
        ("a platform adventure with keys and a door", "platformer"),
        ("run and jump adventure", "platformer"),
        ("a space adventure where you shoot aliens", "space-shooter"),
        ("a shooter with a story", "space-shooter"),
        ("a cafe adventure: serve customers at four counters", "service-lanes"),
    ],
)
def test_words_find_the_right_engine(text, genre):
    assert from_text(text)[0].genre == genre


def test_a_text_adventure_or_an_rpg_is_never_turned_into_something_else():
    for text in ("a text adventure", "a quest rpg"):
        with pytest.raises(Unsupported):
            from_text(text)


def test_the_studio_says_that_it_wrote_no_story():
    spec, notes = from_text('A point and click adventure called "The Lost Page" with 5 rooms')
    assert isinstance(spec, AdventureSpec) and spec.title == "THE LOST PAGE"
    assert any("starter" in n for n in notes) and any("5 rooms" in n for n in notes)


def test_verbs_have_a_fixed_order():
    assert VERBS[0] == "walk" and len(VERBS) == 10
