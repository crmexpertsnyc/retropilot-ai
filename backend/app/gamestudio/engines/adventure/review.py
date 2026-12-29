"""What the studio can say about an adventure without building it: what does not fit, what it needs, whether the story works."""

from __future__ import annotations

from typing import Any

from . import art, limits, sizes
from .design import AdventureSpec
from .model import Rulebook, explore, sentence
from .world import fault, faults


def wrong(spec: AdventureSpec) -> list[dict[str, str]]:
    """What has to be put right before it can be built."""
    blocks, stamps = art.starter()
    return faults(spec.world, stamps, set(blocks)) or limits(spec)


def words(book: Rulebook, way: list[tuple[Any, ...]]) -> list[str]:
    """A way through the story in words, with what is answered."""
    from .model import Game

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
    return {"faults": bad, "sizes": sizes(spec) if not bad else None, "story": story(spec) if not bad else None}


__all__ = ["review", "story", "wrong"]
