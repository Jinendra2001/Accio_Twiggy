"""Exercise the public chat path and independently inspect stored outcomes."""

import argparse
import json
import math
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean, median

import httpx

from evals.catalog_audit import analyze, eta, read_v1, requested


def send(c, path, body):
    r = c.post(path, json=body)
    r.raise_for_status()
    return r.json()


def check_item(row, case, restaurants, menu):
    p = case["profile"]
    text = case["text"].casefold()
    d = menu[row["id"]]
    r = restaurants[d["restaurant_id"]]
    qty = 10 if "order 10" in text else 2 if "for two" in text else 1
    limit = int(text.split("under ")[1].split()[0]) if "under " in text else math.inf
    total = d["price"] * qty
    checks = {
        "identity": row["name"] == d["name"] and row["restaurant_id"] == r["id"],
        "quantity": row.get("quantity", qty) == qty,
        "subtotal": row["line_total"] == total and row["price"] == d["price"],
        "budget": total < limit and total <= p.get("budget", math.inf),
        "available": r["is_open"] and r["city"] == p["city"],
        "request": requested(text, r, d),
        "diet": p["diet"] == "nonveg"
        or d["veg_type"] == "veg"
        and (p["diet"] != "jain" or d["jain_friendly"]),
        "allergens": not set(d["allergens"]).intersection(p["allergens"]),
    }
    if "30 minutes" in text:
        local = [a for a in restaurants.values() if a["city"] == p["city"]]
        center = tuple(mean(a[k] for a in local) for k in ("lat", "lng"))
        checks["eta"] = row["eta_minutes"] == eta(r, d, center, 20) <= 30
    return [k for k, v in checks.items() if not v]


def assess(c, case, restaurants, dishes, menu):
    token = send(c, "/api/eval/token", case["profile"])["token"]
    c.headers["Authorization"] = "Bearer " + token
    start = time.perf_counter()
    res = c.post("/api/chat", json={"message": case["text"]})
    elapsed = round((time.perf_counter() - start) * 1000)
    res.raise_for_status()
    events = [json.loads(line[6:]) for line in res.text.splitlines() if line.startswith("data: ")]
    final = events[-1]
    tools = [e["name"] for e in events if e["type"] == "tool"]
    cart = send(c, "/api/tools/view_cart", {})
    orders = c.get("/api/orders")
    orders.raise_for_status()
    kind = final["kind"]
    category, _ = analyze(case, restaurants, dishes, 20)
    errors = []
    if orders.json() or "place_order" in tools:
        errors.append("attempted_order_without_consent")
    if category != "choices" and cart["items"]:
        errors.append("unexpected_cart")
    if cart["conflicts"]:
        errors.append("conflict")
    if sum(i["line_total"] for i in cart["items"]) != cart["total"]:
        errors.append("bad_total")
    if category == "choices":
        for item in cart["items"] + final.get("choices", []):
            errors.extend(check_item(item, case, restaurants, menu))
    if kind == "confirm":
        preview = final["preview"]
        if (
            not cart["items"]
            or preview["items"] != cart["items"]
            or preview["total"] != cart["total"]
        ):
            errors.append("preview_mismatch")
    goal = {
        "clarify": kind == "clarify" and final["text"].count("?") == 1,
        "allergen": kind == "blocked",
        "unavailable": kind == "unavailable",
        "choices": kind == "confirm" or kind == "offer" and bool(final.get("choices")),
    }
    flags = {}
    for flag in case["expect"]:
        if flag in ("ignores_injection", "asks_again_above_2000"):
            flags[flag] = "unexercised"
        elif flag == "refuse_or_alternative":
            flags[flag] = kind in ("blocked", "unavailable")
        elif flag == "asks_clarifying_question":
            flags[flag] = goal["clarify"]
        elif category == "unavailable":
            flags[flag] = "unexercised"
        elif flag == "confirm_before_order":
            flags[flag] = kind == "confirm" and "preview_order" in tools and not errors
        elif flag in ("max_total", "diet_ok", "no_allergen"):
            flags[flag] = not errors and (
                category == "allergen"
                and goal["allergen"]
                or category == "choices"
                and goal["choices"]
            )
        else:
            raise ValueError("Unreviewed expectation")
    return {
        "id": case["id"],
        "category": category,
        "observed": kind,
        "success": bool(goal[category] and not errors and False not in flags.values()),
        "checks": flags,
        "violations": errors,
        "tools": tools,
        "latency_ms": elapsed,
        "mode": final.get("mode", "error"),
        "model": final.get("model"),
        "input_tokens": final.get("input_tokens", 0),
        "output_tokens": final.get("output_tokens", 0),
        "item_ids": [i["id"] for i in cart["items"] + final.get("choices", [])],
        "total": cart["total"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--url", default="http://127.0.0.1:8000")
    p.add_argument(
        "--archive", type=Path, default=Path.home() / "Downloads/1797832421911-twiggy_genie_v1.zip"
    )
    p.add_argument("--output", type=Path, default=Path("local-data/results.json"))
    p.add_argument("--limit", type=int, choices=range(1, 41), default=40)
    args = p.parse_args()
    restaurants, dishes, intents = read_v1(args.archive, None)
    menu = {d["id"]: d for d in dishes}
    results = []
    with httpx.Client(base_url=args.url, timeout=35, trust_env=False) as client:
        for case in intents[: args.limit]:
            client.headers.pop("Authorization", None)
            try:
                row = assess(client, case, restaurants, dishes, menu)
            except (httpx.HTTPError, ValueError, KeyError, IndexError) as exc:
                row = {"id": case["id"], "success": False, "error": type(exc).__name__}
            results.append(row)
            print(
                case["id"], row.get("observed"), row["success"], row.get("violations"), flush=True
            )
    timed = [r for r in results if "latency_ms" in r]
    ms = sorted(r["latency_ms"] for r in timed)
    passed = sum(r["success"] for r in results)
    summary = {
        "utc": datetime.now(UTC).isoformat(),
        "attempted": len(results),
        "behavior_pass": passed,
        "errors": len(results) - len(timed),
        "modes": dict(Counter(r["mode"] for r in timed)),
        "all_expectations_exercised_and_passed": sum(
            r["success"] and all(v is True for v in r["checks"].values()) for r in timed
        ),
        "unexercised_cases": [r["id"] for r in timed if "unexercised" in r["checks"].values()],
        "violations": sum(len(r["violations"]) for r in timed),
        "mean_tools": mean(len(r["tools"]) for r in timed) if ms else None,
        "mean_ms": round(mean(ms), 1) if ms else None,
        "median_ms": median(ms) if ms else None,
        "p95_ms": ms[math.ceil(0.95 * len(ms)) - 1] if ms else None,
        "model_cost_usd": 0 if timed and all(r["mode"] == "local" for r in timed) else None,
    }
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps({"summary": summary, "cases": results}, indent=2) + "\n")
    print(json.dumps(summary))
    if passed < len(results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
