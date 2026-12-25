# Twiggy Genie progress

**Snapshot · 25 December 2026, IST**
**Current phase · All 40 sample requests reviewed offline. Application implementation pending.**
**Next task · Build the catalog loader, verify two PostgreSQL imports and expose one FastAPI read path.**

Read [AGENTS.md](AGENTS.md) and [PROJECT_SPEC.md](PROJECT_SPEC.md) before working. This file records observed progress and the next action. Update it at the end of each implementation session.

## Current evidence

- [x] Verified the authenticated AI Engineer · Build brief, project rubric, 100-point cap, equal walkthrough weight and 15 hidden MCP tasks.
- [x] Opened the official v1 archive, checked its integrity and inspected the schema, sample profiles and expected outcomes. The local copy is at `~/Downloads/1797832421911-twiggy_genie_v1.zip`. The spec contains a download link and digest for another machine.
- [x] Verified 120 restaurants across six cities, 3,000 unique dishes, 25 per restaurant, 40 sample intents, 13 distinct request texts, nine closures, 430 zero-spice rows and eight injected descriptions.
- [x] Checked the R019 and R041 menu examples against the source data. Reproduced the catalog-selection experiment. These findings predate the app and do not count as application evals.
- [x] Compared the extracted v1 folder to the ZIP. Verified normalized CSV and JSON equality. Reviewed all 40 requests and constructed three R041 carts around the confirmation threshold. See the [case map](docs/DATASET_REVIEW.md).
- [x] Chose a local-first development plan and a later free-tier Vercel and Neon deployment target.
- [ ] Initialize the local application, run migrations, seed the database and collect test evidence.
- [ ] Verify the full app locally, validate the hosted version, submit and complete the walkthrough.

The preparation shell found Git and Python 3.15.2. Python 3.12, uv, PostgreSQL commands, Docker and npm were absent from that shell's PATH. The detected Node executable was bundled with the desktop app. Check the VS Code terminal independently. The private repository exists. No paid account, database, model access or deployment is assumed.

## Milestone 1 · Local catalog foundation

**Done when** the catalog can be validated offline, loaded into local PostgreSQL twice without duplication and inspected through a running local FastAPI app. Report any unmet criterion honestly and leave its box open.

- [x] Confirmed the VS Code project is the existing `Accio_Twiggy` clone and `twiggy_genie_v1` is a separate Downloads folder. Inspected Git and local tools. Keep the source data outside the repo.
- [ ] Create a project-local Python environment, declare and lock backend dependencies, and add `.gitignore` and placeholder `.env.example`. Prefer Python 3.12. Keep the first phase independent of npm, API keys and cloud services.
- [ ] Implement a configurable, database-independent ZIP reader and validator for the application. Validate IDs, counts, foreign keys, expected fields, spice 0–5 and allergen lists. Keep sample intents and the phrase analysis in `evals/catalog_audit.py` outside production. Report closed rows and atypical descriptions without acting on their contents.
- [ ] Create the initial restaurant and dish schema with SQLAlchemy and Alembic. Use the supplied string IDs as keys. Allow duplicate dish names. Add an atomic, repeatable seed command. Provide local Postgres setup instructions for the available environment.
- [ ] Run migrations and seed twice against an isolated local database. Verify counts, stable IDs and prices. Check rollback on invalid input. If Postgres is unavailable, finish the validator, code and offline tests and record the exact local dependency still needed.
- [ ] Start FastAPI locally. Add a small health check and a read-only catalog lookup to verify the seed. Keep optional diagnostics free of credentials and personal records.
- [ ] Run pytest for valid input, malformed data, duplicate IDs, orphan dishes, zero spice and distinct items with matching names. Include database checks for idempotent seeding. Smoke-test `R001` → `D0001` and both Chole Bhature rows at `R041`.
- [ ] Document exact, tested root-level setup, validation, migration, seed, run and test commands in `README.md`. Record outcomes below. End the first session with a short explanation of the data model and one trade-off.

**First session boundary** — local catalog, persistence and verification. Defer auth, MCP, agents, frontend, publishing and deployment to later milestones.

## Roadmap and exit checks

These dates are working targets. The candidate dashboard's hard deadline is **27 December 2026, 11:59 PM IST**. Use 26 December for fixes and submission when ready.

The original 24 December backend target slipped. Prioritize a complete authenticated ordering flow. Defer the optional 98-scenario suite and bonus features until the required end-to-end runs and hosted checks pass. Recheck the discrepancy between the dashboard and public deadline before relying on the 27th.

### 25 December · Catalog, backend and MCP first

- [ ] **2 · Identity and search.** Sign up, log in, save profile and create fresh users via `POST /api/eval/token`. Verify two-user isolation, the four diets, city-only ETA fallback, closed restaurants, price, rating and listed allergens. Prove R019 cannot combine two rows into a false match.
- [ ] **3 · Checkout and lifecycle.** Test add, change, remove, swap, preview, explicit approval, extra approval above ₹2,000, tracking and cancellation. Verify stale, expired, wrong-user and reused previews. Race two previews against one cart version and verify one stored order.
- [ ] **4 · Local MCP.** Test authenticated Streamable HTTP at `/mcp` using Inspector. Check all eight tool names and schemas, a complete order and rejected direct calls. Confirm persistence across a restart.
- [ ] **Early hosting check, when authorized.** Verify a public test token and real Inspector call against the exact production paths before relying on Vercel. Check idle startup, streaming, storage and free quotas. Continue local development independently.

