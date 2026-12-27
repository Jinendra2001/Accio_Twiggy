# Twiggy Genie progress

**Snapshot · 27 December 2026, IST**
**Current phase · [Twiggy Genie](https://twiggy-genie-jinendra.vercel.app/) is live. Hosted build `0f0e6cd` passed the public checks.**
**Next task · Review repository contents and obtain the owner's authorization for public visibility before submission.**

Read [AGENTS.md](AGENTS.md) and [PROJECT_SPEC.md](PROJECT_SPEC.md) before working. This file records observed progress and the next action. Update it at the end of each implementation session.

## Current evidence

- [x] Verified the authenticated AI Engineer · Build brief, project rubric, 100-point cap, equal walkthrough weight and 15 hidden MCP tasks.
- [x] Opened the official v1 archive, checked its integrity and inspected the schema, sample profiles and expected outcomes. The local copy is at `~/Downloads/1797832421911-twiggy_genie_v1.zip`. The spec contains a download link and digest for another machine.
- [x] Verified 120 restaurants across six cities, 3,000 unique dishes, 25 per restaurant, 40 sample intents, 13 distinct request texts, nine closures, 430 zero-spice rows and eight injected descriptions.
- [x] Checked the R019 and R041 menu examples against the source data. Reproduced the catalog-selection experiment. These findings predate the app and do not count as application evals.
- [x] Compared the extracted v1 folder to the ZIP. Verified normalized CSV and JSON equality. Reviewed all 40 requests and constructed three R041 carts around the confirmation threshold. See the [case map](docs/DATASET_REVIEW.md).
- [x] Chose a local-first development plan and a later free-tier Vercel and Neon deployment target.
- [x] Initialize the local application, run migrations, seed the database and collect test evidence.
- [x] Verify the local app and record the [local report](docs/LOCAL_REPORT.md).
- [x] Validate the hosted version with the production database, external MCP client, browsers and original sample intents.
- [ ] Submit and complete the walkthrough.

The active VS Code checkout now has project-local Python 3.12.16, uv, Node 22.24, npm and PostgreSQL 16.2. Development uses a private Unix socket and separate databases for the app and tests. The local runtime, database files, downloaded archives, browser binaries and credentials are ignored by Git. Run `sh scripts/local.sh run` if the server is stopped.

## Milestone 1 · Local catalog foundation

**Done when** the catalog can be validated offline, loaded into local PostgreSQL twice without duplication and inspected through a running local FastAPI app. Report any unmet criterion honestly and leave its box open.

- [x] Confirmed the VS Code project is the existing `Accio_Twiggy` clone and `twiggy_genie_v1` is a separate Downloads folder. Inspected Git and local tools. Keep the source data outside the repo.
- [x] Create a project-local Python environment, declare and lock backend dependencies, and add `.gitignore` and placeholder `.env.example`. Prefer Python 3.12. Keep the first phase independent of npm, API keys and cloud services.
- [x] Implement a configurable, database-independent ZIP reader and validator for the application. Validate IDs, counts, foreign keys, expected fields, spice 0–5 and allergen lists. Keep sample intents and the phrase analysis in `evals/catalog_audit.py` outside production. Report closed rows and atypical descriptions without acting on their contents.
- [x] Create the initial restaurant and dish schema with SQLAlchemy and Alembic. Use the supplied string IDs as keys. Allow duplicate dish names. Add an atomic, repeatable seed command. Provide local Postgres setup instructions for the available environment.
- [x] Run migrations and seed twice against an isolated local database. Verify counts, stable IDs and prices. Check rollback on invalid input. If Postgres is unavailable, finish the validator, code and offline tests and record the exact local dependency still needed.
- [x] Start FastAPI locally. Add a small health check and a read-only catalog lookup to verify the seed. Keep optional diagnostics free of credentials and personal records.
- [x] Run pytest for valid input, malformed data, duplicate IDs, orphan dishes, zero spice and distinct items with matching names. Include database checks for idempotent seeding. Smoke-test `R001` → `D0001` and both Chole Bhature rows at `R041`.
- [x] Document exact, tested root-level setup, validation, migration, seed, run and test commands in `README.md`. Record outcomes below. End the first session with a short explanation of the data model and one trade-off.

**First session boundary** — local catalog, persistence and verification. Defer auth, MCP, agents, frontend, publishing and deployment to later milestones.

## Roadmap and exit checks

These dates are working targets. The candidate dashboard's hard deadline is **27 December 2026, 11:59 PM IST**. Use 26 December for fixes and submission when ready.

The original 24 December backend target slipped. Prioritize a complete authenticated ordering flow. Defer the optional 98-scenario suite and bonus features until the required end-to-end runs and hosted checks pass. Recheck the discrepancy between the dashboard and public deadline before relying on the 27th.

### 25 December · Catalog, backend and MCP first

- [x] **2 · Identity and search.** Sign up, log in, save profile and create fresh users via `POST /api/eval/token`. Verify two-user isolation, the four diets, city-only ETA fallback, closed restaurants, price, rating and listed allergens. Prove R019 cannot combine two rows into a false match.
- [x] **3 · Checkout and lifecycle.** Test add, change, remove, swap, preview, explicit approval, extra approval above ₹2,000, tracking and cancellation. Verify stale, expired, wrong-user and reused previews. Race two previews against one cart version and verify one stored order.
- [x] **4 · Local MCP.** Test authenticated Streamable HTTP at `/mcp` using Inspector. Check all eight tool names and schemas, a complete order and rejected direct calls. Confirm persistence across a restart.
- [x] Verify a public test token, Inspector call, cold function startup, streaming and deployed storage.
- [ ] Check long-idle resume and monitor free quotas during judging.

### 25–26 December · End-to-end product

- [x] **5 · Genie.** Use the same MCP server as Inspector. Test ambiguity, multi-turn edits, explicit consent, precise alternatives, injection handling and cart changes through a second client.
- [x] **6 · Web.** Build responsive streaming chat, readable tool activity, live cart, preview, order status and “Why this meal?”. Test signup, keyboard interaction, mobile width, no matches and recovery after a failed request.
- [x] **7 · Evals.** Run the official intents end to end. Target all 40, minimum 25. The first 25 cover all 13 phrases. Preserve the original expectations and log unexercised checks separately. Add direct MCP tests, especially the R041 boundary carts, all eight injections and the missing eggetarian diet. Record metrics and failure traces. Reproduce a failure, fix it and rerun the related cases.
- [x] **8 · Targeted bonus.** The R041 Hinglish correction demo passed in both screen sizes. Additional bonus features are deferred.

### 26 December · Verification and release

- [x] **9 · Production verification.** Matched release files to Git. Used fresh browser contexts without Vercel credentials. Verified tokens, Inspector, streaming, order placement, tracking, cancellation and unauthorized attempts.
- [x] Run the hosted evaluation and record the build, commands, metrics, cold starts and limitations. Model calls are disabled.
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

### 27 December · Public release and verification

- Deployed [the app](https://twiggy-genie-jinendra.vercel.app/) from a clean, standalone source export with `vercel deploy --prod`. Compared all 36 upload files to `0f0e6cd`. The local Git author email did not match the Vercel account. The release uses the owner's CLI login. Git-based deployment is not connected.
- Provisioned Neon Free in Singapore on Vercel Hobby. The Mac could not resolve the database hosts. In a separate Vercel build with `--skip-domain`, confirmed the direct Neon connection, an empty database and the official ZIP checksum. Ran Alembic to `343d23090790` and the seed function once. Verified 120 restaurants, 3,000 dishes and zero users before testing. The served build excludes the importer script, migrations, tests, environment files and ZIP.
- The first Chrome desktop checkout timed out after five seconds on the Pune order turn. The initial evaluation spanned the region change and had a protocol error on case 8 and a read timeout on case 21. Vercel logged a median 1,889 ms across 39 chat invocations in Mumbai. After moving the API alongside Neon, a separate sample of 82 chat invocations in Singapore had a median of 385.5 ms. These samples include different traffic. The longest observed cold invocation in the second sample was 2,106 ms.
- Set `PUBLIC_ORIGIN=https://twiggy-genie-jinendra.vercel.app`. Ran `python -m evals.smoke "$PUBLIC_ORIGIN"` successfully. Two isolated identities exercised all eight authenticated tools, ₹456 preview, stale consent, cross-user rejection, replay protection, placement, tracking and cancellation. Inspector CLI 2.20.0 passed `tools/list` and `tools/call` for `view_cart`.
- Ran `WEB_URL="$PUBLIC_ORIGIN" BROWSER_ENGINE=chrome sh scripts/local.sh browser --workers=1` and repeated with `webkit`. All 12 passed at desktop and phone widths with unchanged timeouts.
- Ran `python -m evals.run --url "$PUBLIC_ORIGIN" --output local-data/singapore-results.json` and saved the [report](evals/results/vercel-v1.json). The fresh run passed 40/40 behaviors, 32/40 with all expectations exercised, zero detected violations or errors, 2.075 mean tool calls, 523.3 ms mean, 503 ms median, 725 ms P95 and $0 model cost. Cases 8 and 21 passed. The eight unavailable targets remain in the denominator.
- Public access applies to the app. The repository is private and the contest entry is unsubmitted. No paid model was enabled. Review public-release permissions, rate limits and service usage before wider sharing.

### 27 December · Merge and deployment preparation

- Fetched both branches, verified nine commits ahead and none behind. Rebuilt the frontend and ran `sh scripts/local.sh check`, `sh scripts/local.sh eval --url http://127.0.0.1:8073 --output local-data/release-validation.json` and the Chrome and WebKit suites against the feature branch. All 83 backend and 12 browser tests passed. All 40 supplied behaviors passed with zero detected violations. Fast-forwarded main to `b3650c9` and confirmed the remote SHA.
- Prepared the same-origin deployment with `backend.api:app`, the compiled frontend and an authenticated in-process HTTP transport for Genie on Vercel. Verified the exact build command in an isolated copy with a clean frontend install. Validated `vercel.json` against Vercel's published schema. The external route remains `/mcp`.
- Ran `sh scripts/local.sh check` with 86 passing tests. Repeated the 40-intent evaluation with `VERCEL=1`, `GENIE_MODEL=''` and `MCP_URL=''` on loopback. All 40 passed with 32 fully exercised and eight unavailable targets. Mean latency was 229.8 ms, P95 was 294 ms and no violations were reported. Both browser engines passed all six tests each. The separate `python -m evals.smoke http://127.0.0.1:8073` check exercised all eight tools with two isolated users and one cancelled simulation. The public endpoint still needs this check.
- Pushed the release setup and CI changes through `902f461` to main. [GitHub Actions run 2](https://github.com/Jinendra2001/Accio_Twiggy/actions/runs/52066882496) passed on this commit. The repository remains private. No contest submission or paid inference has been performed.

### 26 December · Agent and MCP validation

- On `feature/genie-validation`, enabled MCP SDK argument checks ahead of the shared Pydantic service. Added guards for repeated constraints, allowed actions, selected dish IDs, cart changes, verified totals, consent stages and receipts. M3, M4 and M5 are covered by the expanded regression suite. The ranking and commerce logic still use the same underlying catalog.
- `sh scripts/local.sh check` passed Ruff, Alembic comparison and 83 tests. The dedicated test database was used. The first browser run exposed the old restaurant filter carrying over to a new order. Fixed in `69b9d12`. A regression also verifies the user's allergen restrictions survive that change.
- Started the temporary app with `GENIE_MODEL='' MCP_URL=http://127.0.0.1:8073/mcp sh scripts/local.sh run --port 8073`. Ran `WEB_URL=http://127.0.0.1:8073 BROWSER_ENGINE=webkit sh scripts/local.sh browser` and repeated with `BROWSER_ENGINE=chrome`. Six tests passed per engine after the fix.
- Ran `sh scripts/local.sh eval --url http://127.0.0.1:8073 --output local-data/validation-results.json`. Saved the [local evidence](evals/results/guardrails-v1.json) from `69b9d12` and stopped the temporary server. The [GitHub Actions job](https://github.com/Jinendra2001/Accio_Twiggy/actions/runs/51940074616/job/160588395170) on `a8c14e6` passed all 83 tests in 28.34 s. Both environments passed the behavior checks for all 40 intents with zero reported violations. Eight requests had unavailable targets, leaving 32 that exercised all expectations.
- The cloud workflow runs on relevant pushes to this feature branch. Its database and loopback API are temporary. No model provider was called. The code remains on the separate branch, with no production deployment or submission. Next, review the branch and trial the optional planner on novel requests once an authorized provider and cost limit are available.

### 25 December · Local implementation and verification

- Runtime and seed commands included `uv sync`, `python -m backend.catalog ~/Downloads/*twiggy*.zip`, `alembic upgrade head` and `python -m backend.seed ~/Downloads/*twiggy*.zip` twice. The first release candidate has 120 restaurants and 3,000 dishes. The rollback test deliberately violates a price check on the last dish.
- `sh scripts/local.sh check` passed Ruff, Alembic schema comparison and 56 pytest cases. `pytest -q tests/test_chat.py` passed all six scenarios in three additional fresh runs. `sh scripts/local.sh build` compiled TypeScript and the production assets. Started the app with `sh scripts/local.sh run`.
- Inspector CLI 2.20.0 called all eight tools against loopback. The separate restart probe recovered the ₹456 pending preview after restarting Uvicorn and created one order only after consent. The schema and call examples are in [README.md](README.md).
- Ran `sh scripts/local.sh eval --output evals/results/local-v1.json` on build `2314de2`. All 40 cases ran with local interpretation. 32 exercised every supplied check. Eight had missing local targets. Read [the measured results](evals/results/local-v1.json). The Agents SDK provider was simulated in an isolated test.
- Ran Playwright against the compiled bundle with `WEB_URL=http://127.0.0.1:8000` and each of `BROWSER_ENGINE=chrome` and `BROWSER_ENGINE=webkit`. All six tests per engine passed. The standalone Chromium headless shell initially stalled during capture. Installed Chrome and WebKit worked. A screenshot exposed a partly hidden approval and a wrapped price. The layout now scrolls after the approval button appears, and the tests check the button is in the viewport.
- R019 originally returned a match in a test expecting no exact match. Investigation found a separately named Special variant. The API now distinguishes exact labels from partial queries. Chat asks before substitution. A second regression fixed cart-wide limits when adding another line. See the [AI log](AI_WORK_LOG.md) and [release assessment](docs/LOCAL_REPORT.md).
- Remaining work includes live provider trials, quota and hosting verification, publication after authorization, submission and walkthrough. No external release action has been taken.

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
