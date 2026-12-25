# Twiggy Genie architecture

```mermaid
flowchart LR
  Web[React client] -->|session token| HTTP[FastAPI accounts and commerce]
  Web -->|SSE| Chat[Genie conversation policy]
  Chat -->|optional read tool| Model[Agents SDK search planner]
  Model -->|validated filters| Chat
  Chat -->|Streamable HTTP| MCP[Authenticated /mcp]
  Inspector[External MCP client] --> MCP
  MCP --> Ops[Typed operation registry]
  HTTP --> Ops
  Ops --> PG[(PostgreSQL)]
  Chat -->|conversation state| PG
  HTTP -->|profiles and history| PG
  Data[ZIP validator] -->|explicit seed| PG
```

## Request path

The browser starts a guest account or signs in. A signed, expiring token identifies the actor. The server resolves the actor per request and reads their stored profile. MCP and HTTP use the same typed operations and transactions. Genie uses the official client over HTTP and the same bearer token. The extra transport hop costs latency and makes the external contract observable.

The conversation controller owns the eight actions. The optional Agents SDK sees the user search request and a restricted search tool. The deterministic interpreter retains explicit filters and handles cart changes, tracking and consent. Only validated IDs from returned offers can be picked. Restaurant descriptions stay in storage and never enter tool responses or model instructions. Tool activity and response text are sent as SSE. The UI shows the visible actions without internal reasoning.

## PostgreSQL state

| Table | Keys and responsibility |
|---|---|
| restaurants | Original restaurant ID, coordinates, city, rating, cuisine and availability |
| dishes | Original dish ID and restaurant foreign key. Price, spice, prep, diet and listed allergens stay on one row. Names may repeat. |
| users | UUID string, optional unique username and Argon2 password hash, JSON profile, monotonic version |
| carts | One row per user. JSON object keyed by dish ID with quantities and request constraints |
| conversations | One row per user containing pending offer, approval ID, proposal or latest order reference |
| previews | Random opaque ID, user, version, immutable summary, expiry and approval stage |
| orders | UUID string, unique user/version pair, order snapshot, placement and optional cancellation timestamps |

Small bounded carts make JSONB practical. This keeps reads and edits simple. Database foreign keys enforce account ownership and catalog relationships. Application checks enforce references inside JSONB. Product prices come from the database at every cart read, preview and placement. Fulfilled order summaries retain the original prices.

## State transitions and trade-offs

1. Match the city and open flag. Apply profile and request restrictions to each concrete ID before ranking. An ETA uses Haversine distance with a 6,371 km radius and rounded-up travel at 20 km/h. Multi-line carts use the longest prep. The only available city fallback is an estimate.
2. A write locks the actor row. Rebuild the cart and validate prices, ownership, diet, exclusions and budget. A successful mutation or profile edit advances the version. Invalid swaps roll back without removing the previous line.
3. Preview captures the version, exact lines, destination and total for five minutes. Genie accepts only a distinct affirmative utterance. An external MCP client is responsible for showing its human the preview. The server can enforce possession, expiry, separate approval stages and state consistency. It cannot prove that a human saw a client’s screen.
4. On placement, re-read locked menu rows. Reject mismatched versions and snapshots. Above ₹2,000 consume the first proof and return a different proof with the original expiry. Final confirmation stores the order and empties the cart in one transaction. A unique constraint on user and version protects the single-order invariant.
5. Derive status at 0, 15, 30, 60 and 120 seconds from the persisted order time. Cancellation remains terminal and is accepted before dispatch at 60 seconds. Polling keeps operation independent of background workers. The clock is a demo simulation separate from the distance-based ETA.

## What still needs verification

The local deployment serves a compiled frontend and FastAPI on one origin. No environment is provisioned by startup. Vercel and Neon are candidates. Check the remote HTTP route, lifespan support, streaming, self-call latency, allowed origins, pool sizes, request limits and account quotas under real deployment conditions. Concurrent edits and placements serialize in PostgreSQL. Conversation turns should be sent sequentially per account. Simultaneous chat tabs can overwrite conversational context, while checkout still enforces the current cart version.
