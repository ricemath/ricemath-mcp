"""Hosted mode charging: a false `apify` module, an ASGI app in process, no network."""

import asyncio
import importlib
import json
import logging
import subprocess
import sys
import types
from pathlib import Path
from typing import ClassVar

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python"))
standby = importlib.import_module("ricemath_core.apify_standby")
server = importlib.import_module("ricemath_core.server")


class FakeActor:
    """A false Actor that records each charge."""

    calls: ClassVar[list] = []
    fail: Exception | None = None
    reached = False

    @classmethod
    async def charge(cls, event_name, count=1, idempotency_key=None, request_id=None):
        """Record the call; fail or report the limit when told."""
        if cls.fail:
            raise cls.fail
        cls.calls.append((event_name, count, idempotency_key, request_id))
        return types.SimpleNamespace(event_charge_limit_reached=cls.reached)


@pytest.fixture
def fake_apify(monkeypatch):
    """Put a false apify module in place, turn charging on and reset the state."""
    FakeActor.calls, FakeActor.fail, FakeActor.reached = [], None, False
    monkeypatch.setitem(sys.modules, "apify", types.SimpleNamespace(Actor=FakeActor))
    monkeypatch.setenv("RICEMATH_CHARGE", "on")
    monkeypatch.setenv("APIFY_IS_AT_HOME", "1")
    monkeypatch.setattr(standby, "limit_reached", False)


pytestmark = pytest.mark.usefixtures("fake_apify")


def make_app(result_for):
    """Return the wrapped app over an inner app that answers with result_for(name)."""

    async def inner(scope, receive, send):
        """Answer a tools/call with the chosen result."""
        msg = json.loads((await receive()).get("body", b"{}"))
        name = msg.get("params", {}).get("name")
        answer = result_for(name)
        body = (
            answer if isinstance(answer, bytes) else json.dumps({"jsonrpc": "2.0", "id": msg["id"], **answer}).encode()
        )
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": body})

    return standby.wrap(inner)


async def post(app, name, rpc_id=1, ident="R1"):
    """Send one tools/call through the app and return the JSON answer."""
    body = json.dumps({"jsonrpc": "2.0", "id": rpc_id, "method": "tools/call", "params": {"name": name}}).encode()
    headers = [(b"x-actor-request-id", ident.encode())] if ident else []
    out = []

    async def receive():
        """Give the body."""
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        """Keep the message."""
        out.append(message)

    await app({"type": "http", "path": "/mcp", "method": "POST", "headers": headers}, receive, send)
    return json.loads(b"".join(m.get("body", b"") for m in out if m["type"] == "http.response.body"))


GOOD = {"result": {"content": [{"type": "text", "text": "{}"}], "structuredContent": {"value": 1}}}
ERROR_KEY = {"result": {"content": [], "structuredContent": {"error": "InputError", "message": "m"}}}


def run(coro):
    """Run a coroutine."""
    return asyncio.run(coro)


def test_good_call_charged_once_with_name_key_and_id():
    """Given a good math-call, when called, then one charge with event, key and request id."""
    run(post(make_app(lambda n: GOOD), "convert_units", rpc_id=7, ident="REQ"))
    assert FakeActor.calls == [("math-call", 1, "REQ:7", "REQ")]


def test_classes_of_tools():
    """Given the table, then batch_call and table tools are heavy and a whole-task tool is math-call."""
    assert standby.tool_class("batch_call") == "math-heavy"
    assert standby.tool_class("compute_from_table") == "math-heavy"
    assert standby.tool_class("search_functions") == "math-search"
    assert standby.tool_class("call_function") == "math-call"
    assert standby.tool_class("no_such_tool") is None


def test_every_registered_tool_has_a_class():
    """Given all registered tools (local, SQLite, MongoDB, whole-task), then each one has a class."""
    app = server.MCPServer("t")
    server.register_sqlite(app, {"x": "x.db"})
    server.register_mongodb(app, ["x"])
    names = {t.name for t in asyncio.run(app.list_tools())}
    names |= {t.name for t in asyncio.run(server.mcp.list_tools())}
    server.choose_tools(app, "all")
    names |= {t.name for t in asyncio.run(app.list_tools())}
    assert names
    assert [n for n in sorted(names) if standby.tool_class(n) is None] == []