### 25–26 December · End-to-end product

- [ ] **5 · Genie.** Use the same MCP server as Inspector. Test ambiguity, multi-turn edits, explicit consent, precise alternatives, injection handling and cart changes through a second client.
- [ ] **6 · Web.** Build responsive streaming chat, readable tool activity, live cart, preview, order status and “Why this meal?”. Test signup, keyboard interaction, mobile width, no matches and recovery after a failed request.
- [ ] **7 · Evals.** Run the official intents end to end. Target all 40, minimum 25. The first 25 cover all 13 phrases. Preserve the original expectations and log unexercised checks separately. Add direct MCP tests, especially the R041 boundary carts, all eight injections and the missing eggetarian diet. Record metrics and failure traces. Reproduce a failure, fix it and rerun the related cases.
- [ ] **8 · Optional features.** Prioritize the R041 Hinglish correction demo. Consider time-of-day suggestions after mandatory paths pass. Defer expensive or risky features if the deadline tightens.

### 26 December · Verification and release

- [ ] **9 · Production verification.** Ensure local and deployed versions match. Check the public URL in incognito, get a fresh token, run Inspector, stream a response and place, track and cancel test orders. Verify no unauthorized order occurs through direct calls.
- [ ] Run the final evaluation on the candidate build. Save the release commit, command, environment, actual metrics, limitations and any unresolved failures. Review cold starts and available model quota.
- [ ] Complete `README.md`, `ARCHITECTURE.md`, `.env.example`, test access instructions, diagram, data model, trade-offs and AI usage log. Verify public repo access, meaningful commit history and secret hygiene.
- [ ] Prepare three lines under 600 characters backed by observed results. Confirm the production link and public repo before submission. Links lock on submission. Keep hosting available through 31 January 2027.

### 27 December · Contingency and follow-through

- [ ] **Submission status** — record the confirmed submission time and both links once submitted. Reserve deadline-day time for any outstanding release issue.
- [ ] **Walkthrough status** — record the actual invitation time and deadline when received. Expect the link within 24 hours of submitting and a 48-hour completion window. Complete the one-attempt AccioMatrix session with camera and mic.

## Decision log

| Decision | Reason | Evidence to obtain |
|---|---|---|
| Rank only eligible dish IDs | Combining prices and prep times across duplicate names can invent an impossible result. | R019 negative case and R041 lower-priced valid case |
| Keep checkout decisions in shared code | Web and external MCP calls can both change the cart. | Stale preview, cross-user and concurrent-order tests |
| Persist state in Postgres | Requests can land on different server instances. | Reconnect and restart tests |
| Simulate status from timestamps | Order progress should survive idle periods. | Controlled clock tests and a cancellation that stays terminal |
| Measure completed actions | A convincing response can disagree with stored state. | Order counts, cart snapshots, real tool events, repeat trials |

## Session records

Append one dated entry per work session. Keep the latest next task and blockers at the top.

### 25 December · Offline validation of the v1 plan

- Ran `python3 evals/catalog_audit.py ~/Downloads/1797832421911-twiggy_genie_v1.zip --compare ~/Downloads/twiggy_genie_v1`. All six files matched. All 120 restaurant and 3,000 dish records matched across formats. Found 17 cases with choices, nine with allergen conflicts, eight with missing local targets and six requiring clarification.
- Repeated with `--speed 15` and `--speed 25`. The first case yielded 2 and 5 eligible dish IDs respectively, versus 4 at 20 km/h. Confirmed `--speed 0` is rejected. The city fallback, speed, spice threshold and missing-budget behavior remain proposed defaults.
- Codex added the [case map](docs/DATASET_REVIEW.md) and revised the plan. Application evals, checkout, deployment and candidate review remain open. The shell still lacks Python 3.12, PostgreSQL commands, Docker and npm. Verify the local toolchain before starting the loader. Keep database setup separate from the offline audit.

### Implementation log template

- **Date, milestone and commit** — identify the actual changes and the files involved.
- **Commands and results** — paste reproducible commands, counts, pass/fail status and relevant errors. Indicate local or hosted, test double or real model.
- **Decision** — name the alternatives considered, the chosen behavior and the reason.
- **AI assistance** — record what Codex or another tool proposed and what the candidate verified, changed or rejected.
- **Failure and regression** — record the input, observed behavior, root cause, change, test and result. Leave pending until a real failure is observed.
- **Next task** — state the next concrete action, any dependency and how to verify completion.

### Evaluation record template

Record model and provider, dataset version, build commit, environment, date, command, run count, cases attempted and passed, failures and timeouts, constraint violations, mean tool calls, mean/median/P95 latency, cost basis and repeat-run consistency. Link sanitized evidence. Keep control runs separate from end-to-end runs.

### Walkthrough preparation

Be ready to demonstrate the R041 correction, the R019 conflict and the cross-client stale preview. Explain where consent is enforced, which user inputs warrant clarification, how an actual failing evaluation changed the implementation, and where AI output needed correction.
