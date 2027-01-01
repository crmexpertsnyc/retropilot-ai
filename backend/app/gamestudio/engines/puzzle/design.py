"""The design of a puzzle game: boards of 20 by 11 cells, one letter for each, and the words the studio understands.

``layout.py`` makes boards by lot, ``model.py`` solves them. What the engine can't do is said in the remarks. No AI is needed.
"""

from __future__ import annotations

import random
import re
import zlib
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from ... import assets
from ...spec import (
    _ABOUT,
    _LEVEL,
    _N,
    _NUM,
    MOOD_WORDS,
    OTHER_PLATFORMS,
    PALETTE_WORDS,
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
from .layout import PIECES, make
from .model import COLS, MOST_ENEMIES, ROWS, TILES, solved

GENRE = "puzzle"
WORDS = r"\bpuzzles?\b|\bpuzzlers?\b|\bcrates?\b|\bboxes\b|\bplates?\b|\bslid(?:e|es|ing)\b|\bice\b|\bbrain.?teasers?\b|\blogic\b"
WORDS += r"|\bgems?\b|\bmazes?\b|\bpush(?:es|ing)?\b|\bboards?\b"
SURE = r"\bpuzzle (?:game|with|about|of|in|on)\b|\b(?:a|board|logic|sliding|ice|crate) puzzle\b|\bpuzzler\b|\bbrain.?teaser\b"
MAX_LEVELS, MOST_GEMS, HINT = 20, 60, 38
CLOCK = r"\b(?:time.?limits?|timers?|timed|countdowns?|against time)\b"
# a clock tower is a place, not a time limit
CLOCK += r"|(?:(?<=with a )|(?<=add a )|(?<=no )|(?<=without )|(?<=without a )|(?<=the ))\bclock\b"
CLOCK += r"(?! ?(?:tower|maker|shop|work|face))"
USUAL_SECONDS = 6
Look = Literal["auto", "store", "frost", "garden", "ruins", "station"]
LOOKS: tuple[Look, ...] = ("store", "frost", "garden", "ruins", "station")
Piece = Literal["ice", "crates", "cracks", "gates", "arrows", "pads", "enemies"]
# what boards are made of when nobody asks for more: enemies are only in games that want them
USUAL = tuple(p for p in PIECES if p != "enemies")
LOOK_WORDS = (
    ("frost", r"\bsnow\w*|\bicy\b|\bice (?:cave|palace|world|castle|land)s?\b|\bfrozen\b|\bfrost\w*|\bwinter\b|\bglacier\b"),
    ("garden", r"\bgardens?\b|\bhedges?\b|\bwoods?\b|\bforests?\b|\bjungle\b|\bparks?\b|\bmeadows?\b"),
    ("ruins", r"\bruins?\b|\btemples?\b|\bpyramids?\b|\bdeserts?\b|\btombs?\b|\bcastles?\b|\bancient\b"),
    ("station", r"\bspace\b|\bstations?\b|\bspaceships?\b|\brockets?\b|\bmoon\b|\borbit\b|\blabs?\b|\blaborator(?:y|ies)\b"),
    ("store", r"\bwarehouses?\b|\bstore(?:s|rooms?|houses?)?\b|\bfactor(?:y|ies)\b|\bcellars?\b|\bbasements?\b|\bdepots?\b"),
)
PIECE_WORDS = {
    "ice": r"\bice\b|\bicy\b|\bslid(?:e|es|ing)\b|\bslippery\b",
    "crates": r"\bcrates?\b|\bboxes\b|\bbox\b|\bplates?\b",
    "cracks": r"\bcrack(?:s|ed)?\b|\bbreaking floors?\b|\bcrumbl\w+",
    "gates": r"\bgates?\b",
    "arrows": r"\barrows?\b|\bone.way\b",
    "pads": r"\bteleport\w*|\bportals?\b|\bwarps?\b",
    "enemies": r"\benem(?:y|ies)\b|\bmonsters?\b|\bghosts?\b|\bguards?\b|\bbeetles?\b|\bpatrols?\b",
}
LABELS = {
    "ice": "Ice", "crates": "Crates", "cracks": "Cracked floor", "gates": "Gates", "arrows": "Arrows", "pads": "Teleporters",
    "enemies": "Enemies",
}  # fmt: skip
HINTS = {
    "": "FIND ALL GEMS, THEN THE WAY OUT",
    "ice": "ON ICE YOU SLIDE TO THE NEXT STOP",
    "crates": "PUSH A CRATE ONTO EVERY PLATE",
    "cracks": "CRACKED FLOOR BREAKS BEHIND YOU",
    "gates": "PLATES OPEN THE GATES",
    "arrows": "ARROWS CAN BE CROSSED ONE WAY ONLY",
    "pads": "STEP ON A PAD, COME OUT AT THE OTHER",
    "enemies": "WHEN YOU MOVE, THEY MOVE",
}
NAMES = {
    "store": ("THE STOREROOM", "NIGHT DELIVERY", "TOO MANY CRATES", "THE BACK DOOR"),
    "frost": ("FIRST FROST", "THE FROZEN POND", "SLIPPERY FLOOR", "NORTH WIND"),
    "garden": ("THE HEDGE", "GREEN CORNERS", "THE LONG WAY ROUND", "GARDEN PATHS"),
    "ruins": ("THE OLD COURT", "SAND AND STONE", "THE SEALED ROOM", "LOST STEPS"),
    "station": ("DECK ONE", "LOW POWER", "THE AIRLOCK", "LAST ORBIT"),
}
NOT_YET = (
    (r"\bshoot\w*|\bfight\w*|\bkill\w*", "fighting enemies: they can only be avoided or shut out"),
    (r"\btetris\b|\bfalling (?:block|piece)s?\b|\bmatch.?(?:3|three)\b", "falling blocks and matching colors"),
    (r"two.?player|2.?player|co-?op\b|multiplayer", "two players"),
    (r"leader.?boards?", "online leaderboards"),
)


class Board(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field("", max_length=24, description="shown above the board, for example THE FROZEN POND")
    look: Look = Field("auto", description="how it looks")
    hint: str = Field("", max_length=HINT, description="a line below the board")
    rows: list[str] = Field(
        min_length=ROWS,
        max_length=ROWS,
        description="11 rows of 20 letters: # wall, space nothing, . floor, P start (one), E way out (one), o gem, i ice: who "
        "steps on it slides on, * gem on ice, B crate, b crate on ice, X crate on a plate, T plate, O hole that a crate fills, "
        "x cracked floor that breaks behind the player, G gate, open while a crate stands on every plate, ^ v < > floor that "
        "can only be entered this way, @ teleporter (none or two): who steps on one stands on the "
        "other, W w M m an enemy that goes up, down, left, right first: after each move it goes one cell over floor, "
        "and where it can't it turns round; at most 6. The outermost cells are # or space.",
    )

    @field_validator("name", "hint")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("rows")
    @classmethod
    def _drawn(cls, v: list[str]) -> list[str]:
        if any(len(x) != COLS for x in v):
            raise ValueError(f"a board is {COLS} by {ROWS} cells")
        line = "".join(v)
        if set(line) - set(TILES):
            raise ValueError("a board has letters that mean nothing")
        if set(v[0] + v[-1] + "".join(x[0] + x[-1] for x in v)) - set("# "):
            raise ValueError("at the edge of a board there can only be walls or nothing")
        if line.count("P") != 1 or line.count("E") != 1:
            raise ValueError("a board needs one start and one way out")
        if line.count("@") not in (0, 2):
            raise ValueError("a board has two teleporters or none")
        if sum(line.count(c) for c in "WwMm") > MOST_ENEMIES:
            raise ValueError(f"a board has at most {MOST_ENEMIES} enemies")
        if sum(line.count(c) for c in "o*") > MOST_GEMS:
            raise ValueError(f"a board has at most {MOST_GEMS} gems")
        return v


ART = Path(__file__).with_name("art.txt")
COLORS = ("dark", "light", "player")


class PuzzleSpec(BaseModel):
    """Version 1 of the design. Unknown fields are refused, so a model can't smuggle anything along."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    title: str = Field("SLIDE AND STACK", min_length=1, max_length=21)
    tagline: str = Field("THINK FIRST, THEN MOVE", max_length=32)
    presents: str = Field("", max_length=38, description="a line above the title")
    author: str = Field("RETROPILOT STUDIOS", max_length=28)
    platform: Literal["c64"] = "c64"
    genre: Literal["puzzle"] = GENRE
    use: Literal["personal", "commercial"] = "personal"
    difficulty: Difficulty = "normal"
    levels: int = Field(10, ge=1, le=MAX_LEVELS, description="how many boards")
    pieces: list[Piece] = Field(list(USUAL), max_length=len(PIECES), description="what boards made by the studio are built from")
    look: Look = Field("auto", description="how the boards look; auto: another look each time")
    seconds: int = Field(0, ge=0, le=20, description="a clock: seconds for each move of the goal, and ten more; 0: no time limit")
    palette: Palette = "ocean"
    joystick_port: Literal[1, 2] = 2
    music: bool = True
    sound_effects: bool = True
    mood: Mood = "calm"
    music_seed: int = Field(1, ge=0, le=0xFFFFFFFF)
    layout_seed: int = Field(1, ge=0, le=0xFFFFFFFF, description="another number makes other boards")
    formats: list[Literal["prg", "d64"]] = Field(["prg", "d64"], min_length=1, max_length=2)
    win_lines: list[str] = Field(["WELL DONE!", "EVERY BOARD IS SOLVED"], min_length=1, max_length=4)
    sprites: dict[str, str] = Field({}, description="pictures drawn again by a person")
    colors: dict[str, int] = Field({}, description="colors chosen by a person instead of those of the palette")
    plan: list[Board] = Field([], max_length=MAX_LEVELS, description="boards made by hand; empty: from the numbers above")

    @field_validator("title", "tagline", "presents", "author")
    @classmethod
    def _letters(cls, v: str) -> str:
        return " ".join(assets.clean(v).split())

    @field_validator("title")
    @classmethod
    def _some(cls, v: str) -> str:
        if not v:
            raise ValueError("this needs letters or digits")
        return v

    @field_validator("seconds")
    @classmethod
    def _enough(cls, v: int) -> int:
        return max(v, 3) if v else 0  # a long slide takes more than a second

    @field_validator("win_lines")
    @classmethod
    def _list(cls, v: list[str]) -> list[str]:
        v = [" ".join(assets.clean(x).split()) for x in v]
        if any(len(x) > 38 for x in v):
            raise ValueError("at most 38 letters each")
        return v

    @field_validator("sprites")
    @classmethod
    def _own(cls, v: dict[str, str]) -> dict[str, str]:
        return assets.check_own(ART, None, v)

    @field_validator("colors")
    @classmethod
    def _colored(cls, v: dict[str, int]) -> dict[str, int]:
        return assets.check_colors(COLORS, v)

    @field_validator("pieces")
    @classmethod
    def _in_order(cls, v: list[str]) -> list[str]:
        return [p for p in PIECES if p in v]

    @field_validator("formats")
    @classmethod
    def _once(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def _planned(self) -> PuzzleSpec:
        if self.plan:
            self.levels = len(self.plan)
        return self

    def changed(self, fields: dict[str, Any]) -> PuzzleSpec:
        """With other values. Boards made by hand are kept: a new look and a new number of boards are worked into them. Pieces,
        difficulty and another layout only count for boards made after that."""
        old = self.model_dump()
        v = {**old, **fields}
        if not self.plan or v["plan"] != old["plan"]:
            return PuzzleSpec(**v)
        fresh = PuzzleSpec(**{**v, "plan": []})  # checks the numbers first
        plan = v["plan"]
        if v["levels"] != self.levels:
            plan = plan[: v["levels"]] + [x.model_dump() for x in auto_plan(fresh)[len(plan) :]]
        if v["look"] != self.look:
            for x in plan:
                x["look"] = v["look"]
        return PuzzleSpec(**{**v, "plan": plan})


def look_of(spec: PuzzleSpec, board: Board, i: int) -> str:
    """The look of a board: the chosen one, else one that fits its name, else the game's, else another one each time."""
    if board.look != "auto":
        return board.look
    return _look(board.name) or (LOOKS[i % len(LOOKS)] if spec.look == "auto" else spec.look)


def _use(spec: PuzzleSpec, i: int) -> tuple[tuple[str, ...], str]:
    """The pieces of board ``i``, and the one that is new in it. First they come one by one, later mixed."""
    known, n = spec.pieces, spec.levels
    known = known[: i if n > len(known) else max(1, round(len(known) * (i + 1) / n))]
    if not known:
        return (), ""
    before = spec.pieces[: i - 1] if n > len(spec.pieces) else spec.pieces[: round(len(spec.pieces) * i / n)] if i else []
    new = known[-1] if len(known) > len(before) else ""
    r = random.Random(f"pieces:{spec.layout_seed}:{i}")
    rest = [p for p in known if p != new]
    more = r.sample(rest, min(len(rest), 1 if new else r.choice((2, 2, 3))))
    return tuple(p for p in PIECES if p == new or p in more), new


def auto_board(spec: PuzzleSpec, i: int, seed: int | None = None, harder: float = 0) -> Board:
    """Board ``i`` from the numbers of the design: every one a little harder."""
    t = i / max(spec.levels - 1, 1)
    hard = {"easy": 0.0, "normal": 0.12, "hard": 0.35}[spec.difficulty] + 0.6 * t + harder
    use, new = _use(spec, i)
    look = LOOKS[i % len(LOOKS)] if spec.look == "auto" else spec.look
    turn = i // len(LOOKS) if spec.look == "auto" else i
    rows = make(spec.layout_seed if seed is None else seed, i, round(min(1, max(0, hard)), 2), use)
    hint = HINTS[new] if new or i == 0 else ""
    return Board(name=NAMES[look][turn] if turn < 4 else "", look=look, hint=hint, rows=list(rows))


def auto_plan(spec: PuzzleSpec) -> list[Board]:
    return [auto_board(spec, i) for i in range(spec.levels)]


# ------------------------------------------------------------------ words
def matches(text: str) -> int:
    """How much a text sounds like this kind of game."""
    found = len({m.lower().rstrip("s") for m in re.findall(WORDS, text, re.I)})
    return found + (3 if re.search(SURE, text, re.I) else 0)


def _look(text: str) -> str | None:
    found = [(m.start(), n) for n, p in LOOK_WORDS if (m := re.search(p, text, re.I))]
    return min(found)[1] if found else None


def _levels(text: str) -> str:
    """People call them boards, puzzles or rooms; the shared words know levels."""
    text = re.sub(r"\b(boards|rooms|puzzles)\b", "levels", text, flags=re.I)
    one = rf"\b(?:board|room|puzzle)(?= {_N}\b)|(?<=last )board\b|(?<=first )board\b|(?<=a )board\b"
    return re.sub(one, "level", text, flags=re.I)


def _clock(low: str, now: int) -> int | None:
    """Seconds for each move that a sentence asks for. None: it says nothing about time."""
    if m := re.search(rf"\b{_NUM} seconds? (?:for|per|a|each|every)(?: each| every| one)? moves?\b", low):
        return max(3, min(20, _number(m[1]))) if _number(m[1]) else 0
    if re.search(rf"\b(?:no|without|remove|drop|turn off|switch off)(?: any| an?| the)? (?:{CLOCK})", low):
        return 0
    if now and re.search(r"\b(?:more|longer) time\b|\btoo little time\b", low):
        return min(20, now + 2)
    if now and re.search(r"\b(?:less|shorter) time\b|\btoo much time\b", low):
        return max(3, now - 2)
    return now or USUAL_SECONDS if re.search(CLOCK, low) else None


def _pieces(low: str) -> list[str]:
    """What a sentence wants its boards to be made of. Everything, if it names nothing."""
    gone = [p for p, w in PIECE_WORDS.items() if re.search(rf"\b(?:no|without)(?: any| the)? (?:{w})", low)]
    named = [p for p, w in PIECE_WORDS.items() if re.search(w, low) and p not in gone]
    if named in ([], ["enemies"]):  # a game with enemies has more in it than these
        return [p for p in PIECES if p not in gone and (p in USUAL or p in named)]
    return named


def from_text(text: str) -> tuple[PuzzleSpec, list[str]]:
    """A design from a sentence or a long description, and remarks about what was left out."""
    text = plain(text)
    low = " ".join(_levels(text).lower().split())
    long = len(text) > 600 or len(sections_of(text)) > 1
    if not long and (m := re.search(OTHER_PLATFORMS, low)):
        raise Unsupported(f"Games for the {m[1]} can't be made yet. The Commodore 64 is the first platform.")
    notes: list[str] = []
    seed = zlib.crc32(low.encode())
    v: dict[str, Any] = {"music_seed": seed, "layout_seed": seed}
    title, full = title_of(text)
    if title:
        v["title"] = title
        if title != full:
            v["tagline"] = full if len(full) <= 32 else PuzzleSpec.model_fields["tagline"].default
            notes.append(f"A title has at most 21 letters, so “{full}” became “{title}”. You can change it under All fields.")
    if m := re.search(r"(?mi)\b(?:tagline|slogan|subtitle)\s*(?:is|:)\s*[\"“]?([^\"”\n]+)", text):
        v["tagline"] = fits(m[1], 32) or v.get("tagline", PuzzleSpec.model_fields["tagline"].default)
    if m := re.search(r"(?i)\bpresented by ([A-Z][^\n.,;]{2,36})", text):
        v["presents"] = fits("PRESENTED BY " + m[1], 38)
    names = level_names(re.sub(r"(?mi)^(#*\s*)(?:board|room|puzzle)(?=\s+\d)", r"\1level", text), MAX_LEVELS)
    if names:
        v["levels"] = max(names)
    elif m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,3}}(?:levels?|stages?)\b", low):
        v["levels"] = max(1, min(MAX_LEVELS, _number(m[1])))
        if _number(m[1]) > MAX_LEVELS:
            notes.append(f"A puzzle game has at most {MAX_LEVELS} boards.")
    if m := re.search(r"\b(easy|hard|difficult)\b" if not long else r"\b(easy|hard|difficult) (?:game|difficulty)\b", low):
        v["difficulty"] = "easy" if m[1] == "easy" else "hard"
    if m := re.search(r"(?:joystick )?port (1|2|one|two)\b", low):
        v["joystick_port"] = _number(m[1])
    if (clock := _clock(re.sub(r"[\"“][^\"”]*[\"”]", " ", low), 0)) is not None:
        v["seconds"] = clock
    if re.search(r"\b(no|without)( any)? (music|soundtrack)", low):
        v["music"] = False
    if re.search(r"\b(no|without)( any)? (sound|sfx|effects)", low):
        v["sound_effects"] = False
    about = re.sub(r"[\"“][^\"”]*[\"”]", " ", low)
    v["pieces"] = _pieces(about) if not long else [*USUAL, *(["enemies"] if "enemies" in _pieces(about) else [])]
    if not long:
        if not re.search(_ABOUT, about) and (look := _look(about)):
            v["look"] = look
        if x := _by_word(low, PALETTE_WORDS):
            v["palette"] = x
        if x := _by_word(low, MOOD_WORDS):
            v["mood"] = x
    if re.search(r"\b(for sale|sell (it|the game))\b", low):
        v["use"] = "commercial"
    spec = PuzzleSpec(**v)
    if names:
        plan = [x.model_dump() for x in auto_plan(spec)]
        for n, name in names.items():
            plan[n - 1] |= {"name": name, "look": _look(name) or plan[n - 1]["look"]}
        spec = spec.changed({"plan": plan})
    if not long:
        for part in _clauses(text):
            part = _levels(part)
            m = re.search(_ABOUT, part, re.I)
            if m and not m["all"] and not re.search(rf"\b{_N} (?:\w+ )?{_LEVEL}\b", part[: m.start()], re.I):
                new = level_wish(spec, part)
                if new is None:
                    notes.append(f"Not understood: “{part[:80]}”. Boards can be changed later.")
                spec = new or spec
    if missing := [
        what for p, what in NOT_YET if re.search(p, low) and not re.search(rf"\b(?:no|without)(?: any| an?)? (?:{p})", low)
    ]:
        notes.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    if re.search(r"high.?scores?", low):
        notes.append("The high score is saved on the game's disk (D64). A game started as a PRG keeps it until the C64 is off.")
    return spec, notes


