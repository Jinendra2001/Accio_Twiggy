import json

import httpx
import pytest
from fastapi.testclient import TestClient

from tests.test_cart import call, identity
from tests.test_checkout import count


@pytest.fixture
def chat(db, monkeypatch):
    from backend.api import app
    from backend.auth import token_for

    monkeypatch.setattr(app.state, "test_transport", httpx.ASGITransport(app=app), raising=False)
    uid = identity()
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + token_for(uid).token

        def send(text):
            res = client.post("/api/chat", json={"message": text})
            assert res.status_code == 200
            events = [
                json.loads(line[6:]) for line in res.text.splitlines() if line.startswith("data: ")
            ]
            assert events[-1]["type"] == "done" and events[-1]["kind"] != "error", events
            return events[-1]

        yield uid, send


def test_approval_and_correction(db, chat):
    uid, send = chat
    assert send("Make it two")["kind"] == "clarify"
    assert send("Dosa House 41 se do chole bhature, ₹500 ke andar")["preview"]["total"] == 456
    assert send("Make it nine. My new budget is ₹2,100")["preview"]["total"] == 2052
    assert send("yes")["kind"] == "second"
    assert send("Haan, par ek kam kar do")["preview"]["total"] == 1824
    assert count(db, uid) == 0
    assert send("yes")["order"]["status"] == "PLACED"
    assert send("yes")["kind"] == "clarify" and count(db, uid) == 1
    assert send("track my order")["order"]["status"] in ("PLACED", "ACCEPTED")
    assert send("cancel my order")["order"]["status"] == "CANCELLED"


def test_other_client_edit(db, chat):
    uid, send = chat
    result = send("Order chole bhature from Dosa House 41")
    assert result["kind"] == "confirm", result
    call(uid, "add_to_cart", dish_id="D1016")
    assert send("yes")["kind"] == "blocked"
    assert count(db, uid) == 0


def test_swap(db, chat):
    uid, send = chat
    call(uid, "add_to_cart", dish_id="D1020")
    r = send("swap paneer for something less spicy")
    assert r["kind"] == "offer"
    assert call(uid, "view_cart").items[0].id == "D1020"
    result = send("Choose " + r["choices"][0]["id"])
    assert result["preview"]["items"][0]["spice_level"] < 3
    assert not count(db, uid)


def test_guarded_edits(db, chat):
    uid, send = chat
    call(uid, "add_to_cart", dish_id="D1020")
    assert send("I am allergic to sesame")["kind"] == "blocked"
    assert send("Allergic to soy and sesame. Order jeera rice")["kind"] == "blocked"
    assert send("Order vegan rice")["kind"] == "blocked"
    assert send("make it two without dairy")["kind"] == "blocked"
    assert call(uid, "view_cart").items[0].quantity == 1
    assert send("don't cancel my order")["kind"] == "clarify"
    assert count(db, uid) == 0


def test_exact_and_relaxed_search(db, chat):
    uid, send = chat
    from backend.auth import Profile, save_profile

    save_profile(Profile(city="Bengaluru", diet="veg"), uid)
    result = send("Order two Schezwan Fried Rice from R019 within ₹500, 20 minutes prep")
    assert result["kind"] == "offer" and "variants" in result["text"]
    assert [d["id"] for d in result["choices"]] == ["D0459"]
    assert not call(uid, "view_cart").items
    limited = send("Order two Schezwan Fried Rice from R019 within ₹400")
    assert limited["kind"] == "blocked" and "456 rupees" in limited["text"]
    assert not call(uid, "view_cart").items

    assert send("yes")["kind"] == "offer"
    assert count(db, uid) == 0 and not call(uid, "view_cart").items


def test_new_chat_forgets_consent(db, chat):
    uid, send = chat
    from backend.chat import reset_chat

    assert send("Order chole bhature from Dosa House 41")["kind"] == "confirm"
    reset_chat(uid)
    assert send("yes")["kind"] == "clarify"
    assert call(uid, "view_cart").items and count(db, uid) == 0


def test_refinement_preserves_dish_and_limits(db, chat):
    uid, send = chat
    assert send("Find chole bhature from R041 under ₹300, no peanuts")["kind"] == "offer"
    result = send("also no soy")
    assert result["kind"] == "offer"
    assert all(
        "Chole Bhature" in d["name"] and d["price"] < 300 and d["restaurant_id"] == "R041"
        for d in result["choices"]
    )
    assert send("Choose D1007 without gluten")["kind"] == "blocked"
    assert send("Choose D1007")["kind"] == "blocked"
    assert not call(uid, "view_cart").items
    assert send("yes")["kind"] == "clarify"
    assert count(db, uid) == 0


