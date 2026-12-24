# Delivery sequence

Use [PROGRESS.md](../PROGRESS.md) for the live checklist and exit criteria.

1. Validate the original ZIP offline. Preserve external IDs, allow duplicate names and reject orphan dishes. Prove invalid input cannot partially replace a catalog.
2. Migrate an isolated PostgreSQL database, seed twice and smoke-test read-only FastAPI lookups.
3. Add identity and search before cart changes. Prove isolation with two users. Add transactional preview, checkout, tracking and cancellation.
4. Exercise all eight tools in MCP Inspector before connecting Genie. Test shared state and stale approvals from both clients.
5. Add the streaming web UI, run end-to-end evaluations and save sanitized evidence. Prioritize required cases before bonus work.
6. With owner approval, verify hosting, public access and walkthrough evidence before submission. Keep deployment and submission separate.
