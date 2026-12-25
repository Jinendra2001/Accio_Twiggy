import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(db):
    from backend.api import app

    with TestClient(app) as c:
        yield c


def test_search(client):
    p = {"city": "Bengaluru", "diet": "veg", "allergens": ["peanut"]}
    token = client.post("/api/eval/token", json=p).json()["token"]
    client.headers["Authorization"] = "Bearer " + token

    def search(**args):
        res = client.post("/api/tools/search_restaurants", json=args)
        assert res.status_code == 200, res.text
        return res.json()

    q = {"max_price": 299, "min_spice": 4, "max_eta_minutes": 30}
    data = search(**q)
    assert data["matches"] == 4
    assert any(
        i["id"] == "D2114" and i["eta_minutes"] == 19
        for g in data["restaurants"]
        for i in g["dishes"]
    )
    assert not search(
        restaurant_id="R019",
        dish_name="Schezwan Fried Rice",
        quantity=2,
        max_prep_minutes=20,
        max_price=500,
    )["matches"]
    special = search(
        restaurant_id="R019",
        query="Schezwan Fried Rice",
        quantity=2,
        max_prep_minutes=20,
        max_price=500,
    )
    assert special["matches"] == 1 and special["restaurants"][0]["dishes"][0]["id"] == "D0459"
    assert search(cuisine="Chinese", allergens=["soy"])["matches"] == 0
    assert search(restaurant_id="R013")["matches"] == 0
    assert not search(min_rating=5, query="zzzz")["matches"]
    client.put("/api/profile", json={**p, "lat": 12.98349, "lng": 77.57642})
    assert (
        next(i for g in search(**q)["restaurants"] for i in g["dishes"] if i["id"] == "D2114")[
            "eta_minutes"
        ]
        == 12
    )
    assert not client.post("/api/tools/get_menu", json={"restaurant_id": "R013"}).json()["is_open"]
