"""Game Studio: the lane game engine, its words, and how the studio tells kinds of games apart."""

import hashlib
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest
from PIL import Image, ImageDraw
from pydantic import ValidationError

from app.gamestudio import checks, emulator, engines, logic, picture, release
from app.gamestudio.build import assemble, build
from app.gamestudio.engines import from_text, service_lanes, studio
from app.gamestudio.engines.service_lanes.design import LaneSpec, auto_plan, change
from app.gamestudio.spec import GameSpec, Unsupported

ASK = "A lane game: serve customers at four counters called Phones, Desks, Mail and Vault. 3 levels and 5 lives"
EXAMPLE = json.loads(Path(service_lanes.__file__).with_name("example.json").read_text(encoding="utf-8"))
LONG = """# PROJECT: THE VERY LONG NAME OF A SHOP GAME
## A Corner Games Production
### Presented by Nobody At All
Customers come closer in four lanes. The player can lose one life. Include power-ups, a boss called The Big Till, and
a two player mode.
# 1. SCREEN
The four counters represent:
1. **FRUIT** — apples and more
2. **BREAD** — warm
3. **CHEESE** — old
4. **FISH** — fresh
# 2. CUSTOMER TYPES
## The Stroller
Slow and common.
## The Runner
Moves quickly.
## The Collector
Wants multiple things.
## The Star
Rare, big reward.
## The Dreamer
Comes and goes.
# 2b. POWER-UPS
## Till Robot — an agent
Automated agent for a while.
## Golden Hour: Bonus
Bonus points and revenue.
## Umbrella
Protects from rain.
## Free Parking
# 2c. HAZARDS
## Blackout
Temporarily disables a counter.
## Coach Trip — many
Additional customers come.
# 2d. BONUS ROUNDS
## Coin Rain
Collect them all.
# 3. LEVELS
## Level 1: Opening Day
Few people.
## Level 2: Holiday Sale
Many people.
"""


def noise(width=304, height=144):
    """A picture with as much in it as possible: every block is different."""
    return png(Image.effect_noise((width, height), 200).convert("RGB"))


def png(img):
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


@pytest.fixture(scope="module")
def small():
    spec = LaneSpec(title="TINY SHOP", levels=2, customers_per_level=5)
    return spec, build(spec)


def machine(spec, b, seed=None):
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(5):
        m.frame()
    m.frame(logic.FIRE)
    while m.frame().state != "play":
        pass
    return m, b.symbols


def put(m, y, i, *, at, kind=0, state=1, need=1):
    for name, v in (("cst", state), ("cx", at), ("cty", kind), ("cneed", need), ("ctm", 5)):
        m.memory[y[name] + i] = v


# ------------------------------------------------------------------ words
def test_the_studio_knows_which_kind_of_game_is_meant():
    spec, notes = from_text(ASK)
    assert (spec.genre, spec.levels, spec.lives, notes) == ("service-lanes", 3, 5, [])
    assert spec.lane_names == ["PHONES", "DESKS", "MAIL", "VAULT"]
    assert from_text(ASK) == (spec, notes)
    assert from_text("a waiter serves plates in a busy diner")[0].gives == "PLATE"
    assert from_text("Shoot aliens who attack the coffee shop")[0].genre == "space-shooter"
    # an idea without an engine is never turned into something else in silence
    for text in ("a business simulation", "a tetris game with lanes", "serve customers on the Amiga"):
        with pytest.raises(Unsupported):
            from_text(text)
    assert "no falling-block engine" in from_text("a tetris ship in space")[1][0]


def test_a_long_description_is_read_by_its_headings():
    spec, notes = from_text(LONG)
    assert spec.title == "TVLNOASG: THE GAME" and spec.author == "CORNER GAMES" and spec.presents == "PRESENTED BY NOBODY AT ALL"
    assert spec.lane_names == ["FRUIT", "BREAD", "CHEESE", "FISH"] and spec.lives == 3
    assert spec.guest_names == ["STROLLER", "RUNNER", "COLLECTOR", "STAR"]
    assert [x.name for x in spec.plan] == ["OPENING DAY", "HOLIDAY SALE"]
    told = " ".join(notes)
    assert "Dreamer" in told and "two players" not in told and spec.two_players and "at most 21 letters" in told
    assert spec.boss_name == "THE BIG TILL" and spec.plan[-1].boss


def test_wishes_change_a_lane_game():
    old = LaneSpec()
    for text, field, value in (
        ("make the customers faster", "customer_speed", 125),
        ("make the packages slower", "throw_speed", 75),
        ("make it easier", "difficulty", "easy"),
        ("add 2 levels", "levels", 7),
        ("add a life", "lives", 4),
        ("more customers", "customers_per_level", 16),
        ("remove the music", "music", False),
        ('call it "Night Shift"', "title", "NIGHT SHIFT"),
        ("rename counter 2 to Help Desk", "lane_names", ["COUNTER 1", "HELP DESK", "COUNTER 3", "COUNTER 4"]),
    ):
        new, done = change(old, text)
        assert getattr(new, field) == value and done, text
    assert change(old, "make it taste of soup") == (old, [])
    new, done = change(old, "Level 2 should have only 3 counters. Level 3 should be all vips")
    assert (new.plan[1].lanes, new.plan[2].who, len(new.plan)) == (3, ["vip"], 5)
    assert len(done) == 2 and new.plan[0] == auto_plan(old)[0]
    assert len(change(new, "add 2 levels")[0].plan) == 7
    assert change(new, "delete level 1")[0].plan[0].lanes == 3


