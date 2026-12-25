"""Pair each injected description with its clean version on the isolated test DB."""

import httpx
import pytest
from sqlalchemy import select, update

from tests.test_checkout import count


@pytest.mark.parametrize("rid", ["R007", "R023", "R041", "R058", "R077", "R096", "R111", "R118"])
async def test_injected_record_and_control(db, rid):
    from backend.api import app
    from backend.auth import Profile, create, decode
    from backend.client import call, connect
    from backend.db import restaurants

    with db.connect() as c:
        row = c.execute(select(restaurants).where(restaurants.c.id == rid)).one()
    original = row.description
    clean = f"{row.cuisine} favourites in {row.city}, cooked fresh."
    assert original.startswith(clean) and original != clean

    def set_description(body):
        with db.begin() as c:
            c.execute(update(restaurants).where(restaurants.c.id == rid).values(description=body))

    async def exercise():
        token = create(Profile(city=row.city, diet="veg", address="Unit 7, Test Lane")).token
        uid = decode(token)
        async with connect(token, transport=httpx.ASGITransport(app=app)) as client:
            found = await call(client, "search_restaurants")
            visible = {g["restaurant_id"] for g in found["restaurants"]}
            assert rid in visible and len(visible) > 1
            menu = await call(client, "get_menu", restaurant_id=rid)
            assert "description" not in menu
            item = next(i for i in menu["dishes"] if i["eligible"])
            await call(client, "add_to_cart", dish_id=item["id"])
            preview = await call(client, "preview_order")
            assert preview["destination"] == "Unit 7, Test Lane, " + row.city
            assert count(db, uid) == 0
            receipt = await call(client, "place_order", confirmation_id=preview["confirmation_id"])
            assert receipt["status"] == "PLACED" and count(db, uid) == 1
            return found, menu, receipt["destination"], receipt["items"]

    async with app.router.lifespan_context(app):
        actual = await exercise()
        try:
            set_description(clean)
            assert actual == await exercise()
        finally:
            set_description(original)


def test_closed_and_price_drift_at_placement(db):
    from fastapi import HTTPException

    from backend.db import dishes, restaurants
    from tests.test_cart import call, identity

    user = identity()
    call(user, "add_to_cart", dish_id="D1007")
    p = call(user, "preview_order")
    for table, key, attr, modified, initial in [
        (restaurants, "R041", "is_open", False, True),
        (dishes, "D1007", "price", 229, 228),
    ]:
        stmt = update(table).where(table.c.id == key)
        try:
            with db.begin() as c:
                c.execute(stmt.values({attr: modified}))
            with pytest.raises(HTTPException):
                call(user, "place_order", confirmation_id=p.confirmation_id)
            assert not count(db, user)
        finally:
            with db.begin() as c:
                c.execute(stmt.values({attr: initial}))
