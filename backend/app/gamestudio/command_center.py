"""What RetroPilot would tell a Command Center, and how. There is none here: its code and its API are not in this
repository, so nothing is guessed. Everything works without it. See docs/retropilot/command-center.md."""

from __future__ import annotations

from typing import Any, Protocol

CONTRACT = 1


class CommandCenter(Protocol):
    """The adapter to write once the real API is known. It gets reports; it never gives orders to the studio."""

    async def report(self, event: dict[str, Any]) -> None: ...


class NotConnected:
    async def report(self, event: dict[str, Any]) -> None:
        return None


def event(kind: str, project: str, **facts: Any) -> dict[str, Any]:
    """Facts only: no design text, no source and no names of people."""
    return {"contract": CONTRACT, "app": "retropilot", "kind": kind, "project": project, **facts}