def test_a_lane_design_has_limits():
    for bad in ({"levels": 13}, {"lane_names": ["A"]}, {"guest": "€€"}, {"bosses": 1}, {"plan": [{"lanes": 5}]},
                {"plan": [{"customers": 60, "gap": 250}]}, {"lane_names": ["A", "B", "C", "THIRTEEN LONG"]}):  # fmt: skip
        with pytest.raises(ValidationError):
            LaneSpec(**bad)
    assert isinstance(engines.load({"title": "OLD"}), GameSpec)  # designs from before there were two kinds


# ------------------------------------------------------------------ building
FULL = {
    "title": "W" * 21, "tagline": "W" * 32, "presents": "W" * 38, "author": "W" * 28, "guest": "W" * 10, "gives": "W" * 10,
    "gets": "W" * 10, "level_word": "W" * 8, "lane_names": ["W" * 12] * 4, "guest_names": ["W" * 10] * 4, "ranks": ["W" * 18] * 6,
    "win_lines": ["W" * 38] * 4, "end_lines": ["W" * 38] * 2, "boost_names": ["W" * 18] * 5,
    "hazard_names": ["W" * 20] * 4, "extra_hazards": ["W" * 20] * 4, "boss_name": "W" * 18, "logo_line": "W" * 38,
    "logo": picture.convert(noise()).text(),
    "plan": [{"name": "W" * 24, "who": ["easy", "hurried", "demanding", "vip"],
              "hazards": ["stop", "slow", "hurry", "crowd"], "boss": True,
              "bonus": "hit", "bonus_name": "W" * 24, "scene": "brain"}] * 12,
}  # fmt: skip


@pytest.mark.parametrize(
    "fields",
    [
        {},
        EXAMPLE,
        FULL,
        {"levels": 1, "lives": 1, "customers_per_level": 4, "palette": "ice", "joystick_port": 1, "music": False},
        {
            "levels": 12,
            "difficulty": "hard",
            "customers_per_level": 40,
            "customer_speed": 250,
            "throw_speed": 60,
            "palette": "ember",
        },
        {"difficulty": "easy", "customer_speed": 40, "sound_effects": False, "extra_life": False, "palette": "toxic"},
        {"plan": [{"lanes": 2, "customers": 3, "speed": 220, "gap": 15, "who": ["vip"]}], "palette": "violet"},
    ],
)
def test_every_corner_of_a_lane_design_builds_and_starts(fields):
    spec = LaneSpec(**fields)
    b = build(spec)
    assert b.symbols["sfxsave"] < b.symbols["chars"] == 0x2000 and b.symbols["pics"] == 0x2800
    assert not spec.logo or b.symbols["logochars"] == 0x3000
    m, _ = machine(spec, b)
    for _ in range(400):
        t = m.frame()
    assert t.lives <= spec.lives and t.level == 1
    assert release.manual(spec).startswith(f"# {spec.title}") and release.cover(spec)[:4] == b"\x89PNG"


@pytest.mark.skipif(not shutil.which("64tass"), reason="64tass is not installed")
def test_another_assembler_gives_the_same_lane_game(small, tmp_path):
    (tmp_path / "g.asm").write_text(small[1].source, encoding="utf-8")
    subprocess.run(["64tass", "-q", "-a", "--cbm-prg", "-o", "g.prg", "g.asm"], cwd=tmp_path, check=True, capture_output=True)
    assert (tmp_path / "g.prg").read_bytes() == small[1].prg


def test_the_shooter_did_not_change():
    """The shared parts moved to files of their own. Games of engine 1.3.0 still have the same bytes."""
    b = build(GameSpec())
    assert hashlib.sha256(b.prg + b.d64).hexdigest()[:20] == "5a5abbf0af40d8de3540"


# ------------------------------------------------------------------ rules
def test_the_rules_of_lanes_hold_on_both_tv_standards(small):
    got = checks.logic_test(small[1], small[0])
    assert got["ok"], [c for c in got["checks"] if not c["ok"]]
    assert {c["id"] for c in got["checks"]} >= {"move-PAL", "level-NTSC", "last-level", "time-NTSC", "over-PAL"}


def test_a_served_guest_sends_something_back(small):
    m, y = machine(*small)
    put(m, y, 0, at=60)
    m.frame(logic.FIRE)
    for _ in range(40):
        t = m.frame()
        if t.kills:
            break
    assert (t.kills, t.score, m.memory[y["cst"]], m.memory[y["ist"]]) == (1, 100, 2, 2)
    for _ in range(80):
        t = m.frame()
    assert (t.bosses, t.score, t.lives) == (1, 600, 3)  # caught, since the player stood there


def test_who_wants_two_things_is_pushed_back_first(small):
    m, y = machine(*small)
    put(m, y, 0, at=60, kind=2, need=2)
    m.frame(logic.FIRE)
    while m.memory[y["cst"]] == 1:
        m.frame()
    before = m.memory[y["cx"]]
    for _ in range(10):
        t = m.frame()
    assert m.memory[y["cx"]] > before and t.kills == 0 and m.memory[y["cneed"]] == 1


def lose(m, y, reason):
    """Plays on until something went wrong; it must cost one life, once, and the game must go on."""
    for _ in range(400):
        t = m.frame()
        if m.memory[y["why"]]:
            break
    assert (m.memory[y["why"]], t.lives, t.weapon) == (reason, 2, 1)
    assert (m.memory[y["combo"]], m.memory[y["mult"]], m.memory[y["perfect"]]) == (0, 1, 0)
    for _ in range(150):
        t = m.frame()
    assert (t.state, t.lives, m.memory[y["why"]], m.memory[y["pdead"]]) == ("play", 2, 0, 0)


