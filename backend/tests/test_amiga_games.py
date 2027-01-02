"""Rights tags, the Amiga games list, one click only with proof, and cover pictures from itch.io. No network, no real games."""

import asyncio
import io
import time
import zipfile

import httpx
import pytest
from PIL import Image

from app.library.rights import rights_of, tagged
from app.models.db import Game, NewsItem
from app.services import amiga_games as mod
from app.services.game_store import parse_bigcartel, parse_itch, parse_woo
from app.services.itch_art import page_picture

ADF = b"DOS\0" + bytes(901_116)
PRG = b"\x01\x08\x0b\x08\x0a\x00\x9e2061\x00\x00\x00"
H = {"Origin": "http://testserver"}
SITE = "https://gamescoffer.co.uk"
FEED = """<?xml version="1.0"?><rss><channel>
<item><plainTitle>Moon Digger</plainTitle><imageurl>https://img.itch.zone/a/moon.png</imageurl><price>$0.00</price><currency>USD</currency>
<link>https://dev.itch.io/moon-digger</link><description>Dig</description><platforms></platforms></item>
<item><plainTitle>Star Hopper AGA</plainTitle><imageurl>https://img.itch.zone/a/star.png</imageurl><price>$4.99</price><currency>USD</currency>
<link>https://dev.itch.io/star-hopper</link><description>For the Amiga 1200</description>
<platforms><html>yes</html></platforms></item>
<item><plainTitle>Pixel Thing</plainTitle><price>$0.00</price><link>https://pc.itch.io/pixel-thing</link>
<description>Retro look</description>
<platforms><windows>yes</windows></platforms></item></channel></rss>"""


