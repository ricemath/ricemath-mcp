"""The hosted mode: listen for a platform (Apify Standby), answer its probe, and give no database tool.

Start it with `python -m ricemath_core.apify_standby`. It does not read RICEMATH_SQLITE or RICEMATH_MONGODB_*.
"""

from __future__ import annotations

import contextvars
import importlib
import json
import os
from typing import Any

from . import catalog, server, withdrawn
from .hosted_workers import WorkerPool

PORT_VARIABLE = "ACTOR_WEB_SERVER_PORT"
DEFAULT_PORT = 8080
HOST = "0.0.0.0"
MAX_BODY = 1048576
REQUEST_ID_HEADER = b"x-actor-request-id"
REQUEST_ID_MAX = 200
HOSTED_NOTE = "Your numbers go to the server that runs this service. It stores none of them."
LOCAL_NOTE = "No data leaves the machine."
STATUS = {"status": "ok", "server": "ricemath-mcp"}

request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)


def hosted_instructions(text: str) -> str:
    """Return the assistant text of the hosted mode: the local privacy sentence is replaced."""
    return text.replace(LOCAL_NOTE, HOSTED_NOTE)


def prepare() -> None:
    """Do the start steps of the hosted mode. No SQLite and no MongoDB tool is ever registered."""
    withdrawn.set_hosted(True)
    catalog.clear_caches()
    server.mcp._lowlevel_server.instructions = hosted_instructions(server.INSTRUCTIONS)
    catalog.index()
    server.choose_tools(server.mcp, "default")


async def _reply(send: Any, status: int, body: dict[str, Any]) -> None:
    """Send a small JSON answer."""
    data = json.dumps(body, separators=(",", ":")).encode()
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(data)).encode())]
    await send({"type": "http.response.start", "status": status, "headers": headers})
    await send({"type": "http.response.body", "body": data})


def wrap(inner: Any) -> Any:
    """Return the ASGI app that answers the probe, sets the request id and passes /mcp and lifespan to inner."""

    async def app(scope: dict[str, Any], receive: Any, send: Any) -> None:
        """Route one ASGI event."""
        if scope["type"] == "lifespan":
            await inner(scope, receive, send)
            return
        if scope["type"] != "http":
            return
        path = scope["path"]
        if path == "/" and scope["method"] == "GET":
            await _reply(send, 200, STATUS)
            return
        if path != "/mcp":
            await _reply(send, 404, {"error": "NotFound", "message": "not found"})
            return
        value = None
        for key, raw in scope["headers"]:
            if key == REQUEST_ID_HEADER:
                value = raw.decode("latin-1")[:REQUEST_ID_MAX]
        token = request_id.set(value)
        try:
            await inner(scope, receive, send)
        finally:
            request_id.reset(token)

    return app


def _worker_tool(pool: WorkerPool, name: str) -> Any:
    """Route one hosted calculation to the bounded workers."""

    async def run(**arguments: Any) -> Any:
        """Wait without holding the server event loop."""
        return await pool.call(name, arguments)

    return run


def build_app() -> Any:
    """Prepare the server and return the wrapped ASGI app."""
    prepare()
    pool = WorkerPool()
    for tool in server.mcp._tool_manager.list_tools():
        if tool.name not in {"search_functions", "list_groups", "describe_function"}:
            tool.fn = _worker_tool(pool, tool.name)
            if not tool.is_async:
                tool.is_async = True
    inner = server.mcp.streamable_http_app(
        streamable_http_path="/mcp",
        json_response=True,
        stateless_http=True,
        max_request_body_size=MAX_BODY,
        host=HOST,
    )

    async def managed(scope: dict[str, Any], receive: Any, send: Any) -> None:
        """Keep workers inside the HTTP server lifespan."""
        if scope["type"] == "lifespan":
            async with pool:
                await inner(scope, receive, send)
        else:
            await inner(scope, receive, send)

    return wrap(managed)


def port() -> int:
    """Return the port from ACTOR_WEB_SERVER_PORT, or 8080."""
    try:
        return int(os.environ.get(PORT_VARIABLE, DEFAULT_PORT))
    except ValueError:
        return DEFAULT_PORT


def main() -> None:
    """Run the hosted server. Nothing of a request is logged."""
    uvicorn = importlib.import_module("uvicorn")
    uvicorn.run(build_app(), host=HOST, port=port(), log_level="warning", access_log=False, lifespan="on")


if __name__ == "__main__":
    main()
