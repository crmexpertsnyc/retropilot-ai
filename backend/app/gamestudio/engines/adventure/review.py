"""What the studio can say about an adventure without building it: what does not fit, what it needs, whether the story works."""

from __future__ import annotations

from typing import Any

from . import art, limits, room_blocks, sizes
from .design import AdventureSpec
from .model import Game, Rulebook, explore, holds, sentence
from .world import CARRIED, fault, faults


def wrong(spec: AdventureSpec) -> list[dict[str, str]]:
    """What has to be put right before it can be built."""
    blocks, stamps = art.kit(spec.world)
    return faults(spec.world, stamps, set(blocks)) or limits(spec)


def words(book: Rulebook, way: list[tuple[Any, ...]]) -> list[str]:
    """A way through the story in words, with what is answered."""
    g, out = Game(book), []
    for m in way:
        out.append(f"Say: {book.talks[g.node].choices[m[1]].say}" if m[0] == "say" else sentence(book, m))
        g.play(m)
    return out


def story(spec: AdventureSpec, most: int = 40_000) -> dict[str, Any]:
    """Every state a player can bring about, wrong choices too. When there are too many, it says that nothing is certain."""
    book = Rulebook(spec.world)
    found = explore(book, most)
    ends = {e.id: e for e in spec.world.endings}
    out: list[dict[str, str]] = []
    if found["complete"]:
        for e in found["missing"]:
            out.append(
                fault(f"endings.{e}", f"Nobody can reach the ending “{ends[e].title}”", "Look at what its last step needs")
            )
        if found["dead"] and any(ends[e].good for e in found["endings"]):
            last = words(book, found["dead_way"][-1:]) if len(found["dead_way"]) == 1 else words(book, found["dead_way"])[-1:]
            said = (
                f"A player can get stuck without noticing: after “{last[0] if last else 'the beginning'}” no good ending is left"
            )
            out.append(fault("rules", said, "Give another way, don't take the thing away, or make it a bad ending"))
        for r in spec.world.rooms:
            if r.id not in found["rooms"]:
                out.append(fault(f"rooms.{r.id}", f"Nobody can come into “{r.name}”", "Add a way to it, or open one"))
        seen = {n for n in range(len(spec.world.rules)) if f"rules.{n}" in found["used"]}
    else:
        seen = set()
    changing = [n for n, r in enumerate(spec.world.rules) if any(d.do not in ("say", "sound", "wait", "walk") for d in r.then)]
    return {
        "verdict": "inconclusive" if not found["complete"] else "solvable" if _fine(found, ends) else "broken",
        "states": found["states"],
        "endings": [
            {"id": e, "title": ends[e].title, "good": ends[e].good, "way": words(book, w)} for e, w in found["endings"].items()
        ],
        "dead": found["dead"],
        "dead_way": words(book, found["dead_way"]),
        "never": [f"rules.{n}" for n in changing if n not in seen] if found["complete"] else [],
        "findings": out,
    }


def _fine(found: dict[str, Any], ends: dict[str, Any]) -> bool:
    return not found["dead"] and any(ends[e].good for e in found["endings"])


def review(spec: AdventureSpec) -> dict[str, Any]:
    """For the editor. The story is only looked at when everything it names exists."""
    bad = wrong(spec)
    try:
        blocks = room_blocks(spec)  # also counted while something else is wrong
    except (KeyError, IndexError, ValueError):
        blocks = None
    return {
        "faults": bad,
        "blocks": blocks,
        "sizes": sizes(spec) if not bad else None,
        "story": story(spec) if not bad else None,
    }


def step(spec: AdventureSpec, state: dict[str, Any] | None, move: list[Any] | None) -> dict[str, Any]:
    """One step through the story without a C64: for trying a conversation or a puzzle with any state. Nothing is kept here; the
    state goes out and comes back. It says what was looked at, and which conditions were not true."""
    if bad := faults(spec.world, *_kit(spec)):
        raise ValueError(f"{bad[0]['message']}. {bad[0]['fix']}")
    book = Rulebook(spec.world)
    names = {t.id: t.name for t in (*book.items.values(), *book.objects.values(), *book.actors.values())}
    if state is None:
        g = Game(book)
        if spec.world.intro:
            g.said.insert(0, ("", spec.world.intro))
    else:
        room, node = state.get("room") or spec.world.room, state.get("node")
        if room not in book.rooms:
            raise ValueError("There is no such room")
        if node and tuple(node) not in book.talks:
            raise ValueError("There is no such part of a conversation")
        ended = next((e.id for e in spec.world.endings if e.id == state.get("ended")), "")
        g = Game(book, book.given(state.get("vars") or {}), room, None, ended)
        if state.get("arrive"):
            g._go(room)
        if node and state.get("say"):
            g._open(tuple(node))
        elif node:
            g.node = tuple(node)
    was, looked = list(g.vars), []
    if move:
        if move[0] == "say":
            k = int(move[1])
            g.choose(k)
        else:
            verb, what, other = str(move[0]), str(move[1]), str(move[2]) if len(move) > 2 and move[2] else ""
            if what not in book.chains or other and other not in book.chains or verb not in book.lines:
                raise ValueError("There is no such thing")
            for e in book.chains[what]:
                if e.verb == verb and e.other == other:
                    fits = [holds((t,), g.vars) for t in e.when]
                    looked.append({"source": e.source, "fits": fits})
                    if all(fits):
                        break
            g.act(verb, what, other)
    end = next((e for e in spec.world.endings if e.id == g.ended), None)
    answers = []
    if g.node:
        for k, e in enumerate(book.answers[g.node]):
            fits = [holds((t,), g.vars) for t in e.when]
            answers.append({"n": k, "say": book.talks[g.node].choices[k].say, "ok": all(fits), "fits": fits})
    return {
        "state": {
            "vars": dict(zip(book.names, g.vars, strict=True)),
            "room": g.room,
            "node": list(g.node) if g.node else None,
            "ended": g.ended,
        },
        "said": [{"who": names.get(w, ""), "text": t} for w, t in g.said],
        "changed": [
            {"name": n, "from": a, "to": b} for n, a, b in zip(book.names, was, g.vars, strict=True) if a != b
        ],
        "looked": looked,
        "answers": answers,
        "things": [
            {"id": t, "name": names[t], "carried": t in book.items and g.vars[book.var(t)] == CARRIED, "pairs": g.pairs(t)}
            for t in book.things
            if g.visible(t)
        ],
        "ending": {"title": end.title, "text": end.text, "good": end.good} if end else None,
    }


def _kit(spec: AdventureSpec) -> tuple[dict[str, Any], set[str]]:
    blocks, stamps = art.kit(spec.world)
    return stamps, set(blocks)


__all__ = ["review", "step", "story", "wrong"]
