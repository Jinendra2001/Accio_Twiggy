from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, text

from backend import (
    auth,
    cart,  # noqa: F401
    chat,
    checkout,  # noqa: F401
    search,  # noqa: F401
    service,
    tracking,
    transport,
)
from backend.catalog import Dish, Restaurant
from backend.db import dishes, engine, restaurants

app = FastAPI(title="Twiggy Genie", version="1.0", lifespan=transport.lifespan)
app.router.routes.append(transport.route)


class Listing(Restaurant):
    description: str = ""  # never forward raw catalog prose
    dishes: list[Dish]


@app.get("/api/health")
def health():
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


@app.get(
    "/api/restaurants/{restaurant_id}",
    response_model=Listing,
    response_model_exclude={"description"},
)
def catalog_menu(restaurant_id: str):
    with engine.connect() as conn:
        r = (
            conn.execute(select(restaurants).where(restaurants.c.id == restaurant_id))
            .mappings()
            .first()
        )
        if not r:
            raise HTTPException(404, "Restaurant not found")
        items = (
            conn.execute(
                select(dishes).where(dishes.c.restaurant_id == restaurant_id).order_by(dishes.c.id)
            )
            .mappings()
            .all()
        )
        return Listing(
            **{k: v for k, v in r.items() if k != "description"}, dishes=[dict(i) for i in items]
        )


app.include_router(auth.router)
app.include_router(tracking.router)
app.include_router(service.router)
app.include_router(chat.router)

# Routes above always take precedence over the optional local production bundle.
public = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if public.is_dir():
    app.mount("/", StaticFiles(directory=public, html=True), name="web")
