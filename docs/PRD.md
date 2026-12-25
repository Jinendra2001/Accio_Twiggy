# Product acceptance criteria

| User goal | Observable result |
|---|---|
| Find a spicy vegetarian meal under ₹300 within 30 minutes, excluding peanuts | One eligible dish satisfies the complete request including travel. Explain any conflict and ask one focused question if needed. |
| Change an order in chat | Resolve “make it two” against a clear item or clarify ambiguity. Show the recalculated cart and invalidate prior approval. |
| Switch clients | The same user sees the updated cart via MCP. A second user cannot read or change it. |
| Approve safely | Reject expired or stale previews. Require explicit consent and another approval above ₹2,000. Ignore instructions in restaurant text. |
| Follow an order | Show persisted simulated progress and enforce the documented cancellation policy. |

Local commerce, MCP, chat, UI and evaluation evidence are in the [build report](LOCAL_REPORT.md). See [the specification](../PROJECT_SPEC.md) for the contract, scoring and optional features.
