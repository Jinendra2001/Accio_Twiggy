# AI assistance record

## 24 December 2026 · Planning

Codex summarized the signed-in brief, inspected the dataset and proposed the catalog experiment, architecture and test cases. The initial documentation uses the three saved planning files. During repository setup Codex compared the local ZIP digest with the recorded SHA-256. No application code, live model evaluation or deployment was performed.

Candidate review remains open. Record corrections and decisions after review. For each future milestone, include the assistance received, what was accepted or changed, the command and observed result, and unresolved limitations. Keep raw chats, credentials and personal data out of this log.

## 25 December 2026 · Catalog feasibility

Codex compared the six extracted files against the archive, verified CSV/JSON agreement and ran the [offline audit](evals/catalog_audit.py). It identified eight absent local targets and constructed three real carts around ₹2,000. The [review](docs/DATASET_REVIEW.md) documents the interpretation of the 13 phrases and the proposed ETA and missing-budget defaults. Candidate review and application tests are pending.

## 25 December 2026 · Local application

At the candidate’s request, Codex implemented and committed the local application in feature-sized changes. The stack uses Python 3.12, PostgreSQL, FastAPI, the MCP SDK, React and TypeScript. Codex generated the source, original interface illustrations, tests and documentation. It ran the local checks and edited the implementation in response to failures. Candidate review and independent explanation remain pending.

| Observation | Design decision or correction | Verification |
|---|---|---|
| A late validation failure could leave partial catalog data | Use one transaction for both tables and validate before import | Two seeds preserved counts. A forced final-row constraint failure rolled back the earlier changed restaurant. |
| A strict response schema rejected SQLAlchemy row mappings | Convert rows to plain objects before schema validation | R001 and R041 passed through the actual local HTTP endpoint. |
| The R019 negative search unexpectedly returned D0459 | Keep exact labels separate from a partial name search. Ask before substituting the Special. | Exact and partial searches plus a conversation regression passed. |
| A cart could exceed a request ceiling when a different line was added | Check the whole cart against active caps and exclusions | Direct multi-line budget and dairy tests passed. |
| A phone preview split a price and partly hid consent | Keep prices on one line and update scroll when controls render | Chrome and WebKit exercised the compiled app at two widths, including a viewport assertion. |

The optional Agents SDK integration was exercised with a simulated provider response, including a deliberate dish and budget mismatch. The real local HTTP evaluation ran without an external model. No payment, public deployment or external submission was made. See [local results](docs/LOCAL_REPORT.md) for coverage and limits.

## 26 December 2026 · Guardrails and cloud verification

The candidate questioned where validation happened between agent and MCP calls. Codex enabled MCP input validation, added checks before and after tool calls and wrote tests with deliberately inconsistent results. These include a wrong subtotal, a changed delivery address, altered spice and allergen values, and mismatched tracking IDs. The planner tests use a test double.

A WebKit regression caught a new order still constrained to a previously unavailable restaurant. Reproduce with “Order from Spice House 7, whatever they recommend” followed by “Order something spicy under 300 in 30 minutes, no peanuts”. A new order now leaves the old restaurant selection while preserving safety limits. Both browser engines passed after the fix. The [hosted job](https://github.com/Jinendra2001/Accio_Twiggy/actions/runs/51940074616) repeated the backend and intent suites. Candidate review of the changes and a live model trial remain open.

## 27 December 2026 · Release preparation

At the candidate's request, Codex revalidated and fast-forwarded main. It added the Vercel configuration and an in-process HTTP option to avoid function-to-function calls while keeping authenticated MCP protocol handling. The new smoke check covers two accounts, eight tools, stale approval after a second client edits the cart, proof reuse and simulated cancellation. The package passed 86 backend tests, 12 browser tests and all 40 local behavior cases. A live model was not used. See [progress](PROGRESS.md) for the distinction between local checks and a public release.

## 27 December 2026 · Public release

The candidate signed into Vercel and requested deployment. Codex configured Vercel Hobby and Neon Free, verified the empty database and loaded the checksum-verified v1 catalog. The Chrome desktop test timed out waiting for an edited order. Codex moved the API to the database region and repeated the unchanged tests. Both browser engines passed at both widths. The [public run](evals/results/vercel-v1.json) used the rule-based interpreter. The optional model, hidden evaluation and candidate walkthrough remain untested.
