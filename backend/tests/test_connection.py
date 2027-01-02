"""Losing the C64 and finding it again."""

import asyncio
import logging
import time
from types import SimpleNamespace

import pytest

from app.services import device as mod
from app.services.events import EventHub
from app.ultimate.client import UltimateError


@pytest.fixture
def watch(make_config, monkeypatch):
    """Runs the real watch loop on a clock of its own: every sleep only moves the clock."""
    dev = mod.DeviceService(make_config(), EventHub(), SimpleNamespace(on_client_call=lambda rec: None))

    async def nothing(*a, **k):
        return None
    dev.inputs.expire_stale_holds = dev.revive_streams = nothing
    clock, slept = [time.time()], []

    def run(answers):
        """answers: seconds from the start -> does the machine answer?"""
        start, states = clock[0], []
        dev.connected, dev.last_contact = True, start

        async def sleep(s):
            slept.append(s)
            clock[0] += s
            states.append((round(clock[0] - start), dev.connected))
            if clock[0] - start > 90:
                raise asyncio.CancelledError

        async def ask():
            if not answers(clock[0] - start):
                raise UltimateError("drives.list", 0, detail="timed out")
            dev.last_contact = clock[0]
            return []

        async def connect():
            dev.connected = answers(clock[0] - start)
            if dev.connected:
                dev.last_contact = clock[0]

        async def loop():
            with pytest.raises(asyncio.CancelledError):
                await dev._poll_loop()
        with monkeypatch.context() as m:
            m.setattr(mod, "asyncio", SimpleNamespace(sleep=sleep, CancelledError=asyncio.CancelledError))
            m.setattr(mod, "time", SimpleNamespace(time=lambda: clock[0]))
            m.setattr(dev.caps, "usable", lambda name: True, raising=False)
            m.setattr(dev, "refresh_drives", ask)
            m.setattr(dev, "connect", connect)
            asyncio.run(loop())
        return states
    run.dev, run.slept = dev, slept
    return run


def test_a_short_hiccup_is_not_a_lost_connection(watch):
    states = watch(lambda t: not 4 < t < 11)
    assert all(ok for _, ok in states) and not watch.dev.gaps


def test_a_lost_machine_is_found_again_soon_and_the_gap_is_logged(watch, caplog):
    with caplog.at_level(logging.INFO, logger="c64.device"):
        states = watch(lambda t: not 4 < t < 16)
    gone = [t for t, ok in states if not ok]
    assert gone and max(gone) - min(gone) <= 2, "asked again after 2 seconds; it used to be 15"
    gap = watch.dev.gaps[-1]
    assert 12 <= gap["to"] - gap["from"] <= 20 and "timed out" in gap["why"]
    assert "lost contact with the C64" in caplog.text and "answers again" in caplog.text


def test_a_machine_that_stays_away_is_asked_less_and_less(watch):
    watch(lambda t: False)
    waits = watch.slept[watch.slept.index(2):]
    assert waits == sorted(waits) and waits[:4] == [2, 5, 10, 15]


def test_gaps_are_in_the_diagnostics_report(app_client):
    gap = {"from": 1.0, "to": 9.0, "why": "timed out"}
    with app_client() as client:
        client.app.state.container.device.gaps.append(gap)
        assert client.get("/api/troubleshooting").json()["connectionGaps"] == [gap]
