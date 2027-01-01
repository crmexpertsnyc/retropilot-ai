"""The design of a lane game: counters, guests who come closer, things to hand over and answers to catch.

``from_text`` reads one sentence, and also a long description with headings: levels, lanes, guests, title. What the engine
can't do is said in the remarks, never left out silently. No AI is needed.
"""

from __future__ import annotations

import re
import zlib
from functools import cache
from math import ceil
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ... import assets, picture
from ...spec import (
    _ABOUT,
    _LEVEL,
    _N,
    _NUM,
    MOOD_WORDS,
    OTHER_PLATFORMS,
    PALETTE_WORDS,
    SKILL,
    Difficulty,
    Mood,
    Palette,
    Unsupported,
    Wishes,
    _by_word,
    _clauses,
    _number,
    _which,
)
from ..common.words import fits, level_names, plain, sections_of, title_of

GENRE = "service-lanes"
Kind = Literal["easy", "hurried", "demanding", "vip", "prospect", "loyal", "ghost", "creeper", "dodger"]
KINDS: tuple[Kind, ...] = ("easy", "hurried", "demanding", "vip", "prospect", "loyal", "ghost", "creeper", "dodger")
BASE, MORE = KINDS[:4], KINDS[4:]  # who comes in every game, and who comes only when it is asked for
WORDS = r"\blanes?\b|\bcounters?\b|\bserv(?:e|es|ed|ing|ice)\b|\bcustomers?\b|\bguests?\b|\bwaiters?\b|\bbartenders?\b|\bcafe\b"
WORDS += r"|\bbar\b|\bdiner\b|\brestaurant\b|\bbakery\b|\bpizzeria\b|\bshop\b|\bpatrons?\b"
LANES, MIX, MAX_LEVELS = 4, 8, 12
Hazard = Literal["stop", "slow", "hurry", "crowd", "lure", "creep", "hold", "return"]
Bonus = Literal["none", "catch", "hit", "find", "order"]
BONUSES: tuple[Bonus, ...] = ("none", "catch", "hit", "find", "order")
Scene = Literal["auto", "garage", "shop", "kitchen", "agency", "tower", "cloud", "factory", "brain", "storm"]
HAZARDS: tuple[Hazard, ...] = ("stop", "slow", "hurry", "crowd", "lure", "creep", "hold", "return")
MORE_HAZARDS = HAZARDS[4:]  # only when they are asked for