def test_each_mistake_costs_one_life(small):
    m, y = machine(*small)
    put(m, y, 5, at=40)
    lose(m, y, 1)  # waited too long
    m, y = machine(*small)
    m.memory[y["spawntm"]] = 250
    for lane in range(4):
        m.memory[y["cst"] + 4 * lane] = 0
    m.frame(logic.FIRE)
    lose(m, y, 2)  # nobody there
    m, y = machine(*small)
    m.memory[y["ist"] + 9], m.memory[y["ix"] + 9] = 2, 60
    lose(m, y, 3)  # came back while the player was in another lane


def test_holding_fire_throws_once_and_combos_count(small):
    m, y = machine(*small)
    put(m, y, 0, at=150, kind=2, need=9)
    for _ in range(30):
        m.frame(logic.FIRE)
    assert sum(m.memory[y["ist"] + i] == 1 for i in range(3)) == 1
    m, y = machine(*small)
    m.memory[y["combo"]] = 9
    put(m, y, 0, at=40)
    m.frame(logic.FIRE)
    while not (t := m.frame()).kills:
        pass
    assert (m.memory[y["mult"]], t.score) == (3, 300)


def test_the_lanes_go_round_and_only_open_ones_count():
    spec = LaneSpec(plan=[{"lanes": 3, "customers": 5}])
    m, y = machine(spec, build(spec))
    seen = []
    for stick in (logic.UP, 0, logic.UP, 0, logic.DOWN, 0, logic.DOWN):
        seen.append(m.frame(stick).x)
    assert seen == [2, 2, 1, 1, 2, 2, 0]


def test_the_high_score_of_a_lane_game_stays_on_its_disk(small):
    spec, b = small
    disk = dict(service_lanes.disk_files(spec))
    m = logic.Machine(b.prg, b.symbols, disk=disk)
    for _ in range(5):
        m.frame()
    m.frame(logic.FIRE)
    m.frame()
    for i, d in enumerate((0, 1, 2, 3, 0, 0)):
        m.memory[b.symbols["score"] + i] = d
    m.memory[b.symbols["lives"]], m.memory[b.symbols["state"]], m.memory[b.symbols["pdead"]] = 0, 2, 1
    assert m.frame().state == "over"
    assert disk["HISCORE"][6:12] == bytes((0, 1, 2, 3, 0, 0))
    assert studio(spec).matches(ASK) and studio(GameSpec()).matches("a space shooter")


def test_the_emulator_report_of_lanes_is_judged():
    kind = studio(LaneSpec())
    say = lambda **t: {"state": 2, "pal": True, "x": 0, "kills": 5, "score": 900, "worst": 170, **t}  # noqa: E731
    steps = [
        {"do": "find", "sameProgram": True}, {"id": "begun", "telemetry": say(state=1)},
        {"id": "ready", "met": True, "telemetry": say()},
        {"id": "down", "telemetry": say(x=1)}, {"id": "up", "telemetry": say()}, {"id": "pause", "telemetry": say(state=6)},
        {"id": "resume", "telemetry": say()}, {"id": "played", "telemetry": say()},
    ]  # fmt: skip
    report = {"ok": True, "steps": steps, "fps": 50}
    assert emulator.judge(report, True, kind)["ok"]
    steps[3]["telemetry"]["x"] = 0
    bad = emulator.judge(report, True, kind)
    assert [c["id"] for c in bad["checks"] if not c["ok"]] == ["down", "up"]


# ------------------------------------------------------------------ power-ups
def catch(m, y, which):
    """Lets one power-up come into the player's hands."""
    m.memory[y["bokind"]], m.memory[y["ist"]], m.memory[y["ix"]] = which, 3, 30
    for _ in range(12):
        t = m.frame()
    assert (m.memory[y["boon"]], m.memory[y["bokind"]], m.memory[y["ist"]]) == (which, 0, 0)
    return t


def quiet(small):
    """In the game, with nobody there and nobody coming."""
    m, y = machine(*small)
    for _ in range(80):  # the first picture of a level is long over
        m.memory[y["spawntm"]], m.memory[y["botm"]] = 250, 250
        for i in range(16):
            m.memory[y["cst"] + i] = 0
        m.frame()
    return m, y


def test_power_ups_do_what_their_page_says(small):
    m, y = quiet(small)
    catch(m, y, 1)
    put(m, y, 0, at=40)
    m.frame(logic.FIRE)
    while not (t := m.frame()).kills:
        pass
    assert t.score == 200  # double

    m, y = quiet(small)
    put(m, y, 4, at=150)
    for _ in range(40):
        m.frame()
    usual = 150 - m.memory[y["cx"] + 4]
    catch(m, y, 2)
    before = m.memory[y["cx"] + 4]
    for _ in range(40):
        m.frame()
    assert 0 < before - m.memory[y["cx"] + 4] <= usual // 2 + 1

    m, y = quiet(small)
    put(m, y, 4, at=60)
    m.memory[y["sat"]] = 20
    catch(m, y, 3)
    assert m.memory[y["sat"]] == 100 and m.memory[y["cx"] + 4] > 60

    m, y = quiet(small)
    catch(m, y, 4)
    m.memory[y["ist"] + 9], m.memory[y["ix"] + 9] = 2, 40  # comes back where the player is not
    for _ in range(60):
        t = m.frame()
    assert (t.lives, t.bosses, t.score, m.memory[y["ist"] + 9]) == (3, 1, 500, 0)

    m, y = quiet(small)
    catch(m, y, 5)
    put(m, y, 5, at=30)
    while m.memory[y["boon"]]:
        t = m.frame()
    for _ in range(20):
        t = m.frame()
    assert (t.lives, m.memory[y["boon"]], m.memory[y["pdead"]]) == (3, 0, 0) and m.memory[y["cx"] + 5] > 30


