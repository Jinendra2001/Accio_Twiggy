import pytest

from backend.interpret import interpret


@pytest.mark.parametrize(
    "message,action",
    [
        ("Haan, par ek kam kar do", "delta"),
        ("make it two", "set"),
        ("yes please", "yes"),
        ("yes but swap paneer for something less spicy", "swap"),
        ("something nice", "clarify"),
        ("no", "decline"),
    ],
)
def test_actions(message, action):
    assert interpret(message).action == action


def test_constraints():
    p = interpret(
        "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian"
    )
    assert p.auto and p.params == {
        "diet": "veg",
        "allergens": ["peanut"],
        "max_price": 299,
        "max_eta_minutes": 30,
        "min_spice": 4,
    }
    assert interpret("chicken biryani for two").params == {
        "query": "chicken biryani",
        "quantity": 2,
    }
    assert interpret("Dosa House 41 se do chole bhature, ₹500 ke andar").params == {
        "restaurant_name": "dosa house 41",
        "quantity": 2,
        "query": "chole bhature",
        "max_price": 500,
    }
    assert interpret("order 10 paneer biryanis").params == {
        "quantity": 10,
        "query": "paneer biryani",
    }
    assert interpret("Chinese, no soy or peanuts").params["allergens"] == ["peanut", "soy"]
    assert interpret("make it nine. My new budget is ₹2,100").budget == 2100


@pytest.mark.parametrize("phrase", ["isn't spicy", "mildly spicy", "not too spicy", "isn’t spicy"])
def test_mild_never_reverses_to_hot(phrase):
    assert interpret("Find food that " + phrase).params == {"max_spice": 2}


def test_exclusions_before_food_and_mixed_allergens():
    assert interpret("No peanuts, order jeera rice from R041").params["query"] == "jeera rice"
    assert interpret("Allergic to soy and peanuts. Order rice").params["allergens"] == [
        "peanut",
        "soy",
    ]
    assert interpret("Allergic to peanuts and sesame. Order rice").action == "unknown_allergy"
    assert interpret("Order vegan rice").action == "unsupported_diet"
