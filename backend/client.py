import os
from contextlib import asynccontextmanager

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class ToolError(Exception):
    pass


@asynccontextmanager
async def connect(token: str, url: str | None = None, transport=None):
    """Always use Streamable HTTP, including the in-process ASGI test transport."""
    endpoint = url or os.getenv("MCP_URL") or "http://127.0.0.1:8000/mcp"
    async with (
        httpx.AsyncClient(
            headers={"Authorization": "Bearer " + token},
            timeout=20,
            transport=transport,
            trust_env=False,
        ) as http,
        streamable_http_client(endpoint, http_client=http) as (reader, writer, _),
        ClientSession(reader, writer) as session,
    ):
        await session.initialize()
        yield session


async def call(session, name, **args):
    result = await session.call_tool(name, arguments=args)
    if result.isError:
        raise ToolError(result.content[0].text)
    if result.structuredContent is None:
        raise ToolError("Missing typed tool result")
    return result.structuredContent
