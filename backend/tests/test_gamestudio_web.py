"""A build as one web page. Its player is checked against the machine of the quick check: the same joystick has to give the same
game. That it looks like VICE was compared by eye, see docs/retropilot/PROGRESS.md."""

import base64
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from test_gamestudio import URL, ok

from app.gamestudio import logic, web
from app.gamestudio.build import build
from app.gamestudio.engines import ENGINES, choose, load
from app.gamestudio.engines.maze.design import MazeSpec
from app.gamestudio.spec import GameSpec

HERE = Path(__file__).parent
FIRST = {e.id: next(iter(e.examples.values())) for e in ENGINES.values()}
node = pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")


def _page(spec):
    b, files = build(spec), choose(spec.platform, spec.genre).disk_files(spec)
    return web.page(spec.title, spec.author, b.prg, files, spec.joystick_port), b, files


def _play(tmp_path, page, joystick, poke=None):
    (tmp_path / "page.html").write_text(page, encoding="utf-8")
    (tmp_path / "job.json").write_text(json.dumps({"joystick": joystick, "poke": poke or {}}))
    done = subprocess.run(
        ["node", str(HERE / "web_machine.cjs"), str(tmp_path / "page.html"), str(tmp_path / "job.json")],
        capture_output=True, text=True, timeout=60, check=True,
    )  # fmt: skip
    return json.loads(done.stdout)


# The maze needs two or three pictures of the television for one of its own, so a joystick for each means something else there.
@node
@pytest.mark.parametrize("engine", [e for e in FIRST if e != "c64-maze-shooter"])
def test_the_same_joystick_gives_the_same_game(tmp_path, engine):
    page, b, files = _page(load(FIRST[engine]))
    ways = [logic.RIGHT, logic.FIRE, logic.UP, logic.RIGHT, logic.DOWN, logic.FIRE, logic.LEFT, logic.RIGHT]
    joystick = [0] * 60 + [16] * 6 + [0] * 200 + [16] * 6 + [0] * 150 + [ways[i // 18 % 8] for i in range(900)]
    m = logic.Machine(b.prg, b.symbols, disk=dict(files))
    want = [[logic.STATES.index(t.state), t.level, t.lives, t.score] for t in map(m.frame, joystick)]
    got = _play(tmp_path, page, joystick)
    assert not got["dead"] and got["loud"] > 0.02 and got["colors"] > 3
    # the picture chip takes time from the processor here and not there, so a change may come a little earlier or later
    assert got["seen"][-1] == want[-1]
    changes = [[s for i, s in enumerate(x) if not i or s != x[i - 1]] for x in (got["seen"][5:], want[5:])]
    assert changes[0] == changes[1] and len(changes[0]) > 1


@node
def test_a_maze_goes_the_same_way_on_the_page_whatever_the_speed(tmp_path):
    """Straight ahead: a crystal, a key, its door, and the way out. Both machines see the same in the same order."""
    rows = ["#" * 16, "#P.o.r..R......E", *["#" * 16] * 14]
    page, b, files = _page(MazeSpec(plan=[{"rows": rows}]))
    joystick = [0] * 60 + [logic.FIRE] * 6 + [0] * 150 + [logic.UP] * 900
    m = logic.Machine(b.prg, b.symbols, disk=dict(files))
    want = [[logic.STATES.index(t.state), t.level, t.lives, t.score] for t in map(m.frame, joystick)]
    got = _play(tmp_path, page, joystick)
    assert not got["dead"] and got["loud"] > 0.02 and got["colors"] > 3
    changes = [[s for i, s in enumerate(x) if not i or s != x[i - 1]] for x in (got["seen"][5:], want[5:])]
    assert changes[0] == changes[1]
    assert {logic.STATES[s[0]] for s in changes[0]} >= {"title", "ready", "play", "clear", "win"} and changes[0][-1][3] == 2250


@node
def test_a_high_score_is_kept_and_found_again(tmp_path):
    spec = GameSpec(title="TINY WAR", levels=2, bosses=1, enemies_per_level=5)
    page, b, files = _page(spec)
    at = b.symbols
    start = [0] * 60 + [16] * 6 + [0] * 200
    poke = {len(start): [[at["score"] + i, 7] for i in range(6)] + [[at["lives"], 1]]}
    got = _play(tmp_path, page, start + [0] * 3000, poke)
    assert "over" in {logic.STATES[s[0]] for s in got["seen"]}
    kept = bytes(got["files"]["HISCORE"])
    assert kept != dict(files)["HISCORE"] and len(kept) == len(dict(files)["HISCORE"]) and list(kept[6:8]) == [7, 7]
    again = _play(tmp_path, web.page("X", "", b.prg, [("HISCORE", kept)], 2), [0] * 30)
    assert not again["dead"]


def test_a_title_can_not_break_out_and_nothing_comes_from_elsewhere():
    page = web.page('</script><b>"&@OPS@', "", b"\x01\x08\x00", [], 1)
    assert page.lower().count("</script>") == 3 and "<b>" not in page and page.count("&lt;b&gt;") >= 3
    game = json.loads(re.search(r'<script id="game" type="application/json">(.*?)</script>', page, re.S)[1])
    assert game["title"] == '</script><b>"&@OPS@' and game["port"] == 1 and base64.b64decode(game["prg"]) == b"\x01\x08\x00"
    assert not re.search(r"(?:src|href)=|https?://|fetch\(|XMLHttp|WebSocket|sendBeacon", page)


def test_the_page_of_a_build(app_client):
    with app_client(GAME_STUDIO_ENABLED=True) as c:
        g = ok(c.post(f"{URL}/games", json={"text": "space shooter with 2 levels and one boss"}))
        ok(c.post(f"{URL}/games/{g['id']}/approve-design", json={"version": 1}))
        b = ok(c.post(f"{URL}/games/{g['id']}/builds"))["builds"][0]
        at = f"{URL}/games/{g['id']}/builds"
        r = c.get(f"{at}/{b['id']}/web")
        assert r.status_code == 200 and r.headers["content-type"].startswith("text/html") and '<script id="game"' in r.text
        assert c.get(f"{at}/nothing/web").status_code in (400, 404)
