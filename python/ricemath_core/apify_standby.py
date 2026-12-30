"""The hosted mode: listen for a platform (Apify Standby), answer its probe, and give no database tool.

Start it with `python -m ricemath_core.apify_standby`. It does not read RICEMATH_SQLITE or RICEMATH_MONGODB_*.
"""

from __future__ import annotations

import asyncio
import contextvars
import importlib
import json
import logging
import os
from typing import Any

from . import call_limits, catalog, named_tools, server, withdrawn
from .errors import ToolError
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


TOOL_CLASS: dict[str, str] = {
    "search_functions": "math-search",
    "list_groups": "math-search",
    "describe_function": "math-search",
    "batch_call": "math-heavy",
    "compute_from_table": "math-heavy",
    "table_uncertainty": "math-heavy",
    "convert_table_column": "math-heavy",
    "collection_uncertainty": "math-heavy",
    "call_function": "math-call",
    "convert_units": "math-call",
    "parse_unit": "math-call",
    "check_dimensions": "math-call",
    "pi_groups": "math-call",
    "uncertainty_budget": "math-call",
    "propagate_uncertainty": "math-call",
    "uncertainty_propagate": "math-call",
    "dimensionless_number": "math-call",
    "list_tables": "math-call",
    "describe_table": "math-call",
    "read_rows": "math-call",
    "list_collections": "math-call",
    "describe_collection": "math-call",
    "find_documents": "math-call",
    "aggregate_documents": "math-call",
}
SEARCH_CLASS = "math-search"
LIMIT_MESSAGE = "the spending limit of this run is reached"
LOG = logging.getLogger("ricemath_core.apify_standby")
limit_reached = False


def tool_class(name: str) -> str | None:
    """Return the charge class of a tool, or None when the tool is unknown. A whole-task tool is math-call."""
    if name in TOOL_CLASS:
        return TOOL_CLASS[name]
    if any(row.get("name") == name for row in named_tools.rows()):
        return "math-call"
    return None


def charging_on() -> bool:
    """Say whether charging is on: RICEMATH_CHARGE is "on" and APIFY_IS_AT_HOME is "1"."""
    return os.environ.get("RICEMATH_CHARGE", "off") == "on" and os.environ.get("APIFY_IS_AT_HOME") == "1"


def is_good(answer: Any) -> bool:
    """Say whether a JSON-RPC answer holds a good result: no JSON-RPC error, no isError, no key error."""
    if not isinstance(answer, dict) or "error" in answer or not isinstance(answer.get("result"), dict):
        return False
    result = answer["result"]
    if result.get("isError"):
        return False
    structured = result.get("structuredContent")
    if isinstance(structured, dict):
        return "error" not in structured and structured.get("good", 1) != 0
    for block in result.get("content") or []:
        try:
            data = json.loads(block.get("text", ""))
        except (ValueError, AttributeError, TypeError):
            continue
        if isinstance(data, dict) and ("error" in data or data.get("good", 1) == 0):
            return False
    return True


async def charge(event: str, rpc_id: Any) -> None:
    """Charge one event for a good call. A fault gives one warning with no value and never hides the result."""
    global limit_reached
    ident = request_id.get()
    if not ident:
        LOG.warning("no X-Actor-Request-ID: the call is not charged")
        return
    try:
        from apify import Actor  # pyright: ignore[reportMissingImports]

        outcome = await Actor.charge(event, count=1, idempotency_key=f"{ident}:{rpc_id}", request_id=ident)
        flag = (
            outcome.get("event_charge_limit_reached")
            if isinstance(outcome, dict)
            else getattr(outcome, "event_charge_limit_reached", False)
        )
        if flag is True:
            limit_reached = True
    except Exception as exc:  # noqa: BLE001 - any fault of the charge call must not hide the result
        LOG.warning("the charge call failed: %s", type(exc).__name__)


def _rpc_body(rpc_id: Any, error: dict[str, Any]) -> bytes:
    """Return a JSON-RPC answer that holds a structured tool error."""
    result = {"content": [{"type": "text", "text": json.dumps(error)}], "structuredContent": error, "isError": True}
    return json.dumps({"jsonrpc": "2.0", "id": rpc_id, "result": result}, separators=(",", ":")).encode()


