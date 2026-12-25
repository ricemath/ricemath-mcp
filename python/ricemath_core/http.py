"""Streamable HTTP for the own computer: a bearer token, a Host and Origin check, and a body limit."""

from __future__ import annotations

import argparse
import hmac
import importlib
import ipaddress
import os
import secrets
import sys
from pathlib import Path
from typing import Any

MAX_BODY = 1024 * 1024
MIN_TOKEN = 32
TOKEN_ENV = "RICEMATH_MCP_TOKEN"
INSTALL_LINE = "pip install uvicorn starlette"
EXIT_MISSING = 4


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Read the options of the HTTP mode."""
    parser = argparse.ArgumentParser(prog="ricemath-mcp", description="ricemath MCP server. No option: stdio.")
    parser.add_argument("--http", action="store_true", help="answer over Streamable HTTP on this computer")
    parser.add_argument("--port", type=int, default=8765, help="port, default 8765")
    parser.add_argument("--host", default="127.0.0.1", help="address, default 127.0.0.1 (loopback only)")
    parser.add_argument("--token-file", default=None, help=f"file with the token; else {TOKEN_ENV} is read")
    parser.add_argument(
        "--i-have-a-tls-proxy", action="store_true", help="allow a host that is not loopback, behind a TLS proxy"
    )
    return parser.parse_args(argv)


def is_loopback(host: str) -> bool:
    """Return True when the host is localhost or a loopback address."""
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host.strip("[]")).is_loopback
    except ValueError:
        return False


def load_token(token_file: str | None) -> str:
    """Take the token from the file or the environment; else make one and print it once to stderr."""
    token = ""
    if token_file:
        token = Path(token_file).read_text(encoding="utf-8").strip()
    elif os.environ.get(TOKEN_ENV):
        token = os.environ[TOKEN_ENV].strip()
    else:
        token = secrets.token_urlsafe(32)
        print("Token for this run (shown one time): " + token, file=sys.stderr)
    if len(token) < MIN_TOKEN:
        raise SystemExit(f"The token must have at least {MIN_TOKEN} characters.")
    return token


def allowed_hosts(host: str, port: int) -> set[str]:
    """Return the Host header values that name this server."""
    bare = host.strip("[]")
    names = {"127.0.0.1", "localhost", "[::1]", f"[{bare}]" if ":" in bare else bare}
    return {n for name in names for n in (name, f"{name}:{port}")}


class Guard:
    """ASGI check in front of the MCP app: Host, Origin, token and body size."""

    def __init__(self, app: Any, token: str, hosts: set[str]) -> None:
        """Keep the app, the token and the allowed Host values."""
        self.app = app
        self.token = token.encode()
        self.hosts = {h.lower() for h in hosts}

    async def _reply(self, send: Any, status: int, extra: list[tuple[bytes, bytes]] | None = None) -> None:
        """Send a short plain answer."""
        body = b"error %d\n" % status
        headers = [(b"content-type", b"text/plain"), (b"content-length", str(len(body)).encode())] + (extra or [])
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": body})

    def _denied(self, headers: dict[str, str]) -> tuple[int, list[tuple[bytes, bytes]]] | None:
        """Return the status and headers of a refusal, or None when the request may pass."""
        origin = headers.get("origin")
        if headers.get("host", "").lower() not in self.hosts:
            return 403, []
        if origin is not None and origin.split("://", 1)[-1].lower() not in self.hosts:
            return 403, []
        scheme, _, given = headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not hmac.compare_digest(given.strip().encode(), self.token):
            return 401, [(b"www-authenticate", b"Bearer")]
        length = headers.get("content-length", "")
        if length.isdigit() and int(length) > MAX_BODY:
            return 413, []
        return None

    async def _read_body(self, receive: Any) -> list[dict[str, Any]] | None:
        """Read the body; return None when it is over the limit."""
        chunks: list[dict[str, Any]] = []
        size = 0
        while True:
            message = await receive()
            chunks.append(message)
            size += len(message.get("body", b""))
            if size > MAX_BODY:
                return None
            if message["type"] != "http.request" or not message.get("more_body"):
                return chunks

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        """Check the request, then pass it on."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        denied = self._denied(headers)
        if denied:
            await self._reply(send, denied[0], denied[1])
            return
        if scope["method"] not in ("POST", "PUT", "PATCH"):
            await self.app(scope, receive, send)
            return
        queue = await self._read_body(receive)
        if queue is None:
            await self._reply(send, 413)
            return

        async def replay() -> Any:
            """Give the stored body, then the live receive."""
            return queue.pop(0) if queue else await receive()

        await self.app(scope, replay, send)


def run(argv: list[str]) -> int:
    """Start the HTTP server. Return an exit code."""
    args = parse_args(argv)
    if not args.http:
        print("The options need --http.", file=sys.stderr)
        return 2
    if not is_loopback(args.host) and not args.i_have_a_tls_proxy:
        print(
            f"Refused: {args.host} is not a loopback address. Put a TLS proxy in front of the server, "
            "then use --i-have-a-tls-proxy.",
            file=sys.stderr,
        )
        return 2
    try:
        importlib.import_module("starlette")
        uvicorn = importlib.import_module("uvicorn")
    except ImportError:
        print("The HTTP mode needs uvicorn and starlette. Install them: " + INSTALL_LINE, file=sys.stderr)
        return EXIT_MISSING
    token = load_token(args.token_file)
    from .server import mcp

    inner = mcp.streamable_http_app(json_response=True, stateless_http=True)
    app = Guard(inner, token, allowed_hosts(args.host, args.port))
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning", access_log=False)
    return 0
