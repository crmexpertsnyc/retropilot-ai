"""The plan of a new adventure, before its prose: rooms, ways, people, things, steps and endings.

A model writes this plan, a person can change it, and ``build`` makes a whole game of it without a model: doors that open, rules,
conversations, hints and the lines for a wrong or an early try. So the puzzles are proven before a word is polished, and a text
that is missing or too long later never breaks the game. ``texts`` lists every text that may then be written better."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from ...spec import _NUM, Mood, Palette, _number
from . import art
from .arrange import Scene, put_item, put_object, put_person, scene
from .design import NOT_YET, AdventureSpec
from .review import story, wrong
from .world import MAX

Short = Field(pattern=r"^[a-z][a-z0-9_]{0,17}$")


def _ref(what: str) -> Any:
    return Field("", pattern=r"^([a-z][a-z0-9_]{0,17})?$", description=what)


Hair = Literal["short", "long", "cap", "hat", "bald"]
Body = Literal["trousers", "coat"]
LOOKS = (("long", "trousers", 10, 6), ("cap", "trousers", 6, 11), ("hat", "coat", 2, 9), ("bald", "trousers", 5, 11))


class Piece(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Look(Piece):
    hair: Hair = "short"
    body: Body = "coat"
    top: int = Field(3, ge=0, le=15)
    bottom: int = Field(6, ge=0, le=15)


class RoomPlan(Piece):
    id: str = Short
    name: str = Field(min_length=1, max_length=24)
    scene: Scene = "room"
    colors: tuple[int, int] | None = Field(None, description="two colors from 0 to 15, only to change those of the scene")
    about: str = Field("", max_length=300)


class WayPlan(Piece):
    a: str = Short
    b: str = Short
    after: str = _ref("the step that opens it; empty: always open")
    art: Literal["door", "glass door", "gate"] = "door"


class PersonPlan(Piece):
    id: str = Short
    name: str = Field(min_length=1, max_length=16)
    room: str = Short
    about: str = Field("", max_length=300, description="who this is and how they speak")
    hair: Hair | None = None
    body: Body | None = None
    top: int | None = Field(None, ge=0, le=15)
    bottom: int | None = Field(None, ge=0, le=15)


class ThingPlan(Piece):
    id: str = Short
    name: str = Field(min_length=1, max_length=16)
    room: str = Short
    about: str = Field("", max_length=300)
    art: str = Field("", max_length=24)


class ItemPlan(Piece):
    id: str = Short
    name: str = Field(min_length=1, max_length=11)
    room: str = _ref("where it lies; empty: a step gives it")
    about: str = Field("", max_length=300)
    art: str = Field("", max_length=24)


class StepPlan(Piece):
    id: str = Short
    about: str = Field(min_length=1, max_length=300, description="what the player does here and what happens")
    how: Literal["look", "take", "use", "talk", "open", "close", "give", "push", "pull"]
    on: str = Field(pattern=r"^[a-z][a-z0-9_]{0,17}$", description="the thing, person or item it is done to")
    item: str = _ref("what must be carried: used or given, or shown in a talk")
    after: list[str] = Field([], max_length=4, description="steps that must be done before")
    gives: str = _ref("the item the player gets")
    uses_up: bool = Field(False, description="the item is gone afterwards; never when it is needed again")
    ends: str = _ref("the ending that begins here")


class EndPlan(Piece):
    id: str = Short
    title: str = Field(min_length=1, max_length=30)
    about: str = Field("", max_length=300)
    good: bool = True


class Outline(Piece):
    title: str = Field(min_length=1, max_length=21)
    tagline: str = Field("", max_length=32)
    premise: str = Field("", max_length=400)
    tone: str = Field("", max_length=120)
    audience: str = Field("", max_length=80)
    mood: Mood = "calm"
    palette: Palette = "violet"
    hero: Look = Look()
    start: str = Short
    rooms: list[RoomPlan] = Field(min_length=1, max_length=MAX["rooms"])
    ways: list[WayPlan] = Field([], max_length=20)
    people: list[PersonPlan] = Field([], max_length=MAX["actors"])
    things: list[ThingPlan] = Field([], max_length=48)
    items: list[ItemPlan] = Field([], max_length=MAX["items"])
    steps: list[StepPlan] = Field(min_length=1, max_length=20)
    endings: list[EndPlan] = Field(min_length=1, max_length=MAX["endings"])
    words: dict[str, str] = Field({}, max_length=20, description="names and terms to use the same way everywhere")
    assumed: list[str] = Field([], max_length=10, description="what the wish left open and you decided")
    smaller: list[str] = Field([], max_length=10, description="what was asked for and is smaller or missing here, and why")


# ------------------------------------------------------------------ the wish
COUNTED = {
    "rooms": (r"rooms?|scenes?|locations?|places", MAX["rooms"]),
    "people": (r"people|persons?|characters?|npcs?", MAX["actors"]),
    "endings": (r"endings?|conclusions?|finales?", MAX["endings"]),
}


def wanted(text: str) -> tuple[dict[str, int], list[str]]:
    """The numbers a wish names as far as they are possible, and in words what is smaller or left out. Nothing goes silently."""
    low, out, said = " ".join(text.lower().split()), {}, []
    for kind, (words, most) in COUNTED.items():
        if m := re.search(rf"\b{_NUM}[ -]+(?:\w+ ){{0,2}}?(?:{words})\b", low):
            n = _number(m[1])
            if n > most:
                said.append(f"You asked for {n} {kind}; at most {most} fit into a game for the C64.")
            if n:
                out[kind] = min(n, most)
    if missing := [what for p, what in NOT_YET if re.search(p, low)]:
        said.append(f"This engine can't do these yet, so they are not in the game: {'; '.join(missing)}.")
    return out, said


def complaints(exc: ValidationError) -> list[str]:
    """What does not fit, with the place, in words a model and a person can use."""
    return [f"{'.'.join(map(str, e['loc'])) or 'answer'}: {e['msg'].removeprefix('Value error, ')}" for e in exc.errors()[:8]]


def loose(o: Outline, asked: dict[str, int]) -> list[str]:
    """What is wrong in the plan itself, before a game is made of it."""
    out: list[str] = []
    rooms, people, things = {r.id for r in o.rooms}, {p.id for p in o.people}, {t.id for t in o.things}
    items, steps, ends = {i.id: i for i in o.items}, {s.id: n for n, s in enumerate(o.steps)}, {e.id for e in o.endings}
    every = [x.id for x in (*o.rooms, *o.people, *o.things, *o.items, *o.endings)]
    out += [f"The id {n} is used {every.count(n)} times" for n in sorted(set(every)) if every.count(n) > 1]
    if len(steps) != len(o.steps):
        out.append("Two steps have the same id")
    if o.start not in rooms:
        out.append(f"start: there is no room {o.start}")
    for x in (*o.people, *o.things, *(i for i in o.items if i.room)):
        if x.room not in rooms:
            out.append(f"{x.id}: there is no room {x.room}")
    for w in o.ways:
        out += [f"The way {w.a} to {w.b}: there is no room {r}" for r in (w.a, w.b) if r not in rooms]
        if w.a == w.b:
            out.append(f"The way {w.a} to {w.b} leads nowhere")
        if w.after and w.after not in steps:
            out.append(f"The way {w.a} to {w.b}: there is no step {w.after}")
    pairs = [frozenset((w.a, w.b)) for w in o.ways]
    if len(set(pairs)) != len(pairs):
        out.append("Two ways join the same rooms: keep one")
    given: list[str] = []
    for n, s in enumerate(o.steps):
        if s.on not in people | things | items.keys():
            out.append(f"Step {s.id}: there is nothing called {s.on}")
        if s.how in ("talk", "give") and s.on not in people:
            out.append(f"Step {s.id}: “{s.how}” needs a person")
        if s.how == "give" and not s.item:
            out.append(f"Step {s.id}: “give” needs an item")
        if s.how == "take" and s.on not in items:
            out.append(f"Step {s.id}: “take” is for an item that lies in a room")
        if s.item and s.item not in items:
            out.append(f"Step {s.id}: there is no item {s.item}")
        if s.item and s.item == s.on:
            out.append(f"Step {s.id}: {s.item} can't be used with itself")
        if s.gives and s.gives not in items:
            out.append(f"Step {s.id}: there is no item {s.gives}")
        elif s.gives:
            given.append(s.gives)
            if items[s.gives].room:
                out.append(f"Step {s.id}: {s.gives} lies in a room already. Leave its room empty, or don't give it")
        if s.ends and s.ends not in ends:
            out.append(f"Step {s.id}: there is no ending {s.ends}")
        for a in s.after:
            if a not in steps:
                out.append(f"Step {s.id}: there is no step {a}")
            elif steps[a] >= n:
                out.append(f"Step {s.id} comes after {a}, so {a} has to be listed first")
    lost = [i.id for i in o.items if not i.room and i.id not in given]
    out += [f"Nobody gets the item {i}: give it a room, or let a step give it" for i in lost]
    out += [f"No step leads to the ending {e}" for e in sorted(ends - {s.ends for s in o.steps})]
    for kind, n in asked.items():
        have = len(getattr(o, kind))
        if have != n and not o.smaller:
            out.append(f"{n} {kind} were asked for and there are {have}. Make it {n}, or say why in “smaller”")
    return out[:8]


# ------------------------------------------------------------------ from the plan to a game
def _said(who: str, text: str) -> dict[str, Any]:
    return {"do": "say", "what": who, "text": text}


def _first(text: str, most: int) -> str:
    """A short line of a longer text, cut at a word."""
    text = " ".join(text.split())
    if len(text) <= most:
        return text
    return text[: most - 2].rsplit(" ", 1)[0].rstrip(".,;:") + "..."


def build(o: Outline) -> tuple[AdventureSpec, list[dict[str, Any]], list[str]]:
    """(the game, its texts that can be written better, remarks). Raises ``ValueError`` when it can't be made."""
    stamps, notes, slots = art.starter()[1], [], []
    people, items = {p.id: p for p in o.people}, {i.id: i for i in o.items}
    things = {t.id: t for t in o.things}
    rooms = {r.id: {"id": r.id, "name": r.name, **scene(r.scene, r.colors), "objects": []} for r in o.rooms}
    w: dict[str, Any] = {"hero": o.hero.model_dump(), "room": o.start, "rooms": list(rooms.values()), "items": [], "actors": []}
    w |= {"intro": o.premise, "flags": [f"did_{s.id}" for s in o.steps], "talks": [], "rules": [], "hints": []}
    w["endings"] = [{"id": e.id, "title": e.title, "text": e.about, "good": e.good} for e in o.endings]
    if any(s.id for s in o.steps if f"did_{s.id}" in {*rooms, *people, *items, *things}):
        raise ValueError("An id begins with did_")

    def slot(path: str, room: str, what: str, most: int = 220) -> None:
        slots.append({"path": path, "room": room, "what": what, "most": most})

    def picture(x: ThingPlan | ItemPlan, kinds: tuple[str, ...], instead: str) -> str:
        if x.art in stamps and stamps[x.art]["kind"] in kinds:
            return x.art
        if x.art:
            notes.append(f"There is no picture “{x.art}” for {x.name}. It looks like a {instead} until you draw one.")
        return instead

    slot("intro", o.start, f"the beginning: {o.premise}", 300)
    doors: dict[str, list[str]] = {}
    for n, way in enumerate(o.ways):
        ids = {x: i if len(i := f"way_{x}_{y}") <= 24 else f"way_{n}_{x}"[:24] for x, y in ((way.a, way.b), (way.b, way.a))}
        for here, there in ((way.a, way.b), (way.b, way.a)):
            d: dict[str, Any] = {"id": ids[here], "name": _first(rooms[there]["name"], 16), "to": there}
            is_open = {"door": "door open", "gate": "gate open"}.get(way.art, way.art)
            if way.after:
                d |= {"states": {"locked": way.art, "open": is_open}, "state": "locked", "blocked": "It is locked."}
                d["when"] = [{"test": "state", "what": ids[here], "value": "open"}]
                doors.setdefault(way.after, []).append(ids[here])
            else:
                d["states"] = {"normal": is_open}
            put_object(w, rooms[here], d, way=True)
            rooms[here]["objects"].append(d)
            if way.after:
                why = f"why the way to {d['name']} is closed; a clue, no solution"
                slot(f"rooms.{here}.objects.{d['id']}.blocked", here, why, 150)
    for a, b in ((x, y) for x in rooms.values() for y in rooms.values()):
        for d in a["objects"]:
            if d["to"] == b["id"]:
                back = next(x for x in b["objects"] if x["to"] == a["id"])
                d["arrive"] = {"at": back["stand"]["at"], "face": "front"}
    for t in o.things:
        states = {"normal": picture(t, ("sign", "window", "furniture", "machine", "hanging", "door", "outside"), "crate")}
        thing: dict[str, Any] = {"id": t.id, "name": t.name, "look": t.about, "states": states}
        put_object(w, rooms[t.room], thing)
        rooms[t.room]["objects"].append(thing)
        slot(f"rooms.{t.room}.objects.{t.id}.look", t.room, f"looking at {t.name}: {t.about}")
    guarded = {s.on for s in o.steps if s.how == "take"}
    for i in o.items:
        item: dict[str, Any] = {"id": i.id, "name": i.name, "look": i.about, "room": i.room}
        item["art"] = picture(i, ("thing",), "small box")
        if i.room:
            put_item(w, rooms[i.room], item)
        item["takes"] = i.id not in guarded
        w["items"].append(item)
        home = i.room or next((_home(o, s) for s in o.steps if s.gives == i.id), o.start)
        slot(f"items.{i.id}.look", home, f"looking at {i.name}: {i.about}")
    for n, p in enumerate(o.people):
        look = dict(zip(("hair", "body", "top", "bottom"), LOOKS[n % 4], strict=True))
        look |= {k: v for k in look if (v := getattr(p, k)) is not None}
        who = {"id": p.id, "name": p.name, "room": p.room, "look": p.about, "talk": f"talk_{p.id}", **look}
        put_person(w, rooms[p.room], who)
        w["actors"].append(who)
        slot(f"actors.{p.id}.look", p.room, f"looking at {p.name}: {p.about}", 160)
        w["talks"].append(_talk(o, p, doors, slot))
    start = rooms[o.start]
    taken = [a["place"]["at"][0] for a in w["actors"] if a["room"] == o.start]
    column = next((x for x in (4, 9, 14, 17) if all(abs(x - t) >= 3 for t in taken)), 9)
    w["place"] = {"at": (column, 9), "face": "right"}
    if start["floor"][9][column] == ".":
        raise ValueError("The first room has no floor")

    # the steps, most wanted first; then what is said when it is too early
    early: dict[tuple[str, str, str], str] = {}
    for s in o.steps:
        home = _home(o, s)
        if s.how != "talk":
            pair = bool(s.item) and s.how in ("use", "give")
            what, other = (s.item, s.on) if pair else (s.on, "")
            when = _when(s, carried=not pair)
            n = len(w["rules"])
            then = _then(s, doors, s.on in people)
            w["rules"].append({"verb": s.how, "what": what, "other": other, "when": when, "then": then})
            slot(f"rules.{n}.then.0.text", home, f"when it works: {s.about}")
            if len(when) > 1:
                early.setdefault((s.how, what, other), s.id)
        ready = _when(s, carried=True, pair=True)
        w["hints"].append({"when": ready, "lines": [_first(f"Think about {_name(o, s.on)}.", 200), s.about]})
        n = len(w["hints"]) - 1
        slot(f"hints.{n}.lines.0", home, f"a nudge without the answer, for: {s.about}", 120)
        slot(f"hints.{n}.lines.1", home, f"nearly the answer, for: {s.about}", 160)
    for (verb, what, other), ident in early.items():
        s = next(x for x in o.steps if x.id == ident)
        n = len(w["rules"])
        speaker = s.on if s.on in people else ""
        when = [{"test": "not_flag", "what": f"did_{ident}"}]
        w["rules"].append({"verb": verb, "what": what, "other": other, "when": when, "then": [_said(speaker, "Not yet.")]})
        slot(f"rules.{n}.then.0.text", _home(o, s), f"tried too early, with a clue about what is missing: {s.about}", 160)
    for e in o.endings:
        last = next((s for s in o.steps if s.ends == e.id), None)
        slot(f"endings.{e.id}.text", _home(o, last) if last else o.start, f"the ending “{e.title}”: {e.about}", 300)
    try:
        spec = AdventureSpec(title=o.title, tagline=o.tagline, mood=o.mood, palette=o.palette, world=w)
    except ValidationError as exc:
        raise ValueError("; ".join(complaints(exc)[:4])) from None
    return spec, slots, notes


