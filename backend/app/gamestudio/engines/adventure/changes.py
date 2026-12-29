"""Changes to an adventure as a list of small named steps: change this part, add one, take one out.

A model proposes them; a person looks at each and takes what fits together. A path names a part by its id
(``talks.guard_talk.hello.choices.1``), and nothing outside the named parts is touched. All paths mean the game as it was before
the first change, so the order does not matter and any part of the list can be used alone."""

from __future__ import annotations

import copy
import json
from typing import Any

from pydantic import ValidationError

from .arrange import SCENES, put_item, put_object, put_person, scene
from .design import AdventureSpec
from .outline import complaints
from .review import story, wrong

LISTS = ("rooms", "items", "actors", "talks", "rules", "endings", "hints", "flags", "counters")
INNER = ("objects", "decor", "enter", "nodes", "choices", "then", "when", "lines")
GAME = ("title", "tagline", "presents", "author", "mood", "palette", "music", "sound_effects")
WORLD = ("intro", "lines", "hero", "room", "place")
KINDS = {
    "rooms": "Room",
    "items": "Item",
    "actors": "Person",
    "talks": "Conversation",
    "rules": "Rule",
    "endings": "Ending",
    "hints": "Hint",
    "flags": "Event",
    "counters": "Counter",
    "objects": "Thing",
    "decor": "Decoration",
    "enter": "On coming in",
    "nodes": "Part of a conversation",
    "choices": "Answer",
    "then": "Effect",
    "when": "Condition",
    "lines": "Hint",
}
MOST_CHANGES = 40


