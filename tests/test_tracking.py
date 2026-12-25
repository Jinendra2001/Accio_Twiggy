from datetime import timedelta

import pytest
from fastapi import HTTPException

from tests.test_cart import call, identity


def order():
    u = identity()
    call(u, "add_to_cart", dish_id="D1007")
    p = call(u, "preview_order")
    return u, call(u, "place_order", confirmation_id=p.confirmation_id).order_id


def test_lifecycle(db, monkeypatch):
    from backend import tracking

    uid, oid = order()
    start = call(uid, "track_order", order_id=oid).placed_at
    for op in ("track_order", "cancel_order"):
        with pytest.raises(HTTPException):
            call(identity(), op, order_id=oid)
    for t, expected in zip(
        [0, 15, 30, 60, 120],
        ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"],
        strict=True,
    ):
        monkeypatch.setattr(tracking, "now", lambda t=t: start + timedelta(seconds=t))
        assert call(uid, "track_order", order_id=oid).status == expected
    with pytest.raises(HTTPException):
        call(uid, "cancel_order", order_id=oid)


def test_terminal_cancel(db, monkeypatch):
    from backend import tracking

    uid, oid = order()
    cancelled = call(uid, "cancel_order", order_id=oid)
    monkeypatch.setattr(tracking, "now", lambda: cancelled.placed_at + timedelta(days=1))
    assert call(uid, "track_order", order_id=oid).status == "CANCELLED"


def test_history(db):
    from fastapi.testclient import TestClient

    from backend.api import app
    from backend.auth import token_for

    u, oid = order()
    with TestClient(app) as c:

        def fetch(uid):
            return c.get(
                "/api/orders", headers={"Authorization": "Bearer " + token_for(uid).token}
            ).json()

        assert fetch(u)[0]["order_id"] == oid
        assert fetch(identity()) == []
