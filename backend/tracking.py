from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update

from backend.auth import Input, actor
from backend.checkout import Summary, now
from backend.db import engine, orders

router = APIRouter()
from backend.service import operation


class OrderRef(Input):
    order_id: str


class Tracking(Summary):
    order_id: str
    placed_at: datetime
    status: str
    can_cancel: bool


STAGES = (
    (120, "DELIVERED"),
    (60, "OUT_FOR_DELIVERY"),
    (30, "PREPARING"),
    (15, "ACCEPTED"),
    (0, "PLACED"),
)


def read_order(conn, user, oid):
    row = conn.execute(
        select(orders).where(orders.c.user_id == user.id, orders.c.id == oid)
    ).first()
    if not row:
        raise HTTPException(404, "Order not found")
    return as_tracking(row)


def as_tracking(row):
    oid = row.id
    age = max(0, (now() - row.placed_at).total_seconds())
    status = "CANCELLED" if row.cancelled_at else next(label for t, label in STAGES if age >= t)
    return Tracking(
        **row.snapshot,
        order_id=oid,
        placed_at=row.placed_at,
        status=status,
        can_cancel=age < 60 and row.cancelled_at is None,
    )


@operation()
def track_order(conn, user, args: OrderRef) -> Tracking:
    """Read the current state of your order. Simulated delivery takes two minutes."""
    return read_order(conn, user, args.order_id)


@operation(writes=True)
def cancel_order(conn, user, args: OrderRef) -> Tracking:
    """Cancel your order before dispatch (60 simulated seconds from placement)."""
    order = read_order(conn, user, args.order_id)
    if order.status == "CANCELLED":
        return order
    if not order.can_cancel:
        raise HTTPException(409, "Already dispatched")
    conn.execute(
        update(orders)
        .where(orders.c.id == order.order_id, orders.c.user_id == user.id)
        .values(cancelled_at=now())
    )
    return read_order(conn, user, args.order_id)


@router.get("/api/orders")
def history(uid: str = Depends(actor)) -> list[Tracking]:
    with engine.connect() as c:
        rows = c.execute(
            select(orders)
            .where(orders.c.user_id == uid)
            .order_by(orders.c.placed_at.desc())
            .limit(25)
        )
        return [as_tracking(row) for row in rows]
