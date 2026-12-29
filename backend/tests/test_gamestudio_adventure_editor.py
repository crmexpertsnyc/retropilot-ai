"""Game Studio: what the editor of adventures asks the server for: an empty start, own pictures, test states, one step."""

import copy

import pytest

from app.gamestudio import engines
from app.gamestudio.build import BuildError, build, trial
from app.gamestudio.engines.adventure import art
from app.gamestudio.engines.adventure.design import blank, starter
from app.gamestudio.engines.adventure.review import review, step, wrong

ENGINE = engines.ENGINES["c64-adventure"]
MINE = {
    "id": "own_box",
    "name": "Tall box",
    "letter": "\ue000",
    "size": [2, 1],
    "clear": True,
    "colors": "12345670",
    "dots": "/".join(["33331111222211.."] * 16),
}


def example(change=lambda w: None):
    data = copy.deepcopy(ENGINE.example)
    change(data["world"])
    return engines.load(data)


def test_the_empty_start_has_two_joined_rooms_and_builds():
    spec = blank()
    assert wrong(spec) == []
    look = review(spec)
    assert look["story"]["verdict"] == "broken", "nobody can reach the end yet"
    assert [r["to"] for r in (o.model_dump() for room in spec.world.rooms for o in room.objects)] == ["room_2", "room_1"]
    assert build(spec).prg
    out = step(spec, None, ["walk", "way_1"])
    assert out["state"]["room"] == "room_2"


def test_own_pictures_are_in_the_room_with_a_color_for_each_quarter():
    def mine(w):
        w["own"] = [MINE]
        w["rooms"][0]["decor"].append({"art": "own_box", "at": [4, 5]})
        w["rooms"][1]["blocks"][0] = "\ue001" + w["rooms"][1]["blocks"][0][1:]

    spec = example(mine)
    assert wrong(spec) == []
    kit = art.kit(spec.world)
    assert kit[0]["\ue000"][0] == (1, 2, 5, 6) and kit[0]["\ue001"][0] == (3, 4, 7, 0)
    room = art.plain(spec.world.rooms[0], kit)
    colors, dots = room[5 * 20 + 5]
    assert dots[0][:6] == "222211" and dots[0][6:] == kit[0]["/"][1][0][6:], "the floor is seen where it has no dot"
    assert art.packed(room[5 * 20 + 4])[32:] == bytes([9, 9, 13, 9]), "a quarter without its own color keeps that of the floor"
    assert art.packed(room[5 * 20 + 4]) in build(spec).prg
    assert "own_box" not in art.starter()[1], "other games don't get it"


@pytest.mark.parametrize(
    ("change", "said"),
    [
        ({"dots": "3"}, "is not 16 by 16 dots"),
        ({"letter": "#"}, "belongs to other blocks"),
        ({"id": "door"}, "own"),
        ({"size": [9, 1]}, "1 to 6 by 1 to 5"),
        ({"dots": MINE["dots"].replace("3", "4", 1)}, "own"),
    ],
)
def test_own_pictures_are_checked(change, said):
    with pytest.raises(ValueError, match=said):
        example(lambda w: w.update(own=[{**MINE, **change}]))


def test_own_pictures_do_not_share_letters():
    with pytest.raises(ValueError, match="letters of another one"):
        example(lambda w: w.update(own=[MINE, {**MINE, "id": "own_two", "letter": "\ue001"}]))


def test_a_room_is_tried_with_a_state_and_the_design_stays_the_same():
    spec = example()
    before = spec.model_dump_json()
    first = trial(spec, 1)
    assert first == build(spec).prg, "without a state, the first room is the whole game from the beginning"
    given = trial(spec, 1, given={"page": 1, "door": 2})
    assert given != first and trial(spec, 2, given={}) != given
    assert spec.model_dump_json() == before
    for bad in ({"nobody": 1}, {"page": 2}, {"door": 9}, {"asked": 2}, {"asked": True}):
        with pytest.raises(ValueError):
            trial(spec, 1, given=bad)


