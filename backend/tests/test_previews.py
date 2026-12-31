"""The previews of the Game Studio run the same machine as the web pages of finished games."""

import json
from pathlib import Path

from app.gamestudio.engines import ENGINES
from app.gamestudio.web import PAGE, _codes

ROOT = Path(__file__).resolve().parents[2]
FILES = ROOT / "frontend" / "public" / "previews"


def test_the_player_of_the_previews_is_the_one_of_the_web_pages():
    core = PAGE.read_text(encoding="utf-8").split('<script id="core">\n')[1].split("</script>")[0]
    made = (FILES / "player.js").read_text(encoding="utf-8")
    assert made.endswith(core.replace("@OPS@", _codes()).replace("function C64(", "export function C64(", 1))


def test_every_engine_has_a_demo_of_its_own():
    for ident in ENGINES:
        head, rest = (FILES / f"{ident}.bin").read_bytes().split(b"\n", 1)
        info = json.loads(head)
        assert len(rest) == 65536 + 4096 + info["pictures"] and 250 <= info["pictures"] <= 500
        assert info["title"] in {x["title"] for x in ENGINES[ident].examples.values()}