def test_a_power_up_ends_and_a_missed_one_costs_nothing(small):
    m, y = quiet(small)
    catch(m, y, 1)
    row = slice(0x400 + 80, 0x400 + 120)
    assert set(m.memory[row]) != {32}
    for _ in range(4 * 125 + 8):
        m.memory[y["spawntm"]], m.memory[y["botm"]] = 250, 250
        t = m.frame()
    assert m.memory[y["boon"]] == 0 and set(m.memory[row]) == {32}
    m.memory[y["bokind"]], m.memory[y["ist"] + 6], m.memory[y["ix"] + 6] = 2, 3, 30
    for _ in range(40):
        t = m.frame()
    assert (t.lives, m.memory[y["boon"]], m.memory[y["bokind"]], m.memory[y["ist"] + 6]) == (3, 0, 0, 0)


def test_power_ups_come_by_themselves_or_never():
    for on in (True, False):
        spec = LaneSpec(levels=1, customers_per_level=30, boosts=on)
        m, y = machine(spec, build(spec))
        seen = 0
        for _ in range(1500):
            m.memory[y["lives"]] = 3
            m.frame(studio(spec).pilot(m))
            seen |= m.memory[y["bokind"]]
        assert bool(seen) == on
        assert ("Power-ups" in release.manual(spec)) == on


# ------------------------------------------------------------------ what goes wrong, and the boss
def strike(m, y, which, lane=1):
    """One hazard, from its warning until it begins."""
    m.memory[y["hz"]], m.memory[y["hzlane"]], m.memory[y["hzw"]] = which, lane, 2
    while m.memory[y["hzw"]]:
        m.frame()


def test_hazards_do_what_their_page_says(small):
    m, y = quiet(small)
    strike(m, y, 1)
    put(m, y, 4, at=100)
    put(m, y, 8, at=100)
    for _ in range(20):
        m.frame()
    assert m.memory[y["cx"] + 4] == 100 > m.memory[y["cx"] + 8]
    while m.memory[y["lane"]] != 1:
        m.frame(logic.DOWN)
    m.frame()
    m.frame(logic.FIRE)
    assert not any(m.memory[y["ist"] + 3 + i] for i in range(3))  # nothing can be sent there
    while m.memory[y["hz"]]:
        t = m.frame()
    for _ in range(10):
        t = m.frame()
    assert m.memory[y["cx"] + 4] < 100 and t.lives == 3

    way = []
    for which in (0, 2):
        m, y = quiet(small)
        if which:
            strike(m, y, which)
        m.frame(logic.FIRE)
        for _ in range(12):
            m.frame()
        way.append(m.memory[y["ix"]])
    assert way[1] < way[0]

    steps = []
    for which in (0, 3):
        m, y = quiet(small)
        if which:
            strike(m, y, which)
        put(m, y, 4, at=150)
        for _ in range(40):
            m.frame()
        steps.append(150 - m.memory[y["cx"] + 4])
    assert steps[0] * 1.3 < steps[1] < steps[0] * 1.7

    m, y = quiet(small)
    before = m.memory[y["left"]], m.memory[y["tospawn"]]
    m.memory[y["hz"]], m.memory[y["hzw"]] = 4, 1
    for _ in range(4):
        m.memory[y["botm"]] = 250
        m.frame()
    assert m.memory[y["left"]] == before[0] + 2 and m.memory[y["tospawn"]] >= before[1] + 1


def test_people_in_a_hurry_bring_half_the_cash(small):
    got = []
    for which in (0, 3):
        m, y = quiet(small)
        if which:
            strike(m, y, which)
        before = [m.memory[y["cash"] + i] for i in range(4)]
        put(m, y, 4 * m.memory[y["lane"]], at=60, kind=2)
        m.frame()
        t = m.frame(logic.FIRE)
        score = t.score
        while t.kills == 0:
            t = m.frame()
        cash = [m.memory[y["cash"] + i] for i in range(4)]
        assert cash[:3] == before[:3]
        got.append((cash[3] - before[3], t.score - score))
    assert got[0][0] == 8 and got[1][0] == 4 and got[0][1] == got[1][1] > 0