class Wrong(ValueError):
    """Changes that can't be made, with everything that is wrong."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


# ------------------------------------------------------------------ paths
def _find(world: dict[str, Any], path: str) -> tuple[Any, Any, str]:
    """(what holds it, its place there, the kind of list). A list is searched by id, or by number when its parts have none."""
    now: Any = world
    hold, key, kind = None, None, ""
    for part in path.split("."):
        if isinstance(now, dict) and "nodes" in now and part not in now:
            now, kind = now["nodes"], "nodes"
        hold = now
        if isinstance(now, dict):
            if part not in now:
                raise KeyError(path)
            key = part
            if part in INNER or part in LISTS:
                kind = part
        elif isinstance(now, list):
            if any(isinstance(x, dict) and "id" in x for x in now):
                key = next((n for n, x in enumerate(now) if x["id"] == part), None)
            elif part in now:
                key = now.index(part)
            else:
                key = int(part) if part.isdigit() and int(part) < len(now) else None
            if key is None:
                raise KeyError(path)
        else:
            raise KeyError(path)
        now = hold[key]
    return hold, key, kind


def _get(world: dict[str, Any], path: str) -> Any:
    hold, key, _ = _find(world, path)
    return hold[key]


def shaped(data: Any) -> tuple[list[dict[str, Any]], list[str]]:
    """The changes of a model in one shape, and what is wrong with their form."""
    if not isinstance(data, list):
        return [], ["“changes” is not a list"]
    out, bad = [], []
    if len(data) > MOST_CHANGES:
        bad.append(f"{len(data)} changes at once, at most {MOST_CHANGES}")
    for n, c in enumerate(data[:MOST_CHANGES]):
        if not isinstance(c, dict):
            bad.append(f"changes.{n}: this is not a change")
            continue
        does = [k for k in ("at", "add", "remove") if isinstance(c.get(k), str)]
        strange = set(c) - {"at", "set", "add", "data", "before", "remove", "why"}
        if len(does) != 1 or strange:
            bad.append(
                f"changes.{n}: use “at” with “set”, “add” with “data”, or "
                f"“remove”{', not ' + ', '.join(sorted(strange)) if strange else ''}"
            )
            continue
        do, path = does[0], c[does[0]]
        body = c.get("set") if do == "at" else c.get("data") if do == "add" else None
        if do == "at" and (not isinstance(body, dict) or not body):
            bad.append(f"changes.{n}: “set” needs the fields that change")
            continue
        if do == "add" and not isinstance(body, dict | str):
            bad.append(f"changes.{n}: “data” is missing")
            continue
        top = path.split(".")[0]
        fits = top in (*LISTS, *WORLD) or do == "at" and path in ("game", "world")
        if not fits or do == "add" and path.split(".")[-1] not in (*LISTS, *INNER) or do == "remove" and "." not in path:
            bad.append(f"changes.{n}: there is no place {path[:60]}")
            continue
        if do == "at" and "id" in body:
            bad.append(f"changes.{n}: an id never changes, only the name")
            continue
        if do == "at" and {"blocks", "floor"} & set(body):
            bad.append(f"changes.{n}: rooms are painted by a person. Use “scene” or “colors”")
            continue
        x: dict[str, Any] = {
            "do": {"at": "set", "add": "add", "remove": "remove"}[do],
            "path": path,
            "why": str(c.get("why") or "")[:200],
        }
        if do != "remove":
            x["data"] = copy.deepcopy(body)
        if do == "add" and isinstance(c.get("before"), str):
            x["before"] = c["before"]
        out.append(x)
    return out, bad


# ------------------------------------------------------------------ making the changes
def _painted(data: dict[str, Any]) -> dict[str, Any]:
    """A scene instead of blocks and floor."""
    name = data.pop("scene", None)
    if name is None:
        return data
    if name not in SCENES:
        raise Wrong([f"There is no scene {name}. Choose one of: {', '.join(SCENES)}"])
    return {**scene(name, data.get("colors")), **data}


def made(spec: AdventureSpec, ops: list[dict[str, Any]]) -> AdventureSpec:
    """A new design with these changes. Raises ``Wrong`` with all reasons; a list that does not fit changes nothing."""
    d = spec.model_dump()
    w, bad = d["world"], []
    # every place is looked up before anything moves
    later: list[tuple[int, dict[str, Any]]] = []
    found: dict[int, Any] = {}

    def look(op: dict[str, Any]) -> Any:
        if op["path"] in ("game", "world"):
            return None
        if op["do"] == "add":
            many = _get(w, op["path"])
            if not isinstance(many, list):
                raise KeyError(op["path"])
            return many, _get(w, op["before"]) if op.get("before") else None
        hold, key, _ = _find(w, op["path"])
        return hold, hold[key]

    for n, op in enumerate(ops):
        try:
            found[n] = look(op)
        except (KeyError, IndexError, TypeError):
            later.append((n, op))  # perhaps it is inside something that is added here
    done: set[int] = set()

    def do(n: int, op: dict[str, Any]) -> None:
        data = copy.deepcopy(op.get("data"))
        if op["do"] == "set":
            if op["path"] in ("game", "world"):
                fields, into = (GAME, d) if op["path"] == "game" else (WORLD, w)
                if strange := set(data) - set(fields):
                    raise Wrong([f"{op['path']} has no field {', '.join(sorted(strange))}"])
                into.update(data)
                return
            hold, target = found[n]
            if not isinstance(target, dict):
                raise Wrong([f"{op['path']} is one value. Change the part around it"])
            if op["path"].startswith("rooms.") and op["path"].count(".") == 1:
                data = _painted(data)
            if isinstance(target.get("states"), dict) is False and "states" in data:
                raise Wrong([f"{op['path']} has no states"])
            target.update(data)
        elif op["do"] == "add":
            many, before = found[n]
            kind = op["path"].split(".")[-1]
            if isinstance(data, dict):
                data = _placed(w, kind, op["path"], data)
            at = next((k for k, x in enumerate(many) if x is before), len(many)) if before is not None else len(many)
            many.insert(at, data)

    for n, op in enumerate(ops):
        if n in found and op["do"] != "remove":
            try:
                do(n, op)
                done.add(n)
            except Wrong as exc:
                bad += [f"{op['path']}: {p}" for p in exc.problems]
            except (KeyError, IndexError, TypeError, ValueError, AttributeError):
                bad.append(f"{op['path']}: the data does not fit there")
    for n, op in later:
        try:
            found[n] = look(op)
            if op["do"] != "remove":
                do(n, op)
        except Wrong as exc:
            bad += [f"{op['path']}: {p}" for p in exc.problems]
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            bad.append(f"There is no {op.get('before') if op['do'] == 'add' and n in found else op['path']}")
    for n, op in enumerate(ops):
        if op["do"] == "remove" and n in found:
            hold, target = found[n]
            if isinstance(hold, dict):
                bad.append(f"{op['path']} belongs to its part and can't be taken out. Empty it instead")
                continue
            k = next((k for k, x in enumerate(hold) if x is target), None)
            if k is not None:
                del hold[k]
    if bad:
        raise Wrong(bad[:8])
    try:
        return AdventureSpec(**d)
    except ValidationError as exc:
        raise Wrong(complaints(exc)) from None


def _placed(w: dict[str, Any], kind: str, path: str, data: dict[str, Any]) -> dict[str, Any]:
    """Something new gets the places in its room that nobody named."""
    if kind == "rooms":
        data.setdefault("scene", "room") if "blocks" not in data else None
        data = _painted(data) | {"objects": []} if not data.get("objects") else _painted(data)
        fresh, data["objects"] = data["objects"], []
        for o in fresh:
            put_object(w, data, o, way=bool(o.get("to")))
            data["objects"].append(o)
        return data
    if kind == "objects":
        put_object(w, _get(w, path.rsplit(".", 1)[0]), data, way=bool(data.get("to")))
        if data.get("to") and not data.get("arrive"):
            home = path.split(".")[1]
            there = next((r for r in w["rooms"] if r["id"] == data["to"]), None)
            back = next((o for o in there["objects"] if o.get("to") == home), None) if there else None
            if there:
                step = (
                    back["stand"]["at"]
                    if back and back.get("stand")
                    else next(
                        (x, y) for y, line in reversed(list(enumerate(there["floor"]))) for x, c in enumerate(line) if c != "."
                    )
                )
                data["arrive"] = {"at": step, "face": "front"}
    if kind in ("items", "actors") and data.get("room"):
        room = next((r for r in w["rooms"] if r["id"] == data["room"]), None)
        if room:
            (put_item if kind == "items" else put_person)(w, room, data)
    return data


# ------------------------------------------------------------------ what belongs together
def _words(value: Any) -> set[str]:
    """Every id a piece of data may name."""
    if isinstance(value, str):
        return {value}
    if isinstance(value, dict):
        return set().union(*map(_words, value.values()), set()) if value else set()
    return set().union(*map(_words, value)) if isinstance(value, list | tuple) and value else set()


def _new_ids(op: dict[str, Any]) -> set[str]:
    data = op.get("data")
    if op["do"] == "set":
        return {f"state {op['path'].split('.')[-1]} {s}" for s in (data.get("states") or {})} if isinstance(data, dict) else set()
    if op["do"] != "add":
        return set()
    if isinstance(data, str):
        return {data}
    inside = {o["id"] for o in data.get("objects") or [] if isinstance(o, dict) and "id" in o}
    return ({data["id"]} if isinstance(data.get("id"), str) else set()) | inside


def _states(value: Any) -> set[str]:
    """States of things that conditions and effects name."""
    if isinstance(value, dict):
        own = {f"state {value.get('what')} {value.get('value')}"} if {"test", "do"} & set(value) else set()
        return own.union(*map(_states, value.values()))
    return set().union(*map(_states, value)) if isinstance(value, list) and value else set()


def needs(spec: AdventureSpec, ops: list[dict[str, Any]]) -> list[list[int]]:
    """For each change the others it can't be without."""
    w = spec.model_dump()["world"]
    old = {x["id"] for k in ("rooms", "items", "actors", "talks", "endings") for x in w[k]}
    old |= {o["id"] for r in w["rooms"] for o in r["objects"]} | {*w["flags"], *w["counters"]}
    new = [_new_ids(op) - old for op in ops]
    gone = [op["path"].split(".")[-1] if op["do"] == "remove" else "" for op in ops]
    out = []
    for n, op in enumerate(ops):
        uses = (
            _words(op.get("data"))
            | _states(op.get("data"))
            | set(op["path"].split("."))
            | set((op.get("before") or "").split("."))
        )
        mine = [k for k, ids in enumerate(new) if k != n and ids & uses]
        if gone[n] in old:
            # whoever named the thing that goes has to change too
            for k, other in enumerate(ops):
                if k != n and other["do"] != "add":
                    try:
                        before = _get(w, other["path"]) if other["path"] not in ("game", "world") else {}
                    except (KeyError, IndexError, TypeError):
                        continue
                    if gone[n] in _words(before) and k not in mine:
                        mine.append(k)
        out.append(sorted(mine))
    return out


