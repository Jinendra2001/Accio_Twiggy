"""Validate and atomically upsert v1. Never run during server startup."""

import argparse
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from backend.catalog import Catalog, load
from backend.db import dishes, engine, restaurants


def seed(data: Catalog) -> None:
    with engine.begin() as conn:
        for table, rows in ((restaurants, data.restaurants), (dishes, data.dishes)):
            stmt = insert(table)
            upsert = stmt.on_conflict_do_update(
                index_elements=["id"],
                set_={c.name: stmt.excluded[c.name] for c in table.c if not c.primary_key},
            )
            for pos in range(0, len(rows), 500):
                conn.execute(upsert.values([r.model_dump() for r in rows[pos : pos + 500]]))
            count = conn.scalar(select(func.count()).select_from(table))
            if count != len(rows):
                raise ValueError(
                    f"Unexpected {table.name} count {count}. Check the selected database."
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    data = load(parser.parse_args().archive)
    seed(data)
    print(f"Committed {len(data.restaurants)} restaurants and {len(data.dishes)} dishes.")
