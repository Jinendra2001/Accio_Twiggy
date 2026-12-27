# Twiggy Genie architecture

```mermaid
flowchart LR
  Web[React client] -->|session token| HTTP[FastAPI accounts and commerce]
  Web -->|SSE| Chat[Genie conversation policy]
  Chat -->|optional read tool| Model[Agents SDK search planner]
  Model -->|validated filters| Chat
  Chat -->|Intent and conversation state| Gate[Check action, offer and cart version]
  Gate -->|Streamable HTTP| MCP[Authenticated /mcp]
  Inspector[External MCP client] --> MCP
  MCP -->|Validate input schema| Ops[Shared Pydantic validation and commerce rules]
  HTTP --> Ops
  Ops -->|Transaction per tool| PG[(PostgreSQL)]
  Ops -->|Typed result| MCP
  MCP -->|Server and client output schemas| Check[Check dish, cart, preview and receipt facts]
  Check -->|Verified facts or blocked action| Chat
  Chat -->|conversation state| PG
  HTTP -->|profiles and history| PG
  Data[ZIP validator] -->|explicit seed| PG
```

## Request path

The browser starts a guest account or signs in. A signed, expiring token identifies the actor. The server resolves the actor per request and reads their stored profile. MCP and HTTP use the same typed operations and transactions. Genie uses the official client over HTTP and the same bearer token. The extra transport hop costs latency and makes the external contract observable.

The conversation controller owns the eight actions. The optional Agents SDK sees the user search request and a restricted search tool. The deterministic interpreter retains explicit filters and handles cart changes, tracking and consent. Only validated IDs from returned offers can be picked. Restaurant descriptions stay in storage and never enter tool responses or model instructions. Tool activity and response text are sent as SSE. The UI shows the visible actions without internal reasoning.

## What happens between calls

The MCP server checks the bearer token, origin when present, tool name and generated JSON input schema. The shared service parses arguments with Pydantic before opening a transaction. This covers direct HTTP calls and MCP. The SDK also checks structured output on the server and the Genie client.

1. A pick must belong to the current offer and cart version. A declined offer cannot authorize a later pick. Short refinements keep earlier filters. A new order can leave an unavailable menu while retaining dietary and spending restrictions.
2. The optional planner can call only search. Explicit filters stay locked and allergy exclusions can only grow. Before ranking, Genie checks each result against the captured request, including the dish and restaurant IDs, quantity × price, tags, spice and time. The service separately enforces the authenticated profile.
3. Cart quantities and version must match the requested edit. Genie checks subtotal arithmetic, the longest ETA and any conflicting lines. A preview after a write must match that cart.
4. The pending chat confirmation contains its ID, exact summary and stage. Genie compares each receipt with that summary before displaying a total, destination or status. A mismatch stops the flow. New requests cannot reuse that confirmation. An older session with only a bare ID needs a fresh review.

Responses use Python templates populated from verified structured values. There is no independent model reading the final prose. A missed phrase can still lead to a missed constraint. A malformed response after an already committed write cannot undo the write. Genie directs the user to inspect cart and order history and avoids retrying placement automatically.

## PostgreSQL state

| Table | Keys and responsibility |
|---|---|
| restaurants | Original restaurant ID, coordinates, city, rating, cuisine and availability |
| dishes | Original dish ID and restaurant foreign key. Price, spice, prep, diet and listed allergens stay on one row. Names may repeat. |
| users | UUID string, optional unique username and Argon2 password hash, JSON profile, monotonic version |
| carts | One row per user. JSON object keyed by dish ID with quantities and request constraints |
| conversations | One row per user containing search context, offer, approval snapshot and stage, proposal or latest order reference |
| previews | Random opaque ID, user, version, immutable summary, expiry and approval stage |
| orders | UUID string, unique user/version pair, order snapshot, placement and optional cancellation timestamps |

Small bounded carts make JSONB practical. This keeps reads and edits simple. Database foreign keys enforce account ownership and catalog relationships. Application checks enforce references inside JSONB. Product prices come from the database at every cart read, preview and placement. Fulfilled order summaries retain the original prices.

## State transitions and trade-offs

1. Match the city and open flag. Apply profile and request restrictions to each concrete ID before ranking. An ETA uses Haversine distance with a 6,371 km radius and rounded-up travel at 20 km/h. Multi-line carts use the longest prep. The only available city fallback is an estimate.
2. A write locks the actor row. Rebuild the cart and validate prices, ownership, diet, exclusions and budget. A successful mutation or profile edit advances the version. Invalid swaps roll back without removing the previous line.
3. Preview captures the version, exact lines, destination and total for five minutes. Genie accepts only a distinct affirmative utterance. An external MCP client is responsible for showing its human the preview. The server can enforce possession, expiry, separate approval stages and state consistency. It cannot prove that a human saw a client’s screen.
4. On placement, re-read locked menu rows. Reject mismatched versions and snapshots. Above ₹2,000 consume the first proof and return a different proof with the original expiry. Final confirmation stores the order and empties the cart in one transaction. A unique constraint on user and version protects the single-order invariant.
5. Derive status at 0, 15, 30, 60 and 120 seconds from the persisted order time. Cancellation remains terminal and is accepted before dispatch at 60 seconds. Polling keeps operation independent of background workers. The clock is a demo simulation separate from the distance-based ETA.

## Serving the app on Vercel

The [public app](https://twiggy-genie-jinendra.vercel.app/) uses one HTTPS origin for the React client, API and MCP. The Vercel function runs in Singapore (`sin1`) alongside Neon Free PostgreSQL. Each chat turn can make several database round trips across multiple tools. Keeping those calls in one region reduced the time spent waiting for the database. The application uses a pooled connection. Initial migrations and catalog import used the direct connection on the empty database.

Vercel builds the React bundle and serves the frontend alongside the FastAPI entry point. FastAPI lifespan starts the stateless MCP session manager. With `VERCEL=1` and no explicit `MCP_URL`, the SDK uses HTTPX's ASGI transport to send the user's signed requests to the same `/mcp` route in the current instance. This avoids a second function invocation and keeps the normal MCP schemas, authorization and tool checks. External clients use the public HTTPS endpoint. The local server normally uses a network connection to loopback.

The Vercel build excludes local databases, environment files, tests and the sample archive. Migration and seeding are separate operations. Test the public HTTPS origin with `python -m evals.smoke` after each release. Concurrent edits and placements serialize in PostgreSQL. Conversation turns should be sent sequentially per account. Simultaneous chat tabs can overwrite conversational context, while checkout still enforces the current cart version.
