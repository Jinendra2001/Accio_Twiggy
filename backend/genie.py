"""Policy and conversation orchestration, executed through an authenticated MCP client."""

from backend import model
from backend.client import ToolError, call
from backend.guards import (
    Unverified,
    check_cart,
    check_edit,
    check_receipt,
    check_search,
    check_tracking,
    pending_preview,
    require,
)
from backend.interpret import interpret
from backend.search import Constraints


def message(kind, text, **values):
    return {"kind": kind, "text": text, **values}


def refine(previous, updates):
    """New limits can revise earlier ones. Diet and tag exclusions stay binding."""
    result = {**previous, **updates}
    if previous.get("allergens"):
        result["allergens"] = sorted(set(previous["allergens"] + updates.get("allergens", [])))
    if previous.get("diet"):
        diets = [None, "nonveg", "eggetarian", "veg", "jain"]
        result["diet"] = max(previous["diet"], updates.get("diet"), key=diets.index)
    if "min_spice" in updates and "max_spice" not in updates:
        result.pop("max_spice", None)
    if "max_spice" in updates and "min_spice" not in updates:
        result.pop("min_spice", None)
    return result


def choose_line(cart, target):
    lines = cart["items"]
    if target:
        lines = [
            line for line in lines if target == line["id"] or target.lower() in line["name"].lower()
        ]
    return lines[0] if len(lines) == 1 else None


def suggestions(data, text):
    choices = [
        {**item, "restaurant": group["name"], "cuisine": group["cuisine"]}
        for group in data["restaurants"]
        for item in group["dishes"]
    ]

    def priority(d):
        preference = 0
        if "light" in text.lower():
            preference = int(d["cuisine"] != "Healthy")
        elif any(t in text.lower() for t in ("lunch", "dinner")):
            preference = int(d["cuisine"] == "Desserts")
        return (preference, -d["rating"], d["eta_minutes"], d["price"], d["id"])

    unique = {}
    for dish in sorted(choices, key=priority):
        unique.setdefault(dish["name"], dish)
    return list(unique.values())[:3]


