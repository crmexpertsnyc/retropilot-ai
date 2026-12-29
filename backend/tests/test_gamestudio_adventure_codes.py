"""Game Studio: codes to go on with an adventure, made and read by the C64 and by Python."""

import json
import random
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.gamestudio import engines
from app.gamestudio.build import assemble, build
from app.gamestudio.engines import adventure
from app.gamestudio.engines.adventure import codes, studio
from app.gamestudio.engines.adventure.model import Game, Rulebook, explore
from app.gamestudio.engines.adventure.pilot import Desk, Player, run

EXAMPLES = engines.ENGINES["c64-adventure"].examples
SNAIL = json.loads((Path(__file__).parent / "data" / "adventure-snail-mail.json").read_text(encoding="utf-8"))
STORIES = {"ferry": EXAMPLES["last-ferry"], "archive": EXAMPLES["c64-adventure"], "snail": SNAIL}
PLAY, ENTER = Desk.PLAY, Desk.ENTER


@cache
def made(name):
    spec = engines.load(json.loads(json.dumps(STORIES[name])))
    return spec, build(spec)


def walk(book, seed, most=40):
    """A game after some moves of chance, in which nobody speaks."""
    r, g = random.Random(seed), Game(book)
    for _ in range(r.randrange(most)):
        n = g.copy()
        n.play(r.choice(g.moves()))
        if not n.ended:
            g = n
    while g.node:
        n = g.copy()
        n.play(r.choice(g.moves()))
        g = n if not n.ended else Game(book)
    return g


class Table(Desk):
    def __init__(self, name, pal=True, program=None):
        spec, b = made(name)
        b = program or b
        super().__init__(spec, b.prg, b.symbols, pal)


# ------------------------------------------------------------------ in Python
@pytest.mark.parametrize("name", STORIES)
def test_every_state_has_a_code_of_its_own_that_leads_back(name):
    spec, _ = made(name)
    book, seen = Rulebook(spec.world), {}
    for seed in range(300):
        g = walk(book, seed)
        code = codes.make(g, spec.title)
        assert len(code) == codes.letters(book) and codes.read(book, spec.title, code).key == g.key
        assert seen.setdefault(code, g.key) == g.key
    assert len(seen) > 8


def test_mistakes_in_a_code_are_found():
    spec, _ = made("ferry")
    book = Rulebook(spec.world)
    good = codes.make(walk(book, 5), spec.title)
    for n, was in enumerate(good):  # each single letter, and each two neighbors that changed places
        for c in codes.ALPHABET:
            assert c == was or codes.read(book, spec.title, good[:n] + c + good[n + 1 :]) is None
        two = good[:n] + good[n + 1 : n + 2] + was + good[n + 2 :]
        assert two == good or codes.read(book, spec.title, two) is None
    for bad in ("", good[:-1], good + "A", good[:-1] + "0", "-" * len(good)):
        assert codes.read(book, spec.title, bad) is None
    assert codes.read(book, spec.title, f" {good[:5].lower()} {good[5:]}")


def test_a_code_belongs_to_one_story():
    spec, _ = made("ferry")
    book = Rulebook(spec.world)
    code = codes.make(Game(book), spec.title)
    assert codes.read(book, "ANOTHER GAME", code) is None
    data = json.loads(json.dumps(STORIES["ferry"]))
    data["world"]["intro"] = "Other words."
    assert codes.read(Rulebook(engines.load(data).world), spec.title, code)  # new words do no harm
    data["world"]["flags"].append("more")
    data["world"]["rules"][0]["then"].insert(0, {"do": "flag", "what": "more"})
    data["world"]["rules"][1]["when"] = [{"test": "flag", "what": "more"}]
    assert codes.read(Rulebook(engines.load(data).world), spec.title, code) is None


def test_a_story_with_too_much_to_remember_has_no_codes(monkeypatch):
    spec, b = made("ferry")
    assert "write down" in studio.manual(spec)
    monkeypatch.setattr(codes, "MOST", 7)
    assert codes.letters(Rulebook(spec.world)) == 0 and codes.make(Game(Rulebook(spec.world)), spec.title) == ""
    assert "is not saved" in studio.manual(spec) and "write down" not in studio.manual(spec)
    t = Table("ferry", program=build(spec))
    t.click(20, 24)
    assert t["nchoice"] == 3 and "AGAIN" in t.line(22) and not t.line(23) + t.line(24)


