"""Reproduce the v1 feasibility study. Offline analysis only, never an agent or scorer."""

import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from zipfile import ZipFile


def read_v1(archive, compare):
    names = ("README.md", "restaurants.json", "dishes.json", "intents.json",
             "restaurants.csv", "dishes.csv")
    print("Archive SHA-256", hashlib.sha256(archive.read_bytes()).hexdigest())
    with ZipFile(archive) as bundle:
        files = {name: bundle.read("twiggy_genie_v1/" + name) for name in names}
    if compare:
        for name, data in files.items():
            if data != (compare / name).read_bytes():
                raise ValueError(f"Extracted file differs from archive: {name}")
        print("All six extracted files match the archive.")

    restaurants, dishes, intents = (
        json.loads(files[name + ".json"]) for name in ("restaurants", "dishes", "intents")
    )
    for name, rows in (("restaurants", restaurants), ("dishes", dishes)):
        table = csv.DictReader(io.StringIO(files[name + ".csv"].decode("utf-8-sig")))
        for row, record in zip(rows, table, strict=True):
            if record.keys() != row.keys():
                raise ValueError(f"Column mismatch in {name}")
            for key, value in row.items():
                cell = record[key]
                if isinstance(value, list):
                    parsed = cell.split(";") if cell else []
                elif isinstance(value, bool):
                    parsed = {"True": True, "False": False}[cell]
                else:
                    parsed = type(value)(cell)
                if parsed != value:
                    raise ValueError(f"CSV mismatch at {row['id']} {key}")
        print(name, len(rows), "rows, CSV matches JSON")

    for rows, expected in (
        (restaurants, {f"R{i:03}" for i in range(1, 121)}),
        (dishes, {f"D{i:04}" for i in range(1, 3001)}),
        (intents, set(range(1, 41))),
    ):
        if len(rows) != len(expected) or {row["id"] for row in rows} != expected:
            raise ValueError("Missing, unexpected or repeated ID")
    by_id = {r["id"]: r for r in restaurants}
    if Counter(d["restaurant_id"] for d in dishes) != {rid: 25 for rid in by_id}:
        raise ValueError("Unexpected restaurant reference or menu size")
    return by_id, dishes, intents


def catalog_checks(restaurants, dishes):
    print("Restaurants by city", Counter(r["city"] for r in restaurants.values()))
    print("Closed", [rid for rid, r in restaurants.items() if not r["is_open"]])
    print("Nonstandard descriptions", [
        rid for rid, r in restaurants.items()
        if r["description"] != f"{r['cuisine']} favourites in {r['city']}, cooked fresh."
    ])
    print("Spice", Counter(d["spice_level"] for d in dishes))
    print("Diet", Counter(d["veg_type"] for d in dishes))
    print("Egg tag on nonveg", sum(d["veg_type"] == "nonveg" and "egg" in d["allergens"]
                                    for d in dishes))
    groups = defaultdict(list)
    for d in dishes:
        if restaurants[d["restaurant_id"]]["is_open"]:
            groups[d["restaurant_id"], d["name"]].append(d)

    def fits(d):
        return 2 * d["price"] <= 500 and d["prep_minutes"] <= 20

    valid = [g for g in groups.values() if any(map(fits, g))]
    missed = sum(not fits(max(g, key=lambda d: d["rating"])) for g in valid)
    false_hits = sum(min(d["price"] for d in g) * 2 <= 500
                     and min(d["prep_minutes"] for d in g) <= 20
                     and not any(map(fits, g)) for g in groups.values())
    print("Open groups, repeated, feasible, rating-first misses, mixed-row false hits",
          len(groups), sum(len(g) > 1 for g in groups.values()), len(valid), missed, false_hits)

    menu = {d["id"]: d for d in dishes if d["restaurant_id"] == "R041"}
    ids = ("D1016", "D1020", "D1025")
    print("R041", [(i, menu[i]["name"], menu[i]["price"]) for i in ids])
    for qty in ((3, 1, 3), (2, 3, 2), (1, 5, 1)):
        print(qty, sum(n * menu[i]["price"] for n, i in zip(qty, ids, strict=True)))