class Genie:
    def __init__(self, session, state, emit):
        self.session = session
        self.state = state
        self.emit = emit
        self.cart = None
        self.usage = {"mode": "local"}
        self.action = None
        self.approval = None

    def authorize(self, name, params):
        if name == "place_order":
            require(
                self.action == "yes"
                and self.approval
                and params["confirmation_id"] == self.approval
            )
            self.approval = None
        elif name in ("cancel_order", "track_order"):
            require(
                name == f"{self.action}_order" and params["order_id"] == self.state.get("order")
            )
        elif name == "add_to_cart":
            require(self.cart and self.cart["version"] == params["expected_version"])
            keys = {line["id"] for line in self.cart["items"]}
            if params["action"] == "set":
                require(self.action in ("set", "delta", "remove") and params["dish_id"] in keys)
            else:
                offer = self.state.get("offer")
                require(params["action"] in ("add", "swap"))
                require(
                    self.action in ("search", "pick")
                    and offer
                    and offer["version"] == self.cart["version"]
                    and params["dish_id"] in offer["ids"]
                )
                require(params["replace_dish_id"] == offer.get("replace"))
                if params["action"] == "swap":
                    require(self.action == "pick" and params["replace_dish_id"] in keys)
        else:
            require(name in ("search_restaurants", "view_cart", "get_menu", "preview_order"))

    async def tool(self, name, **params):
        self.authorize(name, params)
        await self.emit({"type": "tool", "name": name})
        result = await call(self.session, name, **params)
        if name == "search_restaurants":
            check_search(result, params)
        if name == "get_menu":
            require(result["restaurant_id"] == params["restaurant_id"] and result["is_open"])
        if name in ("track_order", "cancel_order"):
            check_tracking(result, params["order_id"], cancel=name == "cancel_order")
        if name in ("view_cart", "add_to_cart"):
            check_cart(result, allow_conflicts=name == "view_cart" or params.get("quantity") == 0)
            if name == "add_to_cart":
                check_edit(self.cart, result, params)
            self.cart = result
        return result

    async def preview(self):
        result = await self.tool("preview_order")
        self.state["confirmation"] = pending_preview(result, self.cart)
        extra = " This total needs two approvals." if result["needs_second_approval"] else ""
        return message(
            "confirm",
            f"₹{result['total']} from {result['restaurant_name']}, about {result['eta_minutes']} min to {result['destination']}.{extra} Place this order?",
            preview=result,
        )

    async def respond(self, text):
        try:
            result = await self.turn(text)
        except Unverified as exc:
            self.cart = None
            for key in ("confirmation", "proposal", "offer"):
                self.state.pop(key, None)
            result = message("blocked", str(exc))
        except ToolError as exc:
            result = message("blocked", str(exc))
        if self.cart is not None:
            result["cart"] = self.cart
        return {**result, **self.usage}

    async def turn(self, text):
        plan = interpret(text)
        old = self.state.pop("confirmation", None)
        proposal = self.state.pop("proposal", None)
        act = plan.action
        self.action = act
        if act == "yes":
            if proposal and not old:
                cart = await self.tool("view_cart")
                if cart["version"] != proposal["version"]:
                    return message("clarify", "Your cart changed. What should I look for now?")
                return await self.search("", proposal["filters"], False, proposal.get("replace"))
            # Older chats stored a bare token and cannot verify the receipt against a preview.
            if not isinstance(old, dict) or not old.get("snapshot"):
                return message(
                    "clarify", "There’s no current preview. Would you like to review your cart?"
                )
            self.approval = old["id"]
            placed = await self.tool("place_order", confirmation_id=old["id"])
            check_receipt(placed, old)
            if placed["status"] == "SECOND_CONFIRMATION_REQUIRED":
                self.state["confirmation"] = {
                    **old,
                    "id": placed.pop("confirmation_id"),
                    "second": True,
                }
                return message(
                    "second",
                    f"₹{placed['total']} exceeds ₹2,000. Please confirm once more to place the order.",
                    preview=placed,
                )
            self.state.clear()
            self.state["order"] = placed["order_id"]
            await self.tool("view_cart")
            return message(
                "order",
                f"Order placed for ₹{placed['total']}. I’ll keep the status here.",
                order=placed,
            )
        if act == "decline":
            self.state.pop("offer", None)
            self.state.pop("search", None)
            return message("decline", "I’ve stopped checkout. Your cart is still here.")
        if act in ("track", "cancel"):
            if not self.state.get("order"):
                return message("clarify", "Which order would you like to check?")
            order = await self.tool(act + "_order", order_id=self.state["order"])
            return message(
                "order",
                "Your order is " + order["status"].lower().replace("_", " ") + ".",
                order=order,
            )
        if act == "unsupported_diet":
            return message("blocked", "The menu has no vegan tag. I can’t verify a vegan meal.")
        if act == "unknown_allergy":
            return message(
                "blocked",
                "I can’t verify that allergy from the available menu tags. I’ve left your cart unchanged.",
            )
        if act == "clarify":
            return message("clarify", "What sounds good right now, a cuisine or a particular dish?")
        if act == "preview":
            return await self.preview()
        cart = await self.tool("view_cart")
        if act == "cart":
            return message(
                "cart",
                f"Your cart totals ₹{cart['total']}." if cart["items"] else "Your cart is empty.",
            )
        if act in ("set", "remove", "delta", "swap"):
            line = choose_line(cart, plan.target)
            if line is None:
                return message("clarify", "Which dish would you like me to change?")
            if act != "swap":
                quantity = (
                    0
                    if act == "remove"
                    else (line["quantity"] + plan.amount if act == "delta" else plan.amount)
                )
                if quantity < 0 or quantity > 100:
                    return message(
                        "clarify", "How many portions would you like, between 1 and 100?"
                    )
                changes = dict(plan.params)
                if plan.budget:
                    changes["max_price"] = plan.budget
                if plan.budget and plan.budget < quantity * line["price"]:
                    return message(
                        "blocked",
                        "That quantity exceeds your new budget. Would you like fewer portions?",
                    )
                result = await self.tool(
                    "add_to_cart",
                    dish_id=line["id"],
                    quantity=quantity,
                    action="set",
                    expected_version=cart["version"],
                    **changes,
                )
                if not result["items"]:
                    return message("cart", "Removed. Your cart is empty.")
                return await self.preview()
            q = plan.params
            if q.pop("milder", False):
                if not line["spice_level"]:
                    return message("blocked", "That’s already the mildest spice level.")
                q.update(min_spice=0, max_spice=line["spice_level"] - 1)
            if q.pop("hotter", False):
                if line["spice_level"] == 5:
                    return message("blocked", "That’s already the highest spice level.")
                q.update(min_spice=line["spice_level"] + 1, max_spice=5)
            q = refine(line["rules"], q)
            q.update(quantity=line["quantity"], restaurant_id=cart["restaurant_id"])
            return await self.search(text, q, False, replace=line["id"])
        if act == "pick":
            offer = self.state.get("offer", {})
            if plan.target not in offer.get("ids", []) or offer["version"] != cart["version"]:
                return message(
                    "clarify", "Those options are out of date. What should I search for now?"
                )
            updated = refine(offer["filters"], plan.params)
            offer["filters"] = updated
            if not offer.get("replace"):
                self.state["search"] = {"filters": updated, "version": cart["version"]}
            return await self.add(plan.target, offer)
        prior = self.state.get("search", {})
        filters = plan.params
        if prior.get("version") == cart["version"]:
            old_filters = prior["filters"]
            # A new order can leave a failed restaurant search. Short follow-ups
            # like "also no soy" still narrow the same menu and quantity.
            if plan.auto or any(
                k in filters for k in ("query", "cuisine", "restaurant_id", "restaurant_name")
            ):
                old_filters = {
                    k: v for k, v in old_filters.items() if k in Constraints.model_fields
                }
            filters = refine(old_filters, filters)
        return await self.search(text, filters, plan.auto and not cart["items"])

    async def add(self, key, offer):
        q = offer["filters"]
        constraints = {k: v for k, v in q.items() if k in Constraints.model_fields}
        await self.tool(
            "add_to_cart",
            dish_id=key,
            quantity=q.get("quantity", 1),
            action="swap" if offer.get("replace") else "add",
            replace_dish_id=offer.get("replace"),
            expected_version=offer["version"],
            **constraints,
        )
        self.state.pop("offer", None)
        return await self.preview()

    async def search(self, text, q, auto, replace=None):
        self.state.pop("offer", None)
        if not replace:
            self.state["search"] = {"filters": q, "version": self.cart["version"]}
        if text and model.configured() and replace is None:

            async def search_only(name, **params):
                require(name == "search_restaurants")
                for key, value in q.items():
                    if key == "allergens":
                        require(set(value) <= set(params.get(key, [])))
                    else:
                        require(params.get(key) == value)
                return await self.tool(name, **params)

            try:
                data, q, self.usage = await model.discover(text, q, search_only)
            except ToolError:
                raise
            except Exception:  # noqa: BLE001 - fall back to deterministic, read-only search
                self.usage = {"mode": "fallback"}
                data = await self.tool("search_restaurants", **q)
        else:
            data = await self.tool("search_restaurants", **q)
        picks = suggestions(data, text)
        if not picks:
            reason = data["reason"]
            if reason == "unavailable":
                return message(
                    "unavailable",
                    "I couldn’t find that on an open menu in your city. Would you like to try a different dish?",
                )
            if "allergen" in reason or "diet" in reason:
                return message(
                    "blocked",
                    "No matching dish fits your diet and listed allergen exclusions. Would you like a different cuisine?",
                )
            for limit, field, unit in (
                ("max_price", "line_total", "rupees"),
                ("max_eta_minutes", "eta_minutes", "minutes"),
                ("max_prep_minutes", "prep_minutes", "minutes of prep"),
            ):
                if q.get(limit) is None:
                    continue
                relaxed = {**q, limit: None, "per_restaurant": 25}
                wider = await self.tool("search_restaurants", **relaxed)
                candidates = [item for group in wider["restaurants"] for item in group["dishes"]]
                if candidates:
                    nearest = min(candidates, key=lambda x: x[field])
                    self.state["proposal"] = {
                        "filters": {**q, limit: nearest[field]},
                        "version": self.cart["version"],
                        "replace": replace,
                    }
                    return message(
                        "blocked",
                        f"The closest match is {nearest['name']} ({nearest['id']}). Can you allow {nearest[field]} {unit} instead of {q[limit]}?",
                    )
            return message(
                "blocked",
                "Nothing matches those limits ("
                + reason
                + "). Which limit would you like to adjust?",
            )
        offer = {
            "ids": [d["id"] for d in picks],
            "filters": q,
            "replace": replace,
            "version": self.cart["version"],
        }
        self.state["offer"] = offer
        if q.get("restaurant_id") and q.get("query") and not replace:
            menu = await self.tool("get_menu", restaurant_id=q["restaurant_id"])
            exact = {d["id"] for d in menu["dishes"] if d["name"].lower() == q["query"].lower()}
            if exact and not any(d["id"] in exact for d in picks):
                return message(
                    "offer",
                    "The exact menu listing doesn’t fit. Would you like one of these variants instead?",
                    choices=picks,
                    quantity=q.get("quantity", 1),
                )
            if exact:
                picks.sort(key=lambda d: d["id"] not in exact)
        if auto and not replace:
            return await self.add(picks[0]["id"], offer)
        return message(
            "offer",
            "Choose a replacement. I’ll keep the current item until you pick."
            if replace
            else "Here’s what fits. Choose a dish to review your order.",
            choices=picks,
            quantity=q.get("quantity", 1),
        )
