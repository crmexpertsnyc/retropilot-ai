"""The rules of an adventure without a computer around them: the same tables the C64 reads, played by Python.

``Rulebook`` puts everything that can happen into chains of one shape, first match wins. ``Game`` plays them, and ``explore``
looks at every state a player can bring about. The C64 program is made from the same chains, so both can be compared after
each action."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any

from .world import CARRIED, GONE, HIDDEN, LINES, PLACED, TWO, VERBS, Deed, Test, World

EQ, NE, GE, LT = 1, 2, 3, 4


@dataclass(frozen=True)
class Entry:
    """One line of a chain: verb, second thing, conditions (op, variable, value), and what happens."""

    verb: str
    other: str
    when: tuple[tuple[int, int, int], ...]
    then: tuple[tuple[Any, ...], ...]
    source: str = ""


class Rulebook:
    def __init__(self, w: World):
        self.world = w
        self.objects = {o.id: o for r in w.rooms for o in r.objects}
        self.home = (
            {o.id: r.id for r in w.rooms for o in r.objects} | {i.id: i.room for i in w.items} | {a.id: a.room for a in w.actors}
        )
        self.items, self.actors = {i.id: i for i in w.items}, {a.id: a for a in w.actors}
        self.rooms = [r.id for r in w.rooms]
        self.things = [*self.items, *self.objects, *self.actors]
        self.talks = {(t.id, n.id): n for t in w.talks for n in t.nodes}
        self.first = {t.id: t.nodes[0].id for t in w.talks}
        self.names: list[str] = []
        self.start: list[int] = []
        for i in w.items:
            self._var(i.id, CARRIED if i.carried else PLACED if i.room else GONE)
        for o in self.objects.values():
            self._var(o.id, self.state(o.id, o.state))
        for a in w.actors:
            self._var(a.id, int(a.present))
        for f in w.flags:
            self._var(f, 0)
        for c in w.counters:
            self._var(c, 0)
        for r in self.rooms:
            self._var(r, 0)
        self.chains: dict[str, list[Entry]] = {t: [] for t in self.things}
        self._rules()
        self.enter = {
            r.id: [self._entry("", "", x.when, x.then, x.once, f"rooms.{r.id}.enter.{n}") for n, x in enumerate(r.enter)]
            for r in w.rooms
        }
        self.answers = {
            key: [
                self._entry("", "", c.when, c.then, c.once, f"talks.{key[0]}.{key[1]}.choices.{k}")
                for k, c in enumerate(n.choices)
            ]
            for key, n in self.talks.items()
        }
        self.hints = [(self._tests(h.when), h.lines) for h in w.hints]
        every = [*(e for c in (*self.chains.values(), *self.enter.values(), *self.answers.values()) for e in c)]
        asked = {n for e in every for _, n, _ in e.when} | {self.var(t) for t in self.things}
        self.matters = sorted(asked)
        self.lines = {v: w.lines.get(v) or LINES[v] for v in VERBS}

    def _var(self, name: str, value: int) -> int:
        self.names.append(name)
        self.start.append(value)
        return len(self.names) - 1

    def var(self, name: str) -> int:
        return self.names.index(name)

    def given(self, values: dict[str, Any]) -> list[int]:
        """The memory of a game that begins with some things changed, for trying something. Unknown names are refused."""
        out = list(self.start)
        for name, value in values.items():
            if name not in self.names or isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"The test can't set {str(name)[:60]}")
            most = 2 if name in self.items else len(self.objects[name].states) if name in self.objects else 1
            if name in self.world.counters:
                most = 99
            if not 0 <= value <= most or value == PLACED and name in self.items and not self.items[name].room:
                raise ValueError(f"{name} can't be {value}")
            out[self.var(name)] = value
        return out

    def state(self, obj: str, name: Any) -> int:
        """0: gone, and from 1 the states in their order."""
        return 0 if name == HIDDEN else list(self.objects[obj].states).index(str(name)) + 1

    def _tests(self, when: list[Test]) -> tuple[tuple[int, int, int], ...]:
        kinds = {
            "has": (EQ, CARRIED),
            "lacks": (NE, CARRIED),
            "placed": (EQ, PLACED),
            "flag": (EQ, 1),
            "not_flag": (EQ, 0),
            "visited": (EQ, 1),
            "here": (EQ, 1),
            "away": (EQ, 0),
        }
        out = []
        for t in when:
            if t.test in ("state", "not_state"):
                out.append((EQ if t.test == "state" else NE, self.var(t.what), self.state(t.what, t.value)))
            elif t.test in ("least", "below"):
                out.append((GE if t.test == "least" else LT, self.var(t.what), int(t.value)))
            else:
                out.append((kinds[t.test][0], self.var(t.what), kinds[t.test][1]))
        return tuple(out)

    def _deed(self, d: Deed) -> tuple[Any, ...]:
        put = {"take": CARRIED, "lose": GONE, "place": PLACED, "flag": 1, "clear": 0, "show": 1, "hide": 0}
        if d.do in put:
            return "set", self.var(d.what), put[d.do]
        if d.do == "state":
            return "set", self.var(d.what), self.state(d.what, d.value)
        if d.do == "add":
            return "add", self.var(d.what), int(d.value)
        if d.do == "say":
            return "say", d.what, d.text
        if d.do == "talk":
            return "talk", d.what, self.first[d.what]
        if d.do == "go":
            return "go", d.what, d.at, d.face or "front"
        if d.do == "walk":
            return "walk", d.at, d.face or "front"
        return d.do, d.value if d.do in ("wait", "sound") else d.what

    def _entry(self, verb: str, other: str, when: list[Test], then: list[Deed], once: bool, source: str) -> Entry:
        tests, deeds = self._tests(when), tuple(self._deed(d) for d in then)
        if once:
            n = self._var(f"once:{source}", 0)
            tests, deeds = ((EQ, n, 0), *tests), (("set", n, 1), *deeds)
        return Entry(verb, other, tests, deeds, source)

    def _rules(self) -> None:
        """What a person wrote comes first, then what follows from the things themselves."""
        w = self.world
        for n, r in enumerate(w.rules):
            e = self._entry(r.verb, r.other, r.when, r.then, r.once, f"rules.{n}")
            self.chains[r.what].append(e)
            if r.other and r.verb == "use" and r.other != r.what:  # A with B is the same as B with A
                self.chains[r.other].append(Entry(r.verb, r.what, e.when, e.then, e.source))
        for o in self.objects.values():
            if o.to:
                go = ("go", o.to, o.arrive.at, o.arrive.face)
                closed = [Entry("walk", "", (), (("say", "", o.blocked),), f"{o.id}.blocked")] if o.when else []
                self.chains[o.id] += [Entry("walk", "", self._tests(o.when), (go,), f"{o.id}.to"), *closed]
        for a in w.actors:
            if a.talk:
                self.chains[a.id].append(Entry("talk", "", (), (("talk", a.talk, self.first[a.talk]),), f"{a.id}.talk"))
        for i in w.items:
            if i.takes and i.room:
                got = (("set", self.var(i.id), CARRIED), ("sound", "pick up"))
                self.chains[i.id].append(Entry("take", "", ((EQ, self.var(i.id), PLACED),), got, f"{i.id}.takes"))
        for t in self.things:
            thing = self.items.get(t) or self.objects.get(t) or self.actors[t]
            for v, text in thing.replies.items():
                self.chains[t].append(Entry(v, "", (), (("say", "", text),), f"{t}.replies.{v}"))
            if thing.look:
                self.chains[t].append(Entry("look", "", (), (("say", "", thing.look),), f"{t}.look"))


def holds(tests: tuple[tuple[int, int, int], ...], v: list[int] | tuple[int, ...]) -> bool:
    return all(v[n] == x if op == EQ else v[n] != x if op == NE else v[n] >= x if op == GE else v[n] < x for op, n, x in tests)


@dataclass
class Game:
    """A game in progress. ``act`` and ``choose`` are all a player can do; walking changes nothing that rules can see."""

    book: Rulebook
    vars: list[int] = field(default_factory=list)
    room: str = ""
    node: tuple[str, str] | None = None
    ended: str = ""
    said: list[tuple[str, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.vars:
            self.vars = list(self.book.start)
            self._go(self.book.world.room)

    def copy(self) -> Game:
        return Game(self.book, list(self.vars), self.room, self.node, self.ended)

    @property
    def key(self) -> tuple[Any, ...]:
        """What the future depends on. A flag that no rule asks for makes no new state."""
        return tuple([self.vars[n] for n in self.book.matters]), self.room, self.node, self.ended

    def _go(self, room: str) -> None:
        self.room = room
        self.vars[self.book.var(room)] = 1
        for e in self.book.enter[room]:
            if holds(e.when, self.vars):
                self._run(e.then)
                break

    def visible(self, thing: str) -> bool:
        """Carried, or there to be seen in this room."""
        b, v = self.book, self.vars[self.book.var(thing)]
        if thing in b.items:
            return v == CARRIED or v == PLACED and b.home[thing] == self.room
        return v > 0 and b.home[thing] == self.room

    def reachable(self, thing: str) -> bool:
        o = self.book.objects.get(thing)
        return o is None or o.stand is not None

    def pairs(self, thing: str) -> bool:
        """Only something carried asks for a second thing."""
        b = self.book
        return thing in b.items and not b.items[thing].alone and self.vars[b.var(thing)] == CARRIED

    def _run(self, then: tuple[tuple[Any, ...], ...]) -> None:
        for d in then:
            if d[0] == "set":
                self.vars[d[1]] = d[2]
            elif d[0] == "add":
                self.vars[d[1]] = max(0, min(99, self.vars[d[1]] + d[2]))
            elif d[0] == "say":
                self.said.append((d[1], d[2]))
            elif d[0] == "talk":
                self._open((d[1], d[2]))
            elif d[0] == "go":
                self._go(d[1])
            elif d[0] == "end":
                self.ended = d[1]

    def _open(self, node: tuple[str, str]) -> None:
        n = self.book.talks[node]
        if n.say:
            self.said.append((n.who, n.say))
        self.node = node if n.choices else None

    def act(self, verb: str, what: str, other: str = "") -> bool:
        """Whether a rule was found; if not, the line for this verb is said."""
        if self.ended or self.node or not self.visible(what) or other and not (self.visible(other) and self.pairs(what)):
            return False
        far = [t for t in (what, other) if t and not self.reachable(t)]
        if far and verb != "look":
            self.said.append(("", "I can't reach that."))
            return False
        if verb == "give" and other in self.book.actors or verb == "use" or not other:
            for e in self.book.chains[what]:
                if e.verb == verb and e.other == other and holds(e.when, self.vars):
                    self._run(e.then)
                    return True
        self.said.append(("", self.book.lines[verb]))
        return False

    def answers(self) -> list[int]:
        """The answers that can be given now."""
        return [k for k, e in enumerate(self.book.answers[self.node]) if holds(e.when, self.vars)] if self.node else []

    def choose(self, k: int) -> None:
        if k not in self.answers():
            raise ValueError("That answer can't be given now.")
        talk, node = self.node
        choice = self.book.talks[self.node].choices[k]
        self.node = None
        self._run(self.book.answers[(talk, node)][k].then)
        if choice.to and not self.ended:
            self._open((talk, choice.to))

    def moves(self) -> list[tuple[Any, ...]]:
        """What could change something now: ("say", answer) in a conversation, else (verb, thing, other thing)."""
        if self.ended:
            return []
        if self.node:
            return [("say", k) for k in self.answers()]
        out = []
        for t, chain in self.book.chains.items():
            if not self.visible(t):
                continue
            seen = set()
            for e in chain:
                key = (e.verb, e.other)
                if key in seen or not holds(e.when, self.vars):
                    continue
                seen.add(key)
                if e.other and not (self.visible(e.other) and self.pairs(t)):
                    continue
                if e.verb != "look" and not (self.reachable(t) and (not e.other or self.reachable(e.other))):
                    continue
                if any(d[0] in ("set", "add", "talk", "go", "end") for d in e.then):
                    out.append((e.verb, t, e.other))
        return out

    def play(self, move: tuple[Any, ...]) -> None:
        self.choose(move[1]) if move[0] == "say" else self.act(*move)


def explore(book: Rulebook, most: int = 40_000) -> dict[str, Any]:
    """Every state that can be reached, with wrong choices too: the shortest way to each ending, and states from which no good
    ending can be reached any more. ``complete`` is False when there were more states than ``most``; then nothing is certain."""
    first = Game(book)
    before: dict[Any, tuple[Any, Any] | None] = {first.key: None}
    after: dict[Any, list[Any]] = {}
    line, games, complete, ends = deque([first.key]), {first.key: first}, True, {}
    used: set[str] = set()
    while line:
        key = line.popleft()
        g = games.pop(key)
        if g.ended:
            ends.setdefault(g.ended, key)
            continue
        after[key] = []
        for m in g.moves():
            n = g.copy()
            n.play(m)
            used.add(_source(g, m))
            if n.key not in before:
                if len(before) >= most:
                    complete = False
                    continue
                before[n.key] = (key, m)
                games[n.key] = n
                line.append(n.key)
            after[key].append(n.key)
        if not complete:
            break

    def way(key: Any) -> list[tuple[Any, ...]]:
        out = []
        while before[key]:
            key, m = before[key]
            out.append(m)
        return out[::-1]

    good = {e.id for e in book.world.endings if e.good}
    back: dict[Any, list[Any]] = {}
    for a, many in after.items():
        for b in many:
            back.setdefault(b, []).append(a)
    alive = {k for k in before if k[3] in good}
    todo = list(alive)
    while todo:
        for a in back.get(todo.pop(), []):
            if a not in alive:
                alive.add(a)
                todo.append(a)
    dead = [k for k in after if k not in alive] if complete else []
    return {
        "complete": complete,
        "states": len(before),
        "endings": {e: way(k) for e, k in ends.items()},
        "missing": [e.id for e in book.world.endings if e.id not in ends] if complete else [],
        "dead": len(dead),
        "dead_way": way(dead[0]) if dead else [],  # the first one found is one of the nearest
        "used": used,
        "rooms": {k[1] for k in before},
    }


def _source(g: Game, m: tuple[Any, ...]) -> str:
    if m[0] == "say":
        return g.book.answers[g.node][m[1]].source
    verb, what, other = m
    return next(e.source for e in g.book.chains[what] if e.verb == verb and e.other == other and holds(e.when, g.vars))


def sentence(book: Rulebook, m: tuple[Any, ...]) -> str:
    """A move in words. For an answer in a conversation only its number is known here."""
    if m[0] == "say":
        return f"Answer {m[1] + 1}"
    name = {t.id: t.name for t in (*book.items.values(), *book.objects.values(), *book.actors.values())}
    verbs = {"walk": "Walk to", "look": "Look at", "take": "Pick up", "talk": "Talk to"}
    link = {"use": "with", "give": "to"}.get(m[0], "")
    return f"{verbs.get(m[0], m[0].capitalize())} {name[m[1]]}" + (f" {link} {name[m[2]]}" if m[2] else "")


__all__ = ["EQ", "GE", "LT", "NE", "TWO", "Entry", "Game", "Rulebook", "explore", "holds", "sentence"]