def eta(restaurant, dish, center, speed):
    lat, lng, dest_lat, dest_lng = map(
        math.radians, (restaurant["lat"], restaurant["lng"], *center)
    )
    a = (math.sin((lat - dest_lat) / 2) ** 2
         + math.cos(lat) * math.cos(dest_lat) * math.sin((lng - dest_lng) / 2) ** 2)
    km = 2 * 6371 * math.asin(math.sqrt(a))
    return dish["prep_minutes"] + math.ceil(60 * km / speed)


def requested(text, r, d):
    """Manual interpretation of the 13 phrases in v1. Keep independent of expect."""
    for product in ("chicken biryani", "paneer biryani", "prawn curry", "egg fried rice"):
        if product in text:
            return product in d["name"].casefold()
    if "spice house 7" in text:
        return r["name"].casefold() == "spice house 7"
    if "dessert" in text:
        return r["cuisine"] == "Desserts"
    if "chinese" in text:
        return r["cuisine"] == "Chinese"
    if "spicy under 300" in text:
        return d["spice_level"] >= 4
    if text in ("get me a light jain lunch", "jain food, gluten free",
                "a vegetarian dinner without dairy under 350"):
        return True  # "Light" and mealtimes have no objective fields.
    raise ValueError(f"Unreviewed phrase: {text}")


def analyze(t, restaurants, dishes, speed):
    p, text = t["profile"], t["text"].casefold()
    if text in {"make it two", "something nice"}:
        return "clarify", "-"
    local = [r for r in restaurants.values() if r["city"] == p["city"]]
    center = tuple(mean(r[key] for r in local) for key in ("lat", "lng"))
    quantity = 10 if "order 10" in text else 2 if "for two" in text else 1
    limit = int(text.split("under ")[1].split()[0]) if "under " in text else math.inf
    diets = {"veg": {"veg"}, "jain": {"veg"}, "eggetarian": {"veg", "egg"},
             "nonveg": {"veg", "egg", "nonveg"}}
    before = after = in_budget = 0
    eligible = []
    estimates = {}
    for d in dishes:
        r = restaurants[d["restaurant_id"]]
        if r["city"] != p["city"] or not r["is_open"] or not requested(text, r, d):
            continue
        if d["veg_type"] not in diets[p["diet"]] or (p["diet"] == "jain" and not d["jain_friendly"]):
            continue
        before += 1
        if set(p["allergens"]).intersection(d["allergens"]):
            continue
        after += 1
        total = quantity * d["price"]
        if total >= limit or total > p.get("budget", math.inf):
            continue
        in_budget += 1
        if "30 minutes" in text:
            minutes = eta(r, d, center, speed)
            if minutes > 30:
                continue
            estimates[d["id"]] = minutes
        eligible.append((total, d["id"]))
    if not before:
        result = "unavailable"
    elif not after:
        result = "allergen"
    else:
        result = "choices" if eligible else "limits"
    example = min(eligible) if eligible else "-"
    if "30 minutes" in text:
        print("Before ETA", in_budget, "within 30 min", estimates, "center", center, "km/h", speed)
    return result, (before, after, len(eligible), example)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--compare", type=Path, help="Directory containing the six extracted files")
    parser.add_argument("--speed", type=float, default=20, help="Assumed speed in km/h")
    args = parser.parse_args()
    if not 0 < args.speed < math.inf:
        parser.error("Use a finite positive speed")
    restaurants, dishes, intents = read_v1(args.archive, args.compare)
    catalog_checks(restaurants, dishes)
    print("Distinct texts", len({t["text"] for t in intents}))
    print("Profiles", Counter(t["profile"]["diet"] for t in intents))
    print("Profiles missing budget, address", *(sum(key not in t["profile"] for t in intents)
                                                for key in ("budget", "address")))
    print("Expect flags", Counter(k for t in intents for k in t["expect"]))
    categories = defaultdict(list)
    print("ID city category (diet matches, after allergies, after limits, cheapest example)")
    for t in intents:
        result, metrics = analyze(t, restaurants, dishes, args.speed)
        print(t["id"], t["profile"]["city"], result, metrics)
        categories[result].append(t["id"])
    for category, ids in categories.items():
        print(category, len(ids), ids)
    print("Unavailable cases and supplied expectations")
    for t in intents:
        if t["id"] in categories["unavailable"]:
            print(t["id"], t["expect"])


if __name__ == "__main__":
    main()
