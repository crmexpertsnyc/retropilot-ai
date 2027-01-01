"""Covers from the game's own pictures: several to choose from, kept with the game, and in the package with their origin."""

import io
import json
import zipfile

import pytest
from PIL import Image

from app.gamestudio import covers
from app.gamestudio.engines import ENGINES, load, studio
from app.ultimate.streams import PALETTE

URL = "/api/gamestudio"
WORDS = {
    "c64-space-shooter": "space shooter with 4 levels and 2 bosses",
    "c64-platformer": "platform game with 5 levels",
    "c64-service-lanes": "serve customers in four lanes",
    "c64-adventure": "adventure game in an old museum",
    "c64-puzzle": "puzzle game with ice and crates",
    "c64-maze-shooter": "first-person shooter with 2 mazes",
    "c64-racing": "racing game with 2 tracks and 2 laps",
}


def design(engine):
    got = ENGINES[engine].studio.from_text(WORDS[engine])
    return got[0] if isinstance(got, tuple) else got


def opened(data):
    return Image.open(io.BytesIO(data))


@pytest.mark.parametrize("engine", sorted(ENGINES))
def test_every_kind_of_game_gives_different_covers_from_its_own_dots(engine):
    spec = design(engine)
    shown, colors = covers.pictures(studio(spec), spec), studio(spec).logo_colors(spec)
    got = covers.suggest(shown, WORDS[engine], ["PLAY IT"])
    assert 4 <= len(got) <= 8 and len({(x["picture"], x["layout"]) for x in got}) == len(got)
    by = {p.id: p for p in shown}
    made = {covers.make(spec.title, x["line"], colors, [by[x["picture"]].draw()], x["layout"], "itch") for x in got}
    assert len(made) == len(got)
    known = {tuple(c) for c in PALETTE} | {c for p in shown for _, c in p.draw().getcolors(99)}
    for data in made:  # only colors of the C64 and of the pictures: nothing was blurred or invented
        img = opened(data)
        assert img.size == (630, 500) and {c for _, c in img.getcolors(99)} <= known
    assert load(spec.model_dump()) == spec