def chosen(ops: list[dict[str, Any]], needed: list[list[int]], pick: list[int] | None) -> list[dict[str, Any]]:
    if pick is None:
        return ops
    if any(type(n) is not int or not 0 <= n < len(ops) for n in pick):
        raise Wrong(["There is no such change"])
    for n in pick:
        if missing := [k + 1 for k in needed[n] if k not in pick]:
            raise Wrong([f"Change {n + 1} needs change {', '.join(map(str, missing))} too"])
    return [op for n, op in enumerate(ops) if n in pick]


# ------------------------------------------------------------------ for people
def _name(w: dict[str, Any], ident: str) -> str:
    every = [*w["rooms"], *w["items"], *w["actors"], *(o for r in w["rooms"] for o in r["objects"])]
    return next((x["name"] for x in every if x["id"] == ident), None) or next(
        (e["title"] for e in w["endings"] if e["id"] == ident), ident.replace("_", " ")
    )


def _tell(w: dict[str, Any], v: Any) -> str:
    """A piece of data in a few words."""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if v is None or v == "" or v == [] or v == {}:
        return "nothing"
    if isinstance(v, dict) and "do" in v:
        words = {
            "say": "say",
            "take": "give the player",
            "lose": "take away",
            "flag": "remember",
            "end": "end with",
            "go": "go to",
        }
        what = _name(w, v.get("what") or "") if v.get("what") else ""
        rest = f"“{v['text']}”" if v.get("text") else str(v.get("value") or "")
        return " ".join(x for x in (words.get(v["do"], v["do"]), what, rest) if x)
    if isinstance(v, dict) and "test" in v:
        return " ".join(x for x in (v["test"].replace("_", " "), _name(w, v.get("what") or ""), str(v.get("value") or "")) if x)
    if isinstance(v, dict) and "verb" in v:
        head = " ".join(
            x
            for x in (
                v["verb"],
                _name(w, v.get("what") or ""),
                "with" if v.get("other") else "",
                _name(w, v["other"]) if v.get("other") else "",
            )
            if x
        )
        when = f" if {_tell(w, v['when'])}" if v.get("when") else ""
        return f"{head}{when}: {_tell(w, v.get('then'))}"
    if isinstance(v, dict):
        return ", ".join(
            f"{k.replace('_', ' ')} {_tell(w, x)}" for k, x in v.items() if k != "id" and x not in ("", None, [], {})
        )
    if isinstance(v, list | tuple):
        return "; ".join(_tell(w, x) for x in v)
    return str(v)