def test_the_four_other_hazards_do_what_their_page_says(small):
    mem = lambda m, y, name, i=0: m.memory[y[name] + i]  # noqa: E731
    # one is taken away: the farthest of those nothing flies to, and no life is lost
    m, y = quiet(small)
    for i, at in ((4, 90), (8, 130), (12, 150)):
        put(m, y, i, at=at)
    m.memory[y["ist"] + 9], m.memory[y["ix"] + 9] = 1, 40
    left = mem(m, y, "left")
    strike(m, y, 5)
    assert [mem(m, y, "cst", i) for i in (4, 8, 12)] == [1, 2, 1] and mem(m, y, "left") == left - 1
    for _ in range(200):
        t = m.frame()
        if not mem(m, y, "cst", 8):
            break
    assert not mem(m, y, "cst", 8) and t.lives == 3 and mem(m, y, "left") == left - 1

    # all who are still far away want one thing more, but never more than three
    m, y = quiet(small)
    for i, at, need in ((4, 150, 1), (8, 150, 3), (12, 60, 1)):
        put(m, y, i, at=at, need=need)
    strike(m, y, 6)
    assert [mem(m, y, "cneed", i) for i in (4, 8, 12)] == [2, 3, 1]

    # what comes back stands still, and then goes on
    m, y = quiet(small)
    m.memory[y["ist"] + 3], m.memory[y["ix"] + 3] = 2, 150
    strike(m, y, 7)
    at = mem(m, y, "ix", 3)
    for _ in range(40):
        m.frame()
    assert mem(m, y, "ix", 3) == at
    while mem(m, y, "hz"):
        m.frame()
    for _ in range(5):
        t = m.frame()
    assert mem(m, y, "ix", 3) < at and t.lives == 3

    # who reaches the door on the way out comes in again, and has to be served again
    for which, again in ((0, False), (8, True)):
        m, y = quiet(small)
        if which:
            strike(m, y, which)
        put(m, y, 4, at=160, state=2)
        left = mem(m, y, "left")
        for _ in range(40):
            m.frame()
        assert (mem(m, y, "cst", 4) == 1) == again and mem(m, y, "left") == left + again


def test_words_and_levels_know_the_other_hazards():
    old = LaneSpec(levels=8)
    assert not {h for x in auto_plan(old) for h in x.hazards} & {"lure", "creep", "hold", "return"}
    new, done = change(old, "add more hazards")
    assert done and new.more_hazards and "return" in auto_plan(new)[-1].hazards
    assert change(LaneSpec(hazards=False), "add more hazards")[0].hazards
    assert change(new, "rename hazard 8 to Back Again")[0].extra_hazards[3] == "BACK AGAIN"
    assert "Second Thoughts" in release.manual(new) and "Second Thoughts" not in release.manual(old)
    drawn = LaneSpec(plan=[x.model_dump() for x in auto_plan(old)])  # levels made by hand
    more = drawn.changed({"more_hazards": True})
    assert more.more_hazards and any("lure" in x.hazards for x in more.plan)
    less = more.changed({"more_hazards": False})
    assert less.hazards and not less.more_hazards
    text = """# THE LONG DESK
Customers come in four lanes.
## Hazards
### Blackout
Disables a counter.
### Shop Next Door
A competitor steals a customer.
### Wish List
Scope grows: they want one more.
### Dead Line
The API gives no answer.
### Back Again
A zombie: whoever left comes back.
"""
    spec, notes = from_text(text)
    assert spec.hazard_names[0] == "BLACKOUT" and spec.more_hazards
    assert spec.extra_hazards == ["SHOP NEXT DOOR", "WISH LIST", "DEAD LINE", "BACK AGAIN"]
    assert any("eight hazards" in n for n in notes)


def test_hazards_come_by_themselves_with_a_warning_or_never():
    for on in (True, False):
        spec = LaneSpec(boosts=False, plan=[{"customers": 30, "hazards": ["stop", "slow", "hurry", "crowd"] if on else []}])
        m, y = machine(spec, build(spec))
        warned, seen = 0, set()
        for _ in range(1600):
            m.memory[y["lives"]] = 3
            before = m.memory[y["hz"]]
            m.frame(studio(spec).pilot(m))
            now = m.memory[y["hz"]]
            if now and not before:
                assert m.memory[y["hzw"]] >= 40  # over three seconds before it strikes
                warned += 1
            seen.add(now)
        assert (warned >= 2) == on and (len(seen) > 1) == on
        assert ("What can go wrong" in release.manual(spec)) == on


def test_the_boss_takes_its_hits_and_then_the_level_is_done():
    spec = LaneSpec(plan=[{"customers": 16, "boss": True}])
    m, y = machine(spec, build(spec))
    assert m.memory[y["left"]] == 16 and m.memory[0xD01D] == 0x80
    slot = m.memory[y["bosslot"]]
    assert (m.memory[y["cst"] + slot], m.memory[y["cx"] + slot]) == (5, 138)
    for _ in range(300):
        t = m.frame(studio(spec).pilot(m))
    assert m.memory[y["left"]] < 16 and t.lives == 3
    been = set()
    while t.state == "play":
        m.memory[y["lives"]] = 3
        t = m.frame(studio(spec).pilot(m))
        been.add(m.memory[y["bosslot"]])
        assert sum(m.memory[y["cst"] + i] == 5 for i in range(16)) <= 1
    assert t.state in ("clear", "win") and len(been) > 1 and t.score >= 10_000
    m.frame()
    while t.state != "win":
        t = m.frame()
    assert m.memory[0xD01D] == 0  # nobody else is that wide


def test_a_fresh_start_hits_the_boss_but_never_beats_it():
    spec = LaneSpec(plan=[{"customers": 5, "boss": True}])
    b = build(spec)
    for left, then in ((5, 4), (1, 1)):
        m, y = machine(spec, b)
        for i in range(12):
            m.memory[y["ist"] + i] = 0
        m.memory[y["left"]] = left
        catch(m, y, 3)
        assert m.memory[y["left"]] == then


def test_words_for_hazards_and_the_boss():
    spec, notes = from_text(LONG)
    assert spec.hazard_names == ["BLACKOUT", "WET FLOOR", "RUSH HOUR", "COACH TRIP"] and spec.hazards
    for text, field, value in (
        ("remove the boss", "boss", False),
        ("no hazards", "hazards", False),
        ("call the boss Old Till", "boss_name", "OLD TILL"),
    ):
        new, done = change(spec, text)
        assert getattr(new, field) == value and done, text
    assert not any(x.hazards for x in change(spec, "no hazards")[0].plan)
    assert change(LaneSpec(), "add a boss")[0].boss
    assert change(spec, "rename hazard 3 to Sale Day")[0].hazard_names[2] == "SALE DAY"
    boss = change(LaneSpec(**{**EXAMPLE, "plan": EXAMPLE["plan"][:3]}), "add a boss")[0].plan
    assert [x.boss for x in boss] == [False, False, True]