# ------------------------------------------------------------------ on the C64
@pytest.mark.parametrize("name, pal", [("ferry", True), ("archive", False), ("snail", True)])
def test_the_c64_shows_and_reads_the_same_codes(name, pal):
    t = Table(name, pal)
    for seed in range(12):
        g = walk(t.book, seed)
        code = codes.make(g, t.spec.title)
        t.set(g)
        assert t.shown() == code
        t.click(5, 5)  # any place: back to the game
        assert t["state"] == PLAY and t["mode"] == 0 and t.game().key == g.key
        other = walk(t.book, seed + 50)
        t.enter(codes.make(other, t.spec.title))
        assert t["state"] == PLAY and t["mode"] == 0, t.line(16)
        assert t.game().key == other.key
        place = codes.entrance(t.spec.world, next(r for r in t.spec.world.rooms if r.id == other.room))
        assert t["pcell"] == place.at[1] * 20 + place.at[0]


def test_a_wrong_code_changes_nothing():
    t = Table("ferry")
    g = walk(t.book, 9)
    t.set(g)
    was = bytes(t.m.memory[t.y["vars"] : t.y["vars"] + len(t.book.names)])
    good = codes.make(walk(t.book, 3), t.spec.title)
    bad = good[:-1] + ("A" if good[-1] != "A" else "B")
    t.enter(bad)
    assert t["state"] == ENTER and t.line(16).strip() == "THIS CODE DOES NOT FIT"
    assert bytes(t.m.memory[t.y["vars"] : t.y["vars"] + len(was)]) == was and t["rm"] == t.book.rooms.index(g.room)
    t.type("Q")  # more letters than there is room for
    assert t["typed"] == len(good)
    t.click(24, 24)  # take one back, and put it right
    assert t["typed"] == len(good) - 1 and t.line(16).strip() == "ENTER YOUR CODE"
    t.type(good[-1])
    assert t["state"] == PLAY and t.game().key == codes.read(t.book, t.spec.title, good).key
    t.enter(bad[:4])
    t.click(3, 24)  # back
    assert t["state"] == PLAY and t.game().key == codes.read(t.book, t.spec.title, good).key


def test_chance_is_no_code():
    t, r = Table("snail"), random.Random(4)
    for _ in range(25):
        code = "".join(r.choice(codes.ALPHABET) for _ in range(codes.letters(t.book)))
        assert codes.read(t.book, t.spec.title, code) is None
        t.enter(code)
        assert t["state"] == ENTER
        t.click(3, 24)


def test_the_story_can_be_finished_after_going_on():
    """Half of the way, a code, the C64 is switched off, the code, and the other half with the joystick."""
    spec, b = made("ferry")
    book = Rulebook(spec.world)
    for ending, way in explore(book)["endings"].items():
        g = Game(book)
        for n, m in enumerate(way):
            g.play(m)
            if n >= len(way) // 2 and not g.node:
                break
        t = Table("ferry")
        t.enter(codes.make(g, spec.title))
        p = Player(spec, b.symbols, way[n + 1 :])
        p.game = codes.read(book, spec.title, codes.make(g, spec.title))
        run(t.m, p)
        for _ in range(4):
            t.m.frame(0)
        assert p.done and t.m.report().state == "win" and t["ending"] == [e.id for e in spec.world.endings].index(ending) + 1
        assert all(t["ok"] for t in p.trace), p.wrong


def test_a_test_with_other_values_makes_no_code_of_the_game():
    spec, _ = made("ferry")
    prg, symbols = assemble(adventure.generate(spec, given={"manifest": 1}))[:2]
    t = Table("ferry", program=SimpleNamespace(prg=prg, symbols=symbols))
    shown = t.shown()
    assert len(shown) == codes.letters(t.book) and codes.read(t.book, spec.title, shown) is None


def test_letters_can_be_typed():
    """Every key of the C64's keyboard that a code needs, by its row and bit."""
    keys = [adventure.KEYS[c] for c in codes.ALPHABET]
    assert len(set(keys)) == 32 and adventure.KEYS["DEL"] == (0, 0)
    assert [adventure.KEYS[c] for c in "AQZ29"] == [(1, 2), (7, 6), (1, 4), (7, 3), (4, 0)]