def cards(spec: AdventureSpec, ops: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every change as something to read: what it is about, how it was and how it would be."""
    d = spec.model_dump()
    w, needed, out = d["world"], needs(spec, ops), []
    after = made(spec, ops).model_dump()["world"]
    for n, op in enumerate(ops):
        parts, data = op["path"].split("."), op.get("data")
        lines: list[dict[str, str]] = []
        if op["do"] == "set":
            old = d if op["path"] == "game" else w if op["path"] == "world" else None
            if old is None:
                try:
                    old = _get(w, op["path"])
                except (KeyError, IndexError, TypeError):
                    old = {}
            for k, v in data.items():
                was = old.get(k) if isinstance(old, dict) else None
                if k == "scene":
                    lines.append({"field": "scene", "from": "as it is painted now", "to": f"painted anew as {v}"})
                elif was != v:
                    lines.append({"field": k.replace("_", " "), "from": _tell(w, was), "to": _tell(after, v)})
            title = "The game" if op["path"] == "game" else "The world" if op["path"] == "world" else _title(w, after, op["path"])
        elif op["do"] == "add":
            kind = KINDS.get(parts[-1], "Part")
            named = data if isinstance(data, str) else data.get("name") or data.get("title") or data.get("id") or ""
            title = f"{kind} {str(named).replace('_', ' ')}".strip()
            if len(parts) > 1:
                title += f" in {_title(w, after, '.'.join(parts[:-1]))}"
            lines.append({"field": "", "from": "", "to": _tell(after, data)})
        else:
            title = _title(w, after, op["path"])
            lines.append({"field": "", "from": _tell(w, _get(w, op["path"])), "to": ""})
        for x in lines:
            x["from"], x["to"] = x["from"][:600], x["to"][:600]
        out.append(
            {"n": n, "do": op["do"], "path": op["path"], "title": title, "lines": lines, "needs": needed[n], "why": op["why"]}
        )
    return out


def _title(w: dict[str, Any], after: dict[str, Any], path: str) -> str:
    parts = path.split(".")
    for world in (w, after):
        try:
            x, kind = _get(world, path), _find(world, path)[2]
        except (KeyError, IndexError, TypeError):
            continue
        word = KINDS.get(kind, "")
        if isinstance(x, dict) and (named := x.get("name") or x.get("title")):
            return f"{word} {named}"
        if kind == "rules" and isinstance(x, dict) and "verb" in x:
            return f"Rule {int(parts[1]) + 1}: {_tell(w, {**x, 'then': [], 'when': []}).split(':')[0]}"
        if parts[0] == "talks" and len(parts) > 1:
            who = next((a["name"] for a in world["actors"] if a["talk"] == parts[1]), parts[1].replace("_", " "))
            return f"Conversation with {who}{', ' + ' '.join(parts[2:]).replace('_', ' ') if len(parts) > 2 else ''}"
        return f"{word} {' '.join(parts[1:]).replace('_', ' ')}".strip()
    return path


def effect(old: AdventureSpec, new: AdventureSpec) -> dict[str, Any]:
    """What the changes do to the whole: faults, memory, and the endings."""
    from . import sizes  # the package loads this module's neighbours first

    bad = wrong(new)
    out: dict[str, Any] = {"faults": bad, "warnings": [], "bytes": None, "endings": []}
    was_fine = not wrong(old)
    before = story(old) if was_fine else None
    if was_fine:
        out["bytes"] = {"before": (s := sizes(old))["bytes"], "after": s["bytes"], "most": s["most_bytes"]}
    if bad:
        return out
    after, s = story(new), sizes(new)
    out["bytes"] = {"before": out["bytes"]["before"] if out["bytes"] else None, "after": s["bytes"], "most": s["most_bytes"]}
    out["verdict"] = {"before": before["verdict"] if before else None, "after": after["verdict"]}
    ways = {e["id"]: e for e in (before["endings"] if before else [])}
    for e in after["endings"]:
        was = ways.pop(e["id"], None)
        if was is None:
            out["endings"].append({"title": e["title"], "change": "can be reached now"})
        elif was["way"] != e["way"]:
            a, b = len(was["way"]), len(e["way"])
            out["endings"].append(
                {"title": e["title"], "change": f"shortest way {a} to {b} moves" if a != b else "is reached in another way"}
            )
    out["endings"] += (
        [{"title": e["title"], "change": "can't be reached any more"} for e in ways.values()]
        if after["verdict"] != "inconclusive"
        else []
    )
    out["warnings"] = [f"{f['message']}. {f['fix']}" for f in after["findings"]]
    return out


# ------------------------------------------------------------------ a newer version of the game
def rebased(old: AdventureSpec, new: AdventureSpec, ops: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """The same changes for a newer version. A part that was changed there meanwhile is left alone, and named."""
    a, b = old.model_dump(), new.model_dump()
    out, conflicts = [], []
    for op in ops:
        if op["path"] in ("game", "world"):
            x, y = (a, b) if op["path"] == "game" else (a["world"], b["world"])
            clash = [k for k in op["data"] if x.get(k) != y.get(k)]
            (conflicts.append(f"{op['path']}: {', '.join(clash)} changed meanwhile") if clash else out.append(op))
            continue
        try:
            moved = {**op, "path": _follow(a["world"], b["world"], op["path"])}
            if op.get("before"):
                moved["before"] = _follow(a["world"], b["world"], op["before"])
        except LookupError:
            conflicts.append(f"{_title(a['world'], b['world'], op['path'])} is not there any more, or not the same")
            continue
        try:
            x, y = _get(a["world"], op["path"]), _get(b["world"], moved["path"])
        except LookupError:
            out.append(moved)  # inside something that these changes add
            continue
        clash = (
            op["do"] == "remove" and x != y or op["do"] == "set" and any(x.get(k) != y.get(k) for k in op["data"] if k != "scene")
        )
        (conflicts.append(f"{_title(a['world'], b['world'], op['path'])} was changed meanwhile") if clash else out.append(moved))
    return out, conflicts


def _follow(a: dict[str, Any], b: dict[str, Any], path: str) -> str:
    """The same place in another version. Parts without an id are found by what is in them."""
    done: list[str] = []
    for part in path.split("."):
        here, there = ".".join([*path.split(".")[: len(done)], part]), ".".join([*done, part])
        if part.isdigit():
            try:
                x, many = _get(a, here), _get(b, ".".join(done))
            except LookupError:
                raise LookupError(path) from None
            same = [n for n, y in enumerate(many) if y == x]
            if len(same) != 1 and int(part) not in same:
                raise LookupError(path)
            part = part if int(part) in same else str(same[0])
        else:
            try:
                _get(a, here)
            except LookupError:
                done.append(part)
                continue
            try:
                _get(b, there)
            except LookupError:
                raise LookupError(path) from None
        done.append(part)
    return ".".join(done)


def context(spec: AdventureSpec) -> str:
    """The game for a model: everything that has a meaning, nothing that is only a drawing. Pictures a person drew stay here."""
    w = spec.model_dump(exclude_defaults=True)["world"]
    w["own"] = [{"id": d.id, "name": d.name, "size": d.size} for d in spec.world.own]
    for r in w["rooms"]:
        r.pop("blocks", None)
        r.pop("floor", None)
    w["rules"] = {str(n): r for n, r in enumerate(w.get("rules", []))}
    game = {k: getattr(spec, k) for k in GAME if k not in ("author", "presents")}
    return json.dumps({"game": game, "world": w}, ensure_ascii=False)


__all__ = ["MOST_CHANGES", "Wrong", "cards", "chosen", "context", "effect", "made", "needs", "rebased", "shaped"]