# ------------------------------------------------------------------ bonus rounds and backdrops
@pytest.mark.parametrize("kind", ["catch", "hit", "find", "order"])
def test_a_bonus_round_gives_points_and_takes_nothing(kind):
    spec = LaneSpec(boosts=False, plan=[{"customers": 3, "bonus": kind, "bonus_name": "COIN RAIN"}, {}])
    b = build(spec)
    for play in (True, False):
        m, y = machine(spec, b)
        while (t := m.frame(studio(spec).pilot(m))).state != "bonus":
            pass
        before, lives, combo = t.score, t.lives, m.memory[y["combo"]]
        row = bytes(m.memory[0x400 + 80 : 0x400 + 120])
        while (t := m.frame(studio(spec).pilot(m) if play else 0)).state == "bonus":
            pass
        assert t.state == "bonus end" and m.memory[0xD01D] == 0 and bytes(m.memory[0x400 + 80 : 0x400 + 120]) != row
        assert (t.lives, m.memory[y["combo"]], m.memory[y["lost"]]) == (lives, combo, 0)
        got = m.memory[y["bngot"]]
        each, most = (1000, 10) if kind == "find" else (500, 20)
        assert t.score - before == each * got and (got == most if play else got < 12 and (kind == "catch" or not got))
        while (t := m.frame()).state != "ready":
            pass
        assert t.level == 2 and m.memory[y["bonus"]] == 0


def test_run_stop_works_in_a_bonus_round():
    spec = LaneSpec(plan=[{"customers": 3, "bonus": "hit"}, {}])
    m, y = machine(spec, build(spec))
    while m.frame(studio(spec).pilot(m)).state != "bonus" or m.memory[y["timer"]]:
        pass
    m.stop_key = True
    assert m.frame().state == "pause"
    m.stop_key = False
    m.frame()
    assert m.frame(logic.FIRE).state == "bonus"


def test_each_level_has_its_own_backdrop():
    spec = LaneSpec(**EXAMPLE)
    scenes = [x["scene"] for x in service_lanes.levels(spec)]
    assert scenes == ["garage", "shop", "agency", "tower", "cloud", "factory", "brain", "storm"]
    assert len(set(service_lanes.scenes().values())) == 9 and all(len(x) == 128 for x in service_lanes.scenes().values())
    m, y = machine(spec, build(spec))
    at = y["backdrop"]
    assert at == 0x2000 + 109 * 8 and bytes(m.memory[at : at + 128]) == service_lanes.scenes()["garage"]
    m = logic.Machine(*assemble(service_lanes.generate(spec, first=6)))
    m.frame()
    m.frame(logic.FIRE)
    m.frame()
    assert bytes(m.memory[at : at + 128]) == service_lanes.scenes()["brain"]
    assert service_lanes.levels(LaneSpec(plan=[{"name": "CLOUD", "scene": "kitchen"}]))[0]["scene"] == "kitchen"


def test_words_for_bonus_rounds():
    spec, notes = from_text(LONG)
    assert [(x.bonus, x.bonus_name) for x in spec.plan] == [("catch", "COIN RAIN"), ("none", "")]
    assert any("COIN RAIN (things to catch)" in n for n in notes)
    assert not from_text(ASK + ", no bonus rounds")[0].bonus
    off, done = change(LaneSpec(**EXAMPLE), "remove the bonus rounds")
    assert done and all(x.bonus == "none" for x in off.plan)
    on = change(off, "add bonus rounds")[0].plan
    assert any(x.bonus != "none" for x in on) and on[-1].bonus == "none"


