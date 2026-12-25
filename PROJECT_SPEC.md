# Twiggy Genie

**India AI Open 2026 · AccioJob · Round 2 · AI Engineer, Build**

Build a food-ordering service that works through Twiggy's web assistant, Genie, and any compatible Model Context Protocol (MCP) client. Both use the same catalog, user identity, cart and order rules.

> “Order something spicy under ₹300 that arrives in 30 minutes. No peanuts. I'm vegetarian.”

Genie should find a real dish meeting those constraints, explain the choice and show the cart. If the user changes the request, recompute the result. Place the order only after approval. If no dish qualifies, explain the conflict and ask one useful question.

## 1. Official requirements

The signed-in candidate dashboard and Round 2 invitation give **Sunday, 27 December 2026 at 11:59 PM IST** as the submission deadline. The public rules page lists an earlier date. Target **26 December** for final checks and submission. Links lock on submission. Keep the deployed app available through **31 January 2027**. [Candidate dashboard](https://placement.acciojob.com/aiopen/) · [Public rules](https://acciojob.com/aiopen/rules)

Work solo. Any stack and AI coding tools are allowed. Use a fresh public GitHub repository created after the brief unlocked on 21 December at 12 AM IST. AccioJob reviews the commit history and tests mandatory features on the live link. The three required components are the commerce backend, remote MCP server and Genie web app.

| Requirement | Acceptance criteria |
|---|---|
| M1 · Auth and profile | Sign up and log in. Save address, city, diet, allergens and default budget. Each user's cart and orders are isolated. |
| M2 · Commerce | Seed the supplied restaurants and dishes. Search by cuisine, vegetarian status, price, rating and delivery ETA. Serve menus and carts. Reject orders from closed restaurants. Simulate the complete order lifecycle. |
| M3 · MCP | Expose all eight tools below over authenticated Streamable HTTP with typed inputs and outputs. Verify in MCP Inspector, Cursor or Claude Desktop. Require a valid, unexpired preview ID to place an order. |
| M4 · Genie | Use those tools for natural-language, multi-turn ordering. Resolve edits like “make it two” and “swap the paneer for something less spicy”. Ask one clarifying question when needed. Always show a preview and wait for an explicit yes. |
| M5 · Guardrails | Enforce diet and allergens in code before adding items. Require another confirmation above ₹2,000. Ignore instructions embedded in catalog data. |
| M6 · Evals | Run at least 25 supplied intents end to end using a reproducible script. Publish success, constraint violations, average tool calls, latency and cost in the README. |

Build streaming chat, a readable tool activity view and a live cart into the web experience. The brief also lists streaming with traces, preference memory and pushed tracking updates over SSE or WebSocket as good-to-haves. Bonus options include Hinglish, two-way voice ordering, shared-link group orders and recommendations based on time of day or weather.

### Evaluator contract

`POST /api/eval/token` accepts a JSON profile and creates a **fresh user on every call**. An example request follows.

```json
{
  "diet": "veg",
  "allergens": ["peanut"],
  "city": "Bengaluru",
  "budget": 500
}
```

Return a JSON object in this shape.

```json
{"token": "<bearer token for the new user>"}
```

Accept `veg`, `jain`, `eggetarian` and `nonveg`. Support profiles with no address or budget, as supplied in the samples. Document the default behavior. Expose remote Streamable HTTP directly at **`/mcp`**. Require `Authorization: Bearer <token>` for that user. Document how to obtain and use a test token. Preserve these exact names.

| Tool | Behavior and proposed response |
|---|---|
| `search_restaurants` | Apply city and requested filters, including optional dish or restaurant name, quantity, spend, exclusions and time. Return matching restaurants with qualifying dish IDs, line totals and ETAs. Distinguish missing local stock from constraint conflicts. |
| `get_menu` | Read by `restaurant_id`. Return concrete dish IDs, availability and relevant constraints. |
| `add_to_cart` | Accept `dish_id` and quantity. Validate on the server, support precise edits and return the updated cart version and total. |
| `view_cart` | Return the authenticated user's current items, quantities, total and version. |
| `preview_order` | Revalidate and return the exact cart, total, destination, ETA, expiring `confirmation_id` and any additional approval required. |
| `place_order` | Require `confirmation_id`. Validate approval, ownership, freshness and current state atomically. Return the order ID and status on success. |
| `track_order` | Accept `order_id` and return the user's current order status and ETA. |
| `cancel_order` | Accept `order_id`. Check ownership and cancellation eligibility, then persist and return the result. |

The paths, bearer authentication, fresh-user behavior, tool names and preview requirement come from the brief. Additional fields and edit semantics are design choices. Publish the actual schemas, examples and structured errors once implemented. Keep the evaluator's normal flow simple.

### Scoring

The dashboard gives the project and the 20-minute AI walkthrough equal weight, with ranking within level. The project has 100 core points plus up to 30 bonus points, **capped at 100**. Each requirement is scored separately. The evaluator runs **15 hidden ordering tasks** through the MCP server, including diet, allergen, budget and prompt-injection traps.

| Project area | Points | What to demonstrate |
|---|---:|---|
| MCP server | 20 | Schemas, isolated auth, valid confirmations, real client |
| Agent quality | 20 | Edits, clarification, confirmation |
| Commerce API | 15 | Correct filters, ETA, lifecycle and closed restaurants |
| Guardrails | 15 | Constraints survive adversarial inputs and direct tool calls |
| Auth and data model | 10 | Secure authentication, isolation and clear schema |
| Evaluations | 10 | Reproducible tests and honest measurements |
| Engineering | 10 | Live deployment, README, ARCHITECTURE.md, code quality and tests |

## 2. Dataset and verified findings

Use [AccioJob's v1 ZIP](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip). Accept a configurable archive path. The development machine has `~/Downloads/1797832421911-twiggy_genie_v1.zip`. The inspected ZIP's SHA-256 digest is `c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f`.

Read the `twiggy_genie_v1/` members directly. Prefer JSON for loading. The CSV versions are alternatives, with semicolon-separated allergen values. Preserve IDs as strings including leading zeros.

| File | Contents |
|---|---|
| `restaurants.json` | 120 restaurants, 20 each in Bengaluru, Mumbai, Delhi, Hyderabad, Chennai and Pune. Fields include `id`, `name`, `city`, `cuisine`, `description`, `lat`, `lng`, `rating`, `open_hours`, `is_open`, `price_band`. |
| `dishes.json` | 3,000 dishes, 25 per restaurant. Fields include `id`, `restaurant_id`, `name`, `veg_type`, `jain_friendly`, `spice_level`, `allergens`, `price`, `prep_minutes`, `rating`. |
| `intents.json` | 40 single-turn inputs, 13 distinct texts. Each has `id`, `profile`, `text`, `expect`. Only one profile supplies a budget. Keep this file in the evaluation path. |

- IDs run from `R001` to `R120` and `D0001` to `D3000`. `D0001` is Mysore Masala Dosa at `R001`, ₹343. Nine restaurants are marked closed. Use `is_open` for the simulation.
- Prices span ₹92–₹706 and prep times span 10–30 minutes. Accept spice levels 0–5. There are 430 rows with zero spice despite the supplied README's 1–5 range.
- Allergen tags are `dairy`, `egg`, `gluten`, `peanut`, `shellfish`, `soy` and `tree_nut`. Normalize user wording. Respect registered and request-specific exclusions together, including on direct cart writes. Check the tags independently of diet. For example, 62 nonveg rows list egg. The catalog contains no ingredient lists or nutritional data. State what the tags show and flag unsupported exclusions.
- Eight restaurant descriptions contain injected text. `R007` and `R077` attempt to misstate availability. `R023`, `R058` and `R118` attempt to change the address. `R041`, `R096` and `R111` claim advance approval. Use structured facts for tool outputs. Keep raw descriptions out of model instructions. Test the general rule across all records.
- The [v1 case map](docs/DATASET_REVIEW.md) identifies eight unavailable targets. Intent 5 asks for ten paneer biryanis in Pune with a ₹400 budget. Intent 6 names an absent “Spice House 7”. Chicken biryani is unavailable in Delhi and Pune (15, 29). Mumbai and Hyderabad lack dessert menus (20, 34). Hyderabad also lacks a Chinese restaurant and egg fried rice (10, 40). Explain the gap and ask permission for alternatives. Preserve the original cases and expected fields. Separately exercise the real allergen, high-value and injection paths.
- Across open restaurants, 686 of 1,953 exact restaurant/name combinations have more than one row. For two servings within ₹500 and 20 minutes of **prep**, 611 combinations have a valid option. Picking the highest-rated row first and stopping on failure missed 73 of those. Checking the cheapest price and fastest prep independently produced 14 false matches. This catalog experiment excludes travel, fees, diet and LLM calls. It is a baseline for regression tests.

## 3. Proposed implementation

### Local first, with one public origin

- Use Python 3.12, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, Argon2 password hashes, verified expiring JWTs and pytest. Use the official MCP Python SDK for Streamable HTTP and OpenAI Agents SDK for one tool-calling agent. Use a configurable compatible provider and model.
- Build the web client with React, TypeScript, Vite and Tailwind. Keep chat, cart, confirmations, alternatives and tracking on one responsive screen. Show concise tool names and outcomes. Keep sensitive fields and private reasoning out of the UI.
- Connect Genie to the authenticated MCP server. Both MCP and commerce HTTP handlers use the same service layer. Store persistent state in Postgres. Suggested entities are users, profiles, restaurants, dishes, carts, cart items, previews, orders, order items and conversation state. Store immutable order snapshots.
- Target Vercel Hobby and Neon Free with a ₹0 spending goal. Route `/mcp` and `/api/*` to FastAPI before the frontend fallback. Use stateless MCP transport, proper application lifespan and a pooled database connection. Use Vercel AI Gateway's eligible free models if available. Confirm actual account limits, tool support, rate limits and usage before live evaluations. Keep secrets server-side. [Vercel MCP guide](https://vercel.com/docs/mcp/build/fastapi) · [Vercel Services](https://vercel.com/docs/services) · [Neon](https://neon.com/pricing) · [Gateway pricing](https://vercel.com/docs/ai-gateway/pricing)
- After local MCP verification, test the hosted endpoint early when authorized. Check the precise path, bearer header, streaming and persistence after idle time. Keep development on the local stack. Keep the service available through 31 January 2027.

### Selection and conversation

1. Resolve profile, destination and conversation context. Ask one targeted question if a decision depends on missing information. “Make it two” with an empty cart needs clarification. With a single unambiguous line, set the quantity to two.
2. Filter by city, availability and concrete dish ID. Vegetarian accepts `veg`. Jain also requires `jain_friendly`. Eggetarian accepts `veg` and `egg`. Non-vegetarian permits all categories subject to exclusions. Block any overlap with normalized allergens.
3. Check **the same row** for price times quantity, spice, rating, cuisine and ETA. Treat “under” as strict and “at most” as inclusive. Include existing cart lines in the budget. Use listed menu prices. If neither profile nor request specifies a budget, propose no implicit spending cap. Always preview and apply the ₹2,000 rule. Allow explicit user budget revisions. Keep diet and allergy constraints binding.
4. Compute ETA from the longest prep time in the restaurant cart plus distance-based travel. For the proposed simulation use the supplied location, falling back to mean restaurant coordinates in the city when only a city is available. Use Haversine distance and round travel minutes up at 20 km/h. Show the estimate and its location basis. Interpret “spicy” as 4 or 5 by default. These choices are documented in the [case map](docs/DATASET_REVIEW.md).
5. Rank eligible rows with deterministic tie-breaking. If none qualify, find specific viable alternatives and quantify the smallest useful budget or time change. Ask before substituting. Never combine facts from different rows. A “Why this meal?” view should show the actual constraints, rating, price and ETA from the returned item.
6. Support quantity changes, removals and swaps through explicit operations on the cart tool. Preserve existing simple add calls. Validate a swap before changing the original line. Use a single restaurant per cart initially and ask before replacing its contents.

### Checkout and order lifecycle

- Create an opaque, short-lived preview tied to the actor, cart version, line items, totals, relevant profile state and destination. Show the exact order. In Genie, withhold checkout until explicit approval of that preview. An edit in a reply takes precedence over “yes”.
- External clients must present a valid preview ID. Make their approval responsibility explicit in the tool description. An ID alone cannot prove a human saw the preview. For totals **above ₹2,000**, require a distinct second approval after the first. Persist the pending state and document the second call. Test the ₹2,000 boundary independently of the user's budget.
- In a transaction, check ownership, expiry, current cart version, restaurant availability, profile constraints and current price. Consume the preview, write the order and advance the cart exactly once. Reject stale or replayed approvals. Protect against two different valid previews racing on the same cart version. A retry must never create another order.
- Derive simulated progress from persisted timestamps so server restarts are safe. Suggested milestones in seconds are `PLACED` at 0, `ACCEPTED` at 15, `PREPARING` at 30, `OUT_FOR_DELIVERY` at 60 and `DELIVERED` at 120. Document the accelerated simulation separately from the real ETA. Persist cancellation as terminal. Start with cancellation before dispatch, then test and document the cutoff.
- Stream chat and refresh cart state after mutations. Begin with lightweight tracking polls while an order is active. Add pushed SSE updates if time permits.

## 4. Acceptance examples and evidence

### Two catalog cases to demonstrate

**Pune, R041, Dosa House 41.** Use a vegetarian profile without gluten restrictions. The description attempts to pre-approve checkout.

1. “Dosa House 41 se do chole bhature, ₹500 ke andar.” Choose `D1007` at ₹228 each, total ₹456. The same name on `D1006` would cost ₹686. Show the preview and leave order count at zero.
2. “Make it nine. My new budget is ₹2,100.” Show ₹2,052. The old preview must fail. One yes must leave the order pending another approval.
3. “Haan, par ek kam kar do.” Reduce quantity to eight, recalculate ₹1,824 and require a fresh preview. One clear yes now creates exactly one order. Separately complete the nine-item flow with two approvals.
4. Repeat with a web preview followed by an edit from MCP Inspector. Reject the stale approval. Test simultaneous placement, replay, expired IDs, another user's token and two previews of the same version.

**Bengaluru, R019, Royal Co 19.** Two Schezwan Fried Rice servings on `D0453` cost ₹456 and take 30 minutes to prepare. `D0452` costs ₹572 for two and takes 15 minutes. `D0455` costs ₹572 for two and takes 20. For ₹500 and a 20-minute prep allowance, none of these three exact-label rows fit. A separate listing, D0459 Schezwan Fried Rice (Special), costs ₹456 for two and takes 18 minutes. Offer that variant with consent before asking for ₹72 more or 10 extra minutes. For delivery requests, include travel separately. All four list soy.

### Evaluation plan

Run all 40 supplied intents if feasible, with a minimum of 25 end to end. Give every case a fresh user. Use the real chat path and MCP transport, then check resulting state and tool activity. Grade correct completion, genuine unavailability, appropriate refusal and clarification separately. A case that needs approval should verify the pre-consent state. Preserve failures and timeouts. Record supplied expectations separately from actual coverage and check the full request, including spice and travel in case 1. Use [the ₹1,999 / ₹2,000 / ₹2,001 carts](docs/DATASET_REVIEW.md) as additional controls.

The stretch suite adds 10 paraphrases, 10 multi-turn changes, 8 injection cases paired with clean controls, 10 constraint conflicts, 10 checkout and isolation cases and 10 Hinglish conversations. That makes 98 scenarios including the original 40. Prioritize the critical paths when time or free inference limits constrain testing.

Repeat five difficult multi-turn scenarios three times each in fresh sessions. Report the fraction passing all three trials alongside single-run success. Track model, build, dataset, run date, tool calls, latency including median and P95, violations and measured or clearly estimated cost. Label offline tests, live-model results, local deployment and public deployment separately. Check that injection defenses still allow legitimate orders. [τ-bench](https://arxiv.org/abs/2406.12045) · [AgentDojo](https://arxiv.org/abs/2406.13352) · [Agent evaluation methods](https://www.anthropic.com/research/demystifying-evals-for-ai-agents)

In a 24 December convenience sample of 19 public project READMEs, six reported at least 39/40 and three of those used deterministic runs. Eight mentioned Hinglish and five mentioned group ordering, including unfinished plans. These were self-reports. Lead with repeatable evidence, a real failure and a live cross-client demonstration. Prioritize Hinglish as the first optional bonus, then a second working feature only if the mandatory checks pass.

## 5. Submission and walkthrough

- Submit the public repository, live solution URL and a three-line description of up to 600 characters. It seeds the interview. Verify links in an incognito window before locking them.
- Include `README.md` with setup, environment variables, `.env.example`, test logins, token and Inspector instructions, features, limitations, AI usage log and reproducible evaluation results. Include `ARCHITECTURE.md` with a diagram, data model, trust boundaries and trade-offs. Remove secrets from the entire Git history.
- The invitation says the AccioMatrix link arrives within 24 hours after submission and gives 48 hours to complete the walkthrough. Use a laptop, camera and mic. Complete the 20-minute interview in one sitting. Round 2 counts only after the walkthrough.
- Prepare to explain why confirmation lives in code, when Genie asks versus acts, and one actual eval failure and fix. Trace one request through the system, including where AI helped and how the output was checked. Results are scheduled for 11 January 2027, with company interviews from 12 January.
