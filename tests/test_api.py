from fastapi.testclient import TestClient


def test_catalog_api(db):
    from backend.api import app

    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        assert client.get("/api/restaurants/R001").json()["dishes"][0]["id"] == "D0001"
        menu = client.get("/api/restaurants/R041").json()
        assert "description" not in menu
        assert [d["price"] for d in menu["dishes"] if d["name"] == "Chole Bhature"] == [343, 228]
        assert client.get("/api/restaurants/000").status_code == 404
