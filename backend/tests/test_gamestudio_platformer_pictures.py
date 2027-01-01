"""Pictures after a level, in platform games."""

from __future__ import annotations

import io
import random

import pytest
from PIL import Image, ImageDraw
from pydantic import ValidationError

from app.gamestudio import logic, picture
from app.gamestudio.build import build
from app.gamestudio.engines import ENGINES, load
from app.gamestudio.engines.platformer import pilot
from app.gamestudio.engines.platformer.design import PlatformSpec, level_changes, unnamed
from app.gamestudio.engines.platformer.pack import packed, page

CRM = load(ENGINES["c64-platformer"].examples["super-crm-brothers"])
ROOM = ["." * 20] * 8 + [".P.....E............"] + ["#" * 20] * 2


def unpacked(data: bytes) -> tuple[bytes, int]:
    out, i = bytearray(), 0
    while n := data[i]:
        i += 1
        if n < 128:
            out += data[i : i + n]
            i += n
        else:
            for _ in range(n - 125):
                out.append(out[-data[i]])
            i += 1
    return bytes(out), i + 1


@pytest.mark.parametrize(
    "data",
    [b"", b"a", bytes(700), bytes(range(256)) * 3, b"abc" * 90, random.Random(4).randbytes(900), b"xy" + bytes(131) + b"xy" * 9],
)
def test_what_is_packed_comes_back(data):
    small = packed(data)
    assert unpacked(small) == (data, len(small))
    assert len(small) <= len(data) + len(data) // 127 + 2


def game(**more) -> PlatformSpec:
    levels = [{**x.model_dump(), "rooms": [ROOM], "secrets": [], "signs": []} for x in CRM.plan[:2]]
    return CRM.changed({"plan": levels, "levels": 2, "screens_per_level": 1, "scroll": False, "two_players": False} | more)


def begun(made) -> logic.Machine:
    m = logic.Machine(made.prg, made.symbols)
    for _ in range(20):
        m.frame()
    m.frame(16)
    return m


def until(m: logic.Machine, seen, most: int = 3000) -> None:
    for _ in range(most):
        if seen():
            return
        m.frame(pilot.pilot(m) if m.report().state in ("play", "clear") else 0)
    raise AssertionError("it did not happen")


@pytest.mark.parametrize("scroll", [False, True])
def test_the_picture_is_shown_and_the_tiles_come_back(scroll):
    rooms = [["." * 20] * 9 + ["." * 17 + "P.."] + ["#" * 20], ["." * 20] * 9 + ["..E" + "." * 17] + ["#" * 20]]
    levels = [{**x.model_dump(), **({"rooms": rooms} if scroll else {})} for x in game().plan]
    made = build(game(scroll=scroll, screens_per_level=2 if scroll else 1, plan=levels))
    y, m = made.symbols, begun(made)
    until(m, lambda: m.memory[y["state"]] == 2)
    tiles = bytes(m.memory[0x3800:0x4000])
    until(m, lambda: m.memory[y["pgst"]])
    for _ in range(3):
        m.frame(0)
    shown = picture.read(CRM.plan[0].picture)
    top = page(CRM.plan[0].picture)[0]
    for i, shape in enumerate(shown.shapes):
        at = (top + i // shown.wide) * 40 + (40 - shown.wide) // 2 + i % shown.wide
        code = m.memory[0x0400 + at]
        if any(shape):
            assert bytes(m.memory[0x3800 + code * 8 : 0x3808 + code * 8]) == shape
            assert m.memory[0xD800 + at] & 15 == shown.colors[i]
        else:
            assert code == 32
    assert bytes(m.memory[0x3800:0x3A00]) == tiles[:0x200]  # the letters stay
    until(m, lambda: m.memory[y["level"]] == 1 and m.memory[y["state"]] == 2)
    assert bytes(m.memory[0x3800:0x4000]) == tiles


def test_it_goes_on_by_itself_and_after_the_button():
    made = build(game())
    y, m = made.symbols, begun(made)
    until(m, lambda: m.memory[y["pgst"]])
    n = 0
    while m.memory[y["pgst"]]:
        m.frame(0)
        n += 1
    assert 490 <= n <= 510
    assert m.memory[y["qst"]]  # then the question


def test_a_game_without_pictures_gets_nothing_of_it():
    made = build(game(plan=[{**x.model_dump(), "picture": ""} for x in game().plan]))
    assert "pgst" not in made.symbols


def test_only_pictures_of_the_studio_and_on_black():
    for bad in ("abc", "A" * 20000):
        with pytest.raises(ValidationError):
            game(plan=[{**game().plan[0].model_dump(), "picture": bad}] * 2)
    img, out = Image.new("RGB", (60, 40), "white"), io.BytesIO()
    ImageDraw.Draw(img).ellipse((10, 5, 50, 35), fill="red")
    img.save(out, "PNG")
    with pytest.raises(ValidationError, match="stands on black"):
        game(plan=[{**game().plan[0].model_dump(), "picture": picture.convert(out.getvalue(), True).text()}] * 2)
    assert game(plan=[{**game().plan[0].model_dump(), "picture": picture.convert(out.getvalue()).text()}] * 2)


def test_a_template_has_no_pictures_and_a_change_is_told():
    assert not any(x["picture"] for x in unnamed(CRM)["plan"])
    without = CRM.changed({"plan": [x.model_dump() | {"picture": ""} for x in CRM.plan]})
    assert any("no picture after it" in x for x in level_changes(CRM, without))
    assert any("another picture after it" in x for x in level_changes(without, CRM))


def test_every_level_of_the_crm_game_has_one():
    assert all(x.picture for x in CRM.plan)