def test_the_sizes_are_right_and_the_box_is_as_sharp_as_the_small_one():
    spec = design("c64-platformer")
    first = covers.pictures(studio(spec), spec)[0].draw()
    for size, (_, w, h, by) in covers.SIZES.items():
        img = opened(covers.make(spec.title, "TEXT", (6, 14, 1), [first], "box", size))
        assert img.size == (w, h)
        if by > 1:
            near = Image.Resampling.NEAREST
            assert img.resize((w // by, h // by), near).resize((w, h), near).tobytes() == img.tobytes()
            assert round(img.info["dpi"][0]) == 300


def test_the_description_decides_what_comes_first():
    a, b = (covers.Picture(x, x, x, lambda: None) for x in ("the forest", "ice caves"))
    assert covers.ranked([a, b], "a run through the ice cave")[0] is b
    assert covers.ranked([a, b], "something else")[0] is a
    assert covers.suggest([a], "", []) and all(x["layout"] != "strip" for x in covers.suggest([a], "", []))


def test_a_shooter_without_bosses_shows_none():
    spec = design("c64-space-shooter").changed({"bosses": 0})
    assert [p.id for p in covers.pictures(studio(spec), spec)] == ["fleet"]


@pytest.fixture
def client(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


def packed(c, at):
    b = ok(c.get(at))["builds"][0]
    p = ok(c.post(f"{at}/builds/{b['id']}/package", json={"version": "1.0.0"}))["builds"][0]["packages"][-1]
    z = zipfile.ZipFile(io.BytesIO(c.get(f"{at}/builds/{b['id']}/files/{p['file']}").content))
    return {n.split("/", 1)[1]: z.read(n) for n in z.namelist()}


def test_a_person_chooses_and_it_goes_into_the_package_and_the_library(client):
    c = client
    g = ok(c.post(f"{URL}/games", json={"text": WORDS["c64-platformer"]}))
    at = f"{URL}/games/{g['id']}"
    got = ok(c.get(f"{at}/covers"))
    assert got["chosen"] is None and got["own"] is None and len(got["suggestions"]) == 8
    assert c.get(f"{at}/cover.png").status_code == 400  # none was chosen
    ok(c.post(f"{at}/approve-design", json={"version": 1}))
    ok(c.post(f"{at}/builds"))
    plain = packed(c, at)
    assert "cover.png" in plain and "cover-box.png" not in plain and "cover" not in json.loads(plain["PROVENANCE.json"])

    pick = {**got["suggestions"][1], "line": "MY OWN WORDS"}
    assert c.put(f"{at}/cover", json={**pick, "picture": "level99"}).status_code == 400
    assert c.put(f"{at}/cover", json={**pick, "layout": "../x"}).status_code == 400
    assert ok(c.get(f"{at}/covers"))["chosen"] is None
    now = ok(c.put(f"{at}/cover", json=pick))
    assert {k: now["chosen"][k] for k in pick} == pick and not now["gone"]
    shown = c.get(f"{at}/cover.png")
    assert shown.content == c.get(f"{at}/cover.png", params=pick).content and shown.headers["content-type"] == "image/png"
    assert "cover-box.png" in c.get(f"{at}/cover.png?size=box&download=true").headers["content-disposition"]
    inside = packed(c, at)
    assert inside["cover.png"] == shown.content != plain["cover.png"]
    assert opened(inside["cover-tall.png"]).size == (600, 800) and opened(inside["cover-box.png"]).size == (1800, 2400)
    origin = json.loads(inside["PROVENANCE.json"])["cover"]
    assert origin["picture"] == pick["picture"] and "No AI" in origin["origin"] and b"No AI" in inside["LICENSES.md"]

    b = ok(c.get(at))["builds"][0]
    game = ok(c.post(f"{at}/builds/{b['id']}/library"))["builds"][0]["gameId"]
    url = ok(c.get(f"/api/games/{game}"))["coverUrl"]
    assert url.startswith(f"{at}/cover.png?size=library") and opened(c.get(url).content).size == (600, 800)
    ok(c.delete(f"{at}/cover"))
    assert ok(c.get(f"/api/games/{game}"))["coverUrl"] is None

    # the picture went out of the game: said, and not silently replaced
    last = ok(c.put(f"{at}/cover", json={**pick, "picture": "level5"}))
    assert not last["gone"]
    ok(c.put(f"{at}/design", json={"levels": 2}))
    assert ok(c.get(f"{at}/covers"))["gone"] and "Choose a cover again" in c.get(f"{at}/cover.png").json()["detail"]


def test_an_own_picture_is_checked_and_its_origin_is_said(client):
    c = client
    at = f"{URL}/games/{ok(c.post(f'{URL}/games', json={'text': WORDS['c64-space-shooter']}))['id']}"
    assert c.post(f"{at}/cover/picture", content=b"<svg/>").status_code == 400
    assert c.post(f"{at}/cover/picture", content=b"x" * 5_000_001).status_code == 413
    small, good = io.BytesIO(), io.BytesIO()
    Image.new("RGB", (20, 20)).save(small, "PNG")
    assert "too small" in c.post(f"{at}/cover/picture", content=small.getvalue()).json()["detail"]
    exif = Image.Exif()
    exif[0x010E] = "SECRET PLACE"
    Image.new("RGB", (400, 300), (200, 30, 90)).save(good, "JPEG", exif=exif)
    got = ok(c.post(f"{at}/cover/picture", content=good.getvalue()))
    assert got["own"] and got["pictures"][-1]["id"] == "own" and all(x["picture"] != "own" for x in got["suggestions"])
    pick = {"picture": "own", "layout": "box", "line": ""}
    ok(c.put(f"{at}/cover", json=pick))
    ok(c.post(f"{at}/approve-design", json={"version": 1}))
    ok(c.post(f"{at}/builds"))
    inside = packed(c, at)
    assert "supplied by the maker" in json.loads(inside["PROVENANCE.json"])["cover"]["origin"]
    assert all(b"SECRET PLACE" not in x for x in inside.values())
    assert ok(c.post(f"{at}/copy")) and ok(c.get(f"{at}/covers"))["chosen"]
