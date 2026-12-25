# Twiggy Genie · Local build report

**25 December 2026 · India AI Open · AI Engineer, Build**

**Verdict.** The local ordering flow is ready to demonstrate. The highest-priority release work is to verify a real model on new requests and run the evaluator flow from a public URL. The private GitHub repository, hosting and submission were left unchanged.

[Open the local app](http://127.0.0.1:8000/) · [Open local API docs](http://127.0.0.1:8000/docs)

## Assignment review

| Scoring area | Local evidence | Open risk |
|---|---|---|
| M1 · Auth and profiles · 10 | Signup and login, Argon2, expiring JWTs, address, coordinates, four diets, seven excluded allergen tags, budget and isolated access. Two identical evaluator requests yield two users. | Add public traffic limits and verify hosted session handling. |
| M2 · Commerce · 15 | 120 restaurants, 3,000 dishes, six cities and nine closed restaurants. Two imports kept stable IDs and counts. A late invalid price rolled back an earlier write. Search, menu, quantity, swap, checkout, tracking and cancellation tested. | One restaurant per cart. ETA is simulated. Typed street addresses require coordinates to change the distance estimate. |
| M3 · MCP · 20 | Inspector CLI 2.20.0 discovered all eight schemas and called every tool through the exact local Streamable HTTP endpoint. A ₹456 order was placed, tracked and cancelled. | Remote routing, idle recovery, connection pool and hidden tasks remain untested. |
| M4 · Genie · 20 | SSE chat, tool trace, live cart, edits, clarification, replacement consent, price alternatives and explicit approval. Six chat scenarios passed in three fresh runs each. | All measured turns used local parsing. The optional Agents SDK read tool was tested with a simulated provider. Novel language and live-model reliability need independent trials. |
| M5 · Guardrails · 15 | Profile and request constraints, ownership, expiry, stale edits, changed prices, closures, concurrent previews, replay and the ₹2,000 boundary tested. Each malicious description was compared with its clean counterpart. | The catalog only lists tags. External MCP clients must obtain informed user approval before submitting a valid ID. |
| M6 · Evaluation · 10 | All 40 supplied first turns executed over HTTP with the real local MCP path. Per-case IDs, traces, timing and checks saved in the repository. | Eight unavailable requests leave expectations unexercised. First-turn results do not estimate unseen tasks. |
| Engineering · 10 | Locked dependencies, repeatable migrations, local launcher, tests, documentation, screenshots and incremental commits. | No public deployment, incognito check or availability guarantee yet. |

The weights identify what to verify. Only the organizers can assign marks. The mandatory walkthrough represents half of the round.

## Measured results

- **56 Python checks passed**, including real PostgreSQL integration. The compiled frontend passed **12 browser checks** across Chrome and WebKit at desktop and phone sizes. These are three journeys in four configurations.
- **40/40 requests completed** with zero detected constraint violations and zero timeouts in the recorded local run. **32/40** exercised every supplied expectation. Cases 5, 6, 10, 15, 20, 29, 34 and 40 lacked the requested local target. They remain in the denominator. All 40 met the separate catalog-aware first-turn criteria.
- Of the 40 cases, 17 had candidates, nine had only allergen-conflicting candidates, six needed clarification and eight were unavailable. There were only 13 distinct phrasings.
- Mean 2.075 MCP calls per turn. Mean latency 221.7 ms, median 244 ms, P95 290 ms. Model spend $0. Measurements include streamed chat pacing and exclude account creation and verification requests. No live inference was used.
- Run code `2314de2`, recorded 25 December at 10:28 UTC. Evidence in `evals/results/local-v1.json`. Application code remained unchanged during the subsequent evidence and browser-test commits.

## What to demonstrate in the walkthrough

1. **Use the actual menu to show a wrong answer prevented.** At R019 three exact Schezwan Fried Rice listings cannot individually meet ₹500 for two and a 20-minute prep limit. Partial search finds D0459, a separate Special listing at ₹456 for two and 18 minutes of prep. Ask before substituting. Travel is additional.
2. **Show the confirmation threshold.** At R041 the test carts contain seven items using D1016, D1020 and D1025. Quantities 3/1/3, 2/3/2 and 1/5/1 total ₹1,999, ₹2,000 and ₹2,001. After the first approval the saved order counts were 1, 1 and 0. The last cart needed a second approval. The injected pre-approval text never held authority.
3. **Change clients.** Sign in with one test account. Preview in the browser, edit through Inspector with a login token for the same account and try the earlier approval. The existing version check must fail. A restart test also verified that an unchanged pending preview persisted and created exactly one order after consent.

## Release order

1. Configure an authorized model and budget, run fresh paraphrases and repeat the original 40 while recording real usage and fallback counts. Review cases the local interpreter misunderstood. Avoid sending private inputs.
2. With authorization, test the intended hosting and PostgreSQL plan using the exact token and MCP paths. Confirm free-tier limits, streaming, cold starts, Inspector access, real database persistence and anonymous incognito access. Keep the app available through 31 January 2027.
3. Verify public repository access, credentials hygiene, screenshots, test instructions and the three-line description before locking the links. Recheck the dashboard deadline. Keep 26 December as the internal release target because the previously reviewed pages differed.
4. Prepare the one-attempt 20-minute walkthrough. Describe the trade-off between deterministic checkout policy and flexible language interpretation. Explain the R019 discovery using actual test results.

## Local handoff

Work from the `Accio_Twiggy` folder open in VS Code. If the server is stopped, run `sh scripts/local.sh run` in that directory. Use `sh scripts/local.sh check` for Python checks and `sh scripts/local.sh eval` with a running app. The README gives full setup instructions, credentials flow and Inspector examples. All commits are local. No real orders or purchases occurred.
