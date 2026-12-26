from datetime import UTC, datetime, timedelta
from secrets import token_urlsafe
from uuid import uuid4

from fastapi import HTTPException
from pydantic import Field
from sqlalchemy import delete, select

from backend.auth import Input
from backend.cart import Cart, Empty, entries, save, snapshot
from backend.db import orders, previews
from backend.service import operation

SECOND_APPROVAL_ABOVE = 2000


def now():
    return datetime.now(UTC)


class Summary(Cart):
    destination: str
    needs_second_approval: bool


class Preview(Summary):
    confirmation_id: str
    expires_at: datetime


class Place(Input):
    confirmation_id: str = Field(min_length=1, max_length=200)


class Receipt(Summary):
    status: str
    order_id: str | None = None
    confirmation_id: str | None = None


def current(conn, user):
    cart = snapshot(conn, user, entries(conn, user))
    if not cart.items:
        raise HTTPException(409, "Cart is empty")
    address = user.profile["address"] or "City estimate"
    return Summary(
        **cart.model_dump(),
        destination=f"{address}, {user.profile['city']}",
        needs_second_approval=cart.total > SECOND_APPROVAL_ABOVE,
    )


def issue(conn, user, summary, expires, second):
    key = token_urlsafe(24)
    conn.execute(
        previews.insert().values(
            id=key,
            user_id=user.id,
            snapshot=summary.model_dump(),
            version=user.version,
            expires=expires,
            second=second,
        )
    )
    return key


@operation(writes=True)
def preview_order(conn, user, args: Empty) -> Preview:
    """Review exact items, destination, total and ETA. Present to user and wait for explicit consent before place_order."""
    summary = current(conn, user)
    expires = now() + timedelta(minutes=5)
    conn.execute(delete(previews).where(previews.c.user_id == user.id, previews.c.expires < now()))
    key = issue(conn, user, summary, expires, False)
    return Preview(**summary.model_dump(), confirmation_id=key, expires_at=expires)


@operation(writes=True)
def place_order(conn, user, args: Place) -> Receipt:
    """Submit the current confirmation_id only after explicit approval. If SECOND_CONFIRMATION_REQUIRED, ask again and use the new confirmation_id only after a distinct yes."""
    # invoke() locks the actor first, serializing every cart mutation for this account.
    proof = conn.execute(
        select(previews)
        .where(previews.c.id == args.confirmation_id, previews.c.user_id == user.id)
        .with_for_update()
    ).first()
    if not proof or proof.expires <= now() or proof.version != user.version:
        raise HTTPException(409, "Invalid, expired or stale preview. Review the cart again.")
    summary = current(conn, user)
    if summary.model_dump() != proof.snapshot:
        raise HTTPException(409, "Price or order changed. Review a new preview.")
    conn.execute(delete(previews).where(previews.c.user_id == user.id))
    if summary.needs_second_approval and not proof.second:
        key = issue(conn, user, summary, proof.expires, True)
        return Receipt(
            **summary.model_dump(), status="SECOND_CONFIRMATION_REQUIRED", confirmation_id=key
        )
    oid = str(uuid4())
    conn.execute(
        orders.insert().values(
            id=oid, user_id=user.id, version=user.version, snapshot=proof.snapshot, placed_at=now()
        )
    )
    save(conn, user, {})
    return Receipt(**summary.model_dump(), status="PLACED", order_id=oid)
