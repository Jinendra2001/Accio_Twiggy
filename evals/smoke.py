"""Check a deployed Twiggy origin with two disposable users and one simulated order."""

import argparse
import asyncio
import json
import re

import httpx

from backend.client import call, connect


async def chat(http, token, message):
    headers = {"Authorization": f"Bearer {token}"}
    async with http.stream("POST", "/api/chat", json={"message": message}, headers=headers) as r:
        r.raise_for_status()
        assert r.headers["content-type"].startswith("text/event-stream")
        events = [json.loads(s[6:]) async for s in r.aiter_lines() if s.startswith("data: ")]
    assert events[-1]["type"] == "done"
    assert any(e["type"] == "tool" for e in events)
    return events[-1]


async def smoke(origin):
    profile = {"city": "Pune", "diet": "veg", "allergens": ["peanut"], "budget": 500}
    async with httpx.AsyncClient(base_url=origin, timeout=45, trust_env=False) as http:
        page = (await http.get("/")).raise_for_status()
        assert "Twiggy Genie" in page.text
        assets = re.findall(r'(?:src|href)="(/assets/[^"]+\.(?:js|css))"', page.text)
        assert len(assets) >= 2
        for path in assets:
            asset = (await http.get(path)).raise_for_status()
            assert "text/html" not in asset.headers["content-type"]
        assert (await http.get("/api/health")).raise_for_status().json()["status"] == "ok"
        assert (await http.post("/mcp")).status_code == 401
        print("Frontend assets, database health and MCP authentication passed.")

        async def fresh_user():
            r = await http.post("/api/eval/token", json=profile)
            return r.raise_for_status().json()["token"]

        token, other = await fresh_user(), await fresh_user()
        assert token != other
        preview = await chat(http, token, "Order two chole bhature from R041 within ₹500")
        assert preview["kind"] == "confirm" and preview["preview"]["total"] == 456
        assert "confirmation_id" not in preview["preview"]
        url = origin + "/mcp"
        async with connect(token, url) as a, connect(other, url) as b:
            tools = (await a.list_tools()).tools
            assert len(tools) == 8 and all(t.inputSchema and t.outputSchema for t in tools)
            assert (await call(a, "search_restaurants", restaurant_id="R041"))["matches"]
            menu = await call(a, "get_menu", restaurant_id="R041")
            assert "description" not in menu and len(menu["dishes"]) == 25
            assert (await call(a, "view_cart"))["total"] == 456
            assert not (await call(b, "view_cart"))["items"]
            await call(a, "add_to_cart", dish_id="D1007", quantity=1, action="set")
            assert (await chat(http, token, "yes"))["kind"] == "blocked"
            headers = {"Authorization": f"Bearer {token}"}
            assert (await http.get("/api/orders", headers=headers)).raise_for_status().json() == []
            print("Chat streaming, cross-client persistence, isolation and stale consent passed.")
            current = await call(a, "preview_order")
            assert current["total"] == 228 and current["items"][0]["id"] == "D1007"
            proof = {"confirmation_id": current["confirmation_id"]}
            assert (await b.call_tool("place_order", arguments=proof)).isError
            placed = await call(a, "place_order", **proof)
            assert placed["status"] == "PLACED" and placed["total"] == 228
            assert (await a.call_tool("place_order", arguments=proof)).isError
            order_id = placed["order_id"]
            assert (await call(a, "track_order", order_id=order_id))["can_cancel"]
            assert (await call(a, "cancel_order", order_id=order_id))["status"] == "CANCELLED"
            assert not (await call(a, "view_cart"))["items"]
        print("All eight MCP tools, proof ownership, replay protection and cancellation passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", help="Public HTTPS origin or loopback test origin")
    asyncio.run(smoke(parser.parse_args().origin.rstrip("/")))
