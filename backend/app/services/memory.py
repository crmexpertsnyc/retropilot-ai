"""How much memory the console uses, and giving back what it no longer needs.

A long-running server keeps memory it once needed: Python holds on to unused objects until it looks for them, and the
C library keeps freed blocks. Every ten minutes this looks; when use has grown by GROWN megabytes since the last time it
tidies up, unless a game is being started or the C64's picture is on. Nothing people saved is touched: only answers that
can be worked out again are dropped.
"""

from __future__ import annotations

import asyncio
import ctypes
import gc
import logging
import sys
import time
from pathlib import Path
from typing import Any

log = logging.getLogger("c64.memory")

EVERY = 600        # seconds between looks
GROWN = 25         # MB more than after the last tidy-up
MB = 1024 * 1024
# (module, function) with an lru_cache whose answers can be worked out again
CACHES = (("app.services.releases", "_key"), ("app.gamestudio.engines.platformer", "_checked"),
          ("app.gamestudio.engines.platformer.layout", "make"), ("app.gamestudio.engines.platformer.layout", "make_wide"),
          ("app.gamestudio.engines.puzzle.layout", "make"), ("app.gamestudio.engines.puzzle.model", "solved"),
          ("app.gamestudio.engines.racing.layout", "make"), ("app.gamestudio.engines.racing.model", "line_of"),
          ("app.gamestudio.engines.racing.model", "race"),
          ("app.gamestudio.engines.maze.model", "look"))


def _windows() -> tuple[int, int] | None:
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                           "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                                           "PagefileUsage", "PeakPagefileUsage")]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    ask = k.K32GetProcessMemoryInfo
    ask.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    ask.restype = wintypes.BOOL
    c = Counters()
    c.cb = ctypes.sizeof(c)
    return (c.WorkingSetSize, c.PeakWorkingSetSize) if ask(k.GetCurrentProcess(), ctypes.byref(c), c.cb) else None


def in_use() -> tuple[int, int] | None:
    """(now, the most so far) in bytes, or None where this system does not say."""
    try:
        if sys.platform == "win32":
            return _windows()
        status = Path("/proc/self/status")
        if status.is_file():
            got = {k: int(v.split()[0]) * 1024 for k, v in (x.split(":", 1) for x in status.read_text().splitlines())
                   if k in ("VmRSS", "VmHWM")}
            return got["VmRSS"], got["VmHWM"]
    except (OSError, KeyError, ValueError, AttributeError) as exc:
        log.info("memory use unknown: %s", exc)
    return None


def _give_back() -> None:
    """Ask the C library to return freed blocks to the system."""
    try:
        if sys.platform == "win32":
            import msvcrt
            msvcrt.heapmin()
        elif sys.platform.startswith("linux"):
            ctypes.CDLL(None).malloc_trim(0)
    except (OSError, AttributeError):
        pass


def _drop_caches() -> int:
    dropped = 0
    for module, name in CACHES:
        fn = getattr(sys.modules.get(module), name, None)       # never loads a module to empty it
        if hasattr(fn, "cache_info"):
            dropped += fn.cache_info().currsize
            fn.cache_clear()
    return dropped


class Memory:
    def __init__(self, container: Any):
        self.c = container
        self._task: asyncio.Task | None = None
        self.last: dict[str, Any] | None = None
        self.floor: int | None = None

    def status(self) -> dict[str, Any]:
        use = in_use()
        return {"known": use is not None, "now": round(use[0] / MB, 1) if use else None,
                "peak": round(use[1] / MB, 1) if use else None, "last": self.last,
                "aiTools": "app.mcp.server" in sys.modules}

    def free(self, by: str = "person") -> dict[str, Any]:
        before = in_use()
        dropped = _drop_caches()
        gc.collect()
        _give_back()
        after = in_use()
        self.floor = after[0] if after else None
        self.last = {"at": time.time(), "by": by, "dropped": dropped,
                     "freed": round(max(0, before[0] - after[0]) / MB, 1) if before and after else None}
        return self.status()

    def busy(self) -> bool:
        return bool(self.c.device.streams.active) or any(j.status == "running" for j in self.c.launcher.jobs.values())

    def look(self) -> bool:
        """One look: tidies up if it is worth it and nothing would stutter."""
        use = in_use()
        if use is None or self.busy():
            return False
        if self.floor is None:
            self.floor = use[0]
        if use[0] - self.floor < GROWN * MB:
            return False
        self.free("RetroPilot")
        log.info("memory tidied up: %s MB given back, %s MB in use", self.last["freed"], self.status()["now"])
        return True

    async def _loop(self) -> None:
        while True:
            await asyncio.sleep(EVERY)
            try:
                self.look()
            except Exception as exc:  # noqa: BLE001 - never the reason the console stops
                log.info("memory: %s", exc)

    def start(self) -> None:
        self._task = asyncio.create_task(self._loop(), name="memory")

    async def stop(self) -> None:
        if self._task is not None:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)


def attach(container: Any) -> Memory:
    return Memory(container)