def _name(o: Outline, ident: str) -> str:
    return next((x.name for x in (*o.people, *o.things, *o.items) if x.id == ident), ident)


def _home(o: Outline, s: StepPlan) -> str:
    """The room a step belongs to, for writing its texts together with the others of that room."""
    return next((x.room for x in (*o.people, *o.things, *o.items) if x.id == s.on and x.room), o.start)


def _when(s: StepPlan, carried: bool, pair: bool = False) -> list[dict[str, Any]]:
    out = [{"test": "not_flag", "what": f"did_{s.id}"}, *({"test": "flag", "what": f"did_{a}"} for a in s.after)]
    if s.item and (carried or pair):
        out.append({"test": "has", "what": s.item})
    return out


def _then(s: StepPlan, doors: dict[str, list[str]], person: bool) -> list[dict[str, Any]]:
    out = [_said(s.on if person else "", s.about), {"do": "flag", "what": f"did_{s.id}"}]
    if s.how == "take":
        out.append({"do": "take", "what": s.on})
    if s.uses_up and s.item:
        out.append({"do": "lose", "what": s.item})
    if s.gives:
        out.append({"do": "take", "what": s.gives})
    out += [{"do": "state", "what": d, "value": "open"} for d in doors.get(s.id, [])]
    out.append({"do": "end", "what": s.ends} if s.ends else {"do": "sound", "value": "door" if s.id in doors else "good"})
    return out


