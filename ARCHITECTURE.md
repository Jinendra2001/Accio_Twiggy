# Proposed architecture

```mermaid
flowchart TD
  Web[React web client] --> Agent[Genie streaming API]
  Agent --> MCP[Authenticated /mcp]
  External[External MCP client] --> MCP
  MCP --> Service[Commerce services]
  HTTP[FastAPI commerce routes] --> Service
  Service --> DB[(PostgreSQL)]
  ZIP[Validated catalog import] --> DB
```

Restaurants own dishes keyed by source ID. Users own profiles, carts, conversations and orders. Cart lines reference dish IDs. A preview binds a user to a cart version, destination, profile and price snapshot. Within one transaction, validate the current state, consume approval and store an immutable order snapshot.

Shared services keep direct calls subject to the same constraints as chat. Routing Genie through MCP adds latency but exercises the same contract as an external client. Stateless hosting makes durable storage necessary. Verify streaming and idle recovery before relying on Vercel and Neon. See [design details](PROJECT_SPEC.md).
