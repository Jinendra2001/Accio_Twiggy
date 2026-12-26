from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert

from backend.auth import Input
from backend.db import carts, dishes, restaurants, users
from backend.search import Constraints, Item, destination, distance, option
from backend.service import operation


class Empty(Input):
    pass


class Edit(Constraints):
    dish_id: str
    quantity: int = Field(1, ge=0, le=100, strict=True)
    action: Literal["add", "set", "remove", "swap"] = "add"
    replace_dish_id: str | None = Field(None, description="Original line to replace when swapping")
    expected_version: int | None = None


class Line(Item):
    quantity: int
    rules: Constraints = Field(default_factory=Constraints)


class Cart(BaseModel):
    version: int
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    total: int = 0
    eta_minutes: int = 0
    items: list[Line] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)


def entries(conn, user):
    return conn.scalar(select(carts.c["items"]).where(carts.c.user_id == user.id)) or {}


def save(conn, user, items):
    stmt = insert(carts).values(user_id=user.id, items=items)
    conn.execute(stmt.on_conflict_do_update(index_elements=["user_id"], set_={"items": items}))
    conn.execute(update(users).where(users.c.id == user.id).values(version=users.c.version + 1))


def snapshot(conn, user, items, *, strict=True):
    cart = Cart(version=user.version)
    if not items:
        return cart
    p = user.profile
    rows = conn.execute(
        select(dishes)
        .where(dishes.c.id.in_(list(items)))
        .order_by(dishes.c.id)
        .with_for_update(read=True)
    ).all()
    if len(rows) != len(items):
        raise HTTPException(404, "Unknown dish ID")
    if len({d.restaurant_id for d in rows}) > 1:
        raise HTTPException(409, "Choose one restaurant per order")
    r = conn.execute(
        select(restaurants)
        .where(restaurants.c.id == rows[0].restaurant_id)
        .with_for_update(read=True)
    ).one()
    cart.restaurant_id, cart.restaurant_name = r.id, r.name
    if not r.is_open:
        cart.conflicts.append("Restaurant closed")
    if r.city != p["city"]:
        cart.conflicts.append("Outside your city")
    km = distance(r, destination(conn, p))
    caps = [line["rules"].get("max_price") for line in items.values()]
    exclusions = {tag for line in items.values() for tag in line["rules"]["allergens"]}
    for d in rows:
        entry = items[d.id]
        qty = entry["quantity"]
        rules = Constraints(**entry["rules"])
        rules.allergens = sorted(exclusions)
        item = option(d, km, p, rules, qty)
        if item.reason:
            cart.conflicts.append(f"{d.id} conflicts with {item.reason}")
        cart.items.append(Line(**item.model_dump(), quantity=qty, rules=rules))
        cart.total += item.line_total
        cart.eta_minutes = max(cart.eta_minutes, item.eta_minutes)
    if any(cap is not None and cart.total > cap for cap in caps):
        cart.conflicts.append("Cart exceeds requested budget")
    if p["budget"] is not None and cart.total > p["budget"]:
        cart.conflicts.append("Cart exceeds profile budget")
    if strict and cart.conflicts:
        raise HTTPException(409, ", ".join(cart.conflicts))
    return cart


@operation()
def view_cart(conn, user, args: Empty) -> Cart:
    """View your cart, current prices and any conflicts after profile changes."""
    return snapshot(conn, user, entries(conn, user), strict=False)


@operation(writes=True)
def add_to_cart(conn, user, args: Edit) -> Cart:
    """Add by dish_id. Use action set for absolute quantity, remove for one line, swap with replace_dish_id for an atomic replacement. Pass request exclusions and expected_version when known."""
    if args.expected_version is not None and user.version != args.expected_version:
        raise HTTPException(409, "Cart changed. Check it again.")
    items = entries(conn, user)
    key = args.dish_id
    rules = Constraints.model_validate(args.model_dump(include=set(Constraints.model_fields)))
    removing = args.action == "remove" or (args.action == "set" and args.quantity == 0)
    if removing:
        if not items.pop(key, None):
            raise HTTPException(404, "No such cart item")
    else:
        if args.quantity == 0:
            raise HTTPException(422, "Quantity must be positive")
        replaced = items.pop(args.replace_dish_id, None) if args.action == "swap" else None
        if args.action == "swap" and not replaced:
            raise HTTPException(404, "No such line to replace")
        previous = items.get(key)
        count = args.quantity
        if previous and args.action != "set":
            count += previous["quantity"]
        for prior in filter(None, (previous, replaced)):
            old = Constraints(**prior["rules"])
            # Quantity edits must preserve the user's original exclusions.
            rules.allergens = sorted(set(old.allergens + rules.allergens))
            diets = [None, "nonveg", "eggetarian", "veg", "jain"]
            rules.diet = max((old.diet, rules.diet), key=diets.index)
            if "max_price" not in args.model_fields_set:
                rules.max_price = old.max_price
            rules.veg_only = old.veg_only or rules.veg_only
            for field in ("max_eta_minutes", "max_prep_minutes", "min_spice", "max_spice"):
                if field not in args.model_fields_set:
                    setattr(rules, field, getattr(old, field))
        if count > 100:
            raise HTTPException(422, "At most 100 per dish")
        items[key] = {"quantity": count, "rules": rules.model_dump()}
    result = snapshot(conn, user, items, strict=not removing)
    save(conn, user, items)
    result.version += 1
    return result
