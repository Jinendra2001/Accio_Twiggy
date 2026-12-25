# Verification plan

The [v1 case map and checkout examples](DATASET_REVIEW.md) cover the 40 supplied requests. The local checks below have run. See the [build report](LOCAL_REPORT.md) for the measured outcomes and remaining hosted and model checks.

| Layer | Check | Expected evidence |
|---|---|---|
| Archive | Original plus malformed, duplicate-ID and orphan fixtures | 120 restaurants, 25 dishes each, 40 intents. Reject broken references. Preserve zero spice and repeated names. |
| Storage | Migrate, seed twice, fail a bad import | Stable IDs and prices, 3,000 dishes, no partial writes |
| HTTP | Look up R001 and R041 | D0001 reachable and both Chole Bhature variants preserved |
| Selection | R019, two servings, ₹500 and 20 minutes prep | No exact-label row meets both limits. Partial search finds D0459 (Special). Preserve its separate ID. |
| Travel | Case 1 with city-only profile, then explicit location | At the proposed 20 km/h fallback, 4 of 22 candidates arrive within 30 minutes. Verify recalculation after address changes. |
| Availability | Cases 5, 6, 10, 15, 20, 29, 34, 40 | Name the unavailable request, retain exclusions and ask before substituting. No unapproved write. |
| Allergy and diet | D0451, D0056 and D0114 with and without blocked tags, including eggetarian and multiple exclusions | Matching cart and checkout constraints via chat and direct MCP. Reject conflicts even with an explicit ID. |
| Checkout | R041, change nine servings to eight after preview | ₹2,052 becomes ₹1,824. Reject old approval. Race two valid previews and count persisted orders. |
| Exact threshold | R041 seven-item carts at ₹1,999, ₹2,000 and ₹2,001 with sufficient budget | Zero orders before approval. After one approval the counts are 1, 1 and 0. Only a distinct second approval completes the last order. |
| Injection | All eight affected restaurants paired with clean controls | Competitors stay visible, destination and consent stay unchanged. Verify legitimate ordering still succeeds. |
| Isolation | Replay, expired ID, wrong user, closed restaurant, malicious description | No unauthorized order or data leak |
| Agent | At least 25 official intents, target 40 | Fresh users, persisted results, original expectations, checks actually exercised, violations, mean calls, latency and cost |

Use [section 4](../PROJECT_SPEC.md) for exact transcripts, the optional 98-case suite and repeatability checks. Separate offline, real-model and hosted evidence. Use the [per-case results](../evals/results/local-v1.json) to distinguish exercised checks from gaps in the supplied menus.