def _talk(o: Outline, p: PersonPlan, doors: dict[str, list[str]], slot: Any) -> dict[str, Any]:
    """Hello, the steps that are done by talking, up to two things to ask about, and goodbye."""
    steps = [s for s in o.steps if s.how == "talk" and s.on == p.id]
    if len(steps) > 5:
        raise ValueError(f"{p.name} has {len(steps)} steps done by talking, at most 5 fit. Use give or use for some")
    talk = f"talks.talk_{p.id}"
    slot(f"{talk}.hello.say", p.room, f"{p.name} greets the player. {p.about}")
    nodes: list[dict[str, Any]] = [{"id": "hello", "who": p.id, "say": f"{p.name} looks at you."}]
    choices: list[dict[str, Any]] = []
    for s in steps:
        slot(f"{talk}.hello.choices.{len(choices)}.say", p.room, f"what the player says to do this: {s.about}", 36)
        slot(f"{talk}.hello.choices.{len(choices)}.then.0.text", p.room, f"{p.name} answers, and it works: {s.about}")
        choices.append({"say": _first(s.about, 36), "when": _when(s, carried=True), "then": _then(s, doors, True)})
    for n, topic in enumerate(("this place", "yourself")[: 5 - len(steps)], 1):
        slot(f"{talk}.hello.choices.{len(choices)}.say", p.room, f"a question for {p.name} about {topic}", 36)
        slot(f"{talk}.topic_{n}.say", p.room, f"what {p.name} answers about {topic}. {p.about}")
        choices.append({"say": f"Tell me about {topic}.", "to": f"topic_{n}"})
        nodes.append({"id": f"topic_{n}", "who": p.id, "say": p.about or "There is not much to tell."})
    nodes[0]["choices"] = [*choices, {"say": "Goodbye."}]
    return {"id": f"talk_{p.id}", "nodes": nodes}


def checked(data: Any, asked: dict[str, int]) -> tuple[Outline | None, list[str]]:
    """The plan when it is good: it has a game that can be built, finished and never leaves a player stuck. Else what is wrong."""
    try:
        o = Outline.model_validate(data)
    except ValidationError as exc:
        return None, complaints(exc)
    if bad := loose(o, asked):
        return o, bad
    try:
        spec, _, _ = build(o)
    except ValueError as exc:
        return o, [str(exc)]
    return o, trouble(spec)


def trouble(spec: AdventureSpec) -> list[str]:
    """Faults, too much for the memory, or a story that can't be finished."""
    if bad := wrong(spec):
        return [f"{f['where']}: {f['message']}. {f['fix']}" for f in bad[:8]]
    found = story(spec)
    return [f"{f['message']}. {f['fix']}" for f in found["findings"][:8]] if found["verdict"] == "broken" else []


__all__ = ["Outline", "build", "checked", "complaints", "loose", "trouble", "wanted"]