def test_a_story_step_by_step_says_which_condition_failed():
    spec = example()
    out = step(spec, None, None)
    assert out["said"][0]["text"].startswith("It is late") and out["state"]["room"] == "hall"
    out = step(spec, out["state"], ["talk", "guard"])
    assert out["said"][-1] == {"who": "Guard", "text": "We are closed. Unless you have a pass."}
    assert [a["ok"] for a in out["answers"]] == [True, False, False, True] and out["answers"][1]["fits"] == [False]
    out = step(spec, out["state"], ["say", 3])
    out = step(spec, out["state"], ["take", "pass"])
    assert out["changed"] == [{"name": "pass", "from": 2, "to": 1}]
    out = step(spec, out["state"], ["use", "pass", "door"])
    assert {"name": "door", "from": 1, "to": 2} in out["changed"] and out["looked"] == [{"source": "rules.0", "fits": [True]}]
    out = step(spec, out["state"], ["open", "door"])
    assert out["looked"] == [{"source": "rules.3", "fits": [False]}, {"source": "rules.4", "fits": []}]
    # a conversation tried in the middle, with something that was never picked up
    out = step(spec, {"vars": {"page": 1}, "node": ["guard_talk", "hello"], "say": True}, None)
    assert out["answers"][2]["ok"] and out["said"][-1]["who"] == "Guard"
    out = step(spec, step(spec, out["state"], ["say", 2])["state"], ["say", 0])
    assert out["ending"]["title"] == "The map is whole again"
    with pytest.raises(ValueError):
        step(spec, {"room": "nowhere"}, None)


@pytest.fixture
def web(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def test_the_editor_over_the_web(web):
    base = "/api/gamestudio/games"
    g = web.post(base, json={"text": "Two empty rooms", "engine": "c64-adventure", "blank": True}).json()
    at, world = f"{base}/{g['id']}", g["spec"]["world"]
    assert web.post(base, json={"text": "Two empty rooms", "engine": "c64-platformer", "blank": True}).status_code >= 400
    kit = web.get(f"{at}/drawings").json()["kit"]
    assert kit["blocks"]["#"]["rows"][0] == "1" * 8 and "head cap side" in kit["people"]
    world["flags"] = ["tried"]
    r = web.post(f"{at}/try", json={"level": 2, "world": world, "given": {"tried": 1}})
    assert r.status_code == 200, r.text
    assert web.post(f"{at}/try", json={"level": 2, "given": {"tried": 1}}).status_code >= 400, "that flag was never saved"
    out = web.post(f"{at}/step", json={"world": world, "state": {"vars": {"tried": 1}}, "move": ["walk", "way_1"]}).json()
    assert out["state"]["vars"]["tried"] == 1 and out["state"]["room"] == "room_2"
    assert web.post(f"{at}/step", json={"move": ["say", 0]}).status_code >= 400
    now = web.get(at).json()
    assert now["version"] == 1 and now["spec"]["world"]["flags"] == [] and not now["builds"], "trying keeps nothing"

    # two windows with the same game: the second one can't overwrite the first
    assert web.put(f"{at}/design?base=1", json={"world": world}).json()["version"] == 2
    r = web.put(f"{at}/design?base=1", json={"world": {**world, "flags": ["lost"]}})
    assert r.status_code >= 400 and "Nothing was overwritten" in r.json()["detail"]
    assert web.get(at).json()["spec"]["world"]["flags"] == ["tried"]


def test_a_template_of_an_adventure_loses_its_story_and_still_builds(web):
    base = "/api/gamestudio/games"
    g = web.post(base, json={"text": "A point and click adventure", "engine": "c64-adventure"}).json()
    t = web.post(f"{base}/{g['id']}/copy", json={"template": True}).json()
    text = str(t["spec"]["world"])
    for word in ("archive keeps", "sandwich", "Rain", "late", "map is whole"):
        assert word not in text
    assert t["problems"] == [] and len(t["spec"]["world"]["rules"]) == len(starter().rules)


def test_too_many_blocks_are_counted_while_something_else_is_wrong():
    broken = {"verb": "use", "what": "nothing_here", "then": [{"do": "sound", "value": "good"}]}
    spec = example(lambda w: w["rules"].append(broken))
    look = review(spec)
    assert look["faults"] and look["story"] is None and [r["blocks"] for r in look["blocks"]] == [30, 21]
    with pytest.raises(BuildError):
        build(spec)




def test_every_picture_of_the_studio_can_be_put_into_a_room():
    spec = blank()
    blocks, stamps = art.kit(spec.world)
    assert not [name for name, s in stamps.items() if set("".join(s["rows"])) - set(blocks)]
    names = sorted(stamps)
    for part in (names[n : n + 6] for n in range(0, len(names), 6)):
        world = spec.world.model_dump()
        world["rooms"][0]["decor"] = [{"art": a, "at": (3 * n, 1)} for n, a in enumerate(part)]
        game = type(spec).model_validate({**spec.model_dump(), "world": world})
        assert review(game)["blocks"][0]["blocks"] > 0
