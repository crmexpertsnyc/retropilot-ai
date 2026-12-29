"""The world of an adventure as data: rooms, things, people, conversations, rules and endings.

This is what the editor changes, what a model may propose and what the C64 program is made from. It names no computer: places are
blocks (20 by 8 in a room) and steps (20 by 12 on the floor). Nothing in it can run; tests and deeds are words from a fixed list.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

BLOCKS, BLOCK_ROWS = 20, 8  # a room in blocks of 16 by 16 dots
STEPS, STEP_ROWS = 20, 12  # the floor: 20 columns, the character rows 4 to 15
VERBS = ("walk", "look", "take", "use", "talk", "open", "close", "give", "push", "pull")
VERB_NAMES = ("WALK TO", "LOOK AT", "PICK UP", "USE", "TALK TO", "OPEN", "CLOSE", "GIVE", "PUSH", "PULL")
TWO = ("use", "give")  # these can take a second thing
Verb = Literal["walk", "look", "take", "use", "talk", "open", "close", "give", "push", "pull"]
Face = Literal["right", "left", "front"]
Ident = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,23}$")]
Ref = Annotated[str, Field(pattern=r"^([a-z][a-z0-9_]{0,23})?$")]
Say = Annotated[str, Field(max_length=400)]
OWN = 0xE000  # letters of blocks a person drew begin here: no keyboard has them
MAX = {
    "drawings": 40,
    "rooms": 12,
    "items": 24,
    "actors": 8,
    "objects": 96,
    "rules": 200,
    "flags": 48,
    "counters": 8,
    "talks": 24,
    "endings": 8,
}
HIDDEN = "gone"  # the state of an object nobody can see
GONE, CARRIED, PLACED = 0, 1, 2


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Test(Part):
    """One condition. All conditions of a rule have to be true."""

    test: Literal["has", "lacks", "placed", "state", "not_state", "flag", "not_flag", "least", "below", "visited", "here", "away"]
    what: Ident
    value: str | int = Field("", description="a state's name for state and not_state, a number for least and below")


class Deed(Part):
    """One effect. The effects of a rule happen in order, and all of them."""

    do: Literal[
        "say",
        "take",
        "lose",
        "place",
        "state",
        "flag",
        "clear",
        "add",
        "show",
        "hide",
        "talk",
        "go",
        "walk",
        "wait",
        "sound",
        "end",
    ]
    what: Ref = Field("", description="who speaks, or the thing, flag, counter, person, conversation, room or ending")
    value: str | int = Field("", description="a state's name, a number to add, a sound, or tenths of a second")
    text: Say = ""
    at: tuple[int, int] | None = Field(None, description="where to walk or arrive: column and row of the floor")
    face: Face | None = None


class Place(Part):
    at: tuple[int, int]
    face: Face = "front"

    @model_validator(mode="after")
    def _inside(self) -> Place:
        _on_floor(self.at)
        return self


def _on_floor(at: tuple[int, int] | None) -> None:
    if at is not None and not (0 <= at[0] < STEPS and 0 <= at[1] < STEP_ROWS):
        raise ValueError(f"the floor has {STEPS} columns and {STEP_ROWS} rows")


class Thing(Part):
    id: Ident
    name: str = Field(min_length=1, max_length=16)
    look: Say = ""
    replies: dict[Verb, Say] = {}
    default: Verb = "look"


class Item(Thing):
    """Something that can be carried."""

    name: str = Field(min_length=1, max_length=11)
    room: Ref = Field("", description="where it lies; empty: nowhere until a rule gives it")
    at: tuple[int, int] = Field((0, 0), description="its block in the room")
    art: str = "paper"
    stand: Place | None = None
    default: Verb = "take"
    takes: bool = Field(True, description="it can simply be picked up")
    alone: bool = Field(False, description="USE works on it without a second thing")
    carried: bool = Field(False, description="carried from the beginning")


class Object(Thing):
    """Something in a room that stays there: scenery, a door, a machine. With ``to`` it is a way to another room."""

    at: tuple[int, int]
    size: tuple[int, int] = Field((1, 1), description="blocks")
    states: dict[Ident, str] = Field({"normal": ""}, min_length=1, max_length=8, description="name of a state: its picture")
    state: Ident = "normal"
    stand: Place | None = Field(None, description="where one stands to use it; none: too far away to touch")
    to: Ref = ""
    arrive: Place | None = None
    when: list[Test] = Field([], max_length=6, description="only then the way is open")
    blocked: Say = ""

    @model_validator(mode="after")
    def _fits(self) -> Object:
        (x, y), (w, h) = self.at, self.size
        if x < 0 or y < 0 or w < 1 or h < 1 or x + w > BLOCKS or y + h > BLOCK_ROWS:
            raise ValueError(f"{self.id} is not inside the room")
        if self.state != HIDDEN and self.state not in self.states:
            raise ValueError(f"{self.id} begins in a state it does not have")
        if self.to and (self.stand is None or self.arrive is None):
            raise ValueError(f"the way {self.id} needs a place to stand and a place to arrive")
        return self


class Actor(Thing):
    """Somebody to talk to."""

    room: Ident
    place: Place
    present: bool = True
    hair: Literal["short", "long", "cap", "hat", "bald"] = "short"
    body: Literal["trousers", "coat"] = "trousers"
    top: int = Field(5, ge=0, le=15)
    bottom: int = Field(6, ge=0, le=15)
    stand: Place | None = None
    talk: Ref = ""
    default: Verb = "talk"


class Decor(Part):
    """A picture that only looks nice: nobody can point at it."""

    art: str
    at: tuple[int, int]


class Room(Part):
    id: Ident
    name: str = Field(min_length=1, max_length=24)
    colors: tuple[int, int] = Field((6, 14), description="the two colors all blocks of the room share")
    blocks: list[str] = Field(min_length=BLOCK_ROWS, max_length=BLOCK_ROWS)
    floor: list[str] = Field(
        min_length=STEP_ROWS, max_length=STEP_ROWS, description=". blocked, # floor, + floor behind the scenery"
    )
    decor: list[Decor] = Field([], max_length=30)
    objects: list[Object] = Field([], max_length=20)
    enter: list[Rule] = Field([], max_length=8, description="what happens when the player comes in; the first that fits")

    @model_validator(mode="after")
    def _drawn(self) -> Room:
        if any(len(r) != BLOCKS for r in self.blocks):
            raise ValueError(f"a room is {BLOCKS} by {BLOCK_ROWS} blocks")
        if any(len(r) != STEPS or set(r) - set(".#+") for r in self.floor):
            raise ValueError(f"the floor of a room is {STEPS} by {STEP_ROWS} steps of . # +")
        if any(not 0 <= c <= 15 for c in self.colors):
            raise ValueError("a color is a number from 0 to 15")
        return self


class Rule(Part):
    """When somebody does ``verb`` with ``what`` (and ``other``), and the conditions are true, these things happen."""

    verb: Verb = "use"
    what: Ref = ""
    other: Ref = Field("", description="the second thing of use and give")
    when: list[Test] = Field([], max_length=6)
    then: list[Deed] = Field(min_length=1, max_length=12)
    once: bool = False


class Choice(Part):
    say: str = Field(min_length=1, max_length=36)
    when: list[Test] = Field([], max_length=6)
    then: list[Deed] = Field([], max_length=10)
    to: str = Field("", pattern=r"^[a-z0-9_]{0,24}$", description="the next part of the conversation; empty: it ends")
    once: bool = False


class Node(Part):
    id: Ident
    who: Ref = ""
    say: Say = ""
    choices: list[Choice] = Field([], max_length=6)


class Talk(Part):
    id: Ident
    nodes: list[Node] = Field(min_length=1, max_length=24, description="it begins with the first one")


class Ending(Part):
    id: Ident
    title: str = Field(min_length=1, max_length=30)
    text: Say = ""
    good: bool = True


class Hint(Part):
    when: list[Test] = Field([], max_length=6)
    lines: list[Say] = Field(min_length=1, max_length=3, description="from a nudge to nearly the answer")


class Hero(Part):
    hair: Literal["short", "long", "cap", "hat", "bald"] = "short"
    body: Literal["trousers", "coat"] = "trousers"
    top: int = Field(3, ge=0, le=15)
    bottom: int = Field(6, ge=0, le=15)


class Drawing(Part):
    """A picture a person drew or brought along: blocks of 8 by 16 double dots, each quarter with a color of its own."""

    id: str = Field(pattern=r"^own_[a-z0-9_]{1,19}$")
    name: str = Field(min_length=1, max_length=24)
    letter: str = Field(min_length=1, max_length=1, description="of its first block; the others follow, row by row")
    size: tuple[int, int] = (1, 1)
    clear: bool = Field(False, description="what is behind it shows where it has no dot")
    colors: str = Field(pattern=r"^[0-7]*$", description="the own color of every 4 by 8 dots, row by row")
    dots: str = Field(pattern=r"^[.123/]*$", max_length=5000, description="rows parted by /")

    @model_validator(mode="after")
    def _whole(self) -> Drawing:
        w, h = self.size
        if not (1 <= w <= 6 and 1 <= h <= 5):
            raise ValueError("a picture has 1 to 6 by 1 to 5 blocks")
        rows = self.dots.split("/")
        if len(rows) != h * 16 or any(len(r) != w * 8 for r in rows) or len(self.colors) != w * h * 4:
            raise ValueError(f"{self.name} is not {w * 8} by {h * 16} dots with {w * h * 4} colors")
        if not OWN <= ord(self.letter) <= OWN + 0xF00:
            raise ValueError(f"{self.name} has a letter that belongs to other blocks")
        return self


class World(Part):
    hero: Hero = Hero()
    room: Ident
    place: Place
    intro: Say = ""
    rooms: list[Room] = Field(min_length=1, max_length=MAX["rooms"])
    items: list[Item] = Field([], max_length=MAX["items"])
    actors: list[Actor] = Field([], max_length=MAX["actors"])
    flags: list[Ident] = Field([], max_length=MAX["flags"])
    counters: list[Ident] = Field([], max_length=MAX["counters"])
    talks: list[Talk] = Field([], max_length=MAX["talks"])
    rules: list[Rule] = Field([], max_length=MAX["rules"])
    endings: list[Ending] = Field(min_length=1, max_length=MAX["endings"])
    hints: list[Hint] = Field([], max_length=24)
    lines: dict[Verb, Say] = Field({}, description="what is said when nothing else fits")
    own: list[Drawing] = Field([], max_length=MAX["drawings"], description="pictures a person drew")

    @model_validator(mode="after")
    def _letters(self) -> World:
        seen: set[int] = set()
        for d in self.own:
            now = {ord(d.letter) + n for n in range(d.size[0] * d.size[1])}
            if now & seen or sum(x.id == d.id for x in self.own) > 1:
                raise ValueError(f"the picture {d.name} uses the letters of another one")
            seen |= now
        return self


Room.model_rebuild()
World.model_rebuild()

LINES = {
    "walk": "I can't go there.",
    "look": "Nothing special about it.",
    "take": "I don't need that.",
    "use": "That does not work.",
    "talk": "No answer.",
    "open": "It does not open.",
    "close": "There is nothing to close.",
    "give": "That would not help.",
    "push": "It does not move.",
    "pull": "It does not move.",
}
SOUNDS = ("step", "pick up", "door", "machine", "good", "bad")


def fault(where: str, message: str, fix: str = "") -> dict[str, str]:
    return {"where": where, "message": message, "fix": fix}


def faults(w: World, stamps: dict[str, Any], letters: set[str]) -> list[dict[str, str]]:  # noqa: C901 - one list of checks
    """What is wrong between the parts: each with the place in the data, and what would repair it."""
    out: list[dict[str, str]] = []
    rooms, items, actors = {r.id: r for r in w.rooms}, {i.id: i for i in w.items}, {a.id: a for a in w.actors}
    objects = {o.id: (o, r) for r in w.rooms for o in r.objects}
    talks, endings = {t.id: t for t in w.talks}, {e.id for e in w.endings}
    flags, counters = set(w.flags), set(w.counters)
    names = [*rooms, *items, *actors, *objects, *talks, *endings, *flags, *counters]
    every = [x.id for x in (*w.rooms, *w.items, *w.actors, *(o for r in w.rooms for o in r.objects), *w.talks, *w.endings)]
    every += [*w.flags, *w.counters]
    for n in sorted({n for n in every if every.count(n) > 1}):
        out.append(fault(n, f"The name {n} is used {every.count(n)} times", "Give each part a name of its own"))
    if len(objects) > MAX["objects"]:
        out.append(fault("rooms", f"There are {len(objects)} objects, at most {MAX['objects']} fit", "Remove some scenery"))

    def known(where: str, ref: str, among: Any, kind: str) -> bool:
        if ref in among:
            return True
        near = "It is the name of something else" if ref in names else "Choose one that exists, or add it"
        out.append(fault(where, f"There is no {kind} called {ref or '(empty)'}", near))
        return False

    def floor(where: str, place: Place | None, room: Room | None) -> None:
        if place and room and room.floor[place.at[1]][place.at[0]] == ".":
            out.append(
                fault(where, f"{place.at} is not on the floor of {room.id}", "Choose a step on the floor, or paint floor there")
            )

    def tests(where: str, when: list[Test]) -> None:
        for n, t in enumerate(when):
            at = f"{where}.when.{n}"
            if t.test in ("has", "lacks", "placed"):
                known(at, t.what, items, "item")
            elif t.test in ("state", "not_state"):
                if known(at, t.what, objects, "object") and t.value not in (*objects[t.what][0].states, HIDDEN):
                    out.append(fault(at, f"{t.what} has no state {t.value or '(empty)'}", "Choose one of its states"))
            elif t.test in ("flag", "not_flag"):
                known(at, t.what, flags, "flag")
            elif t.test in ("least", "below"):
                if known(at, t.what, counters, "counter") and not (isinstance(t.value, int) and 0 <= t.value <= 99):
                    out.append(fault(at, "A counter is compared with a number from 0 to 99", "Write a number"))
            elif t.test == "visited":
                known(at, t.what, rooms, "room")
            else:
                known(at, t.what, actors, "person")

    def deeds(where: str, then: list[Deed], entering: bool = False, talking: bool = False, room: Room | None = None) -> None:
        for n, d in enumerate(then):
            at = f"{where}.then.{n}"
            last = n == len(then) - 1
            if d.do == "say":
                if d.what:
                    known(at, d.what, actors, "person")
                if not d.text.strip():
                    out.append(fault(at, "Nothing is said", "Write a text"))
            elif d.do in ("take", "lose", "place"):
                if known(at, d.what, items, "item") and d.do == "place" and not items[d.what].room:
                    out.append(fault(at, f"{d.what} has no place in a room", "Choose a room for it"))
            elif d.do == "state":
                if known(at, d.what, objects, "object") and d.value not in (*objects[d.what][0].states, HIDDEN):
                    out.append(fault(at, f"{d.what} has no state {d.value or '(empty)'}", "Choose one of its states"))
            elif d.do in ("flag", "clear"):
                known(at, d.what, flags, "flag")
            elif d.do == "add":
                if known(at, d.what, counters, "counter") and not (isinstance(d.value, int) and -99 <= d.value <= 99):
                    out.append(fault(at, "A counter changes by a number from -99 to 99", "Write a number"))
            elif d.do in ("show", "hide"):
                known(at, d.what, actors, "person")
            elif d.do == "talk":
                known(at, d.what, talks, "conversation")
                if talking:
                    out.append(fault(at, "A conversation can't begin inside another one", "Use the next part of this one"))
            elif d.do == "go":
                if known(at, d.what, rooms, "room"):
                    if d.at is None:
                        out.append(fault(at, "The place to arrive is missing", "Choose a step on the floor"))
                    else:
                        floor(at, Place(at=d.at), rooms[d.what])
                if entering:
                    out.append(fault(at, "Coming in can't send somebody on to another room", "Do that with a rule for a thing"))
            elif d.do == "walk":
                if d.at is None:
                    out.append(fault(at, "The place to walk to is missing", "Choose a step on the floor"))
                else:
                    floor(at, Place(at=d.at), room)
            elif d.do == "wait":
                if not (isinstance(d.value, int) and 1 <= d.value <= 50):
                    out.append(fault(at, "A wait lasts 1 to 50 tenths of a second", "Write a number"))
            elif d.do == "sound":
                if d.value not in SOUNDS:
                    out.append(fault(at, f"There is no sound {d.value or '(empty)'}", "Choose one of: " + ", ".join(SOUNDS)))
            else:
                known(at, d.what, endings, "ending")
            if d.do in ("talk", "go", "end") and not last:
                out.append(fault(at, f"Nothing can happen after “{d.do}”", "Put it at the end"))

    if known("room", w.room, rooms, "room"):
        floor("place", w.place, rooms[w.room])
    for r in w.rooms:
        here = f"rooms.{r.id}"
        for y, line in enumerate(r.blocks):
            if strange := sorted(set(line) - letters):
                out.append(fault(f"{here}.blocks.{y}", f"There is no block {strange[0]!r}", "Choose a block from the list"))
        for n, d in enumerate(r.decor):
            if known(f"{here}.decor.{n}", d.art, stamps, "picture"):
                w2, h2 = stamps[d.art]["size"]
                if d.at[0] < 0 or d.at[1] < 0 or d.at[0] + w2 > BLOCKS or d.at[1] + h2 > BLOCK_ROWS:
                    out.append(fault(f"{here}.decor.{n}", f"The picture {d.art} does not fit there", "Move it"))
        cells = {(x, y) for y, line in enumerate(r.floor) for x, c in enumerate(line) if c != "."}
        if not cells:
            out.append(fault(f"{here}.floor", "The room has no floor", "Paint some floor"))
        elif len(reach(r.floor, min(cells))) != len(cells):
            out.append(
                fault(f"{here}.floor", "The floor is in separate parts", "Join them: nobody could walk from one to the other")
            )
        people = [a for a in w.actors if a.room == r.id]
        if len(people) > 2:
            out.append(fault(here, f"{len(people)} people are in {r.id}, at most 2 fit", "Move somebody to another room"))
        for o in r.objects:
            at = f"{here}.objects.{o.id}"
            floor(f"{at}.stand", o.stand, r)
            for s, art in o.states.items():
                if art and known(f"{at}.states.{s}", art, stamps, "picture"):
                    w2, h2 = stamps[art]["size"]
                    if o.at[0] + w2 > BLOCKS or o.at[1] + h2 > BLOCK_ROWS:
                        out.append(fault(f"{at}.states.{s}", f"The picture {art} does not fit there", "Move the object"))
            if o.to:
                if known(f"{at}.to", o.to, rooms, "room"):
                    floor(f"{at}.arrive", o.arrive, rooms[o.to])
                tests(at, o.when)
                if o.when and not o.blocked:
                    out.append(fault(f"{at}.blocked", "Nobody says why the way is closed", "Write what the player reads"))
        for n, rule in enumerate(r.enter):
            tests(f"{here}.enter.{n}", rule.when)
            deeds(f"{here}.enter.{n}", rule.then, entering=True, room=r)
        # the C64 looks at things to pick up first, then at the smallest object
        taken: set[tuple[int, int]] = set()
        for o in sorted(r.objects, key=lambda o: o.size[0] * o.size[1]):
            own = {(o.at[0] + a, o.at[1] + b) for a in range(o.size[0]) for b in range(o.size[1])}
            if own <= taken:
                out.append(
                    fault(f"{here}.objects.{o.id}", f"{o.id} is covered by other things: nobody can point at it", "Move it")
                )
            taken |= own if o.state != HIDDEN else set()
        for i in w.items:
            if i.room == r.id and (o := next((o for o in r.objects if o.at == i.at and o.size == (1, 1)), None)):
                out.append(fault(f"{here}.objects.{o.id}", f"{i.id} lies exactly on {o.id} and covers it", "Move one of them"))
    for i in w.items:
        if i.room and known(f"items.{i.id}.room", i.room, rooms, "room"):
            if not (0 <= i.at[0] < BLOCKS and 0 <= i.at[1] < BLOCK_ROWS):
                out.append(fault(f"items.{i.id}.at", f"{i.id} is not inside the room", "Move it"))
            if i.stand is None:
                out.append(fault(f"items.{i.id}.stand", f"Nobody can reach {i.id}", "Choose where one stands to take it"))
            floor(f"items.{i.id}.stand", i.stand, rooms[i.room])
        known(f"items.{i.id}.art", i.art, stamps, "picture")
    for a in w.actors:
        if known(f"actors.{a.id}.room", a.room, rooms, "room"):
            floor(f"actors.{a.id}.place", a.place, rooms[a.room])
            floor(f"actors.{a.id}.stand", a.stand, rooms[a.room])
        if a.talk:
            known(f"actors.{a.id}.talk", a.talk, talks, "conversation")
    things = {*items, *actors, *objects}
    for n, rule in enumerate(w.rules):
        here = f"rules.{n}"
        known(f"{here}.what", rule.what, things, "thing")
        if rule.other:
            known(f"{here}.other", rule.other, things, "thing")
            if rule.verb not in TWO:
                out.append(fault(f"{here}.other", f"“{rule.verb}” takes one thing", "Use USE or GIVE for two things"))
        tests(here, rule.when)
        home = [
            rooms.get(actors[x].room) if x in actors else objects[x][1]
            for x in (rule.what, rule.other)
            if x in actors or x in objects
        ]
        deeds(here, rule.then, room=home[0] if home else None)
    for t in w.talks:
        ids = [n.id for n in t.nodes]
        if len(set(ids)) != len(ids):
            out.append(fault(f"talks.{t.id}", "Two parts have the same name", "Rename one"))
        for node in t.nodes:
            here = f"talks.{t.id}.{node.id}"
            if node.who:
                known(here, node.who, actors, "person")
            if node.choices and all(c.when or c.once for c in node.choices):
                out.append(
                    fault(here, "Every answer has a condition, so there may be none", "Give one answer without a condition")
                )
            for k, c in enumerate(node.choices):
                if c.to and c.to not in ids:
                    out.append(fault(f"{here}.choices.{k}", f"There is no part {c.to}", "Choose a part of this conversation"))
                tests(f"{here}.choices.{k}", c.when)
                deeds(f"{here}.choices.{k}", c.then, talking=True)
                if c.to and any(d.do in ("go", "end") for d in c.then):
                    out.append(fault(f"{here}.choices.{k}", "The conversation goes on after leaving", "Let it end there"))
        leave = _ways_out(t)
        for i in ids:
            if i not in leave:
                out.append(fault(f"talks.{t.id}.{i}", "This conversation can't be left from here", "Add an answer that ends it"))
    for n, h in enumerate(w.hints):
        tests(f"hints.{n}", h.when)
    return out


def _ways_out(t: Talk) -> set[str]:
    """Parts from which the talk can always be left: by answers without conditions, step by step."""
    good: set[str] = set()
    while True:
        more = {
            n.id
            for n in t.nodes
            if n.id not in good
            and (not n.choices or any(not c.when and not c.once and (not c.to or c.to in good) for c in n.choices))
        }
        if not more:
            return good
        good |= more


def reach(floor: list[str], start: tuple[int, int]) -> set[tuple[int, int]]:
    """Steps that can be walked to; corners are not cut."""
    seen, line = {start}, [start]
    while line:
        x, y = line.pop()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (x + dx, y + dy)
            if 0 <= q[0] < STEPS and 0 <= q[1] < STEP_ROWS and floor[q[1]][q[0]] != "." and q not in seen:
                seen.add(q)
                line.append(q)
    return seen
