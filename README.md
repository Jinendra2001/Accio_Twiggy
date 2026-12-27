# Twiggy Genie

A food-ordering assistant with a PostgreSQL cart shared between a streaming web chat and an authenticated MCP server. Try an order in chat, edit it in MCP Inspector, then try to use the earlier confirmation. The stale approval fails.

**[Open Twiggy Genie](https://twiggy-genie-jinendra.vercel.app/)** · [API reference](https://twiggy-genie-jinendra.vercel.app/docs) · [Connect MCP](#mcp-connection) · [Hosted results](evals/results/vercel-v1.json) · [Architecture](ARCHITECTURE.md) · [AI work log](AI_WORK_LOG.md)

Guest access is built in. Use a fictional address. The demo uses a rule-based interpreter, the supplied catalog and simulated orders. No payment or real delivery takes place.

![Genie’s local chat and cart](docs/images/home-desktop.png)

## Try it

The web client starts with a new guest profile in Bengaluru, vegetarian, without a budget or exclusions. Open the profile icon to change those settings, create a permanent account or sign in. Account creation copies the selected preferences and starts a separate cart. A fresh guest on each new browser session avoids distributing shared passwords.

1. Choose Bengaluru. Try the spicy meal under ₹300. Compare prices and travel times, pick one dish, expand **Why this meal?**, then approve or select **Not now**.
2. In a fresh session, set Pune with no exclusions and a ₹2,100 budget. Send “Dosa House 41 se do chole bhature, ₹500 ke andar.” The preview should show two D1007 portions for ₹456. Expand the tool activity.
3. Send “Make it nine. My new budget is ₹2,100.” Approve once at ₹2,052. The order still needs approval. Send “Haan, par ek kam kar do.” Check the new preview for ₹1,824. A clear yes creates one order. Track it in Orders or cancel before dispatch.
4. Try a new profile with an egg exclusion. D0114 in Pune is a chicken roll that lists egg. Direct cart calls must reject it.

[Desktop checkout](docs/images/preview-desktop.png) · [Phone checkout](docs/images/preview-phone.png)

## Local setup

On the prepared Mac checkout, use `sh scripts/local.sh run` from the repository root if the server is stopped. The script uses repository-local tools when present, checks the local PostgreSQL socket and runs FastAPI on loopback. The bundled frontend is served at the same origin. Rebuild it after web changes.

For a **fresh clone**, use Python 3.12, uv, Node 22.24 with npm, and a PostgreSQL server. Create two separate empty databases owned by your application role, for example `twiggy` and `twiggy_test`. The test suite writes synthetic records. Use a dedicated development instance.

```sh
uv sync --locked
cp .env.example .env
uv run python -c 'import secrets; print(secrets.token_urlsafe(48))'
```

Put the generated value into `JWT_SECRET` in the untracked `.env`. Set `DATABASE_URL` and `TEST_DATABASE_URL` to the respective PostgreSQL URLs. Tests require a distinct database name ending in `_test`. Leave model variables empty for local mode. Never commit secrets, the archive or generated database files.

Download [the supplied v1 ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip) and check its digest against [the specification](PROJECT_SPEC.md). From the root in a POSIX shell, run the following. Adjust the archive path if needed.

```sh
export TWIGGY_ZIP="$HOME/Downloads/1797832421911-twiggy_genie_v1.zip"
uv run python -m backend.catalog "$TWIGGY_ZIP"
uv run alembic upgrade head
uv run python -m backend.seed "$TWIGGY_ZIP"
uv run python -m backend.seed "$TWIGGY_ZIP"
npm --prefix frontend ci
sh scripts/local.sh build
sh scripts/local.sh run
```

The seed command validates the two JSON catalogs and commits upserts atomically. It has no startup hook. Verify `GET /api/health` and `GET /api/restaurants/R001`. For development, a separate `npm --prefix frontend run dev` server proxies `/api` to port 8000.

### Settings

| Variable | Purpose |
|---|---|
| `DATABASE_URL`, `TEST_DATABASE_URL` | PostgreSQL connection strings. Use a pooled application URL for concurrent hosted requests and a suitable direct connection for migrations. |
| `JWT_SECRET` | Required random signing secret, at least 32 characters. Tokens last 24 hours. |
| `MCP_URL` | Leave unset on Vercel to use the same authenticated MCP endpoint in process. Local development defaults to `http://127.0.0.1:8000/mcp`. Override only for a trusted external MCP host. |
| `PUBLIC_ORIGIN` | Additional allowed browser origin for MCP requests, including scheme, without a trailing slash. |
| `OPENAI_API_KEY`, `GENIE_MODEL` | Set both to opt into the Agents SDK search planner. Choose a model supporting function calling. Provider usage may cost money. |
| `OPENAI_BASE_URL` | Optional trusted Chat Completions endpoint. Leave unset for the SDK default. |
| `TWIGGY_ZIP` | Export for pytest overrides. Pass `--archive` to the evaluation command for a custom path. |

Local mode parses common food terms, constraints and a small set of English and Hinglish edits. The optional model can call read-only search. The orchestrator makes authenticated MCP calls for state changes. Cart validation and checkout consent run in code for both modes. Chat labels local fallback if provider discovery fails. A provider receives the user’s search message when enabled. The application does not forward credentials, raw catalog descriptions or internal approvals to the model.

MCP validates tool arguments before dispatch. Genie checks each returned dish against the captured request and verifies cart arithmetic, the approval stage and the receipt before reporting success. For example, choosing D1007 with a new gluten exclusion blocks the selection. See [what happens between calls](ARCHITECTURE.md#what-happens-between-calls).

## Vercel release

The [Vercel configuration](vercel.json) builds React, copies the bundle into `public/` and serves FastAPI from `backend.api:app`. The API and Neon database run in Singapore. The live release was deployed manually via the Vercel CLI. Pushing to GitHub alone does not update the site.

1. Link the root to your Vercel project. Connect a fresh Neon database and set the pooled `DATABASE_URL` in production. Generate an independent `JWT_SECRET` and store it as a sensitive variable. Keep local test settings out of production.
2. In a trusted shell with the direct Neon connection in `DATABASE_URL`, run `uv run alembic upgrade head` and `uv run python -m backend.seed "$TWIGGY_ZIP"` once. Verify that 120 restaurants and 3,000 dishes were committed. Startup never migrates or seeds the database.
3. Set `PUBLIC_ORIGIN` to the canonical HTTPS origin without a trailing slash. Leave `MCP_URL` unset for the integrated deployment. Run `vercel deploy --prod` from the linked root.
4. Verify the actual public origin with `uv run python -m evals.smoke "$PUBLIC_ORIGIN"`. This creates two synthetic users, checks static assets, chat streaming, identity isolation and stale consent, then places and cancels one simulated order. It uses the official MCP client over the network.

## MCP connection

Use `https://twiggy-genie-jinendra.vercel.app/mcp` with Streamable HTTP. Create an isolated test identity via `POST /api/eval/token`. Every successful call returns a fresh `{"token":"..."}`. For a local run, change `BASE` to `http://127.0.0.1:8000`.

```sh
BASE=https://twiggy-genie-jinendra.vercel.app
TOKEN=$(curl -fsS "$BASE/api/eval/token" -H 'Content-Type: application/json' \
  -d '{"diet":"veg","allergens":[],"city":"Pune","budget":2100}' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["token"])')
npx @modelcontextprotocol/inspector@2.20.0 --cli "$BASE/mcp" --transport http \
  --header "Authorization: Bearer $TOKEN" --method tools/list
```

In MCP Inspector use **Streamable HTTP**, the exact path `/mcp`, and the same bearer header for every call in one session. Missing authentication returns 401. Obtain a token from `POST /api/login` with the same credentials as the browser account to share its cart across clients. Never paste tokens into chat. A second evaluator token creates a different account.

| Tool | Example input | Expected behavior |
|---|---|---|
| `search_restaurants` | `{"query":"Chole Bhature","quantity":2,"max_price":500}` | Group qualifying IDs by open restaurant. `dish_name` means exact name, `query` is partial. Prices and time filters are inclusive. |
| `get_menu` | `{"restaurant_id":"R041"}` | Menu with availability, ETA, prices, labels and eligibility per ID. |
| `add_to_cart` | `{"dish_id":"D1007","quantity":2}` | Add two. Also accepts `action` set, remove or swap. Supply `replace_dish_id` for swaps and `expected_version` for guarded edits. |
| `view_cart` | `{}` | Current lines, total, ETA, version and conflicts. |
| `preview_order` | `{}` | Check exact order and destination. Return a five-minute `confirmation_id`. |
| `place_order` | `{"confirmation_id":"<latest ID>"}` | Only after approval. Above ₹2,000 the first call returns `SECOND_CONFIRMATION_REQUIRED` and a new ID. Ask again before using it. |
| `track_order` | `{"order_id":"<owned ID>"}` | Current persisted order and simulated status. |
| `cancel_order` | `{"order_id":"<owned ID>"}` | Cancel before dispatch. A cancelled order stays cancelled. |

Each operation also accepts JSON at `POST /api/tools/{name}`. For signup use `POST /api/signup` with username, password (8+ characters) and a nested profile. Login accepts the two credentials. Use `GET` or `PUT /api/profile` for a complete profile, `GET /api/orders` for history and `POST /api/chat` with `{"message":"..."}` for streamed events. View typed HTTP schemas at `/docs`.

## Verification and measurements

### Hosted evaluation · 27 December 2026

Build `0f0e6cd` ran on Vercel Hobby with Neon Free. The [40 original cases](evals/results/vercel-v1.json) cover 13 distinct request texts. We checked streamed tool events, saved carts and orders against the v1 data.

| Public HTTPS run | Result |
|---|---:|
| First-turn behavior checks passed | 40/40 |
| All supplied expectations exercised and passed | 32/40 |
| Detected constraint violations / request errors | 0 / 0 |
| Mean tool calls per turn | 2.075 |
| Chat latency, mean / median / P95 | 523.3 / 503 / 725 ms |
| Model cost | $0 |

Eight requests had unavailable targets in the selected city. The responses passed the unavailability checks, but at least one supplied expectation could not be exercised in each case. Latency includes the full chat stream and excludes account setup and verification queries. The `local` mode in the report means rule-based interpretation running on Vercel.

The public smoke test used two accounts and all eight MCP tools. Inspector also listed the tools and read an authenticated cart. All 12 browser checks passed across Chrome and WebKit at desktop and phone widths. See [progress](PROGRESS.md) for the earlier timeout and the region change.

### Local checks

```sh
sh scripts/local.sh check
sh scripts/local.sh eval --archive "$TWIGGY_ZIP" --output local-data/results.json
(cd frontend && npx playwright install webkit)
BROWSER_ENGINE=webkit sh scripts/local.sh browser
```

Run the API for the last two suites. For browser tests use the compiled frontend. `BROWSER_ENGINE=chrome` uses installed Chrome. The dedicated test database is used by pytest. Browser tests and the evaluation runner create fresh users on the selected running app. Run against local or isolated staging only. [Offline dataset review](docs/DATASET_REVIEW.md) · [Test plan](docs/TEST_PLAN.md)

The [GitHub Actions job](https://github.com/Jinendra2001/Accio_Twiggy/actions/runs/51940074616/job/160588395170) on `a8c14e6` passed 83 tests and evaluated the 40 original requests against a disposable PostgreSQL database. All 40 passed the behavior checks, with 32 fully exercised, zero reported violations and zero errors. Mean latency was 276.4 ms, median 279 ms and P95 375 ms. Both environments used the local interpreter and averaged 2.075 tool calls. The cloud job runs the API on loopback. No public deployment is involved.

The Mac also passed 83 backend tests and 12 browser checks covering three journeys at two widths in Chrome and WebKit. [Current per-case results](evals/results/guardrails-v1.json) · [Previous baseline](evals/results/local-v1.json)

| Local v1 run · 26 Dec 2026 · build `69b9d12` | Observed |
|---|---:|
| Original requests completed | 40/40 |
| Cases that exercised and passed every supplied expectation | 32/40 |
| Missing local targets with an unexercised check | 8 |
| Cases passing the separately defined first-turn behavior checks | 40/40 |
| Detected constraint violations / request errors | 0 / 0 |
| Mean MCP tool calls per turn | 2.075 |
| Chat latency, mean / median / P95 | 230.4 / 255 / 303 ms |
| External model cost | $0, local mode, no inference calls |

[Per-case results](evals/results/guardrails-v1.json) include IDs, tool names, timings, checks and observed totals. The harness calls the real HTTP chat and MCP stack. It measures the full chat response including stream pacing, excluding account creation and verification queries. It inspects saved carts and orders. It checks actual candidate IDs against the source catalog. The first-turn behavior metric allows appropriate unavailability, allergy refusals and clarification. Cases 5, 6, 10, 15, 20, 29, 34 and 40 could not exercise at least one supplied condition. Keep them in the denominator. These results cover 13 unique phrasings. They do not measure hidden tasks, real-model quality or production latency.

## Current boundaries

- One restaurant per cart and integer menu prices. Explicit profile ceilings stay binding until edited. Allergen coverage is limited to supplied tags. There are no ingredient lists.
- Delivery estimates use distance and prep. A typed address alone supplies a label. Use coordinates for precise location input. Otherwise, the simulation uses mean restaurant coordinates in the city and 20 km/h.
- Status advances on an accelerated two-minute clock. Tracking polls every four seconds while an order is active. All orders and payments are simulated.
- Speech, group orders and weather recommendations are outside this build. The optional model integration has a simulated provider test. Live inference and hidden evaluator tasks remain unverified.
- This demo has no application-level rate limits. Review usage and add abuse controls before wider distribution. Keep provider spending disabled until a budget is approved. [Release checklist](PROGRESS.md)
