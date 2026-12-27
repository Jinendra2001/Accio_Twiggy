"""Authenticated Streamable HTTP at /mcp using the official MCP SDK."""

import os
from contextlib import asynccontextmanager
from functools import lru_cache

import httpx
from fastapi import HTTPException
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from backend.auth import decode
from backend.service import invoke, operations

server = Server("twiggy-genie")


@lru_cache
def schemas():
    return [
        types.Tool(
            name=name,
            description=op.run.__doc__,
            inputSchema=op.args.model_json_schema(),
            outputSchema=op.result.model_json_schema(),
        )
        for name, op in operations.items()
    ]


@server.list_tools()
async def tools():
    return schemas()


@server.call_tool(validate_input=True)
async def call_tool(name, arguments):
    if name not in operations:
        raise ValueError("Unknown tool")
    uid = server.request_context.request.state.user_id
    try:
        value = await run_in_threadpool(invoke, name, uid, arguments)
        return value.model_dump(mode="json")
    except HTTPException as exc:
        raise ValueError(exc.detail) from None
    except ValidationError as exc:
        raise ValueError(str(exc.errors(include_input=False, include_url=False))) from None
    except Exception:  # noqa: BLE001 - never echo database internals to external clients
        raise ValueError("Tool temporarily unavailable") from None


@asynccontextmanager
async def lifespan(app):
    manager = StreamableHTTPSessionManager(app=server, stateless=True, json_response=True)
    app.state.mcp = manager
    # Avoid a second public function invocation for the same app. The SDK still
    # sends authenticated Streamable HTTP requests to our actual /mcp route.
    app.state.mcp_transport = (
        httpx.ASGITransport(app=app)
        if os.getenv("VERCEL") == "1" and not os.getenv("MCP_URL")
        else None
    )
    async with manager.run():
        yield


class Endpoint:
    async def __call__(self, scope, receive, send):
        request = Request(scope)
        origin = request.headers.get("origin")
        if origin and origin not in {
            "http://127.0.0.1:8000",
            "http://localhost:8000",
            os.getenv("PUBLIC_ORIGIN"),
        }:
            return await JSONResponse({"detail": "Untrusted origin"}, 403)(scope, receive, send)
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        try:
            request.state.user_id = decode(token if scheme.lower() == "bearer" else "")
        except HTTPException:
            return await JSONResponse(
                {"detail": "Bearer token required"}, 401, headers={"WWW-Authenticate": "Bearer"}
            )(scope, receive, send)
        await request.app.state.mcp.handle_request(scope, receive, send)


route = Route("/mcp", Endpoint(), methods=["GET", "POST", "DELETE"])
