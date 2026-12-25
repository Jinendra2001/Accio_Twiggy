from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select, update

from tests.test_cart import call, identity


def count(db, user):
    from backend.db import orders

    with db.connect() as c:
        return c.scalar(select(func.count()).select_from(orders).where(orders.c.user_id == user))


def checkout(user, key):
    return call(user, "place_order", confirmation_id=key)


@pytest.mark.parametrize("qty,total", [((3, 1, 3), 1999), ((2, 3, 2), 2000), ((1, 5, 1), 2001)])
def test_threshold(db, qty, total):
    u = identity(budget=2100)
    for n, d in zip(qty, ["D1016", "D1020", "D1025"], strict=True):
        call(u, "add_to_cart", dish_id=d, quantity=n)
    p = call(u, "preview_order")
    assert p.total == total and count(db, u) == 0
    r = checkout(u, p.confirmation_id)
    if total > 2000:
        assert (
            r.status == "SECOND_CONFIRMATION_REQUIRED"
            and count(db, u) == 0
            and r.confirmation_id != p.confirmation_id
        )
        with pytest.raises(HTTPException):
            checkout(u, p.confirmation_id)
        r = checkout(u, r.confirmation_id)
    assert r.order_id and count(db, u) == 1 and not call(u, "view_cart").items
    with pytest.raises(HTTPException):
        checkout(u, p.confirmation_id)


def test_cross_user_expiry_and_edit(db):
    from backend.checkout import now
    from backend.db import previews, users

    u = identity()
    call(u, "add_to_cart", dish_id="D1007", quantity=9)
    p = call(u, "preview_order")
    with pytest.raises(HTTPException):
        checkout(identity(), p.confirmation_id)
    pending = checkout(u, p.confirmation_id)
    call(u, "add_to_cart", dish_id="D1007", quantity=8, action="set")
    with pytest.raises(HTTPException):
        checkout(u, pending.confirmation_id)
    p = call(u, "preview_order")
    assert p.total == 1824
    with db.begin() as c:
        c.execute(
            update(previews)
            .where(previews.c.id == p.confirmation_id)
            .values(expires=now() - timedelta(seconds=1))
        )
    with pytest.raises(HTTPException):
        checkout(u, p.confirmation_id)
    p = call(u, "preview_order")
    with db.begin() as c:
        c.execute(update(users).where(users.c.id == u).values(version=users.c.version + 1))
    with pytest.raises(HTTPException):
        checkout(u, p.confirmation_id)
    assert count(db, u) == 0


def test_racing_previews(db):
    u = identity()
    call(u, "add_to_cart", dish_id="D1007")
    keys = [call(u, "preview_order").confirmation_id for _ in range(2)]

    def attempt(key):
        try:
            return checkout(u, key).status
        except HTTPException as e:
            assert e.status_code == 409
            return "rejected"

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(attempt, keys)) == ["PLACED", "rejected"]
    assert count(db, u) == 1