async def _read_body(receive: Any) -> tuple[list[dict[str, Any]], bytes]:
    """Read the request messages up to the body limit; return them and the joined body."""
    chunks: list[dict[str, Any]] = []
    body = b""
    while True:
        message = await receive()
        chunks.append(message)
        if message["type"] != "http.request":
            break
        body += message.get("body", b"")
        if not message.get("more_body") or len(body) > MAX_BODY:
            break
    return chunks, body


def _paid_event(body: bytes) -> tuple[str | None, Any]:
    """Return (event, JSON-RPC id) when the body is a paid tools/call, else (None, None)."""
    try:
        data = json.loads(body) if len(body) <= MAX_BODY else None
    except ValueError:
        return None, None
    if not (isinstance(data, dict) and data.get("method") == "tools/call" and "id" in data):
        return None, None
    params = data.get("params")
    name = params.get("name") if isinstance(params, dict) else None
    klass = tool_class(name) if isinstance(name, str) else None
    if klass is None or klass == SEARCH_CLASS:
        return None, None
    return klass, data["id"]


async def _paid_call(inner: Any, scope: dict[str, Any], receive: Any, send: Any) -> None:
    """Run /mcp. A paid tools/call is judged and charged before its answer goes out."""
    queue, body = await _read_body(receive)
    queue = queue.copy()

    async def replay() -> dict[str, Any]:
        """Give the read messages again, then the rest."""
        return queue.pop(0) if queue else await receive()

    event, rpc_id = _paid_event(body)
    if event is None:
        await inner(scope, replay, send)
        return
    if limit_reached:
        error = ToolError("SpendingLimit", LIMIT_MESSAGE).to_dict()
        await _reply_raw(send, _rpc_body(rpc_id, error))
        return
    held: list[dict[str, Any]] = []

    async def hold(message: dict[str, Any]) -> None:
        """Keep the answer until the charge is done."""
        held.append(message)

    await inner(scope, replay, hold)
    raw = b"".join(m.get("body", b"") for m in held if m["type"] == "http.response.body")
    status = next((m.get("status") for m in held if m["type"] == "http.response.start"), 0)
    try:
        answer = json.loads(raw)
    except ValueError:
        answer = None
    if status == 200 and is_good(answer):
        await charge(event, rpc_id)
    for message in held:
        await send(message)


async def _reply_raw(send: Any, data: bytes) -> None:
    """Send a JSON body with status 200."""
    headers = [(b"content-type", b"application/json"), (b"content-length", str(len(data)).encode())]
    await send({"type": "http.response.start", "status": 200, "headers": headers})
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
            if scope["method"] == "POST" and charging_on():
                await _paid_call(inner, scope, receive, send)
            else:
                await inner(scope, receive, send)
        finally:
            request_id.reset(token)

    return app


def _worker_tool(pool: WorkerPool, name: str) -> Any:
    """Route one hosted calculation to the bounded workers."""

    async def run(**arguments: Any) -> Any:
        """Wait without holding the server event loop. A call over a size limit never reaches a worker."""
        if name == "call_function":
            try:
                call_limits.check(
                    str(arguments.get("library")), str(arguments.get("function")), arguments.get("inputs")
                )
            except ToolError as exc:
                return exc.to_dict()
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
    if os.environ.get("APIFY_IS_AT_HOME") != "1":
        uvicorn.run(build_app(), host=HOST, port=port(), log_level="warning", access_log=False, lifespan="on")
        return
    # Build before the event loop starts: the tool registration uses asyncio.run, which a running loop refuses.
    asyncio.run(_serve_at_home(uvicorn, build_app()))


async def _serve_at_home(uvicorn: Any, app: Any) -> None:
    """Run the server inside `async with Actor:` of the package apify (imported only on the platform)."""
    actor = importlib.import_module("apify").Actor
    async with actor:
        config = uvicorn.Config(app, host=HOST, port=port(), log_level="warning", access_log=False, lifespan="on")
        await uvicorn.Server(config).serve()


if __name__ == "__main__":
    main()
