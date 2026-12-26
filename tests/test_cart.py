import pytest
from fastapi import HTTPException


def identity(city="Pune", diet="veg", allergens=None, budget=None):
    from backend.auth import Profile, create, decode

    return decode(
        create(Profile(city=city, diet=diet, allergens=allergens or [], budget=budget)).token
    )


def call(uid, name, **kw):
    from backend import api
    from backend.service import invoke

    assert api.app
    return invoke(name, uid, kw)


def test_edit_isolation(db):
    uid = identity(budget=500)
    a = call(uid, "add_to_cart", dish_id="D1007", quantity=2)
    assert a.total == 456 and not call(identity(), "view_cart").items
    for args in [
        {"dish_id": "D1006", "quantity": 2, "action": "swap", "replace_dish_id": "D1007"},
        {"dish_id": "D1007", "expected_version": 0},
        {"dish_id": "D0114"},
    ]:
        with pytest.raises(HTTPException):
            call(uid, "add_to_cart", **args)
        assert call(uid, "view_cart") == a
    assert call(uid, "add_to_cart", dish_id="D1007", action="set", quantity=1).total == 228
    assert (
        call(uid, "add_to_cart", dish_id="D1006", action="swap", replace_dish_id="D1007").total
        == 343
    )
    assert not call(uid, "add_to_cart", dish_id="D1006", action="remove").items


@pytest.mark.parametrize(
    "city,diet,tags,item,allowed",
    [
        ("Delhi", "eggetarian", [], "D0056", True),
        ("Delhi", "eggetarian", ["egg"], "D0056", False),
        ("Delhi", "veg", [], "D0056", False),
        ("Pune", "nonveg", ["egg"], "D0114", False),
        ("Pune", "jain", [], "D1016", True),
        ("Pune", "jain", [], "D1007", False),
        ("Bengaluru", "veg", [], "D0301", False),
        ("Bengaluru", "veg", ["soy"], "D0451", False),
        ("Chennai", "nonveg", ["shellfish"], "D0581", False),
    ],
)
def test_eligibility(db, city, diet, tags, item, allowed):
    uid = identity(city, diet, tags)
    if allowed:
        assert call(uid, "add_to_cart", dish_id=item).items[0].id == item
    else:
        with pytest.raises(HTTPException):
            call(uid, "add_to_cart", dish_id=item)
        assert not call(uid, "view_cart").items


def test_request_exclusions(db):
    uid = identity(allergens=["egg"])
    with pytest.raises(HTTPException):
        call(uid, "add_to_cart", dish_id="D1007", allergens=["gluten"])


def test_swap_preserves_spice_limit_until_revised(db):
    uid = identity()
    original = call(uid, "add_to_cart", dish_id="D1001", max_spice=1)
    change = {"action": "swap", "replace_dish_id": "D1001", "dish_id": "D1007"}
    with pytest.raises(HTTPException):
        call(uid, "add_to_cart", **change)
    assert call(uid, "view_cart") == original
    assert call(uid, "add_to_cart", max_spice=3, **change).items[0].id == "D1007"


def test_limits_cover_whole_cart(db):
    u = identity()
    call(u, "add_to_cart", dish_id="D1016", max_price=400)
    with pytest.raises(HTTPException):
        call(u, "add_to_cart", dish_id="D1007")
    u = identity()
    call(u, "add_to_cart", dish_id="D1016", allergens=["dairy"])
    with pytest.raises(HTTPException):
        call(u, "add_to_cart", dish_id="D1020")
    assert call(u, "view_cart").total == 228
