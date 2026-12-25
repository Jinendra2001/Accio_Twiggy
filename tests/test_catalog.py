import json
import os
from pathlib import Path
from zipfile import ZipFile

import pytest

from backend.catalog import load

archive = Path(
    os.environ.get("TWIGGY_ZIP", "~/Downloads/1797832421911-twiggy_genie_v1.zip")
).expanduser()


def test_real_data():
    data = load(archive)
    assert sum(not r.is_open for r in data.restaurants) == 9
    assert sum(d.spice_level == 0 for d in data.dishes) == 430
    assert [
        (d.id, d.price)
        for d in data.dishes
        if d.restaurant_id == "R041" and d.name == "Chole Bhature"
    ] == [("D1006", 343), ("D1007", 228)]


@pytest.mark.parametrize(
    "patch",
    [
        {"id": "D0002"},
        {"restaurant_id": "R222"},
        {"spice_level": 6},
        {"price": "343"},
        {"allergens": "egg"},
        {"allergens": ["unknown"]},
    ],
)
def test_bad_row(tmp_path, patch):
    target = tmp_path / "bad.zip"
    with ZipFile(archive) as z, ZipFile(target, "w") as bad:
        key = "twiggy_genie_v1/restaurants.json"
        bad.writestr(key, z.read(key))
        key = "twiggy_genie_v1/dishes.json"
        dishes = json.loads(z.read(key))
        dishes[0].update(patch)
        bad.writestr(key, json.dumps(dishes))
    with pytest.raises(ValueError):
        load(target)


def test_malformed(tmp_path):
    bad = tmp_path / "fake.zip"
    bad.write_bytes(b"bad")
    with pytest.raises(ValueError):
        load(bad)
