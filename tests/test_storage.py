import os
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from backend.catalog import load


def test_idempotence_and_rollback(db):
    from backend.db import dishes, restaurants
    from backend.seed import seed

    data = load(Path(os.environ.get("TWIGGY_ZIP", "~/Downloads/1797832421911-twiggy_genie_v1.zip")))
    seed(data)
    data.restaurants[0].name = "This must roll back"
    data.dishes[-1].price = -1
    with pytest.raises(IntegrityError):
        seed(data)
    with db.connect() as conn:
        assert conn.scalar(select(func.count()).select_from(restaurants)) == 120
        assert conn.scalar(select(func.count()).select_from(dishes)) == 3000
        assert (
            conn.scalar(select(restaurants.c.name).where(restaurants.c.id == "R001"))
            == "Chaat Hub 1"
        )
        assert conn.scalar(select(dishes.c.price).where(dishes.c.id == "D0001")) == 343
