"""Serve the MCP server from inside the console at /mcp (Streamable HTTP).

Access rules (checked on every request, so changing the token in Settings applies immediately):
* MCP_TOKEN set  → every request needs ``Authorization: Bearer <token>``; any host may connect.
* no MCP_TOKEN   → only programs on this machine, or requests addressed to a host listed in MCP_ALLOWED_HOSTS
                   (signed in, when the console has a password). The Host header alone proves nothing: any device
                   can send "localhost", so the connection itself must come from this machine. Requests carrying a
                   browser Origin from another site are refused (protects against DNS rebinding from web pages).
"""

from __future__ import annotations

import ast
import asyncio
import hmac
import importlib.util
import json
import logging
from pathlib import Path
from typing import Any

from app.auth import is_local, signed_in
from app.config import ConfigStore

log = logging.getLogger("c64.mcp")

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}


def _host_only(value: str) -> str:
    value = (value or "").strip().lower()
    if value.startswith("["):  # [::1]:8064
        return value.split("]")[0] + "]"
    return value.rsplit(":", 1)[0] if value.count(":") == 1 else value


async def _deny(send, status: int, message: str) -> None:  # noqa: ANN001
    body = json.dumps({"error": message}).encode()
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    if status == 401:
        headers.append((b"www-authenticate", b'Bearer realm="c64-ultimate-mcp"'))
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": body})


class MCPGuard:
    """ASGI wrapper enforcing the access rules above before the MCP transport sees the request."""

    def __init__(self, app, config: ConfigStore):  # noqa: ANN001
        self.app = app
        self.config = config

    async def __call__(self, scope: dict[str, Any], receive, send) -> None:  # noqa: ANN001
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        s = self.config.settings
        if not s.MCP_ENABLED:
            return await _deny(send, 404, "MCP endpoint is disabled (MCP_ENABLED=false)")
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
        token = s.MCP_TOKEN
        if token:
            auth = headers.get("authorization", "")
            given = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
            if not given or not hmac.compare_digest(given, token):
                return await _deny(send, 401, "missing or invalid bearer token")
            return await self.app(scope, receive, send)
        allowed = LOCAL_HOSTS | {h.strip().lower() for h in s.MCP_ALLOWED_HOSTS.split(",") if h.strip()}
        host = _host_only(headers.get("host", ""))
        if host not in allowed:
            return await _deny(send, 403, f"host '{host}' not allowed: set MCP_TOKEN (recommended) or add it to "
                                          "MCP_ALLOWED_HOSTS")
        if host in LOCAL_HOSTS and not is_local(scope):
            return await _deny(send, 403, "only programs on the console's own computer may connect without MCP_TOKEN")
        if not signed_in(self.config, scope):
            return await _deny(send, 401, "the console has a password: set MCP_TOKEN and send it as a bearer token")
        origin = headers.get("origin")
        if origin:
            o_host = _host_only(origin.split("://", 1)[-1].split("/", 1)[0])
            if o_host not in allowed:
                return await _deny(send, 403, "cross-origin requests are not allowed without MCP_TOKEN")
        return await self.app(scope, receive, send)


class LazyMCP:
    """The MCP server itself, loaded with the first request that is let in. It takes about 30 MB, and most people never
    connect a program to it."""

    def __init__(self, config: ConfigStore):
        self.config = config
        self._endpoint: Any = None
        self._lock = asyncio.Lock()
        self._stop = asyncio.Event()
        self._task: asyncio.Task | None = None

    @property
    def loaded(self) -> bool:
        return self._endpoint is not None

    async def __call__(self, scope: dict[str, Any], receive, send) -> None:  # noqa: ANN001
        if self._endpoint is None:
            async with self._lock:
                if self._endpoint is None:
                    self._endpoint = await self._load()
        await self._endpoint(scope, receive, send)

    async def _load(self) -> Any:
        endpoint, sessions = await asyncio.to_thread(_build, self.config)
        ready = asyncio.Event()

        async def hold() -> None:                       # one task opens and closes it, as its task group demands
            async with sessions.run():
                ready.set()
                await self._stop.wait()

        self._task = asyncio.create_task(hold(), name="mcp-sessions")
        waiting = asyncio.create_task(ready.wait())
        await asyncio.wait({self._task, waiting}, return_when=asyncio.FIRST_COMPLETED)
        if not ready.is_set():
            waiting.cancel()
            await self._task                            # says why it did not start
            raise RuntimeError("the MCP server did not start")
        log.info("MCP server loaded (first request)")
        return endpoint

    async def stop(self) -> None:
        self._stop.set()
        if self._task is not None:
            try:
                await self._task
            except Exception as exc:  # noqa: BLE001 - the console is closing
                log.info("MCP server: %s", exc)


def _build(config: ConfigStore):  # noqa: ANN202
    from mcp.server.transport_security import TransportSecuritySettings

    from app.mcp.server import mcp, set_api_base

    set_api_base(f"http://127.0.0.1:{config.settings.WEB_PORT}")
    # Host/Origin checks are done by MCPGuard (so they can follow the Settings at runtime).
    sub = mcp.streamable_http_app(
        streamable_http_path="/mcp",
        transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False),
    )
    inner = next(r for r in sub.routes if getattr(r, "path", None) == "/mcp")
    return (inner.app if hasattr(inner, "app") else inner.endpoint), mcp.session_manager


def build_mcp_route(config: ConfigStore):  # noqa: ANN201
    """Returns (starlette Route for /mcp, LazyMCP) — the app calls its ``stop`` when it closes."""
    from starlette.routing import Route

    lazy = LazyMCP(config)
    return Route("/mcp", endpoint=MCPGuard(lazy, config)), lazy


def tool_names() -> list[str]:
    """The names of the tools, read from the source: listing them must not load the server."""
    if importlib.util.find_spec("mcp") is None:
        return []
    source = Path(__file__).with_name("server.py")
    if not source.is_file():                            # a packed copy without sources
        from app.mcp import server
        return sorted(t.name for t in server.mcp._tool_manager.list_tools())
    names = []
    for node in ast.parse(source.read_text(encoding="utf-8")).body:
        for mark in getattr(node, "decorator_list", []):
            if isinstance(mark, ast.Call) and ast.unparse(mark.func) == "mcp.tool":
                given = [ast.literal_eval(k.value) for k in mark.keywords if k.arg == "name"]
                names.append(given[0] if given else node.name)
    return sorted(names)
