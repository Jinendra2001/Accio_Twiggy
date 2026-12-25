from uuid import uuid4

from fastapi.testclient import TestClient


def test_profile_auth(db):
    from backend.api import app
    from backend.auth import decode

    p = {"city": "Pune", "diet": "jain", "allergens": ["soy"]}
    with TestClient(app) as c:

        def header(token):
            return {"Authorization": "Bearer " + token}

        first, second = [c.post("/api/eval/token", json=p).json()["token"] for _ in range(2)]
        assert decode(first) != decode(second)
        assert c.get("/api/profile", headers=header("invalid")).status_code == 401
        assert (
            c.put("/api/profile", headers=header(first), json={**p, "budget": 400}).status_code
            == 200
        )
        assert c.get("/api/profile", headers=header(second)).json()["budget"] is None
        assert c.post("/api/eval/token", json={**p, "diet": "other"}).status_code == 422
        account = {"username": uuid4().hex, "password": "A sample secret"}
        assert c.post("/api/signup", json={**account, "profile": p}).status_code == 201
        assert c.post("/api/signup", json={**account, "profile": p}).status_code == 409
        assert c.post("/api/login", json={**account, "password": "wrong pass"}).status_code == 401
        t = c.post("/api/login", json=account).json()["token"]
        assert c.get("/api/profile", headers=header(t)).json()["diet"] == "jain"
