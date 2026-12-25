import math

from fastapi import HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from backend.auth import Input
from backend.catalog import Allergen, Diet, Dish
from backend.db import dishes as d
from backend.db import restaurants as r
from backend.service import operation


class Constraints(Input):
    allergens: list[Allergen] = Field(default_factory=list)
    diet: Diet | None = None
    veg_only: bool = False
    max_price: int | None = Field(None, ge=0, description="Maximum total rupees, inclusive")
    min_spice: int = Field(0, ge=0, le=5)
    max_spice: int = Field(5, ge=0, le=5)
    max_eta_minutes: int | None = Field(None, ge=0)
    max_prep_minutes: int | None = Field(None, ge=0)


class Search(Constraints):
    city: str | None = None
    cuisine: str | None = None
    query: str | None = None
    restaurant_name: str | None = None
    restaurant_id: str | None = None
    dish_name: str | None = Field(
        None, description="Exact dish label. Use query for partial names and variants."
    )
    quantity: int = Field(1, ge=1, le=100, strict=True)
    min_rating: float = Field(0, ge=0, le=5, description="Minimum restaurant rating")
    min_dish_rating: float = Field(0, ge=0, le=5)
    limit: int = Field(20, ge=1, le=20)
    per_restaurant: int = Field(3, ge=1, le=25)


class MenuQuery(Input):
    restaurant_id: str


class Item(Dish):
    eta_minutes: int
    line_total: int
    eligible: bool
    reason: str | None = None


class Menu(BaseModel):
    restaurant_id: str
    name: str
    cuisine: str
    rating: float
    city: str
    is_open: bool
    distance_km: float
    dishes: list[Item]


class Results(BaseModel):
    restaurants: list[Menu]
    matches: int
    location_basis: str
    reason: str | None = None


def destination(conn, p):
    if p.get("lat") is not None:
        return p["lat"], p["lng"]
    return conn.execute(
        select(func.avg(r.c.lat), func.avg(r.c.lng)).where(r.c.city == p["city"])
    ).one()


def distance(row, location):
    lat, lng, a, b = map(math.radians, (row.lat, row.lng, *location))
    h = math.sin((lat - a) / 2) ** 2 + math.cos(lat) * math.cos(a) * math.sin((lng - b) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1, h)))


def conflict(item, p, q):
    if set(item.allergens).intersection([*p["allergens"], *q.allergens]):
        return "allergen"
    for diet in (p["diet"], q.diet, "veg" if q.veg_only else None):
        if diet in ("veg", "jain") and item.veg_type != "veg":
            return "diet"
        if diet == "jain" and not item.jain_friendly:
            return "diet"
        if diet == "eggetarian" and item.veg_type == "nonveg":
            return "diet"
    if not q.min_spice <= item.spice_level <= q.max_spice:
        return "spice"
    if q.max_prep_minutes is not None and item.prep_minutes > q.max_prep_minutes:
        return "prep"
    return None


def option(row, km, p, q, quantity=1):
    eta = row.prep_minutes + math.ceil(3 * km)
    cost = row.price * quantity
    reason = conflict(row, p, q)
    if (p["budget"] is not None and cost > p["budget"]) or (
        q.max_price is not None and cost > q.max_price
    ):
        reason = reason or "budget"
    if q.max_eta_minutes is not None and eta > q.max_eta_minutes:
        reason = reason or "eta"
    return Item(
        **row._asdict(), eta_minutes=eta, line_total=cost, eligible=not reason, reason=reason
    )


def group(row, km, items):
    return Menu(
        restaurant_id=row.id,
        name=row.name,
        cuisine=row.cuisine,
        city=row.city,
        rating=row.rating,
        is_open=row.is_open,
        distance_km=round(km, 2),
        dishes=items,
    )


def rank(i):
    return (-i.rating, i.eta_minutes, i.price, i.id)


@operation()
def get_menu(conn, user, args: MenuQuery) -> Menu:
    """Fetch all menu variants by restaurant_id. Check is_open and item eligibility before adding."""
    p = user.profile
    row = conn.execute(select(r).where(r.c.id == args.restaurant_id)).first()
    if not row:
        raise HTTPException(404, "Restaurant not found")
    km = distance(row, destination(conn, p))
    items = []
    for dish in conn.execute(select(d).where(d.c.restaurant_id == row.id).order_by(d.c.id)):
        i = option(dish, km, p, Constraints())
        if not row.is_open or row.city != p["city"]:
            i.eligible = False
            i.reason = "closed" if not row.is_open else "city"
        items.append(i)
    return group(row, km, items)


@operation()
def search_restaurants(conn, user, args: Search) -> Results:
    """Search open local restaurants. Match all constraints on the same dish ID. max_price covers quantity. Supply additional exclusions in allergens."""
    p = user.profile
    location = destination(conn, p)

    def contains(s, part):
        return not part or part.casefold() in s.casefold()

    rows = {
        row.id: row
        for row in conn.execute(
            select(r).where(r.c.city == p["city"], r.c.is_open, r.c.rating >= args.min_rating)
        )
        if contains(row.cuisine, args.cuisine)
        and (not args.restaurant_id or row.id == args.restaurant_id)
        and (not args.restaurant_name or row.name.casefold() == args.restaurant_name.casefold())
        and (not args.city or row.city.casefold() == args.city.casefold())
    }
    kms = {k: distance(row, location) for k, row in rows.items()}
    groups = {k: [] for k in rows}
    conflicts = set()
    for dish in conn.execute(
        select(d).where(d.c.restaurant_id.in_(rows.keys()), d.c.rating >= args.min_dish_rating)
    ):
        row = rows[dish.restaurant_id]
        if (args.dish_name and dish.name.casefold() != args.dish_name.casefold()) or not any(
            contains(v, args.query) for v in (dish.name, row.name, row.cuisine)
        ):
            continue
        item = option(dish, kms[row.id], p, args, args.quantity)
        if item.eligible:
            groups[row.id].append(item)
        else:
            conflicts.add(item.reason)
    found = [
        group(rows[k], kms[k], sorted(items, key=rank)[: args.per_restaurant])
        for k, items in groups.items()
        if items
    ]
    found.sort(key=lambda g: rank(g.dishes[0]))
    return Results(
        restaurants=found[: args.limit],
        matches=sum(map(len, groups.values())),
        location_basis="coordinates" if p["lat"] is not None else "city estimate",
        reason=None if found else (", ".join(sorted(conflicts)) or "unavailable"),
    )
