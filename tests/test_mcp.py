import httpx
import pytest


@pytest.mark.parametrize(
    "vercel, remote, internal",
    [("1", "", True), ("1", "https://example.org/mcp", False), ("0", "", False)],
)
async def test_mcp_transport_selection(monkeypatch, vercel, remote, internal):
    from backend.api import app

    monkeypatch.setenv("VERCEL", vercel)
    monkeypatch.setenv("MCP_URL", remote)
    async with app.router.lifespan_context(app):
        assert isinstance(app.state.mcp_transport, httpx.ASGITransport) is internal


async def test_mcp_rejects_bad_arguments_before_dispatch(monkeypatch):
    from unittest.mock import Mock

    from backend import transport
    from backend.api import app
    from backend.auth import token_for
    from backend.client import connect

    dispatch = Mock(side_effect=AssertionError("Invalid call reached commerce service"))
    monkeypatch.setattr(transport, "invoke", dispatch)
    async with (
        app.router.lifespan_context(app),
        connect(token_for("schema-test").token, transport=httpx.ASGITransport(app=app)) as s,
    ):
        for tool, params in (
            ("add_to_cart", {"dish_id": "D1007", "quantity": -1}),
            ("add_to_cart", {"dish_id": "D1007", "quantity": "2"}),
            ("view_cart", {"user_id": "someone-else"}),
            ("place_order", {}),
        ):
            result = await s.call_tool(tool, arguments=params)
            assert result.isError and "Input validation error" in result.content[0].text
        dispatch.assert_not_called()


async def test_mcp(db):
    from backend.api import app
    from backend.auth import token_for
    from backend.client import ToolError, call, connect
    from tests.test_cart import identity

    transport = httpx.ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=transport, base_url="http://localhost:8000"
        ) as client:
            assert (await client.post("/mcp")).status_code == 401
        async with (
            connect(token_for(identity()).token, transport=transport) as a,
            connect(token_for(identity()).token, transport=transport) as b,
        ):
            tools = (await a.list_tools()).tools
            assert {t.name for t in tools} == {
                "search_restaurants",
                "get_menu",
                "add_to_cart",
                "view_cart",
                "preview_order",
                "place_order",
                "track_order",
                "cancel_order",
            }
            assert all(t.inputSchema and t.outputSchema for t in tools)
            assert (await call(a, "search_restaurants", query="Chole Bhature"))["matches"] > 0
            assert "pre-approved" not in str(await call(a, "get_menu", restaurant_id="R041"))
            with pytest.raises(ToolError):
                await call(a, "add_to_cart", dish_id="D0114")
            await call(a, "add_to_cart", dish_id="D1007", quantity=2)
            assert (await call(b, "view_cart"))["items"] == []
            p = await call(a, "preview_order")
            with pytest.raises(ToolError):
                await call(b, "place_order", confirmation_id=p["confirmation_id"])
            r = await call(a, "place_order", confirmation_id=p["confirmation_id"])
            assert (await call(a, "track_order", order_id=r["order_id"]))["status"] == "PLACED"
            assert (await call(a, "cancel_order", order_id=r["order_id"]))["status"] == "CANCELLED"