# ------------------------------------------------------------------ boards in words
def _s(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def describe(x: Board) -> str:
    line = "".join(x.rows)
    crates, gems = sum(line.count(c) for c in "BbX"), line.count("o") + line.count("*")
    moves = solved(tuple(x.rows)).moves
    more = [_s(gems, "gem")] if gems else []
    more += [_s(crates, "crate")] if crates else []
    if foes := sum(line.count(c) for c in "WwMm"):
        more.append("1 enemy" if foes == 1 else f"{foes} enemies")
    return ", ".join([*more, _s(len(moves), "move") if moves else "no way out yet"])


def level_changes(old: PuzzleSpec, new: PuzzleSpec) -> list[str]:
    a, b, out = old.plan or auto_plan(old), new.plan or auto_plan(new), []
    if len(b) < len(a):
        return [f"Boards: {len(a)} to {len(b)}"]
    for i, x in enumerate(b):
        before, more = a[i] if i < len(a) else None, []
        if x == before:
            continue
        if before is None or x.rows != before.rows:
            more.append(describe(x))
        if x.name and (before is None or x.name != before.name):
            more.append(f"called {x.name}")
        if before and x.look != before.look:
            more.append(f"looks like {x.look}")
        if before and x.hint != before.hint:
            more.append("another line below it")
        out.append(f"Board {i + 1}: {'; '.join(more) or 'changed'}")
    return out if len(out) <= 6 else [*out[:5], f"and {len(out) - 5} more boards"]


def unnamed(spec: PuzzleSpec) -> dict[str, Any]:
    """For a game that begins as a copy of this one."""
    return {"plan": [{**x.model_dump(), "name": f"BOARD {n}"} for n, x in enumerate(spec.plan, 1)]}


def short(spec: PuzzleSpec) -> str:
    """The boards in few words for a model."""
    return "; ".join(
        f"{n}: {x.name or 'no name'}, look {x.look}, hint {x.hint or 'none'}, {describe(x)}"
        for n, x in enumerate(spec.plan or auto_plan(spec), 1)
    )


def level_wish(spec: PuzzleSpec, text: str) -> PuzzleSpec | None:
    """A sentence about certain boards. None: it is not about that."""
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
            raise Unsupported("A game needs at least one board.")
        return spec.changed({"plan": plan})
    name = re.search(r"\b(?:called|named|rename(?:d)?(?: it)? to|name it|call(?: it)?)\s+[\"“']?([^\"”]+?)[\"”']?$", rest)
    hint = re.search(r"\b(?:hint|line below(?: it)?)(?: to| is|:)?\s+[\"“']?([^\"”]+?)[\"”']?$", rest)
    about = rest[: min(x.start() for x in (name, hint) if x)] if name or hint else rest
    for i in at:
        x = plan[i]
        if name:
            x["name"], done = fits(name[1], 24) or name[1][:24], True
        if hint:
            x["hint"], done = fits(hint[1], HINT) or hint[1][:HINT], True
        if look := _look(about):
            x["look"], done = look, True
        harder = re.search(r"\b(harder|tougher|longer|too easy)\b|\b(easier|shorter|too hard)\b", about)
        fresh = re.search(r"\b(new|another|different|other|redesign|change)\b(?! (?:name|color|look))", about)
        if harder or fresh and not name and not look:
            seed = zlib.crc32(repr(x["rows"]).encode())
            x["rows"], done = _other(spec, i, seed, x["rows"], harder and (1 if harder[1] else -1)), True
    return spec.changed({"plan": plan}) if done else None


def _other(spec: PuzzleSpec, i: int, seed: int, rows: list[str], way: int | None) -> list[str]:
    """Another board for this place: any, or one that needs more or fewer moves than this one."""
    if not way:
        return auto_board(spec, i, seed).rows
    moves = len(solved(tuple(rows)).moves or ())
    for n in range(1, 5):
        new = auto_board(spec, i, seed + n, way * 0.15 * n).rows
        if (len(solved(tuple(new)).moves or ()) - moves) * way > 0:
            return new
    what = "harder" if way > 0 else "easier"
    raise Unsupported(f"Board {i + 1} can't be made {what} by lot. You can draw it in the board editor.")


def change(spec: PuzzleSpec, text: str) -> tuple[PuzzleSpec, list[str]]:
    """A changed design and what changed, in words. An empty list: nothing in the text was understood."""
    now, rest = spec, []
    for part in _clauses(text):
        new = level_wish(now, _levels(part))
        if new is None:
            rest.append(part)
        now = new or now
    if now != spec:
        after, more = change(now, ". ".join(rest)) if rest else (now, [])
        return after, [*level_changes(spec, now), *more]
    low = " ".join(_levels(text).lower().split())
    v = spec.model_dump(exclude={"plan"})
    w = Wishes(PuzzleSpec, v, low)
    if m := re.search(rf"\b(add|remove|drop)\s+(?:{_NUM}|a|an|one)\s+(?:more |extra )?(?:new )?levels?\b", low):
        w.nudge("levels", "Boards", m[1] == "add", _number(m[2]) if m[2] else 1)
    elif m := re.search(rf"\b(?:to|have|make it|set|use|with)\b.*?{_NUM}\s+levels?", low):
        w.put("levels", "Boards", max(1, min(MAX_LEVELS, _number(m[1]))))
    if re.search(r"\b(new|other|different|another) (?:set of )?(layouts?|levels)\b", low):
        v["layout_seed"], v["plan"] = (v["layout_seed"] * 1103515245 + 12345) & 0xFFFFFFFF, []
        w.done.append("All boards were made anew")
    named = re.search(r"\b(?:rename|call it|title|tagline|subtitle|slogan)\b", low)
    pieces = list(v["pieces"])
    for p, what in PIECE_WORDS.items():
        if named:
            break
        if re.search(rf"\b(?:no|without|remove)(?: the| all| any| more)* (?:{what})", low):
            pieces = [x for x in pieces if x != p]
        elif re.search(rf"\b(?:add|with|more|put|give|have|want|include)\b.*(?:{what})", low) and p not in pieces:
            pieces.append(p)
    if (pieces := [p for p in PIECES if p in pieces]) != v["pieces"]:
        w.done.append(f"Boards are made with: {', '.join(LABELS[p].lower() for p in pieces) or 'gems and walls only'}")
        v["pieces"] = pieces
        if spec.plan and "plan" not in v:
            w.done.append("The boards you have stay as they are; this counts for new ones")
    if not named and (look := _look(low)):
        w.put("look", "Look of the boards", look)
        w.low = re.sub(r"\blooks?\b", "", w.low)  # else "look" would mean the colors too
    if not named and (clock := _clock(low, spec.seconds)) is not None:
        w.put("seconds", "Seconds for each move (0: no time limit)", clock)
    w.basics(text)
    if spec.plan and "plan" not in v and v["difficulty"] != spec.difficulty:
        w.done.append("The boards you have stay as they are; this counts for new ones")
    return (spec.changed(v) if w.done else spec), w.done


__all__ = ["GENRE", "Board", "PuzzleSpec", "auto_plan", "change", "from_text", "matches"]
