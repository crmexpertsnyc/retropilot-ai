"""Game Studio: adventures as big as they may be, and a joystick in clumsy hands."""

import json

import pytest

from app.gamestudio import engines, logic
from app.gamestudio.build import build
from app.gamestudio.engines import adventure
from app.gamestudio.engines.adventure import codes, studio
from app.gamestudio.engines.adventure.model import Rulebook, explore
from app.gamestudio.engines.adventure.pilot import Desk, Player, route, run

FERRY = engines.ENGINES["c64-adventure"].examples["last-ferry"]
LONG = 16  # letters in the name of a thing in a room


def desk(spec, pal=True):
    b = build(spec)
    return b, Desk(spec, b.prg, b.symbols, pal)


def big():
    """The ferry story with twelve rooms, the longest names, and texts until the memory is full."""
    data = json.loads(json.dumps(FERRY))
    w = data["world"]
    data["title"], data["tagline"], data["author"] = "W" * 22, "M" * 32, "W" * 28
    first = w["rooms"][0]
    for n in range(12 - len(w["rooms"])):
        w["rooms"].append({**json.loads(json.dumps(first)), "id": f"more{n}", "name": f"More {n}", "objects": []})
    # each of the new rooms has a way in and out, so that nothing hangs in the air
    names = [r["id"] for r in w["rooms"] if r["id"].startswith("more")]
    door = next(o for o in first["objects"] if o.get("to"))
    for n, i in enumerate(names):
        room = next(r for r in w["rooms"] if r["id"] == i)
        for k, to in enumerate((names[n - 1] if n else first["id"], names[n + 1] if n + 1 < len(names) else names[0])):
            keep = {k: v for k, v in door.items() if k in ("at", "size", "stand", "arrive", "default")}
            room["objects"].append({**keep, "id": f"{i}{k}", "name": "way", "at": [k * 2, 0], "size": [1, 1], "to": to})
    return data


def test_the_biggest_game_that_fits_can_be_played_to_its_end():
    data, n = big(), 0
    w = data["world"]
    many = next(i for i in w["items"])["id"]
    line = "WIDE WORDS THAT FILL A WHOLE LINE, NO. "
    while True:  # another text for each number, so that none is kept only once
        rule = {"verb": "push", "what": many, "then": [{"do": "say", "text": f"{line * 5}{n}"}]}
        w["rules"].append(rule)
        spec = engines.load(data)
        use = adventure.sizes(spec)
        if use["bytes"] > use["most_bytes"]:
            assert any("bytes" in f for f in studio.problems(spec))
            w["rules"].pop()
            break
        n += 1
    spec = engines.load(data)
    use = adventure.sizes(spec)
    assert len(use["rooms"]) == 12 and use["bytes"] > use["most_bytes"] - 260
    b, t = desk(spec)
    assert len(b.prg) <= 0x8800 - 0x0801 + 2 and b.d64
    way = explore(Rulebook(spec.world))["endings"]
    p = Player(spec, b.symbols, route(spec, next(iter(way))))
    run(t.m, p)
    assert p.done and not p.wrong, p.wrong


@pytest.mark.parametrize("pal", [True, False])
def test_the_pointer_never_leaves_the_picture(pal):
    _, t = desk(engines.load(json.loads(json.dumps(FERRY))), pal)
    for stick in (logic.LEFT | logic.UP, logic.RIGHT | logic.DOWN, logic.LEFT | logic.DOWN, logic.RIGHT | logic.UP):
        for _ in range(160):
            t.m.frame(stick)
            assert t["cx"] <= 158 and t["cy"] <= 198
        t.m.frame(0)


def test_a_place_outside_the_picture_is_not_taken():
    _, t = desk(engines.load(json.loads(json.dumps(FERRY))))
    was = t["cx"], t["cy"]
    mem = t.m.memory
    mem[0x361], mem[0x362] = 200, 250
    mem[0x360] = mem[0x360] + 1 & 255
    t.m.frame(0)
    assert (t["cx"], t["cy"]) == was


def test_a_button_that_is_held_is_one_press():
    spec = engines.load(json.loads(json.dumps(FERRY)))
    _, t = desk(spec)
    t.menu(3)
    assert t["state"] == Desk.CODE
    for _ in range(30):
        t.m.frame(logic.FIRE)
    assert t["state"] == Desk.PLAY and t["mode"] in (0, 1)  # it left the code, and did nothing more
    t.menu(4)
    for _ in range(40):
        t.m.frame(0)
    t.click(4, 20)
    assert t["typed"] == 1
    for _ in range(40):
        t.m.frame(logic.FIRE)
    assert t["typed"] == 2


def test_the_longest_names_fit_into_the_line_of_the_command():
    data = json.loads(json.dumps(FERRY))
    w = data["world"]
    for x in w["items"]:
        x["name"] = "W" * 11
    for r in w["rooms"]:
        for o in r["objects"]:
            o["name"] = "M" * LONG
    spec = engines.load(data)
    book = Rulebook(spec.world)
    _, t = desk(spec)
    g = t.game()
    for i in book.items:
        g.vars[book.var(i)] = 1
    t.set(g)
    t.click(20, 24)
    t.click(5, 18)  # go on: the list is drawn again
    assert t.line(18).endswith("W" * 11) and t.line(24).endswith("MORE")
    t.click(20, 18)  # USE
    t.click(30, 18)
    row = 0x400 + 17 * 40
    for y in range(2, 15):
        for x in range(0, 40, 2):
            t.m.memory[0x361], t.m.memory[0x362] = x * 4, y * 8
            t.m.memory[0x360] = t.m.memory[0x360] + 1 & 255
            t.m.frame(0)
            if "M" * LONG in t.line(16):
                assert t.line(16).strip() == f"USE {'W' * 11} WITH {'M' * LONG}"
                assert set(t.m.memory[row : row + 40]) == {32}  # nothing runs into the next line
                return
    raise AssertionError("no thing was found below the pointer")


def test_a_missing_picture_is_named_before_anything_is_built():
    data = json.loads(json.dumps(FERRY))
    data["world"]["items"][0]["art"] = "nowhere"
    try:
        spec = engines.load(data)
    except ValueError as exc:
        assert "nowhere" in str(exc) or "art" in str(exc)
    else:
        assert any("nowhere" in f for f in studio.problems(spec))


def test_codes_of_the_biggest_story_stay_short_enough_to_write_down():
    spec = engines.load(big())
    assert 0 < codes.letters(Rulebook(spec.world)) <= codes.MOST