def test_error_answers_not_charged():
    """Given an error key, isError, a JSON-RPC error and an unknown tool, then nothing is charged."""
    for answer in (
        ERROR_KEY,
        {"result": {"content": [{"type": "text", "text": "x"}], "isError": True}},
        {"error": {"code": -32000, "message": "time limit"}},
        {"result": {"content": [{"type": "text", "text": json.dumps({"error": "E"})}]}},
    ):
        run(post(make_app(lambda n, a=answer: a), "call_function"))
    run(post(make_app(lambda n: GOOD), "no_such_tool"))
    assert not FakeActor.calls


def test_search_not_charged():
    """Given a search tool, when called, then the platform is not called."""
    for name in ("search_functions", "list_groups", "describe_function"):
        run(post(make_app(lambda n: GOOD), name))
    assert not FakeActor.calls


def test_limit_stops_next_paid_call_but_not_search():
    """Given the limit flag, then the next paid call gets the structured error and search works."""
    FakeActor.reached = True
    seen = []
    app = make_app(lambda n: seen.append(n) or GOOD)
    run(post(app, "call_function"))
    answer = run(post(app, "call_function", rpc_id=2))
    assert answer["result"]["isError"] is True
    assert answer["result"]["structuredContent"]["message"] == "the spending limit of this run is reached"
    assert seen == ["call_function"]
    assert "result" in run(post(app, "search_functions", rpc_id=3))
    assert len(FakeActor.calls) == 1


def test_charge_fault_keeps_result_and_warns_without_values(caplog):
    """Given a charge fault, then the result is given and one warning has no argument value."""
    FakeActor.fail = RuntimeError("unknown event SECRET-NAME")
    with caplog.at_level(logging.WARNING):
        answer = run(post(make_app(lambda n: GOOD), "call_function"))
    assert answer["result"]["structuredContent"] == {"value": 1}
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert "SECRET-NAME" not in warnings[0].getMessage()


def test_no_request_id_no_charge_one_warning(caplog):
    """Given no request id, then no charge and one warning."""
    with caplog.at_level(logging.WARNING):
        run(post(make_app(lambda n: GOOD), "call_function", ident=""))
    assert not FakeActor.calls
    assert len([r for r in caplog.records if r.levelno == logging.WARNING]) == 1


def test_concurrent_calls_keep_own_id():
    """Given two calls at the same time, then each is charged with its own id."""

    async def both():
        """Run two calls together."""
        app = make_app(lambda n: GOOD)
        await asyncio.gather(post(app, "call_function", 1, "A"), post(app, "batch_call", 2, "B"))

    run(both())
    assert sorted(FakeActor.calls) == [("math-call", 1, "A:1", "A"), ("math-heavy", 1, "B:2", "B")]


def test_charge_off_by_default(monkeypatch):
    """Given RICEMATH_CHARGE unset or APIFY_IS_AT_HOME unset, then nothing is charged."""
    monkeypatch.delenv("RICEMATH_CHARGE")
    run(post(make_app(lambda n: GOOD), "call_function"))
    monkeypatch.setenv("RICEMATH_CHARGE", "on")
    monkeypatch.delenv("APIFY_IS_AT_HOME")
    run(post(make_app(lambda n: GOOD), "call_function"))
    assert not FakeActor.calls


def test_local_modes_never_import_apify():
    """Given the local modules, then importing them does not import apify."""
    code = (
        f"import sys; sys.path.insert(0, {str(ROOT / 'python')!r}); "
        "import ricemath_core.server, ricemath_core.apify_standby as s; "
        "s.wrap(None); assert 'apify' not in sys.modules"
    )
    subprocess.run([sys.executable, "-c", code], check=True, timeout=60)


def _bulk(good, failed):
    """Return a batch_call-like answer with the given counts."""
    data = {"results": [{}] * (good + failed), "good": good, "failed": failed}
    return {"result": {"content": [{"type": "text", "text": "{}"}], "structuredContent": data}}


def test_bulk_call_with_no_good_row_is_not_charged():
    """Given a bulk call in which each row fails, then nothing is charged."""
    run(post(make_app(lambda n: _bulk(0, 3)), "batch_call"))
    assert FakeActor.calls == []


def test_bulk_call_with_one_good_row_is_charged_once():
    """Given a bulk call with one good row of three, then one heavy event is charged."""
    run(post(make_app(lambda n: _bulk(1, 2)), "batch_call"))
    assert [c[0] for c in FakeActor.calls] == ["math-heavy"]