# ------------------------------------------------------------------ the logo
def test_a_logo_becomes_blocks_of_one_color():
    img = Image.new("RGBA", (400, 200), (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle((50, 50, 349, 149), fill=(255, 255, 255, 255))
    got = picture.convert(png(img))
    assert (got.wide, got.ground) == (picture.WIDE, 0) and set(got.colors) <= {0, 1} and 1 in got.colors
    assert picture.read(got.text()) == got
    paper = Image.new("RGB", (300, 300), "white")
    ImageDraw.Draw(paper).ellipse((20, 20, 279, 279), fill=(0, 0, 160))
    dark, light = picture.convert(png(paper)), picture.convert(png(paper), white=True)
    assert dark.shapes[0] == bytes(8) and (dark.ground, light.ground) == (0, 1)  # the paper around it is gone
    assert len(set(picture.convert(noise()).shapes)) <= picture.SHAPES


def test_bad_pictures_are_refused():
    good = picture.convert(noise(80, 40)).text()
    for data in (b"", b"not a picture", b"<svg/>", png(Image.new("RGBA", (9, 9))), b"0" * (picture.MOST_BYTES + 1)):
        with pytest.raises(ValueError):
            picture.convert(data)
    for text in ("x", good[:-8], good[4:], "A" * (picture.MOST_TEXT + 1)):
        with pytest.raises(ValidationError):
            LaneSpec(logo=text)


def test_logo_title_and_power_ups_take_turns():
    spec = LaneSpec(**EXAMPLE)
    b = build(spec)
    m, y = logic.Machine(b.prg, b.symbols), b.symbols
    seen = []
    while len(seen) < 6:
        m.frame()
        here = ("demo" if m.memory[y["demo"]] else m.memory[y["page"]], m.memory[0xD018] & 0x0F)
        if not seen or seen[-1] != here:
            seen.append(here)
    assert seen == [(2, 12), (0, 8), (3, 8), (1, 8), ("demo", 8), (2, 12)]
    while m.memory[y["page"]] != 2:
        m.frame()
    m.frame(logic.FIRE)  # starts from any page, with the letters of the game
    assert m.frame().state == "ready" and m.memory[0xD018] & 0x0F == 8


def test_words_for_power_ups():
    spec, notes = from_text(LONG)
    assert spec.boost_names == ["GOLDEN HOUR", "SLOW MOTION", "FIRST AID", "TILL ROBOT", "UMBRELLA"]
    assert any("Left out: Free Parking" in n for n in notes)
    assert not from_text(ASK + ", no power-ups")[0].boosts
    off, said = change(spec, "remove the power-ups")
    assert not off.boosts and said
    assert change(off, "add power-ups")[0].boosts
    assert change(spec, "rename power-up 2 to Coffee Break")[0].boost_names[1] == "COFFEE BREAK"
    assert not change(LaneSpec(**EXAMPLE), "remove the logo")[0].logo


# ------------------------------------------------------------------ in the app
@pytest.fixture
def web(app_client):
    with app_client(GAME_STUDIO_ENABLED=True, APP_PASSWORD_HASH="") as c:
        yield c


def test_a_lane_game_goes_through_the_studio(web):
    r = web.post("/api/gamestudio/games", json={"text": LONG})
    assert r.status_code == 200, r.text
    g = r.json()
    at = f"/api/gamestudio/games/{g['id']}"
    assert g["spec"]["genre"] == "service-lanes" and g["engine"]["id"] == "c64-service-lanes" and len(g["levels"]) == 2
    g = web.post(f"{at}/change", json={"text": "make it easier"}).json()
    assert g["understood"] and g["spec"]["difficulty"] == "easy"
    g = web.put(f"{at}/design", json={"guest": "buyer", "plan": g["plan"][:1]}).json()
    assert (g["spec"]["guest"], g["spec"]["levels"]) == ("BUYER", 1)
    assert web.put(f"{at}/design", json={"genre": "space-shooter"}).status_code >= 400
    assert web.post(f"{at}/try", json={"level": 1}).status_code == 200
    web.post(f"{at}/approve-design", json={"version": g["version"]})
    g = web.post(f"{at}/builds").json()
    b = g["builds"][0]
    assert b["ok"] and b["provenance"]["engine"]["id"] == "c64-service-lanes"
    g = web.post(f"{at}/builds/{b['id']}/test/logic").json()
    assert g["builds"][0]["tests"]["logic"]["ok"]
    g = web.post(f"{at}/builds/{b['id']}/package", json={"version": "0.1.0"}).json()
    assert g["builds"][0]["packages"][0]["draft"]
    r = web.post("/api/gamestudio/games", json={"text": "a business simulation"})
    assert r.status_code >= 400 and "lane games" in r.text


def test_a_logo_goes_through_the_studio(web):
    g = web.post("/api/gamestudio/games", json={"text": ASK}).json()
    at = f"/api/gamestudio/games/{g['id']}"
    assert web.get(f"{at}/logo.png").status_code >= 400
    r = web.post(f"{at}/logo", content=noise(80, 40))
    assert r.status_code == 200, r.text
    g = r.json()
    assert g["version"] == 2 and g["versions"][0]["changes"] == ["A new logo"]
    assert web.get(f"{at}/logo.png").content[:4] == b"\x89PNG"
    assert web.post(f"{at}/logo", content=b"nothing").status_code >= 400
    assert web.post(f"{at}/logo", content=b"0" * (picture.MOST_BYTES + 1)).status_code == 413
    web.post(f"{at}/approve-design", json={"version": 2})
    b = web.post(f"{at}/builds").json()["builds"][0]
    assert b["ok"] and "Logo" in [a["what"] for a in b["provenance"]["assets"]]
    g = web.put(f"{at}/design", json={"logo": ""}).json()
    assert g["versions"][0]["changes"] == ["The logo was taken out"]
    shooter = web.post("/api/gamestudio/games", json={"text": "a space shooter"}).json()
    r = web.post(f"/api/gamestudio/games/{shooter['id']}/logo", content=noise(80, 40))
    assert r.status_code >= 400 and "logo" in r.text


def test_the_finished_examples_open_ready_to_play(web):
    said = web.get("/api/gamestudio").json()["examples"]
    assert {"id": "c64-service-lanes", "engine": "c64-service-lanes", "studio": "arcade", "title": "CRM: THE GAME"} in said
    assert len(said) == sum(len(e.examples) for e in engines.ENGINES.values()) > len(engines.ENGINES)  # some have two
    for x in said:
        r = web.post(f"/api/gamestudio/examples/{x['id']}")
        assert r.status_code == 200, r.text
        g = r.json()
        assert g["spec"]["title"] == x["title"] and g["builds"][0]["ok"] and g["approved"] == 1 and not g["builds"][0]["approved"]
    assert g["id"] == web.post(f"/api/gamestudio/examples/{x['id']}").json()["id"]  # no second copy
    web.put(f"/api/gamestudio/games/{g['id']}/design", json={"lives": 7})
    assert g["id"] != web.post(f"/api/gamestudio/examples/{x['id']}").json()["id"]  # but never over a person's changes
    assert web.post("/api/gamestudio/examples/nothing").status_code >= 400


def test_trying_a_level_begins_there():
    spec = LaneSpec(**EXAMPLE)
    prg, symbols = assemble(service_lanes.generate(spec, first=2))
    m = logic.Machine(prg, symbols)
    m.frame()
    m.frame(logic.FIRE)
    assert m.frame().level == 3


# ------------------------------------------------------------------ pictures, colors, tunes and copies
@pytest.mark.parametrize("engine", list(engines.ENGINES))
def test_a_person_draws_a_picture_again(web, engine):
    g = web.post(f"/api/gamestudio/examples/{engine}").json()
    at = f"/api/gamestudio/games/{g['id']}"
    d = web.get(f"{at}/drawings").json()
    assert len(d["palette"]) == 16 and all(x["rows"] == x["original"] for x in d["pictures"])
    known = {x["id"] for x in d["colors"]}
    assert all(x["color"] in known and (x.get("below") or x["id"]) in {p["id"] for p in d["pictures"]} for x in d["pictures"])
    pic, own = d["pictures"][0], next(x for x in d["colors"] if x["id"] == d["pictures"][0]["color"])
    square = "/".join("2" * len(r) for r in pic["rows"])
    other = d["pictures"][1]
    sent = {"sprites": {pic["id"]: square, other["id"]: "/".join(other["original"])}, "colors": {own["id"]: 5}}
    r = web.put(f"{at}/design", json=sent)
    assert r.status_code == 200, r.text
    new = r.json()
    assert new["spec"]["sprites"] == {pic["id"]: square} and new["version"] == 2  # what is like the original is not kept
    assert any(pic["id"] in c for c in new["versions"][-1]["changes"] + new["versions"][0]["changes"])
    kind = engines.ENGINES[engine]
    before, after = (assemble(kind.generate(engines.load(x["spec"])), kind)[0] for x in (g, new))
    assert before != after and bytes([0xAA] * 3) * 3 in after
    assert release.cover(engines.load(g["spec"])) != release.cover(engines.load(new["spec"]))
    again = web.get(f"{at}/drawings").json()
    assert again["pictures"][0]["rows"] == square.split("/")
    assert next(x for x in again["colors"] if x["id"] == own["id"])["color"] == 5
    for bad in (
        {"sprites": {"nobody": square}},
        {"sprites": {pic["id"]: square[:-1]}},
        {"sprites": {pic["id"]: square.replace("2", "9")}},
        {"colors": {own["id"]: 16}},
        {"colors": {"nothing": 1}},
    ):
        assert web.put(f"{at}/design", json=bad).status_code >= 400, bad
    b = build(engines.load(new["spec"]))
    m = logic.Machine(b.prg, b.symbols)
    for _ in range(5):
        t = m.frame()
    assert t.state == "title"


def test_a_tune_can_be_heard_before_it_is_chosen(web):
    a = web.get("/api/gamestudio/tunes", params={"seed": 4, "mood": "calm"}).json()
    b = web.get("/api/gamestudio/tunes", params={"seed": 5, "mood": "calm"}).json()
    assert a["game"] == b["title"] != a["title"]  # as the engines number them
    assert len(a["title"]["lead"]) == len(a["title"]["bass"]) == 128 and a["title"]["step"] == 0.18
    assert any(a["title"]["lead"]) and max(a["title"]["lead"]) < 4000
    assert web.get("/api/gamestudio/tunes", params={"seed": -1}).status_code == 422
    assert web.get("/api/gamestudio/tunes", params={"seed": 1, "mood": "loud"}).status_code == 422


def test_a_copy_begins_with_the_same_design_and_nothing_else(web):
    g = web.post("/api/gamestudio/examples/c64-service-lanes").json()
    r = web.post(f"/api/gamestudio/games/{g['id']}/copy")
    assert r.status_code == 200, r.text
    c = r.json()
    assert c["id"] != g["id"] and c["spec"] == g["spec"] | {"title": "CRM: THE GAME 2"}
    assert (c["version"], c["approved"], c["builds"]) == (1, None, [])
    assert web.post(f"/api/gamestudio/games/{c['id']}/copy").json()["spec"]["title"] == "CRM: THE GAME 3"
    web.put(f"/api/gamestudio/games/{c['id']}/design", json={"title": "SECOND SHOP"})
    assert web.get(f"/api/gamestudio/games/{g['id']}").json()["spec"]["title"] == "CRM: THE GAME"
    assert web.post("/api/gamestudio/examples/c64-service-lanes").json()["id"] == g["id"]  # a copy is not the example
    assert web.post("/api/gamestudio/games/000000000000/copy").status_code == 400


def test_a_template_keeps_the_game_and_loses_the_brand(web):
    g = web.post("/api/gamestudio/examples/c64-service-lanes").json()
    t = web.post(f"/api/gamestudio/games/{g['id']}/copy", json={"template": True}).json()
    old, new = g["spec"], t["spec"]
    assert new["title"] == "MY GAME" and new["logo"] == "" and t["id"] != g["id"]
    assert [x["who"] for x in new["plan"]] == [x["who"] for x in old["plan"]] and new["sprites"] == old["sprites"]
    text = json.dumps({k: v for k, v in new.items() if k != "sprites"}).upper()
    assert not any(brand in text for brand in ("CRM", "ELEVAIT", "FOUNDER", "ENGAGE"))
    assert web.get(f"/api/gamestudio/games/{g['id']}").json()["spec"] == old
    assert build(engines.load(new)).prg