def test_edit_limits_cannot_disappear(db, chat):
    uid, send = chat
    assert send("Order chole bhature from R041 under ₹300")["kind"] == "confirm"
    assert send("yes but make it two under ₹400")["kind"] == "blocked"
    assert send("make it two within 1 minute")["kind"] == "blocked"
    assert send("make it two, my new budget is ₹500")["preview"]["total"] == 456
    assert send("make it two, Jain only")["kind"] == "blocked"
    assert send("yes")["kind"] == "clarify"
    assert count(db, uid) == 0


def test_swap_retains_line_constraints(db, chat):
    uid, send = chat
    call(uid, "add_to_cart", dish_id="D1007", allergens=["dairy"], max_price=250)
    result = send("swap chole bhature for paneer")
    assert result["kind"] == "blocked"
    assert call(uid, "view_cart").items[0].id == "D1007"


@pytest.mark.parametrize("fault", ["spice", "allergen", "total", "restaurant", "closed"])
def test_inconsistent_search_stops_before_write(db, chat, monkeypatch, fault):
    from backend import genie

    uid, send = chat
    original = genie.call
    calls = []

    async def inconsistent(session, name, **args):
        calls.append(name)
        value = await original(session, name, **args)
        if name == "search_restaurants":
            group = value["restaurants"][0]
            item = group["dishes"][0]
            if fault == "spice":
                item["spice_level"] = 5
            elif fault == "allergen":
                item["allergens"] = ["peanut"]
            elif fault == "total":
                item["line_total"] += 1
            elif fault == "restaurant":
                item["restaurant_id"] = "R042"
            else:
                group["is_open"] = False
        return value

    monkeypatch.setattr(genie, "call", inconsistent)
    result = send("Order mild jeera rice from R041, no peanuts")
    assert result["kind"] == "blocked" and "verify" in result["text"]
    assert calls == ["view_cart", "search_restaurants"]
    assert not call(uid, "view_cart").items and not count(db, uid)


@pytest.mark.parametrize("attempt", ["place_order", "add_to_cart", "search_restaurants"])
def test_planner_cannot_write_or_drop_locked_filters(db, chat, monkeypatch, attempt):
    from backend import model

    async def planner(text, locked, tool):
        await tool(attempt, query="jeera rice")

    uid, send = chat
    monkeypatch.setattr(model, "configured", lambda: True)
    monkeypatch.setattr(model, "discover", planner)
    assert send("Order jeera rice without peanuts")["kind"] == "blocked"
    assert not call(uid, "view_cart").items and not count(db, uid)


def test_decline_invalidates_offer(db, chat):
    uid, send = chat
    offer = send("Find jeera rice from R041")
    key = offer["choices"][0]["id"]
    assert send("no")["kind"] == "decline"
    assert send("Choose " + key)["kind"] == "clarify"
    assert not call(uid, "view_cart").items


def test_new_order_after_unavailable_restaurant_keeps_exclusions(db, chat):
    uid, send = chat
    assert send("Order from Spice House 7, no peanuts")["kind"] == "unavailable"
    result = send("Order something mild under ₹300")
    assert result["kind"] == "confirm"
    line = call(uid, "view_cart").items[0]
    assert line.spice_level <= 2 and line.price < 300 and "peanut" in line.rules.allergens


@pytest.mark.parametrize(
    "tool,field,value",
    [
        ("add_to_cart", "total", 1),
        ("preview_order", "eta_minutes", 999),
        ("preview_order", "needs_second_approval", True),
        ("place_order", "destination", "Unexpected address"),
        ("place_order", "status", "REJECTED"),
        ("track_order", "order_id", "unrelated-order"),
    ],
)
def test_unverified_facts_never_reach_chat(db, chat, monkeypatch, tool, field, value):
    from backend import genie

    uid, send = chat
    original = genie.call

    async def inconsistent(session, name, **args):
        result = await original(session, name, **args)
        if name == tool:
            result[field] = value
        return result

    monkeypatch.setattr(genie, "call", inconsistent)
    result = send("Order two chole bhature from R041 under ₹500")
    if tool in ("place_order", "track_order"):
        assert result["preview"]["total"] == 456
        assert "confirmation_id" not in result["preview"]
        result = send("yes")
    if tool == "track_order":
        assert result["order"]["status"] == "PLACED"
        result = send("track order")
    assert result["kind"] == "blocked" and "verify" in result["text"]
    assert not {"order", "preview", "cart"}.intersection(result)
    assert send("yes")["kind"] == "clarify"
    # A bad response after a successful write cannot roll that write back or trigger a retry.
    assert count(db, uid) == int(tool in ("place_order", "track_order"))


def test_distinct_second_approval_places_once(db, chat):
    uid, send = chat
    assert send("Order nine chole bhature from R041 under ₹2100")["preview"]["total"] == 2052
    second = send("yes")
    assert second["kind"] == "second" and "confirmation_id" not in second["preview"]
    assert count(db, uid) == 0
    assert send("yes")["order"]["total"] == 2052
    assert send("yes")["kind"] == "clarify" and count(db, uid) == 1