class LaneLevel(BaseModel):
    """Times are in pictures (1/50 second) of a game of normal difficulty."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field("", max_length=24, description="shown before the level, for example GRAND OPENING")
    lanes: int = Field(LANES, ge=2, le=LANES, description="open counters")
    speed: int = Field(100, ge=40, le=220, description="percent, on top of the game's customer speed")
    customers: int = Field(12, ge=3, le=60, description="with a boss: how many hits it takes")
    gap: int = Field(100, ge=15, le=250, description="between two customers")
    who: list[Kind] = Field(
        ["easy"], min_length=1, max_length=MIX, description="drawn by lot; repeat a kind to see it more often"
    )

    hazards: list[Hazard] = Field(
        [],
        max_length=4,
        description="drawn by lot, one at a time: a counter stands still; slow things; people hurry; two more people; lure: one "
        "is taken away; creep: all want one thing more; hold: nothing comes back; return: who leaves comes back",
    )
    boss: bool = Field(False, description="a big machine that goes from lane to lane and has to be hit")

    scene: Scene = Field("auto", description="the backdrop; auto: one that fits the name")
    bonus: Bonus = Field("none", description="a bonus round after this level: catch 20 things; hit 20 targets; "
        "find: hit the one of four who is not like the others; order: remember which counters lit up")
    bonus_name: str = Field("", max_length=24)

    @field_validator("name", "bonus_name")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @model_validator(mode="after")
    def _length(self) -> LaneLevel:
        if self.customers * self.gap > 9000:
            raise ValueError("customers may come for at most 3 minutes; use fewer customers or a shorter gap")
        return self


def _texts(size: int, count: int, default: list[str], about: str) -> Any:
    return Field(default, min_length=count, max_length=count, description=f"{about}; at most {size} letters each")


ART = Path(__file__).with_name("art.txt")
COLORS = ("dark", "skin", "player", *KINDS, "give", "get", "boss")


class LaneSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("RUSH HOUR", min_length=1, max_length=21)
    tagline: str = Field("SERVE THEM ALL", max_length=32)
    presents: str = Field("", max_length=38, description="a line above the title")
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["service-lanes"] = GENRE
    use: Literal["personal", "commercial"] = "personal"
    difficulty: Difficulty = "normal"
    levels: int = Field(5, ge=1, le=MAX_LEVELS)
    lives: int = Field(3, ge=1, le=9)
    customers_per_level: int = Field(12, ge=4, le=40)
    customer_speed: int = Field(100, ge=40, le=250, description="percent")
    throw_speed: int = Field(100, ge=60, le=160, description="percent")
    extra_life: bool = True
    palette: Palette = "ocean"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "heroic"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    guest: str = Field("CUSTOMER", min_length=1, max_length=10, description="what one of the people is called")
    gives: str = Field("PACKAGE", min_length=1, max_length=10, description="what the player sends down a lane")
    gets: str = Field("PAYMENT", min_length=1, max_length=10, description="what comes back and must be caught")
    level_word: str = Field("DAY", min_length=1, max_length=8, description="what a level is called")
    lane_names: list[str] = _texts(12, 4, ["COUNTER 1", "COUNTER 2", "COUNTER 3", "COUNTER 4"], "from top to bottom")
    guest_names: list[str] = _texts(10, 4, ["REGULAR", "HURRIED", "HUNGRY", "VIP"], "slow; fast; wants several things; rare")
    more_guests: bool = Field(False, description="five more kinds of people, with ways of their own")
    extra_names: list[str] = _texts(
        10,
        5,
        ["IMPULSE", "FAITHFUL", "GHOST", "PICKY", "LATE PAYER"],
        "more kinds: fast and may walk away; comes back a second time; hard to see; wants three things; pays only at the door",
    )
    ranks: list[str] = _texts(
        18, 6, ["BEGINNER", "HELPER", "ASSISTANT", "EXPERT", "MANAGER", "LEGEND"], "shown at the end, lowest first"
    )
    win_lines: list[str] = Field(["WELL DONE!", "EVERYBODY WAS SERVED"], min_length=1, max_length=4)
    end_lines: list[str] = Field([], max_length=2, description="shown under the result of a game")
    boosts: bool = Field(True, description="power-ups to catch")
    boost_names: list[str] = _texts(
        18,
        5,
        ["JACKPOT", "SLOW MOTION", "FIRST AID", "HELPER", "SAFETY NET"],
        "power-ups: double points; everybody slows down; satisfaction back to 100 and everybody steps back; "
        "catches what comes back; the next mistake is free",
    )
    hazards: bool = Field(True, description="things that go wrong for a short time, announced first")
    hazard_names: list[str] = _texts(
        20,
        4,
        ["POWER CUT", "WET FLOOR", "RUSH HOUR", "TOUR BUS"],
        "hazards: a counter stands still; what the player sends is slow; everybody hurries; two more people come",
    )
    more_hazards: bool = Field(False, description="four more things that go wrong")
    extra_hazards: list[str] = _texts(
        20,
        4,
        ["SHOP NEXT DOOR", "BIG APPETITE", "LONG QUEUE", "SECOND THOUGHTS"],
        "more hazards: one of the people is taken away; all want one thing more; nothing comes back for a while; "
        "whoever leaves comes back",
    )
    bonus: bool = Field(True, description="bonus rounds between levels, with nothing to lose")
    endless: bool = Field(False, description="after the last level is won, play can go on and on, faster every round")
    two_players: bool = Field(True, description="on the title, one can choose two players who take turns with one joystick")
    demo: bool = Field(True, description="the game plays by itself between the title pages")
    boss: bool = Field(False, description="the last level is against a big machine")
    boss_name: str = Field("THE BROKEN MACHINE", min_length=1, max_length=18)
    boss_tricks: bool = Field(False, description="each time the boss goes to another lane it leaves a problem behind")
    trick_names: list[str] = _texts(
        18,
        3,
        ["COPY MACHINE", "MIX-UP", "OPEN BILL"],
        "what the boss leaves behind: one more of the people; all who come turn into another kind; something to catch",
    )
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    logo: str = Field("", max_length=picture.MOST_TEXT, description="a picture made by the studio from an image file")
    logo_line: str = Field("", max_length=38, description="under the logo")
    plan: list[LaneLevel] = Field([], max_length=MAX_LEVELS, description="levels made by hand; empty: from the numbers above")

    @field_validator("title", "tagline", "presents", "author", "guest", "gives", "gets", "level_word", "logo_line", "boss_name")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("sprites")
    @classmethod
    def _drawn(cls, v: dict[str, str]) -> dict[str, str]:
        return assets.check_own(ART, None, v)

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors(COLORS, v)

    @field_validator("title", "guest", "gives", "gets", "level_word", "boss_name")
    @classmethod
    def _some(cls, v: str) -> str:
        if not v:
            raise ValueError("this needs letters or digits")
        return v

    @field_validator(
        *("lane_names", "guest_names", "extra_names", "ranks", "win_lines", "end_lines"),
        *("boost_names", "hazard_names", "extra_hazards", "trick_names"),
    )
    @classmethod
    def _list(cls, v: list[str], info: Any) -> list[str]:
        size = {"lane_names": 12, "guest_names": 10, "extra_names": 10, "ranks": 18, "boost_names": 18, "hazard_names": 20}
        size |= {"extra_hazards": 20, "trick_names": 18}
        most = size.get(info.field_name, 38)
        v = [" ".join(assets.clean(x).split()) for x in v]
        if any(len(x) > most for x in v):
            raise ValueError(f"at most {most} letters each")
        if info.field_name in size and not all(v):
            raise ValueError("each one needs letters or digits")
        return v

    @field_validator("logo")
    @classmethod
    def _logo(cls, v: str) -> str:
        if v:
            picture.read(v)
        return v

    @field_validator("formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _planned(self) -> LaneSpec:
        if self.plan:
            self.levels = len(self.plan)
            self.hazards = any(x.hazards for x in self.plan)
            self.more_hazards = any(h in MORE_HAZARDS for x in self.plan for h in x.hazards)
            self.boss = any(x.boss for x in self.plan)
            self.more_guests = any(k in MORE for x in self.plan for k in x.who)
            self.bonus = any(x.bonus != "none" for x in self.plan[:-1])
        return self

    def changed(self, fields: dict[str, Any]) -> LaneSpec:
        """With other values. Levels made by hand are kept: a new number of levels or customers is worked into them."""
        old = self.model_dump()
        v = {**old, **fields}
        if not self.plan or v["plan"] != old["plan"]:
            return LaneSpec(**v)
        LaneSpec(**{**v, "plan": []})  # checks the numbers first
        plan = v["plan"]
        if v["levels"] != self.levels:
            more = auto_plan(LaneSpec(**{**v, "plan": []}))
            plan = plan[: v["levels"]] + [x.model_dump() for x in more[len(plan) :]]
        if v["hazards"] != self.hazards:
            more = auto_plan(LaneSpec(**{**v, "plan": [], "levels": len(plan), "hazards": True}))
            for x, y in zip(plan, more, strict=True):
                x["hazards"] = list(y.hazards) if v["hazards"] else []
            if v["hazards"] and not any(x["hazards"] for x in plan):
                plan[-1]["hazards"] = ["slow"]
        elif v["hazards"] and v["more_hazards"] != self.more_hazards:
            more = auto_plan(LaneSpec(**{**v, "plan": [], "levels": len(plan)}))
            for x, y in zip(plan, more, strict=True):
                x["hazards"] = list(y.hazards) if v["more_hazards"] else [h for h in x["hazards"] if h not in MORE_HAZARDS]
        if v["bonus"] != self.bonus:
            for i, x in enumerate(plan):
                on = v["bonus"] and (i % 2 or len(plan) < 3) and i < len(plan) - 1
                x["bonus"], x["bonus_name"] = ROUNDS[i // 2 % 2] if on else ("none", "")
        if v["more_guests"] != self.more_guests:
            for i, x in enumerate(plan):
                base = [k for k in x["who"] if k in BASE] or ["easy"]
                x["who"] = with_more(base, i, len(plan)) if v["more_guests"] else base
        if v["boss"] != self.boss:
            for x in plan:
                x["boss"] = False
            if v["boss"]:
                plan[-1] |= {"boss": True, "customers": BOSS_HITS, "gap": max(plan[-1]["gap"], 90)}
        if v["customers_per_level"] != self.customers_per_level:
            by = v["customers_per_level"] / self.customers_per_level
            for x in plan:
                x["customers"] = max(3, min(60, 9000 // x["gap"], round(x["customers"] * by)))
        return LaneSpec(**{**v, "plan": plan})


BOSS_HITS = 16
ROUNDS = (("catch", "QUICK HANDS"), ("hit", "BIG CLEANUP"))
SCENE_WORDS = (
    ("brain", r"\bAI\b|\bROBOTS?\b|\bBRAIN|\bFUTURE|\bINTELLIGEN"),
    ("storm", r"\bSTORM|\bAPOCALYPSE|\bDISASTER|\bCRISIS|\bCHAOS"),
    ("cloud", r"\bCLOUD|\bSERVER|\bINTERNET|\bONLINE"),
    ("factory", r"\bFACTORY|\bAUTOMAT|\bMACHINE|\bINDUSTR"),
    ("tower", r"\bCORPORATE|\bCITY|\bTOWER|\bDOWNTOWN|\bENTERPRISE"),
    ("agency", r"\bAGENCY|\bOFFICE|\bSTUDIO"),
    ("garage", r"\bGARAGE|\bWORKSHOP|\bSTARTUP"),
    ("kitchen", r"\bKITCHEN|\bDINER|\bLUNCH|\bDINNER|\bBREAKFAST|\bRESTAURANT|\bGRILL|\bSOUP"),
    ("shop", r"\bSHOP|\bSTORE|\bMARKET|\bSMALL BUSINESS|\bSALE"),
)


def scene_of(spec: LaneSpec, level: LaneLevel, i: int) -> str:
    """The backdrop of a level: the chosen one, else one that fits its name, else another one each time."""
    if level.scene != "auto":
        return level.scene
    if x := next((n for n, p in SCENE_WORDS if re.search(p, level.name)), None):
        return x
    food = re.search(SCENE_WORDS[7][1], " ".join(spec.lane_names))
    turns = (("kitchen",) if food else ("shop", "agency", "garage")) + ("tower", "factory", "cloud", "brain", "storm")
    return turns[i % len(turns)]


def with_more(who: list[Kind], i: int, count: int) -> list[Kind]:
    """Some of the other kinds among those of a level: none in the first one, then a new one in turn, later three at once."""
    if not i and count > 1:
        return list(who)
    first = max(0, i - 1)
    some = [MORE[(first + n) % len(MORE)] for n in range(1 if count > 1 and i < 2 else 2 if i < 5 else 3)]
    full = [who[n % len(who)] for n in range(MIX)]
    return [*full[: MIX - len(some)], *some]


def auto_plan(spec: LaneSpec) -> list[LaneLevel]:
    """The levels as the numbers of the design give them: more people, faster, and harder ones every time."""
    e, h, d, v = BASE
    mixes: list[list[Kind]] = [
        [e],
        [e, e, e, h],
        [e, e, h, e, d, e, h, v],
        [e, e, h, d, e, h, d, v],
        [e, h, d, h, e, h, d, v],
        [h, d, h, d, e, h, d, v],
    ]
    pool, most = (HAZARDS, 4) if spec.more_hazards else (HAZARDS[:4], 3)
    out = []
    for i in range(spec.levels):
        t = i / max(spec.levels - 1, 1)
        boss = spec.boss and i == spec.levels - 1
        out.append(
            LaneLevel(
                speed=round(80 + 75 * t),
                customers=BOSS_HITS if boss else min(60, spec.customers_per_level + 2 * i),
                gap=max(90, round(125 - 63 * t)) if boss else round(125 - 63 * t),
                who=with_more(mixes[ceil(t * 5)], i, spec.levels) if spec.more_guests else mixes[ceil(t * 5)],
                hazards=pool[: ceil(t * len(pool))][-most:] if spec.hazards else [],
                boss=boss,
                **dict(zip(("bonus", "bonus_name"), ROUNDS[i // 2 % 2], strict=True))
                if spec.bonus and i % 2 and i < spec.levels - 1
                else {},
            )
        )
    return out


# ------------------------------------------------------------------ words
OFFICE = {
    "guest": "CUSTOMER",
    "gives": "PACKAGE",
    "gets": "CONTRACT",
    "level_word": "QUARTER",
    "title": "OFFICE RUSH",
    "tagline": "SURVIVE THE QUARTER",
    "lane_names": ["SALES", "SUPPORT", "SUCCESS", "BILLING"],
    "guest_names": ["NEW LEAD", "ANGRY", "ENTERPRISE", "VIP"],
    "extra_names": ["PROSPECT", "LOYAL", "GHOST", "CREEPER", "DODGER"],
    "ranks": ["INTERN", "SALES ASSOCIATE", "ACCOUNT MANAGER", "BUSINESS OWNER", "CEO", "BUSINESS LEGEND"],
    "win_lines": ["CONGRATULATIONS!", "YOU SAVED THE BUSINESS."],
}
FOOD = {
    "guest": "GUEST",
    "gives": "PLATE",
    "gets": "TIP",
    "level_word": "DAY",
    "title": "LUNCH RUSH",
    "tagline": "HOT PLATES, HUNGRY GUESTS",
    "lane_names": ["GRILL", "SOUPS", "DESSERTS", "DRINKS"],
    "guest_names": ["REGULAR", "HURRIED", "HUNGRY", "CRITIC"],
    "extra_names": ["PASSER BY", "OLD FRIEND", "SHY", "GOURMET", "LATE PAYER"],
    "ranks": ["DISHWASHER", "WAITER", "COOK", "HEAD WAITER", "CHEF", "KITCHEN LEGEND"],
    "win_lines": ["WELL DONE!", "NOBODY WENT HOME HUNGRY"],
}
SHOP = {
    "guest": "SHOPPER",
    "gives": "PARCEL",
    "gets": "PAYMENT",
    "level_word": "DAY",
    "title": "SHOP RUSH",
    "tagline": "THE SALE STARTS NOW",
    "lane_names": ["TOYS", "BOOKS", "MUSIC", "GARDEN"],
    "guest_names": ["REGULAR", "HURRIED", "BIG BUYER", "VIP"],
    "ranks": ["TRAINEE", "CASHIER", "SALES CLERK", "TEAM LEADER", "SHOP OWNER", "SHOP LEGEND"],
    "win_lines": ["WELL DONE!", "EVERYTHING IS SOLD"],
}
THEMES = (
    (
        FOOD,
        r"\b(food|restaurant|diner|cafe|bar|bartender|waiter|pizza|pizzeria|burgers?|kitchen|bakery|coffee|drinks?|soup|cooks?)\b",
    ),
    (OFFICE, r"\b(business|office|crm|company|corporate|sales|support|contracts?|clients?)\b"),
    (SHOP, r"\b(shop|store|market|shoppers?|supermarket)\b"),
)
NOT_YET = (
    (r"leader.?boards?", "online leaderboards"),
    (r"\bshar(e|ing|eable)\b.{0,40}\b(score|social|linkedin|facebook)|social shar", "sharing scores"),
    (
        r"browser (edition|version)|\bpwa\b|web version|phaser",
        "a separate web version (the C64 game itself plays in the browser)",
    ),
    (r"co-?op\b|multiplayer|split.?screen|at the same time", "two players at the same time (they take turns)"),
)


ENDLESS = r"endless(?: play| mode)?|survival mode|without end"
_PEOPLE = r"(?:people|customers|guests|visitors|clients)"


def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    return len({m.lower().rstrip("s") for m in re.findall(WORDS, text, re.I)})


def _kinds(sections: list[tuple[int, str, str]]) -> tuple[dict[int, str], list[str]]:
    """Names for the kinds from a part about customers, and the ones there is no room for."""
    at = next(
        (i for i, s in enumerate(sections) if re.search(r"\b(customer|guest|client|visitor|patron)s?\b.*\btypes?\b", s[1], re.I)),
        None,
    )
    if at is None:
        return {}, []
    names: dict[int, str] = {}
    left = []
    tests = (
        (8, r"\bpays? (?:very )?late|\blate pay|\bdodg"),
        (7, r"\bmore and more|\bkeeps (?:asking|wanting)|\bthree (?:things|packages|plates)"),
        (6, r"\bdisappears? and|\bghost|\binvisible|\bhard to see"),
        (5, r"\brenewals?\b|\breturning\b|\bcomes? back (?:again|later|with)|\bloyal"),
        (4, r"\b(?:may|might|can) (?:vanish|leave|walk away)|\bvanish"),
        (3, r"\brare\b|\bvip\b|extremely valuable"),
        (2, r"\bmultiple\b|\bseveral\b|\blarger\b"),
        (1, r"\bquick|\brapid|\bfast|\burgent"),
        (0, r"\bslow|\bcommon\b"),
    )
    for depth, head, body in sections[at + 1 :]:
        if depth <= sections[at][0]:
            break
        name = fits(re.sub(r"(?i)^the |\bcustomers?$|\bguests?$", "", head).strip(), 10)
        kind = next((k for k, pattern in tests if re.search(pattern, f"{head} {body}", re.I)), None)
        if name and kind is not None and kind not in names:
            names[kind] = name
        else:
            left.append(re.sub(r"(?i)^the ", "", head))
    return names, left


BOOST_WORDS = (
    r"\bbonus|\bdouble|\brevenue|\bpoints|\bhigh-value",
    r"\bslow|\bimpatien|\bfreeze|\bpatien",
    r"\brestor|\brepair|\brescue|\bheal",
    r"\bagent\b|\bhelper|\bautomat|\bassistant",
    r"\bprotect|\bshield|\bresilien|\binsurance",
)
HAZARD_WORDS = (
    r"\bdisabl|\bcounters?\b|\bstops?\b|\bstand|\bcrash|\bcut\b",
    r"\bcorrupt|\bpackages?\b|\bslow",
    r"\bimpatien|\bhurr|\bfaster",
    r"\bduplicate|\badditional customers|\bextra|\bmore (?:customers|guests|people)",
    r"\bcompetit|\blures?\b|\brivals?\b|\bsteals?\b",
    r"\bscope\b|\bwants? (?:one )?more\b|\brequirements?\b|\bdemands? (?:one )?more\b",
    r"\bapi\b|\bno answers?\b|\bdelay|\btime-?outs?\b|\bnothing comes back\b",
    r"\bchurn|\bzombies?\b|\bcomes? back\b",
)


def _names(
    sections: list[tuple[int, str, str]], about: str, tests: tuple[str, ...], most: int
) -> tuple[dict[int, str], list[str]]:
    """Names from a part of the text for things with fixed effects, by what stands there about each, and those left out."""
    at = next((i for i, s in enumerate(sections) if re.search(about, s[1], re.I)), None)
    if at is None:
        return {}, []
    found = []
    for depth, head, body in sections[at + 1 :]:
        if depth <= sections[at][0]:
            break
        name = fits(re.split(r"\s+[—–-]\s+|:", head)[0], most)
        found.append((head, name, [len(re.findall(p, f"{head} {body}", re.I)) if name else 0 for p in tests]))
    # the way to give them out that fits best for all together
    found = found[:8]

    @cache
    def give(i: int, taken: frozenset[int]) -> tuple[int, tuple[int, ...]]:
        if i == len(tests):
            return 0, ()
        ways = [(-1, 0, taken), *((n, f[2][i], taken | {n}) for n, f in enumerate(found) if n not in taken)]
        after = [(n, score, give(i + 1, then)) for n, score, then in ways]
        return max((score + rest[0], (n, *rest[1])) for n, score, rest in after)

    best = give(0, frozenset())[1]
    names = {i: found[n][1] for i, n in enumerate(best) if n >= 0 and found[n][2][i]}
    return names, [head for head, name, _ in found if name not in names.values()]


def _lanes(text: str) -> list[str]:
    """Four names from a list below a line about counters or lanes, or from "lanes called a, b, c and d"."""
    m = re.search(r"(?i)\b(?:counters|lanes|desks)\b[^\n]*:\s*\n((?:\s*(?:\d[.)]|[-*])\s+[^\n]+\n?){4})", text)
    if m:
        items = re.findall(r"(?m)^\s*(?:\d[.)]|[-*])\s+(.+)$", m[1])
        names = [fits(re.split(r"\s+[—–-]\s+|:", x)[0], 12) for x in items]
        return names if all(names) else []
    m = re.search(r"(?i)\b(?:counters|lanes|desks)\s+(?:are\s+)?(?:called|named|for|:)\s*([^.\n]+)", text)
    if m:
        names = [fits(x, 12) for x in re.split(r",\s*(?:and\s+)?|\s+and\s+", m[1])][:LANES]
        return names if len(names) == LANES and all(names) else []
    return []


def _rounds(sections: list[tuple[int, str, str]]) -> list[dict[str, str]]:
    """Bonus rounds from a part of the text about them: a name, and which of the four kinds comes closest."""
    at = next((i for i, s in enumerate(sections) if re.search(r"\bbonus (rounds?|games?|levels?)\b", s[1], re.I)), None)
    out: list[dict[str, str]] = []
    for depth, head, body in sections[at + 1 :] if at is not None else []:
        if depth <= sections[at or 0][0]:
            break
        if name := fits(re.split(r"\s+[—–-]\s+|:", head)[0], 24):
            about = f"{head} {body}"
            hit = re.search(r"\b(identify|duplicate|clean|remove|repair|rescue|fix|serve|shoot|hit|deploy)", about, re.I)
            catch = re.search(r"\b(catch|collect|gather)", about, re.I)
            find = re.search(r"\b(duplicates?|odd|different|identify|spot|which one|impostor|fake)\b", about, re.I)
            order = re.search(r"\b(remember|memory|repeat|same order|sequence|in order|right (?:counter|lane)s?)\b", about, re.I)
            kind = "order" if order else "find" if find and not catch else "hit" if hit and not catch else "catch"
            out.append({"bonus": kind, "bonus_name": name})
    return out


def _effects(names: list[str]) -> str:
    does = ("double points", "all slow down", "satisfaction back to 100 %", "catches what comes back", "one mistake is free")
    return "; ".join(f"{n} ({d})" for n, d in zip(names, does, strict=True))


def from_text(text: str) -> tuple[LaneSpec, list[str]]:
    """A design from a sentence or a long description, and remarks about what was left out."""
    text = plain(text)
    low = " ".join(text.lower().split())
    long = len(text) > 600 or len(sections_of(text)) > 1  # there a single word says little about the whole game
    if not long and (m := re.search(OTHER_PLATFORMS, low)):
        raise Unsupported(f"Games for the {m[1]} can't be made yet. The Commodore 64 is the first platform.")
    notes: list[str] = []
    counts = [(len(re.findall(p, low)), -i, t) for i, (t, p) in enumerate(THEMES)]
    best = max(counts, key=lambda c: c[:2])
    v: dict[str, Any] = {"music_seed": zlib.crc32(low.encode()), **(best[2] if best[0] else {})}
    title, full = title_of(text)
    if title:
        v["title"], v["tagline"] = title, v.get("tagline", "SERVE THEM ALL")
        if title != full:
            v["tagline"] = full if len(full) <= 32 else v["tagline"]
            notes.append(f"A title has at most 21 letters, so “{full}” became “{title}”. You can change it under All fields.")
    if title == full and (m := re.search(r"(?mi)\b(?:tagline|slogan|subtitle)\s*(?:is|:)\s*[\"“]?([^\"”\n]+)", text)):
        v["tagline"] = fits(m[1], 32) or fits(re.split(r"(?<=[.!?])\s", m[1])[0], 32) or v.get("tagline", "")
    if m := re.search(r"(?i)\bpresented by ([A-Z][^\n.,;]{2,36})", text):
        v["presents"] = fits("PRESENTED BY " + m[1], 38)
    if m := re.search(r"\b(?:A|An|a|an) ((?:[A-Z][\w']*[ ]){1,3})[Pp]roduction\b", text):
        v["author"] = fits(m[1], 28) or "RETROPILOT STUDIOS"
    names = level_names(text, MAX_LEVELS)
    if names:
        v["levels"] = max(names)
    elif m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,3}}(?:levels?|stages?|environments?|quarters?|days?)\b", low):
        v["levels"] = max(1, min(MAX_LEVELS, _number(m[1])))
        if _number(m[1]) > MAX_LEVELS:
            notes.append(f"A lane game has at most {MAX_LEVELS} levels.")
    # a long text also says things like "lose one life"
    if m := re.search((r"\b(?:starts?|begins?|has|have|with) (?:with )?" if long else "") + _NUM + r"[ -]+(?:lives|life)\b", low):
        v["lives"] = max(1, min(9, _number(m[1])))
    if m := re.search(r"\b(easy|hard|difficult)\b" if not long else r"\b(easy|hard|difficult) (?:game|difficulty)\b", low):
        v["difficulty"] = "easy" if m[1] == "easy" else "hard"
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
    if not long:
        if x := _by_word(low, PALETTE_WORDS):
            v["palette"] = x
        if x := _by_word(low, MOOD_WORDS):
            v["mood"] = x
    if re.search(r"\b(for sale|sell (it|the game))\b", low):
        v["use"] = "commercial"
    if lanes := _lanes(text):
        v["lane_names"] = lanes
    kinds, left = _kinds(sections_of(text))
    if kinds:
        base = v.get("guest_names", LaneSpec.model_fields["guest_names"].default)
        v["guest_names"] = [kinds.get(i, base[i]) for i in range(4)]
        if any(i > 3 for i in kinds):
            base = v.get("extra_names", LaneSpec.model_fields["extra_names"].default)
            v["extra_names"], v["more_guests"] = [kinds.get(i + 4, base[i]) for i in range(5)], True
    boosts, more = _names(sections_of(text), r"\bpower.?ups?\b", BOOST_WORDS, 18)
    if boosts:
        base = LaneSpec.model_fields["boost_names"].default
        v["boost_names"] = [boosts.get(i, base[i]) for i in range(5)]
        notes.append(
            f"There are five power-ups with fixed effects; yours got the one that fits best: {_effects(v['boost_names'])}."
            + (f" Left out: {', '.join(more)}." if more else "")
        )
    hazards, more = _names(sections_of(text), r"\bhazards?\b|\bdisruptions?\b", HAZARD_WORDS, 20)
    if hazards:
        base = LaneSpec.model_fields["hazard_names"].default
        v["hazard_names"] = [hazards.get(i, base[i]) for i in range(4)]
        named, does = v["hazard_names"], ["a counter stops", "slow things", "all hurry", "two more people"]
        if any(i > 3 for i in hazards):
            base = LaneSpec.model_fields["extra_hazards"].default
            v["extra_hazards"], v["more_hazards"] = [hazards.get(i + 4, base[i]) for i in range(4)], True
            named = named + v["extra_hazards"]
            does += ["one is taken away", "all want one more", "nothing comes back", "who leaves comes back"]
        notes.append(
            f"There are {'eight' if len(does) > 4 else 'four'} hazards with fixed effects: "
            + "; ".join(f"{n} ({d})" for n, d in zip(named, does, strict=True))
            + (f". Left out: {', '.join(more)}." if more else ".")
        )
    if re.search(r"\bboss(es)?\b", low) and not re.search(r"\b(no|without)( an?y?)? boss(es)?\b", low):
        v["boss"] = v["boss_tricks"] = True
        if m := re.search(r"(?i)\bboss (?:is |battle |fight )?(?:called |named )[\"“*]*([^\n.,;\"”*]+)", text):
            v["boss_name"] = fits(m[1], 18) or LaneSpec.model_fields["boss_name"].default
        if re.search(r"\bbosses\b|\b(two|three|four|five|[2-9]) boss", low):
            notes.append("A lane game has one boss, in its last level.")
    if not long and re.search(r"\b(no|without)( any)? (hazards?|disruptions?)\b", low):
        v["hazards"] = False
    if not long and re.search(r"\b(no|without)( any)? power.?ups?", low):
        v["boosts"] = False
    if not long and re.search(r"\b(no|without)( any)? bonus (rounds?|games?|levels?)\b", low):
        v["bonus"] = False
    if re.search(rf"\bmore kinds of {_PEOPLE}\b|\b(?:nine|9) kinds of", low):
        v["more_guests"] = True
    if re.search(r"\b(?:more kinds of|eight|8) hazards\b", low):
        v["more_hazards"] = True
    if re.search(ENDLESS, low) and not re.search(rf"\b(?:no|without)(?: an?y?)? (?:{ENDLESS})", low):
        v["endless"] = True
    if re.search(r"\b(no|without)( an?y?)? (demo|demonstration|attract mode)\b", low):
        v["demo"] = False
    if re.search(r"\b(no|without)( an?y?)? (two|2)[- ]player|\b(single|one|1)[- ]player only\b|\bonly (one|1) player\b", low):
        v["two_players"] = False
    spec = LaneSpec(**v)
    rounds = _rounds(sections_of(text))
    if names or (rounds and spec.levels > 1):
        plan = [x.model_dump() for x in auto_plan(spec)]
        for n, name in names.items():
            plan[n - 1]["name"] = name
        if rounds:
            for x in plan:
                x["bonus"], x["bonus_name"] = "none", ""
            for i, x in enumerate(rounds[: len(plan) - 1]):  # spread over the game, the last one before the last level
                plan[round((i + 1) * (len(plan) - 1) / min(len(rounds), len(plan) - 1)) - 1] |= x
            kinds = {"catch": "things to catch", "hit": "targets to hit", "find": "who is not like the others"}
            kinds["order"] = "remember the order"
            told = "; ".join(f"{x['bonus_name']} ({kinds[x['bonus']]})" for x in rounds[: len(plan) - 1])
            notes.append(f"There are four kinds of bonus rounds; yours became: {told}.")
        spec = spec.changed({"plan": plan})
    if not long:
        for part in _clauses(text):
            about = re.search(_ABOUT, part, re.I)
            if about and not about["all"] and not re.search(rf"\b{_N} (?:\w+ )?{_LEVEL}\b", part[: about.start()], re.I):
                new = level_wish(spec, part)
                if new is None:
                    notes.append(f"Not understood: “{part[:80]}”. Levels can be changed later.")
                spec = new or spec
    if left:
        notes.append(f"There are nine kinds of {spec.guest.lower()}s with fixed ways. Left out: {', '.join(left)}.")
    if missing := [what for pattern, what in NOT_YET if re.search(pattern, low)]:
        notes.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    return spec, notes


# ------------------------------------------------------------------ levels in words
def describe(x: LaneLevel, names: list[str]) -> str:
    kinds = [names[KINDS.index(k)].lower() for k in dict.fromkeys(x.who)]
    lanes = "" if x.lanes == LANES else f" in {x.lanes} lanes"
    if x.boss:
        return f"the boss, {x.customers} hits{lanes} ({', '.join(kinds)})"
    return f"{x.customers} customers{lanes} ({', '.join(kinds)})"


def level_changes(old: LaneSpec, new: LaneSpec) -> list[str]:
    a, b, out = old.plan or auto_plan(old), new.plan or auto_plan(new), []
    if len(b) < len(a):
        return [f"Levels: {len(a)} to {len(b)}"]
    for i, x in enumerate(b):
        before, more = a[i] if i < len(a) else None, []
        if x == before:
            continue
        if before is None or (x.customers, x.lanes, x.who, x.boss) != (
            before.customers,
            before.lanes,
            before.who,
            before.boss,
        ):
            more.append(describe(x, new.guest_names + new.extra_names))
        if before is None or x.name != before.name:
            more += [f"called {x.name}"] if x.name else []
        if before and x.hazards != before.hazards:
            named = [(new.hazard_names + new.extra_hazards)[HAZARDS.index(h)].lower() for h in dict.fromkeys(x.hazards)]
            more.append(f"hazards: {', '.join(named) or 'none'}")
        if before and (x.bonus, x.bonus_name) != (before.bonus, before.bonus_name):
            named = f" called {x.bonus_name}" if x.bonus_name else ""
            more.append("no bonus round" if x.bonus == "none" else f"then a bonus round{named}")
        if before and x.scene != before.scene:
            more.append(f"backdrop {x.scene}")
        if before and x.speed != before.speed:
            more.append(f"speed {before.speed} to {x.speed}")
        if before and x.gap != before.gap:
            more.append(f"time between two {before.gap} to {x.gap}")
        out.append(f"Level {i + 1}: {'; '.join(more) or 'changed'}")
    return out if len(out) <= 6 else [*out[:5], f"and {len(out) - 5} more levels"]


def short(spec: LaneSpec) -> str:
    """The levels in few words for a model."""
    return "; ".join(
        f"{n}: {x.name or 'no name'}, lanes {x.lanes}, "
        f"speed {x.speed}, customers {x.customers}, gap {x.gap}, who {'+'.join(x.who)}, "
        f"hazards {'+'.join(x.hazards) or 'none'}{', boss' if x.boss else ''}"
        f"{f', then bonus round {x.bonus} {x.bonus_name}' if x.bonus != 'none' else ''}"
        for n, x in enumerate(spec.plan or auto_plan(spec), 1)
    )


def _who(text: str, names: list[str]) -> list[Kind]:
    out: list[Kind] = []
    more = ("easy|slow|regular|normal", "hurried|angry|fast|rushed", "demanding|difficult|big", "vip|rare")
    more += ("prospect", "loyal|returning", "ghost|invisible", "creeper|picky", "dodger|late payer")
    for kind, name, words in zip(KINDS, names, more, strict=True):
        if re.search(rf"\b(?:{re.escape(name.lower())}|{words})s?\b", text):
            out.append(kind)
    return out


def level_wish(spec: LaneSpec, text: str) -> LaneSpec | None:
    """A sentence about certain levels. None: it is not about that."""
    low = " ".join(text.lower().split())
    m = re.search(_ABOUT, low)
    if not m:
        return None
    rest = " ".join((low[: m.start()] + " " + low[m.end() :]).split())
    plan = [x.model_dump() for x in spec.plan or auto_plan(spec)]
    at, done = _which(m, len(plan)), False
    if re.fullmatch(r"(please )?(remove|delete|drop)( the)?", rest) and not m["all"]:
        plan = [x for i, x in enumerate(plan) if i not in at]
        if not plan:
            raise Unsupported("A game needs at least one level.")
        return spec.changed({"plan": plan})
    much = (
        1.4
        if re.search(r"\b(much|a lot|way|far)\b", rest)
        else 1.1
        if re.search(r"\b(slightly|a bit|a little)\b", rest)
        else 1.25
    )
    name = re.search(r"\b(?:called|named|rename(?:d)?(?: it)? to|name it|call it)\s+[\"“']?([^\"”]+?)[\"”']?$", rest)
    about = rest[: name.start()] if name else rest
    without = re.search(r"\b(no|without|remove)\b", about)
    who = _who(re.sub(r"\b(faster|slower)\b", "", about), spec.guest_names + spec.extra_names)
    for i in at:
        x = plan[i]
        if name:
            x["name"], done = fits(name[1], 24) or name[1][:24], True
        if c := re.search(rf"\b{_NUM} (?:open )?(?:lanes|counters)\b", about):
            x["lanes"], done = max(2, min(LANES, _number(c[1]))), True
        elif c := re.search(
            rf"\b(\d{{1,2}}|{_NUM[1:-1]}) (?:\w+ )?(?:customers|guests|people|{re.escape(spec.guest.lower())}s)\b", about
        ):
            x["customers"], done = max(3, min(60, _number(c[1]))), True
            x["gap"] = min(x["gap"], 9000 // x["customers"])
        elif c := re.search(r"\b(more|fewer|less) (?:customers|guests|people)\b", about):
            n = round(x["customers"] * (much if c[1] == "more" else 1 / much))
            x["customers"], done = max(3, min(60, 9000 // x["gap"], n)), True
        if who and without:
            x["who"], done = [k for k in x["who"] if k not in who] or ["easy"], True
        elif who and re.search(r"\b(add|also|more|extra|plus)\b", about):
            x["who"], done = [*x["who"], *who][-MIX:], True
        elif who:
            x["who"], done = who, True
        if not m["all"] and (
            way := re.search(r"\b(faster|quicker|harder|tougher|too easy)\b|\b(slower|easier|too hard)\b", about)
        ):
            by = much if way[1] else 1 / much
            x["speed"], done = max(40, min(220, round(x["speed"] * by))), True
            if way[0] in ("harder", "tougher", "too easy", "easier", "too hard"):
                x["gap"] = max(15, min(250, 9000 // x["customers"], round(x["gap"] / by)))
    return spec.changed({"plan": plan}) if done else None


def change(spec: LaneSpec, text: str) -> tuple[LaneSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    now, rest = spec, []
    for part in _clauses(text):
        new = level_wish(now, part)
        if new is None:
            rest.append(part)
        now = new or now
    if now != spec:
        after, more = change(now, ". ".join(rest)) if rest else (now, [])
        return after, [*level_changes(spec, now), *more]
    low = " ".join(text.lower().split())
    v = spec.model_dump(exclude={"plan"})
    w = Wishes(LaneSpec, v, low)
    people = rf"(?:customers?|guests?|people|{re.escape(spec.guest.lower())}s?)"
    if way := re.search(r"\b(faster|quicker|speed up)\b|\b(slower|slow down)\b", low):
        throw = re.search(rf"\b(throw\w*|{re.escape(spec.gives.lower())}s?)\b", low) and not re.search(rf"\b{people}\b", low)
        field = ("throw_speed", "Throwing speed") if throw else ("customer_speed", "Customer speed")
        w.nudge(*field, bool(way[1]))
    if m := re.search(rf"\b(add|remove|drop)\s+{_NUM}\s+(?:more |extra )?(?:new )?(levels?|stages?|li[fv]es?|{people})\b", low):
        life = re.match(r"li[fv]", m[3])
        field = ("lives", "Lives") if life else ("levels", "Levels")
        field = field if life or re.match("lev|stage", m[3]) else ("customers_per_level", "Customers in a level")
        w.nudge(*field, m[1] == "add", _number(m[2]))
    elif m := re.search(rf"\b(?:to|have|make it|set|use|with)\b.*?{_NUM}\s+(levels?|stages?|lives)", low):
        w.put(*(("lives", "Lives") if m[2] == "lives" else ("levels", "Levels")), _number(m[1]))
    elif m := re.search(rf"\blevels to {_NUM}\b", low):
        w.put("levels", "Levels", _number(m[1]))
    elif m := re.search(rf"\b(more|fewer|less) {people}\b", low):
        w.nudge("customers_per_level", "Customers in a level", m[1] == "more", 4)
    if m := re.search(
        r"(?i)\b(?:rename )?(?:lane|counter) ([1-4]|one|two|three|four)(?: should be)?(?: called| named| to| is)? "
        r"[\"“']?(.+?)[\"”']?$",
        text,
    ):
        if name := fits(m[2], 12):
            names = list(v["lane_names"])
            names[_number(m[1].lower()) - 1] = name
            w.put("lane_names", "Counters", names)
        text = low = ""  # "rename lane 2 to X" is not about the title
        w.low = low
    elif m := re.search(
        r"(?i)\b(?:rename |call )?power.?up ([1-5]|one|two|three|four|five)(?: should be)?(?: called| named| to| is)? "
        r"[\"“']?(.+?)[\"”']?$",
        text,
    ):
        if name := fits(m[2], 18):
            names = list(v["boost_names"])
            names[_number(m[1].lower()) - 1] = name
            w.put("boost_names", "Power-ups", names)
        text = low = ""
        w.low = low
    elif m := re.search(
        r"(?i)\b(?:rename |call )(?:the )?(?:boss|hazard ([1-8]|one|two|three|four|five|six|seven|eight))"
        r"(?: to| is)? [\"“']?(.+?)[\"”']?$",
        text,
    ):
        if m[1] and (name := fits(m[2], 20)):
            at = _number(m[1].lower()) - 1
            field = "extra_hazards" if at > 3 else "hazard_names"
            names = list(v[field])
            names[at % 4] = name
            w.put(field, "Hazards", names)
        elif not m[1] and (name := fits(m[2], 18)):
            w.put("boss_name", "Boss", name)
        text = low = ""
        w.low = low
    elif re.search(r"\b(no|without|remove|turn off|switch off)( the| all)? power.?ups?", low):
        w.put("boosts", "Power-ups", False)
    elif re.search(r"\b(add|with|turn on|switch on|want|bring back)( the| some)? power.?ups?", low):
        w.put("boosts", "Power-ups", True)
    for field, label, word in (
        ("hazards", "Hazards", "hazards?"),
        ("bonus", "Bonus rounds", "bonus (?:rounds?|games?|levels?)"),
        ("boss", "Boss in the last level", "boss(?! (?:tricks|problems))"),
        ("boss_tricks", "Problems the boss leaves behind", "(?:boss )?(?:tricks|problems)(?: (?:of|from) the boss)?"),
        ("endless", "Endless play after the last level", "endless(?: play| mode)?"),
        ("demo", "Demonstration between the title pages", "(?:demo(?:nstration)?|attract mode)"),
        ("two_players", "Two players who take turns", "(?:two|2|second)[- ]players?(?: mode| game)?"),
        ("more_hazards", "More kinds of hazards", "(?:more|other|extra) (?:kinds of )?hazards"),
        ("more_guests", "More kinds of people", f"(?:more|other|extra) kinds of {_PEOPLE}"),
    ):
        if re.search(rf"\b(no|without|remove|delete|turn off|switch off)( the| all)? {word}\b", low):
            w.put(field, label, False)
        elif re.search(rf"\b(add|with|turn on|switch on|want|bring back)( the| some| an?)?( final)? {word}\b", low):
            w.put(field, label, True)
            if field == "more_hazards" and not v["hazards"]:
                w.put("hazards", "Hazards", True)
    if re.search(r"\b(remove|no|without|delete)( the| my| our)? logo\b", low) and v["logo"]:
        v["logo"] = ""
        w.done.append("The logo was taken out")
    w.basics(text)
    return (spec.changed(v) if w.done else spec), w.done


__all__ = ["GENRE", "KINDS", "LANES", "SKILL", "LaneLevel", "LaneSpec", "auto_plan", "change", "from_text", "matches"]
