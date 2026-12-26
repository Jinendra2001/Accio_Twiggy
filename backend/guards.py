"""Check the meaning of typed tool results before the next decision or reply."""

from backend.checkout import SECOND_APPROVAL_ABOVE, Summary
from backend.client import ToolError
from backend.search import Item, Search, conflict


class Unverified(ToolError):
    """A tool may have written successfully even if its response is inconsistent."""


def require(condition):
    if not condition:
        raise Unverified(
            "I couldn’t verify that result. Check your cart and orders before retrying."
        )


def check_search(data, params):
    q = Search(**params)
    seen = set()
    for group in data["restaurants"]:
        require(group["is_open"] and group["rating"] >= q.min_rating)
        require(not q.restaurant_id or group["restaurant_id"] == q.restaurant_id)
        require(not q.restaurant_name or group["name"].casefold() == q.restaurant_name.casefold())
        require(not q.city or group["city"].casefold() == q.city.casefold())
        require(not q.cuisine or q.cuisine.casefold() in group["cuisine"].casefold())
        for row in group["dishes"]:
            dish = Item.model_validate(row)
            require(dish.id not in seen and dish.restaurant_id == group["restaurant_id"])
            seen.add(dish.id)
            require(dish.eligible and dish.reason is None and dish.rating >= q.min_dish_rating)
            require(not q.dish_name or dish.name.casefold() == q.dish_name.casefold())
            fields = (dish.name, group["name"], group["cuisine"])
            require(not q.query or any(q.query.casefold() in s.casefold() for s in fields))
            # Profile checks belong to the authenticated tool. Recheck the user's explicit limits.
            require(not conflict(dish, {"allergens": [], "diet": None}, q))
            require(dish.line_total == dish.price * q.quantity)
            require(q.max_price is None or dish.line_total <= q.max_price)
            require(dish.eta_minutes >= dish.prep_minutes)
            require(q.max_eta_minutes is None or dish.eta_minutes <= q.max_eta_minutes)
    require(data["matches"] >= len(seen) and bool(data["matches"]) == bool(seen))
    require(bool(data["reason"]) != bool(seen))


def check_cart(cart, *, allow_conflicts=False):
    items = cart["items"]
    require(allow_conflicts or not cart["conflicts"])
    require(len({line["id"] for line in items}) == len(items))
    for line in items:
        require(line["restaurant_id"] == cart["restaurant_id"])
        require(0 < line["quantity"] <= 100)
        require(line["line_total"] == line["price"] * line["quantity"])
        require(line["eta_minutes"] >= line["prep_minutes"])
        require(allow_conflicts or (line["eligible"] and not line["reason"]))
    require(cart["total"] == sum(line["line_total"] for line in items))
    require(cart["eta_minutes"] == max((line["eta_minutes"] for line in items), default=0))


def check_edit(before, after, params):
    expected = {line["id"]: line["quantity"] for line in before["items"]}
    key, n = params["dish_id"], params["quantity"]
    if params["action"] == "swap":
        expected.pop(params["replace_dish_id"])
    if n:
        expected[key] = n if params["action"] == "set" else expected.get(key, 0) + n
    else:
        expected.pop(key)
    require(after["version"] == before["version"] + 1)
    require(expected == {line["id"]: line["quantity"] for line in after["items"]})


def check_summary(result):
    check_cart(result)
    require(result["items"] and result["restaurant_name"] and result["destination"])
    require(result["needs_second_approval"] == (result["total"] > SECOND_APPROVAL_ABOVE))


def pending_preview(result, cart):
    check_summary(result)
    if cart is not None:
        require(all(result[key] == value for key, value in cart.items()))
    require(result["confirmation_id"])
    return {
        "id": result.pop("confirmation_id"),
        "snapshot": {key: result[key] for key in Summary.model_fields},
        "second": False,
    }


def check_receipt(result, pending):
    check_summary(result)
    require({key: result[key] for key in Summary.model_fields} == pending["snapshot"])
    if result["needs_second_approval"] and not pending["second"]:
        require(result["status"] == "SECOND_CONFIRMATION_REQUIRED" and not result["order_id"])
        require(result["confirmation_id"] and result["confirmation_id"] != pending["id"])
    else:
        require(
            result["status"] == "PLACED" and result["order_id"] and not result["confirmation_id"]
        )


def check_tracking(result, requested_id, *, cancel):
    check_summary(result)
    require(result["order_id"] == requested_id)
    status = result["status"]
    require(
        status in {"PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"}
    )
    require(not cancel or status == "CANCELLED")
    require(result["can_cancel"] == (status in {"PLACED", "ACCEPTED", "PREPARING"}))