def _zip(**files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(name.replace("__", "."), data)
    return buf.getvalue()


def _png(color="red"):
    buf = io.BytesIO()
    Image.new("RGB", (315, 250), color).save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def app(app_client):
    with app_client() as c:
        c.box, c.asked = c.app.state.container, []
        c.web = {}

        def answer(request):
            url = str(request.url)
            c.asked.append(url)
            got = c.web.get(url, httpx.Response(404))
            return got if isinstance(got, httpx.Response) else httpx.Response(200, content=got)
        c.box.amiga_games.transport = c.box.itch_art.transport = httpx.MockTransport(answer)
        c.box.amiga_games.gap = 0
        yield c


def _add(app, name, data, **params):
    r = app.post("/api/library/import", params={"filename": name, **params}, content=data, headers=H)
    assert r.status_code == 200, r.text
    return r.json()["gameId"]


def _set(app, gid, **extra):
    with app.box.sf() as s:
        g = s.get(Game, gid)
        g.extra = {**(g.extra or {}), **extra}
        s.commit()


def _ids(app, **q):
    return {g["id"] for g in app.get("/api/library", params=q).json()["items"]}


def _item(app, title):
    return next(i for i in app.get("/api/amiga-games").json()["items"] if i["title"] == title)


def _coffer(app, letter="Sure - feel free to add my\r\n> old games. phil@example.com", data=None):
    app.web[f"{SITE}/permissions/philruston.txt"] = letter.encode()
    app.web[f"{SITE}/download2.php?ID=1&DL=aquanaut"] = httpx.Response(302, headers={"location": "amiga/games/aquanaut.zip"})
    app.web[f"{SITE}/amiga/games/aquanaut.zip"] = _zip(aquanaut__adf=ADF) if data is None else data


# ---------------------------------------------------------------- rights
def test_unknown_rights_mean_link_only_and_freeware_needs_proof():
    assert rights_of(None)["tag"] == rights_of({"import": {"source": "itch"}})["tag"] == "owned"
    assert rights_of({"import": {"source": "archive"}})["tag"] == rights_of({"assembly64": {"id": 1}})["tag"] == "link"
    assert rights_of({"import": {"source": "something-new"}})["tag"] == "link"
    for proof in (None, {"url": "https://x.example"}, {"quote": "free"}, {"url": "javascript:alert(1)", "quote": "free"}):
        with pytest.raises(ValueError):
            tagged("freeware", proof)
    with pytest.raises(ValueError):
        tagged("mine")
    assert tagged("freeware", {"url": "https://x.example", "quote": "free"})["proof"]["checked"]


def test_the_library_filters_by_computer_and_rights_the_same_way_as_it_labels(app):
    mine, amiga, web, a64 = (_add(app, n, d) for n, d in (
        ("Mine.prg", PRG), ("Disk.adf", ADF), ("Web.prg", PRG + b"1"), ("Cat.prg", PRG + b"2")))
    _set(app, web, **{"import": {"source": "archive", "url": None}})
    _set(app, a64, assembly64={"id": 5, "category": 1})
    assert _ids(app, platform="amiga") == {amiga} and _ids(app, platform="c64") == {mine, web, a64}
    assert app.put(f"/api/games/{mine}/rights", json={"tag": "buy"}).json()["label"] == "Buy"
    r = app.put(f"/api/games/{web}/rights", json={"tag": "freeware"})
    assert r.status_code == 400 and "proof" in r.json()["detail"]
    r = app.put(f"/api/games/{web}/rights", json={"tag": "freeware", "url": "https://x.example/licence", "quote": "CC0"}).json()
    assert r["proof"]["quote"] == "CC0" and not r["auto"]
    items = app.get("/api/library").json()["items"]
    for tag in ("owned", "freeware", "buy", "link"):
        assert _ids(app, rights=tag) == {g["id"] for g in items if g["rights"]["tag"] == tag}, tag
    assert _ids(app, rights="link") == {a64}
    assert app.put(f"/api/games/{web}/rights", json={"tag": None}).json()["tag"] == "link"
    assert app.get("/api/library", params={"rights": "x"}).status_code == 422
    assert app.put(f"/api/games/{web}/rights", json={"tag": "owned"}, headers={"X-C64-Source": "mcp"}).status_code == 403


def test_the_list_that_comes_with_the_app():
    letters, games = mod.coffer()
    assert len(games) > 50 and letters
    for g in games.values():
        r = mod.rights_for(g, letters)
        assert (r["tag"] == "freeware") == bool(g["letter"]) and g["url"].startswith("https://gamescoffer.co.uk/")
        if g["letter"]:
            assert r["proof"]["url"].endswith(".txt") and r["proof"]["quote"] and g["title"]
    by = {g["title"]: g["letter"] for g in games.values()}
    assert by["Lotus Turbo Chall. 1"] is None and by["Turrican"] is None and by["Aquanaut"] == "philruston"


# ---------------------------------------------------------------- one click
def test_one_click_reads_the_letter_keeps_it_and_adds_the_game(app, tmp_path):
    _coffer(app)
    i = _item(app, "Aquanaut")
    assert i["rights"]["tag"] == "freeware" and i["gameId"] is None and app.asked == []
    gid = app.post(f"/api/amiga-games/{i['id']}/add").json()["gameId"]
    assert app.asked[0].endswith("philruston.txt"), "the permission first"
    g = app.get(f"/api/games/{gid}").json()
    assert (g["title"], g["platform"], g["year"], g["publisher"]) == ("Aquanaut", "amiga", 1995, "Phil Ruston")
    assert g["rights"]["tag"] == "freeware" and g["rights"]["proof"]["holder"] == "Phil Ruston"
    kept = (app.box.config.settings.data_path / g["rights"]["proof"]["file"]).read_text(encoding="utf-8")
    assert "feel free" in kept and "phil@example.com" not in kept
    assert g["rights"]["auto"], "not a choice of the person"
    for tag in ("link", "buy"):
        assert not app.put(f"/api/games/{gid}/rights", json={"tag": tag}).json()["auto"]
    assert app.put(f"/api/games/{gid}/rights", json={"tag": None}).json() == g["rights"], "the proof is not lost"
    assert _item(app, "Aquanaut")["gameId"] == gid
    assert app.post(f"/api/amiga-games/{i['id']}/add").json()["gameId"] == gid, "a second click makes no copy"
    assert _ids(app, rights="freeware", platform="amiga") == {gid}


def test_nothing_is_downloaded_without_proof(app):
    _coffer(app, letter="This page is gone")
    i = _item(app, "Aquanaut")
    r = app.post(f"/api/amiga-games/{i['id']}/add")
    assert r.status_code == 403 and len(app.asked) == 1
    lotus = _item(app, "Lotus Turbo Chall. 1")
    assert lotus["rights"]["tag"] == "link" and app.post(f"/api/amiga-games/{lotus['id']}/add").status_code == 403
    assert app.post("/api/amiga-games/nonsense/add").status_code == 403 and len(app.asked) == 1
    assert app.post(f"/api/amiga-games/{i['id']}/add", headers={"X-C64-Source": "mcp"}).status_code == 403
    assert app.get("/api/library").json()["total"] == 0


@pytest.mark.parametrize("change, says", [
    ({f"{SITE}/download2.php?ID=1&DL=aquanaut":
        httpx.Response(302, headers={"location": "https://evil.example/x.zip"})}, "another site"),
    ({f"{SITE}/amiga/games/aquanaut.zip": b"<html>"}, "not a ZIP"),
    ({f"{SITE}/amiga/games/aquanaut.zip": _zip(readme__txt=b"x")}, "no Amiga disk"),
    ({f"{SITE}/amiga/games/aquanaut.zip": httpx.Response(500)}, "HTTP 500")])
def test_a_wrong_download_is_refused(app, change, says):
    _coffer(app)
    app.web.update(change)
    r = app.post(f"/api/amiga-games/{_item(app, 'Aquanaut')['id']}/add")
    assert r.status_code == 502 and says in r.json()["detail"]
    assert not any("evil" in u for u in app.asked) and app.get("/api/library").json()["total"] == 0


# ---------------------------------------------------------------- itch.io and the shops
def test_itch_feeds_label_and_a_pause_is_kept(app):
    for url in mod.FEEDS:
        app.web[url] = FEED.encode()
    d = app.post("/api/amiga-games/refresh").json()
    itch = {i["title"]: i["rights"]["tag"] for i in d["items"] if i["source"] == "itch"}
    assert itch == {"Moon Digger": "link", "Star Hopper AGA": "buy"}, "free is not a licence; a Windows game is left out"
    assert app.post(f"/api/amiga-games/{_item(app, 'Moon Digger')['id']}/add").status_code == 403
    app.web[mod.FEEDS[0]] = httpx.Response(429)
    app.asked.clear()
    d = app.post("/api/amiga-games/refresh").json()
    assert len(app.asked) == 1 and "pause" in d["error"] and any(i["title"] == "Moon Digger" for i in d["items"])
    app.post("/api/amiga-games/refresh")
    assert len(app.asked) == 1


def test_shops_sell_amiga_games_too():
    shop = {"key": "s", "name": "S", "home": "https://s.example", "currency": "GBP"}
    cartel = ('[{"name":"Tiger Claw (Amiga)","url":"/a","price":10,"status":"active","categories":[{"name":"Commodore Amiga"}]},'
              '{"name":"Duo","url":"/b","price":9,"status":"active",'
              '"categories":[{"name":"Commodore 64"},{"name":"Commodore Amiga"}]},'
              '{"name":"Duo (Amiga) and C64","url":"/d","price":9,"status":"active"},{"name":"NES thing","url":"/c","price":1}]')
    assert [i["platform"] for i in parse_bigcartel(shop, cartel)][0::2] == ["amiga", "both"]
    woo = '[{"name":"BS Fast Food 2 &#8211; Amiga","permalink":"https://s.example/f","categories":[{"name":"Amiga"}]}]'
    assert parse_woo(shop, woo)[0]["platform"] == "amiga"
    assert [i["title"] for i in parse_itch(shop, FEED, "amiga")] == ["Star Hopper AGA"]


def test_a_release_for_both_computers_becomes_two_titles(app):
    gid = _add(app, "duo.zip", _zip(duo__prg=PRG, duo_1__adf=ADF, duo_2__adf=ADF[:-1] + b"2"), title="Duo")
    games = {g["title"]: g for g in app.get("/api/library").json()["items"]}
    assert set(games) == {"Duo", "Duo (Amiga)"} and games["Duo"]["id"] == gid
    assert games["Duo"]["platform"] == "c64" and games["Duo (Amiga)"]["numDisks"] == 2


def test_an_amiga_download_from_itch_is_picked_up_and_never_goes_to_the_c64(app, tmp_path, monkeypatch):
    folder = tmp_path / "Downloads"
    folder.mkdir()
    monkeypatch.setattr("app.services.pickup.downloads_folder", lambda: folder)
    monkeypatch.setattr("app.api.pickup_api.is_local", lambda scope: True)
    monkeypatch.setattr("app.services.pickup.PickupService.POLL", 0.02)

    async def page(url):
        return '<a class="buy_btn">'
    monkeypatch.setattr(app.box.news, "_fetch", page)
    monkeypatch.setattr(app.box.collect.copy, "mark", lambda *a: pytest.fail("an Amiga disk must not be copied to the C64"))
    app.post("/api/pickup", json={"title": "Moon Digger", "url": "https://dev.itch.io/moon-digger"})
    time.sleep(0.1)
    (folder / "moon.zip").write_bytes(_zip(moon__adf=ADF, readme__txt=b"hi"))
    end = time.monotonic() + 6
    while not (w := app.get("/api/pickup").json()["waits"][0])["folder"] and time.monotonic() < end:
        time.sleep(0.03)
    assert w["state"] == "added" and w["folder"], w
    g = app.get(f"/api/games/{w['gameId']}").json()
    assert g["platform"] == "amiga" and g["rights"]["tag"] == "owned"


# ---------------------------------------------------------------- covers
@pytest.fixture
def art(app, monkeypatch):
    app.box.config.settings.COVER_ART_ONLINE = True

    async def nothing(title, alts=None):
        return None
    for b in (app.box.boxart, app.box.boxart_amiga):
        monkeypatch.setattr(b, "art_for", nothing)

    async def empty(name, kind="games", **kw):
        return []
    monkeypatch.setattr(app.box.catalog, "search", empty)
    return lambda gid: app.post(f"/api/games/{gid}/cover/find").json()


def _news(app, **kw):
    with app.box.sf() as s:
        s.add(NewsItem(**{"guid": kw["url"], "source": "itch", "kind": "release", "category": "game", **kw}))
        s.commit()


def test_box_art_comes_from_the_itch_page_a_game_was_got_from(app, art):
    gid = _add(app, "Moss.prg", PRG)
    _set(app, gid, **{"import": {"source": "itch", "url": "https://dev.itch.io/moss"}})
    app.web["https://dev.itch.io/moss"] = b'<meta property="og:image" content="https://img.itch.zone/x/orig.png"/>'
    app.web["https://img.itch.zone/x/orig.png"] = _png()
    r = art(gid)
    assert r["source"] == "itch" and app.get(r["coverUrl"]).headers["content-type"] == "image/png"
    asked = len(app.asked)
    assert art(gid)["coverUrl"] == r["coverUrl"] and len(app.asked) == asked + 1, "the picture is kept; only the page is asked"


def test_box_art_by_title_needs_one_exact_match_for_the_same_computer(app, art):
    c64, amiga = _add(app, "Rust Harbor.prg", PRG), _add(app, "Rust Harbor.adf", ADF)
    app.web["https://img.itch.zone/c64.png"], app.web["https://img.itch.zone/am.png"] = _png("blue"), _png("green")
    _news(app, url="https://a.itch.io/rust", title="Rust Harbor", image="https://img.itch.zone/c64.png")
    _news(app, url="https://a.itch.io/rust-a", title="Rust Harbor", image="https://img.itch.zone/am.png", category="amiga")
    one, two = art(c64), art(amiga)
    assert one["source"] == two["source"] == "itch" and one["coverUrl"] != two["coverUrl"]
    other = _add(app, "Rust Harbour Nights.prg", PRG + b"9")
    assert art(other)["coverUrl"] is None
    _news(app, url="https://b.itch.io/other", title="Rust Harbor", image="https://img.itch.zone/z.png")
    assert asyncio.run(app.box.itch_art.by_title(["Rust Harbor"], "c64")) is None, "two different games: no guess"


def test_covers_only_come_from_itch_and_must_be_pictures(app, art):
    assert page_picture('<meta property="og:image" content="https://evil.example/x.png">') is None
    gid = _add(app, "Moss.prg", PRG)
    _set(app, gid, **{"import": {"source": "itch", "url": "https://dev.itch.io/moss"}})
    app.web["https://dev.itch.io/moss"] = b'<meta property="og:image" content="https://img.itch.zone/x/orig.png"/>'
    app.web["https://img.itch.zone/x/orig.png"] = b"<html>no picture"
    assert art(gid)["coverUrl"] is None
    app.web["https://dev.itch.io/moss"] = httpx.Response(429)
    art(gid)
    asked = len(app.asked)
    art(gid)
    assert len(app.asked) == asked, "itch.io asked for a pause"


def test_missing_covers_are_looked_for_again_by_themselves(app, art, monkeypatch):
    """A picture was looked for once, when a game was added. Not there yet: the game stayed bare for good."""
    from datetime import UTC, datetime, timedelta

    from app.models.db import Game
    box = app.box
    late, bare, old, mine = (_add(app, f"{n}.prg", PRG + n.encode()) for n in ("Late Bird", "No Picture", "Old Timer", "My Own"))
    _set(app, late, **{"import": {"source": "itch", "url": "https://dev.itch.io/late"}})
    _set(app, mine, coverSource="user")
    with box.sf() as s:
        s.get(Game, mine).cover_url = "/api/screenshots/x.png"
        s.get(Game, old).created_at = datetime.now(UTC) - timedelta(days=90)
        s.commit()
    asked, real = [], box.ensure_cover

    async def ensure(gid, force=False):
        asked.append(gid)
        return await real(gid, force)
    monkeypatch.setattr(box, "ensure_cover", ensure)
    first = asyncio.run(box.find_missing_covers(gap=0))
    assert first["found"] == 0 and {late, bare} <= set(asked) and mine not in asked
    assert (old in asked) == (old % 7 == datetime.now(UTC).toordinal() % 7), "older games once a week"
    app.web["https://dev.itch.io/late"] = b'<meta property="og:image" content="https://img.itch.zone/late.png"/>'
    app.web["https://img.itch.zone/late.png"] = _png()
    assert asyncio.run(box.find_missing_covers(gap=0))["found"] == 1
    asked.clear()
    assert asyncio.run(box.find_missing_covers(gap=0))["found"] == 0 and late not in asked


def test_a_csdb_game_gets_the_picture_of_its_release(app, art, monkeypatch, tmp_path):
    from datetime import UTC, datetime

    from PIL import Image

    from app.models.db import NewsItem
    gid = _add(app, "Demo Game.prg", PRG + b"csdb")
    with app.box.sf() as s:
        s.add(NewsItem(guid="c1", source="csdb", kind="release", title="Demo Game", game_id=gid,
                       url="https://csdb.dk/release/?id=4711", published_at=datetime.now(UTC)))
        s.commit()
    picture = tmp_path / "csdb-4711.png"
    im = Image.new("RGB", (320, 200))
    im.putdata([((x * 7) % 256, (y * 13) % 256, (x * y) % 256) for y in range(200) for x in range(320)])
    im.save(picture)
    wanted = []

    async def csdb(release):
        wanted.append(release)
        return picture
    monkeypatch.setattr(app.box.screenshots, "csdb_art", csdb)
    r = art(gid)
    assert wanted == ["4711"] and (r["source"], r["coverUrl"]) == ("csdb", "/api/art/csdb/4711")


def _hit(i, name, kind="game", group="A", category=0):
    return {"id": str(i), "name": name, "kind": kind, "group": group, "category": category, "rank": 0}


def test_a_game_of_your_own_gets_the_picture_of_the_csdb_release_with_its_title(app, art, monkeypatch, tmp_path):
    from PIL import Image
    stripes = Image.new("RGB", (320, 200))
    for i in range(8):
        stripes.paste((i * 30, 255 - i * 30, i * 17), (i * 40, 0, i * 40 + 40, 200))
    stripes.save(tmp_path / "good.png")
    Image.new("RGB", (320, 200), "blue").save(tmp_path / "blank.png")
    app.box.config.settings.ASSEMBLY64_URL, app.box.config.settings.ASSEMBLY64_CLIENT_ID = "https://a64.test", "x"
    pictures, hits = {"1": "blank.png", "2": "good.png", "9": "good.png"}, []

    async def search(name, kind="games", **kw):
        return hits

    async def csdb(release):
        return tmp_path / pictures[release] if release in pictures else None
    monkeypatch.setattr(app.box.catalog, "search", search)
    monkeypatch.setattr(app.box.screenshots, "csdb_art", csdb)
    gid = _add(app, "Koala Sports.prg", PRG + b"k")
    hits[:] = [_hit(9, "Koala Sports II"), _hit(9, "Koala Sports", "music", category=4)]
    assert art(gid)["coverUrl"] is None, "another title, or music"
    hits[:] = [_hit(9, "Koala Sports", "demo", "A", 1), _hit(2, "Koala Sports", "demo", "B", 1)]
    assert art(gid)["coverUrl"] is None, "two groups' demos: no guess"
    hits[:] = [_hit(9, "Koala Sports", "demo", "A", 1), _hit(1, "Koala Sports"), _hit(3, "Koala Sports"), _hit(2, "Koala Sports")]
    assert art(gid)["coverUrl"] == "/api/art/csdb/2", "a game comes first, and a blank picture is passed over"

    async def broken(name, kind="games", **kw):
        raise Assembly64Error("down")
    from app.services.assembly64 import Assembly64Error
    monkeypatch.setattr(app.box.catalog, "search", broken)
    assert art(_add(app, "Other Thing.prg", PRG + b"o"))["coverUrl"] is None


def test_two_colour_artwork_is_a_picture_and_two_colour_text_is_not():
    from PIL import Image

    from app.services.screenshots import image_quality
    shaded, text = Image.new("RGB", (384, 272), "gray"), Image.new("RGB", (384, 272), "gray")
    for y in range(272):
        for x in range(384):
            if (x + y) % 2 and y > 60:
                shaded.putpixel((x, y), (0, 0, 0))
            if y % 8 < 6 and (x // 2) % 3 == 0:
                text.putpixel((x, y), (0, 0, 0))
    assert image_quality(shaded)["ok"] and not image_quality(text)["ok"]
