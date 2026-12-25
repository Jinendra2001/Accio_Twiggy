"""Offline validation for the two public v1 catalog members."""

import argparse
from collections import Counter
from pathlib import Path
from typing import Literal
from zipfile import BadZipFile, ZipFile

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

Allergen = Literal["dairy", "egg", "gluten", "peanut", "shellfish", "soy", "tree_nut"]
Diet = Literal["veg", "eggetarian", "nonveg", "jain"]


class Row(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str = Field(min_length=1, max_length=150)
    rating: float = Field(ge=0, le=5)


class Restaurant(Row):
    id: str = Field(pattern=r"^R[0-9]{3}$")
    city: str = Field(min_length=1)
    cuisine: str = Field(min_length=1)
    description: str
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    open_hours: str
    is_open: bool
    price_band: int = Field(ge=1, le=4)


class Dish(Row):
    id: str = Field(pattern=r"^D[0-9]{4}$")
    restaurant_id: str
    price: int = Field(gt=0)
    prep_minutes: int = Field(gt=0)
    veg_type: Literal["veg", "nonveg", "egg"]
    jain_friendly: bool
    spice_level: int = Field(ge=0, le=5)
    allergens: list[Allergen]


class Catalog(BaseModel):
    restaurants: list[Restaurant]
    dishes: list[Dish]


def load(path: Path) -> Catalog:
    def member(z: ZipFile, name: str) -> bytes:
        key = f"twiggy_genie_v1/{name}.json"
        if z.namelist().count(key) != 1 or z.getinfo(key).file_size > 4_000_000:
            raise ValueError(f"Expected one bounded {key}")
        return z.read(key)

    try:
        with ZipFile(path.expanduser()) as z:
            restaurants = TypeAdapter(list[Restaurant]).validate_json(member(z, "restaurants"))
            dishes = TypeAdapter(list[Dish]).validate_json(member(z, "dishes"))
    except BadZipFile as error:
        raise ValueError("Invalid catalog archive") from error
    for rows, count, prefix, width in [(restaurants, 120, "R", 3), (dishes, 3000, "D", 4)]:
        if len(rows) != count or {r.id for r in rows} != {
            f"{prefix}{i:0{width}}" for i in range(1, count + 1)
        }:
            raise ValueError(f"Missing, duplicated or unexpected {prefix} IDs")
    if Counter(d.restaurant_id for d in dishes) != {r.id: 25 for r in restaurants}:
        raise ValueError("Orphan dish or wrong menu size")
    return Catalog(restaurants=restaurants, dishes=dishes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    data = load(parser.parse_args().archive)
    print(
        len(data.restaurants),
        "restaurants,",
        len(data.dishes),
        "dishes,",
        sum(not r.is_open for r in data.restaurants),
        "closed,",
        sum(
            r.description != f"{r.cuisine} favourites in {r.city}, cooked fresh."
            for r in data.restaurants
        ),
        "nonstandard descriptions",
    )
