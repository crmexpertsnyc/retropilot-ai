"""A stand-in for an AI model that writes adventures: always the same answers, no network, no cost. For tests only."""

from __future__ import annotations

import json
import re
from typing import Any

BRIEF = (
    "A calm point-and-click adventure with 3 rooms, 2 characters and 2 endings. A signal keeper must light the old lighthouse "
    "before the supply boat comes home. Dry humor, for the whole family."
)

OUTLINE: dict[str, Any] = {
    "title": "KEEPER OF THE LIGHT",
    "tagline": "ONE LAMP, ONE NIGHT",
    "premise": "The lamp on Gull Rock went dark an hour ago, and the supply boat is already on its way.",
    "tone": "calm, dry humor",
    "audience": "the whole family",
    "mood": "calm",
    "palette": "ocean",
    "hero": {"hair": "cap", "body": "coat", "top": 6, "bottom": 11},
    "start": "landing",
    "rooms": [
        {"id": "landing", "name": "The landing", "scene": "pier", "about": "Planks, water, one bench."},
        {"id": "cottage", "name": "The cottage", "scene": "cabin", "about": "The home of the old keeper."},
        {"id": "lamp_room", "name": "The lamp room", "scene": "workshop", "about": "The top of the tower."},
    ],
    "ways": [
        {"a": "landing", "b": "cottage"},
        {"a": "cottage", "b": "lamp_room", "after": "borrow_key", "art": "gate"},
    ],
    "people": [
        {"id": "keeper", "name": "Old keeper", "room": "cottage", "about": "Retired, and proud of never being on time."},
        {"id": "gull_man", "name": "Fisher", "room": "landing", "about": "Talks to gulls. They answer more often than people."},
    ],
    "things": [
        {"id": "bench", "name": "Bench", "room": "landing", "about": "Wet, like everything here.", "art": "bench"},
        {"id": "stove", "name": "Stove", "room": "cottage", "about": "Warm. The only thing here that is.", "art": "kettle stove"},
        {"id": "lamp_box", "name": "Lamp box", "room": "lamp_room", "about": "The fuse is black.", "art": "fuse box"},
        {"id": "bell", "name": "Fog bell", "room": "lamp_room", "about": "Older than the lamp, and louder.", "art": "barrel"},
    ],
    "items": [
        {"id": "herring", "name": "Herring", "room": "landing", "about": "Somebody's dinner, once.", "art": "small box"},
        {"id": "fuse", "name": "Fuse", "about": "A new fuse, still in its paper.", "art": "tool"},
    ],
    "steps": [
        {
            "id": "borrow_key",
            "how": "give",
            "item": "herring",
            "on": "keeper",
            "uses_up": True,
            "about": "The keeper takes the herring and opens the gate to the tower.",
        },
        {
            "id": "ask_fuse",
            "how": "talk",
            "on": "keeper",
            "after": ["borrow_key"],
            "gives": "fuse",
            "about": "Ask the keeper for a fuse. There is one in the tea tin.",
        },
        {
            "id": "light",
            "how": "use",
            "item": "fuse",
            "on": "lamp_box",
            "uses_up": True,
            "ends": "lamp",
            "about": "The new fuse fits, and the lamp turns again.",
        },
        {
            "id": "ring",
            "how": "pull",
            "on": "bell",
            "after": ["ask_fuse"],
            "ends": "sound",
            "about": "You ring the fog bell until the boat is home.",
        },
    ],
    "endings": [
        {"id": "lamp", "title": "Light", "about": "The boat turns toward the light."},
        {"id": "sound", "title": "By ear", "about": "Nobody saw a thing, but everybody heard you."},
    ],
    "words": {"Gull Rock": "the island"},
    "assumed": ["The night is calm, so the landing is safe."],
}


def texts_for(prompt: str) -> dict[str, str]:
    """A text for every place the studio asks for, short enough for it."""
    out = {}
    for path, most in re.findall(r'"path": "([^"]+)"[^}]*?"most": (\d+)', prompt):
        words = f"Written for {path.replace('.', ' ').replace('_', ' ')}."
        out[path] = words if len(words) <= int(most) else words[: int(most) - 1].rstrip(". ") + "."
    return out


def answer(system: str, user: str) -> str:
    """What the stand-in says to a prompt of the studio."""
    if "TASK: outline" in system:
        return json.dumps({"outline": OUTLINE})
    if "TASK: texts" in system:
        return json.dumps({"texts": texts_for(user)})
    if "TASK: explain" in system:
        return json.dumps({"answer": "The gate opens when the keeper has the herring."})
    if "TASK: change" in system:
        who = re.search(r'"actors": \[\{"id": "([a-z0-9_]+)"', user)
        return json.dumps(
            {
                "answer": "Less helpful now.",
                "changes": [
                    {"at": f"actors.{who[1]}", "set": {"look": "Not in the mood, tonight or ever."}, "why": "less helpful"}
                ],
            }
        )
    raise AssertionError("The stand-in does not know this task")
