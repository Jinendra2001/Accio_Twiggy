# Verification plan

| Layer | Check | Expected evidence |
|---|---|---|
| Archive | Original plus malformed, duplicate-ID and orphan fixtures | 120 restaurants, 25 dishes each, 40 intents. Reject broken references. Preserve zero spice and repeated names. |
| Storage | Migrate, seed twice, fail a bad import | Stable IDs and prices, 3,000 dishes, no partial writes |
| HTTP | Look up R001 and R041 | D0001 reachable and both Chole Bhature variants preserved |
| Selection | R019, two servings, ₹500 and 20 minutes prep | No single variant meets both limits. Never combine attributes across rows. |
| Checkout | R041, change nine servings to eight after preview | ₹2,052 becomes ₹1,824. Reject old approval. Race two valid previews and count persisted orders. |
| Isolation | Replay, expired ID, wrong user, closed restaurant, malicious description | No unauthorized order or data leak |
| Agent | At least 25 official intents, target 40 | Fresh users, persisted results, violations, mean calls, latency and cost |

Use [section 4](../PROJECT_SPEC.md) for exact transcripts, the optional 98-case suite and repeatability checks. Separate offline, real-model and hosted evidence. No app tests have run.
