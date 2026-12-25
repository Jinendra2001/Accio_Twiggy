# Twiggy Genie

India AI Open 2026 · AI Engineer Build · Round 2

Genie will help a user find a meal, edit a cart in conversation and approve the exact order they see. A separate MCP client must be able to use the same cart safely. The first design test is simple. If another client edits a cart, an earlier approval must fail.

**Catalog reviewed.** The [offline review](docs/DATASET_REVIEW.md) covers all 40 sample requests. There is no running app, test account, deployment or evaluation score yet.

## Start locally

1. Read [the working instructions](AGENTS.md), [full project specification](PROJECT_SPEC.md) and [milestone checklist](PROGRESS.md).
2. Obtain the v1 archive from section 2 of the specification. Keep it outside Git. Compare its SHA-256 with the recorded digest.
3. Reproduce the catalog findings with the standard library audit below. The [implementation plan](docs/IMPLEMENTATION_PLAN.md) describes the application loader, database and API checks still to build.

```sh
python3 evals/catalog_audit.py ~/Downloads/1797832421911-twiggy_genie_v1.zip --compare ~/Downloads/twiggy_genie_v1
```

Omit `--compare` if you have only the ZIP. The audit interprets the supplied phrases offline. Keep its case logic out of the app and the end-to-end scorer.

## Review

- [Brief](docs/BRIEF.md) and [product acceptance criteria](docs/PRD.md)
- [Proposed architecture](ARCHITECTURE.md) and [decision rationale](docs/DECISIONS.md)
- [Test plan](docs/TEST_PLAN.md) and [AI assistance record](AI_WORK_LOG.md)

Before submission, document setup, test access, MCP connection, actual evaluation metrics and limitations. Keep this repository private during preparation. Obtain explicit owner approval before making it public for submission.
