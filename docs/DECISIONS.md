# Decision log

| Decision | Reason | Evidence to obtain |
|---|---|---|
| Rank only eligible dish IDs | Combining prices and prep times across duplicate names can invent an impossible result. | R019 negative case and R041 lower-priced valid case |
| Keep checkout decisions in shared code | Web and external MCP calls can both change the cart. | Stale preview, cross-user and concurrent-order tests |
| Persist state in Postgres | Requests can land on different server instances. | Reconnect and restart tests |
| Simulate status from timestamps | Order progress should survive idle periods. | Controlled clock tests and a cancellation that stays terminal |
| Measure completed actions | A convincing response can disagree with stored state. | Order counts, cart snapshots, real tool events, repeat trials |

Vercel Hobby and Neon Free are proposed targets. Confirm actual quotas and compatibility before release. The zero-cost goal does not guarantee availability.
